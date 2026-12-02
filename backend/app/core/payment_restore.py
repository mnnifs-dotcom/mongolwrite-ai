"""One-time bank-account verification to restore lost paid subscriptions.

Admin pastes QPay payer account numbers. Signed-in users pick a masked
account and enter the last 4 digits. On match we grant pro_3m and mark
that account claimed so it cannot be reused.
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

from app.core.users import activate_plan_for_user, public_user
from app.engine.dictionary import persist_dir

_lock = threading.Lock()
RESTORE_PLAN_ID = "pro_3m"
LAST4_LEN = 4
MIN_ACCOUNT_DIGITS = 5  # at least 1 visible prefix digit + 4 secret
_DIGITS_RE = re.compile(r"\D+")


def _path() -> Path:
    return persist_dir() / "payment_restore.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _empty() -> dict[str, Any]:
    return {"accounts": [], "updated_at": None}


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
    accounts = raw.get("accounts")
    if not isinstance(accounts, list):
        accounts = []
    cleaned: list[dict[str, Any]] = []
    for item in accounts:
        if not isinstance(item, dict):
            continue
        number = normalize_account(str(item.get("account_number") or ""))
        if len(number) < MIN_ACCOUNT_DIGITS:
            continue
        cleaned.append(
            {
                "id": str(item.get("id") or _account_id(number)),
                "account_number": number,
                "note": str(item.get("note") or "").strip()[:120],
                "claimed_by": item.get("claimed_by") or None,
                "claimed_email": item.get("claimed_email") or None,
                "claimed_at": item.get("claimed_at") or None,
                "created_at": item.get("created_at") or _now(),
            }
        )
    return {"accounts": cleaned, "updated_at": raw.get("updated_at")}


def _save(data: dict[str, Any]) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = _now()
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def normalize_account(value: str) -> str:
    """Keep digits only."""
    return _DIGITS_RE.sub("", (value or "").strip())


def _account_id(number: str) -> str:
    digest = hashlib.sha256(number.encode("utf-8")).hexdigest()[:16]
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
        "available": not bool(row.get("claimed_by")),
    }


def _admin_row(row: dict[str, Any]) -> dict[str, Any]:
    number = str(row["account_number"])
    return {
        "id": row["id"],
        "account_number": number,
        "masked": mask_account(number),
        "note": row.get("note") or "",
        "claimed_by": row.get("claimed_by"),
        "claimed_email": row.get("claimed_email"),
        "claimed_at": row.get("claimed_at"),
        "created_at": row.get("created_at"),
        "available": not bool(row.get("claimed_by")),
    }


def list_public_accounts() -> dict[str, Any]:
    """Masked accounts still available to claim (signed-in users)."""
    with _lock:
        data = _load()
        items = [_public_row(row) for row in data["accounts"] if not row.get("claimed_by")]
    return {"items": items, "count": len(items), "last4_len": LAST4_LEN}


def admin_snapshot() -> dict[str, Any]:
    with _lock:
        data = _load()
        items = [_admin_row(row) for row in data["accounts"]]
    available = sum(1 for row in items if row["available"])
    claimed = len(items) - available
    return {
        "items": items,
        "count": len(items),
        "available": available,
        "claimed": claimed,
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
        # Split note on first run of whitespace / comma / tab after digits block.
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

    replace=False (default): append new numbers; keep existing claimed rows.
    replace=True: drop unclaimed rows and rebuild from text; keep claimed history.
    """
    parsed = parse_accounts_text(text)
    if not parsed and not replace:
        raise ValueError("Дансны дугаар олдсонгүй. Нэг мөрөнд нэг данс бичнэ үү.")

    with _lock:
        data = _load()
        claimed_keep = [row for row in data["accounts"] if row.get("claimed_by")]

        if replace:
            by_number = {str(row["account_number"]): dict(row) for row in claimed_keep}
        else:
            by_number = {str(row["account_number"]): dict(row) for row in data["accounts"]}

        added = 0
        for number, note in parsed:
            if number in by_number:
                if note and not by_number[number].get("note"):
                    by_number[number]["note"] = note
                continue
            by_number[number] = {
                "id": _account_id(number),
                "account_number": number,
                "note": note,
                "claimed_by": None,
                "claimed_email": None,
                "claimed_at": None,
                "created_at": _now(),
            }
            added += 1

        if replace:
            # Drop unclaimed that are not in the new paste.
            keep_numbers = {number for number, _ in parsed} | {
                str(row["account_number"]) for row in claimed_keep
            }
            by_number = {key: value for key, value in by_number.items() if key in keep_numbers}

        data["accounts"] = sorted(
            by_number.values(),
            key=lambda row: (bool(row.get("claimed_by")), str(row.get("account_number") or "")),
        )
        _save(data)

    snap = admin_snapshot()
    snap["added"] = added
    snap["ok"] = True
    return snap


def admin_clear_unclaimed() -> dict[str, Any]:
    with _lock:
        data = _load()
        data["accounts"] = [row for row in data["accounts"] if row.get("claimed_by")]
        _save(data)
    return admin_snapshot()


def claim_account(
    *,
    account_id: str,
    last_four: str,
    user_id: str,
    email: str = "",
) -> dict[str, Any]:
    """Verify last 4 digits and grant pro_3m. Raises ValueError on failure."""
    account_id = (account_id or "").strip()
    digits = normalize_account(last_four)
    if not account_id:
        raise ValueError("Данс сонгоогүй")
    if len(digits) != LAST4_LEN or not digits.isdigit():
        raise ValueError(f"Төгсгөлийн {LAST4_LEN} орон оруулна уу")

    with _lock:
        data = _load()
        target: dict[str, Any] | None = None
        for row in data["accounts"]:
            if str(row.get("id")) == account_id:
                target = row
                break
        if target is None:
            raise ValueError("Данс олдсонгүй")
        if target.get("claimed_by"):
            if str(target.get("claimed_by")) == str(user_id):
                raise ValueError("Энэ дансаар аль хэдийн эрх нээгдсэн")
            raise ValueError("Энэ данс аль хэдийн ашиглагдсан")

        expected = last4(str(target["account_number"]))
        # Constant-time compare; pad to same length for safety.
        if not hmac.compare_digest(expected, digits):
            raise ValueError("Төгсгөлийн дугаар таарахгүй байна")

        # Mark claimed before granting plan so a crash mid-flight still blocks reuse.
        target["claimed_by"] = user_id
        target["claimed_email"] = (email or "").strip()[:200] or None
        target["claimed_at"] = _now()
        _save(data)
        masked = mask_account(str(target["account_number"]))

    row = activate_plan_for_user(user_id, RESTORE_PLAN_ID)
    if not row:
        # Extremely unlikely after login; roll claim back so user can retry.
        with _lock:
            data = _load()
            for item in data["accounts"]:
                if str(item.get("id")) == account_id and str(item.get("claimed_by")) == str(user_id):
                    item["claimed_by"] = None
                    item["claimed_email"] = None
                    item["claimed_at"] = None
                    _save(data)
                    break
        raise ValueError("Хэрэглэгч олдсонгүй")

    return {
        "ok": True,
        "masked": masked,
        "plan": RESTORE_PLAN_ID,
        "user": public_user(row),
        "message": "Өмнөх төлбөр баталгаажлаа. 3 сарын эрх нээгдлээ.",
    }
