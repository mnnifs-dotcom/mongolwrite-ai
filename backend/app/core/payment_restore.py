"""One-time bank-account verification to restore lost paid subscriptions.

Admin pastes QPay payer account numbers. Signed-in users pick a masked
account and enter the last 4 digits. On match we grant pro_3m, remove that
account from the live list, and archive the claim so it cannot be reused.
When no accounts remain, the public restore entry point is hidden.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.users import activate_plan_for_user, normalize_device_id, public_user
from app.engine.dictionary import persist_dir

_lock = threading.Lock()
RESTORE_PLAN_ID = "pro_3m"
LAST4_LEN = 4
MIN_ACCOUNT_DIGITS = 5  # at least 1 visible prefix digit + 4 secret
MAX_WRONG_ATTEMPTS = 5
MAX_ACCOUNT_ATTEMPTS = 10
BLOCKED_DETAIL = "Сэргээх боломжгүй."
_DIGITS_RE = re.compile(r"\D+")


def _path() -> Path:
    return persist_dir() / "payment_restore.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _empty() -> dict[str, Any]:
    return {"accounts": [], "claims": [], "devices": {}, "updated_at": None}


def _normalize_claim(item: dict[str, Any]) -> dict[str, Any] | None:
    number = normalize_account(str(item.get("account_number") or ""))
    if len(number) < MIN_ACCOUNT_DIGITS:
        return None
    return {
        "id": str(item.get("id") or _account_id(number)),
        "account_number": number,
        "masked": mask_account(number),
        "note": str(item.get("note") or "").strip()[:120],
        "claimed_by": item.get("claimed_by") or None,
        "claimed_email": item.get("claimed_email") or None,
        "claimed_at": item.get("claimed_at") or _now(),
    }


def _load() -> dict[str, Any]:
    path = _path()
    if not path.is_file():
        return _empty()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return _empty()
    if not isinstance(raw, dict):
        return _empty()

    claims_raw = raw.get("claims")
    claims: list[dict[str, Any]] = []
    if isinstance(claims_raw, list):
        for item in claims_raw:
            if not isinstance(item, dict):
                continue
            claim = _normalize_claim(item)
            if claim:
                claims.append(claim)

    claimed_numbers = {str(row["account_number"]) for row in claims}
    accounts: list[dict[str, Any]] = []
    legacy_accounts = raw.get("accounts")
    if isinstance(legacy_accounts, list):
        for item in legacy_accounts:
            if not isinstance(item, dict):
                continue
            number = normalize_account(str(item.get("account_number") or ""))
            if len(number) < MIN_ACCOUNT_DIGITS:
                continue
            # Migrate previously marked-claimed rows into claims and drop from live list.
            if item.get("claimed_by"):
                if number not in claimed_numbers:
                    claim = _normalize_claim(item)
                    if claim:
                        claims.append(claim)
                        claimed_numbers.add(number)
                continue
            if number in claimed_numbers:
                continue
            accounts.append(
                {
                    "id": _account_id(number),
                    "account_number": number,
                    "note": str(item.get("note") or "").strip()[:120],
                    "created_at": item.get("created_at") or _now(),
                }
            )

    devices_raw = raw.get("devices")
    devices: dict[str, dict[str, Any]] = {}
    if isinstance(devices_raw, dict):
        for key, value in devices_raw.items():
            device_id = normalize_device_id(str(key))
            if not device_id or not isinstance(value, dict):
                continue
            try:
                fails = max(0, int(value.get("fails") or 0))
            except (TypeError, ValueError):
                fails = 0
            devices[device_id] = {
                "fails": fails,
                "blocked": bool(value.get("blocked")) or fails >= MAX_WRONG_ATTEMPTS,
                "updated_at": value.get("updated_at") or None,
            }

    return {
        "accounts": accounts,
        "claims": claims,
        "devices": devices,
        "updated_at": raw.get("updated_at"),
    }


def _save(data: dict[str, Any]) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = _now()
    if "devices" not in data or not isinstance(data.get("devices"), dict):
        data["devices"] = {}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _device_row(data: dict[str, Any], device_id: str | None) -> dict[str, Any] | None:
    normalized = normalize_device_id(device_id)
    if not normalized:
        return None
    devices = data.setdefault("devices", {})
    if not isinstance(devices, dict):
        data["devices"] = {}
        devices = data["devices"]
    row = devices.get(normalized)
    if not isinstance(row, dict):
        row = {"fails": 0, "blocked": False, "updated_at": None}
        devices[normalized] = row
    return row


def device_is_blocked(device_id: str | None) -> bool:
    normalized = normalize_device_id(device_id)
    if not normalized:
        return False
    with _lock:
        data = _load()
        row = data.get("devices", {}).get(normalized)
        if not isinstance(row, dict):
            return False
        return bool(row.get("blocked")) or int(row.get("fails") or 0) >= MAX_WRONG_ATTEMPTS


def _scope_key(scope: str, value: str) -> str:
    return f"{scope}_{hashlib.sha256(value.encode('utf-8')).hexdigest()[:32]}"


def _fails(data: dict[str, Any], key: str) -> int:
    row = data.get("devices", {}).get(key)
    return int(row.get("fails") or 0) if isinstance(row, dict) else 0


def _record_failed_attempt(data: dict[str, Any], device_id: str | None) -> None:
    row = _device_row(data, device_id)
    if row is None:
        return
    fails = int(row.get("fails") or 0) + 1
    row["fails"] = fails
    row["blocked"] = fails >= MAX_WRONG_ATTEMPTS
    row["updated_at"] = _now()


def _clear_device_fails(data: dict[str, Any], device_id: str | None) -> None:
    row = _device_row(data, device_id)
    if row is None:
        return
    row["fails"] = 0
    row["blocked"] = False
    row["updated_at"] = _now()


def normalize_account(value: str) -> str:
    """Keep digits only."""
    return _DIGITS_RE.sub("", (value or "").strip())


def _account_id(number: str) -> str:
    # Keyed, so the public id cannot be used to brute-force the hidden digits.
    digest = hmac.new(
        settings.secret_key.encode("utf-8"), f"restore:{number}".encode(), hashlib.sha256
    ).hexdigest()[:24]
    return f"acc_{digest}"


def mask_account(number: str) -> str:
    """Show prefix digits; hide the last 4 as bullets."""
    digits = normalize_account(number)
    if len(digits) < MIN_ACCOUNT_DIGITS:
        return "••••"
    return f"{digits[:-LAST4_LEN]}{'•' * LAST4_LEN}"


def last4(number: str) -> str:
    digits = normalize_account(number)
    if len(digits) < LAST4_LEN:
        return ""
    return digits[-LAST4_LEN:]


def _public_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "masked": mask_account(str(row["account_number"])),
        "available": True,
    }


def _admin_account_row(row: dict[str, Any]) -> dict[str, Any]:
    number = str(row["account_number"])
    return {
        "id": row["id"],
        "account_number": number,
        "masked": mask_account(number),
        "note": row.get("note") or "",
        "claimed_by": None,
        "claimed_email": None,
        "claimed_at": None,
        "created_at": row.get("created_at"),
        "available": True,
    }


def _admin_claim_row(row: dict[str, Any]) -> dict[str, Any]:
    number = str(row["account_number"])
    return {
        "id": row["id"],
        "account_number": number,
        "masked": row.get("masked") or mask_account(number),
        "note": row.get("note") or "",
        "claimed_by": row.get("claimed_by"),
        "claimed_email": row.get("claimed_email"),
        "claimed_at": row.get("claimed_at"),
        "created_at": None,
        "available": False,
    }


def public_status(*, device_id: str | None = None) -> dict[str, Any]:
    """Lightweight flag for hiding the restore button when the list is empty."""
    with _lock:
        data = _load()
        available = len(data["accounts"])
        blocked = False
        normalized = normalize_device_id(device_id)
        if normalized:
            row = data.get("devices", {}).get(normalized)
            if isinstance(row, dict):
                blocked = bool(row.get("blocked")) or int(row.get("fails") or 0) >= MAX_WRONG_ATTEMPTS
    enabled = available > 0 and not blocked
    return {
        "enabled": enabled,
        "available": available if enabled else 0,
        "blocked": blocked,
        "last4_len": LAST4_LEN,
    }


def list_public_accounts(
    *, device_id: str | None = None, user_id: str | None = None
) -> dict[str, Any]:
    """Masked accounts still available to claim (signed-in users)."""
    if device_is_blocked(device_id):
        raise ValueError(BLOCKED_DETAIL)
    if user_id and device_is_blocked(_scope_key("user", str(user_id))):
        raise ValueError(BLOCKED_DETAIL)
    with _lock:
        data = _load()
        items = [
            _public_row(row)
            for row in data["accounts"]
            if _fails(data, _scope_key("acct", str(row["account_number"]))) < MAX_ACCOUNT_ATTEMPTS
        ]
    return {
        "items": items,
        "count": len(items),
        "enabled": len(items) > 0,
        "last4_len": LAST4_LEN,
    }


def admin_snapshot() -> dict[str, Any]:
    with _lock:
        data = _load()
        live = [_admin_account_row(row) for row in data["accounts"]]
        claimed_rows = [_admin_claim_row(row) for row in data["claims"]]
        # Newest claims first, then remaining live accounts.
        items = live + sorted(
            claimed_rows,
            key=lambda row: str(row.get("claimed_at") or ""),
            reverse=True,
        )
    return {
        "items": items,
        "count": len(live) + len(claimed_rows),
        "available": len(live),
        "claimed": len(claimed_rows),
        "enabled": len(live) > 0,
        "last4_len": LAST4_LEN,
        "updated_at": data.get("updated_at"),
    }


def parse_accounts_text(text: str) -> list[tuple[str, str]]:
    """Parse pasted lines into (account_number, note) pairs.

    Accepts one account per line. Optional note after whitespace/comma/tab.
    """
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([0-9][0-9\s\-.]{3,})(?:[\s,;|\t]+(.+))?$", line)
        if match:
            number = normalize_account(match.group(1))
            note = (match.group(2) or "").strip()
        else:
            parts = re.split(r"[\s,;|\t]+", line, maxsplit=1)
            number = normalize_account(parts[0])
            note = parts[1].strip() if len(parts) > 1 else ""
        if len(number) < MIN_ACCOUNT_DIGITS:
            continue
        if number in seen:
            continue
        seen.add(number)
        out.append((number, note[:120]))
    return out


def admin_replace_accounts(text: str, *, replace: bool = False) -> dict[str, Any]:
    """Load accounts from pasted text.

    replace=False (default): append new numbers; keep claims + existing live rows.
    replace=True: rebuild live list from text; never re-add already claimed numbers.
    """
    parsed = parse_accounts_text(text)
    if not parsed and not replace:
        raise ValueError("Дансны дугаар олдсонгүй. Нэг мөрөнд нэг данс бичнэ үү.")

    with _lock:
        data = _load()
        claimed_numbers = {str(row["account_number"]) for row in data["claims"]}

        if replace:
            by_number: dict[str, dict[str, Any]] = {}
        else:
            by_number = {str(row["account_number"]): dict(row) for row in data["accounts"]}

        added = 0
        skipped_claimed = 0
        for number, note in parsed:
            if number in claimed_numbers:
                skipped_claimed += 1
                continue
            if number in by_number:
                if note and not by_number[number].get("note"):
                    by_number[number]["note"] = note
                continue
            by_number[number] = {
                "id": _account_id(number),
                "account_number": number,
                "note": note,
                "created_at": _now(),
            }
            added += 1

        if replace:
            keep_numbers = {number for number, _ in parsed if number not in claimed_numbers}
            by_number = {key: value for key, value in by_number.items() if key in keep_numbers}

        data["accounts"] = sorted(
            by_number.values(),
            key=lambda row: str(row.get("account_number") or ""),
        )
        _save(data)

    snap = admin_snapshot()
    snap["added"] = added
    snap["skipped_claimed"] = skipped_claimed
    snap["ok"] = True
    return snap


def admin_clear_unclaimed() -> dict[str, Any]:
    with _lock:
        data = _load()
        data["accounts"] = []
        _save(data)
    return admin_snapshot()


def claim_account(
    *,
    account_id: str,
    last_four: str,
    user_id: str,
    email: str = "",
    device_id: str | None = None,
) -> dict[str, Any]:
    """Verify last 4 digits, remove account from the live list, grant pro_3m."""
    account_id = (account_id or "").strip()
    digits = normalize_account(last_four)
    if not account_id:
        raise ValueError("Данс сонгоогүй")
    if len(digits) != LAST4_LEN or not digits.isdigit():
        raise ValueError(f"Төгсгөлийн {LAST4_LEN} орон оруулна уу")
    if device_is_blocked(device_id):
        raise ValueError(BLOCKED_DETAIL)

    user_key = _scope_key("user", str(user_id))
    with _lock:
        data = _load()
        if _fails(data, user_key) >= MAX_WRONG_ATTEMPTS:
            raise ValueError(BLOCKED_DETAIL)
        normalized = normalize_device_id(device_id)
        if normalized:
            row = data.get("devices", {}).get(normalized)
            if isinstance(row, dict) and (
                bool(row.get("blocked")) or int(row.get("fails") or 0) >= MAX_WRONG_ATTEMPTS
            ):
                raise ValueError(BLOCKED_DETAIL)

        target: dict[str, Any] | None = None
        target_index = -1
        for index, row in enumerate(data["accounts"]):
            if str(row.get("id")) == account_id:
                target = row
                target_index = index
                break
        if target is None:
            # Already claimed / removed.
            for claim in data["claims"]:
                if str(claim.get("id")) == account_id:
                    if str(claim.get("claimed_by")) == str(user_id):
                        raise ValueError("Энэ дансаар аль хэдийн эрх нээгдсэн")
                    raise ValueError("Энэ данс аль хэдийн ашиглагдсан")
            raise ValueError("Данс олдсонгүй")

        acct_key = _scope_key("acct", str(target["account_number"]))
        if _fails(data, acct_key) >= MAX_ACCOUNT_ATTEMPTS:
            raise ValueError(BLOCKED_DETAIL)
        expected = last4(str(target["account_number"]))
        if not hmac.compare_digest(expected, digits):
            _record_failed_attempt(data, device_id)
            _record_failed_attempt(data, user_key)
            acct_row = _device_row(data, acct_key)
            if acct_row is not None:
                acct_row["fails"] = int(acct_row.get("fails") or 0) + 1
                acct_row["updated_at"] = _now()
            blocked_now = (
                _fails(data, user_key) >= MAX_WRONG_ATTEMPTS
                or (normalized is not None and _fails(data, normalized) >= MAX_WRONG_ATTEMPTS)
            )
            _save(data)
            if blocked_now:
                raise ValueError(BLOCKED_DETAIL)
            raise ValueError("Төгсгөлийн дугаар таарахгүй байна")

        claim = {
            "id": target["id"],
            "account_number": target["account_number"],
            "masked": mask_account(str(target["account_number"])),
            "note": target.get("note") or "",
            "claimed_by": user_id,
            "claimed_email": (email or "").strip()[:200] or None,
            "claimed_at": _now(),
        }
        # Remove from live list immediately so other users no longer see it.
        data["accounts"].pop(target_index)
        data["claims"].append(claim)
        _clear_device_fails(data, device_id)
        _clear_device_fails(data, user_key)
        remaining = len(data["accounts"])
        _save(data)
        masked = claim["masked"]

    row = activate_plan_for_user(user_id, RESTORE_PLAN_ID)
    if not row:
        # Extremely unlikely after login; put the account back so the user can retry.
        with _lock:
            data = _load()
            data["claims"] = [
                item
                for item in data["claims"]
                if not (
                    str(item.get("id")) == account_id
                    and str(item.get("claimed_by")) == str(user_id)
                )
            ]
            data["accounts"].append(
                {
                    "id": claim["id"],
                    "account_number": claim["account_number"],
                    "note": claim.get("note") or "",
                    "created_at": _now(),
                }
            )
            _save(data)
        raise ValueError("Хэрэглэгч олдсонгүй")

    return {
        "ok": True,
        "masked": masked,
        "plan": RESTORE_PLAN_ID,
        "remaining": remaining,
        "enabled": remaining > 0,
        "user": public_user(row),
        "message": "Өмнөх төлбөр баталгаажлаа. 3 сарын эрх нээгдлээ.",
    }
