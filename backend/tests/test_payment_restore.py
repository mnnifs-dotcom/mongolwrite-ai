from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.payment_restore import (
    LAST4_LEN,
    admin_replace_accounts,
    admin_snapshot,
    claim_account,
    last4,
    list_public_accounts,
    mask_account,
    normalize_account,
    parse_accounts_text,
    public_status,
)
from app.core.users import get_user, public_user, upsert_google_user
from app.main import app


def test_normalize_and_mask() -> None:
    assert normalize_account("5001-234-567") == "5001234567"
    assert last4("5001234567") == "4567"
    assert mask_account("5001234567") == "500123" + ("•" * LAST4_LEN)
    assert LAST4_LEN == 4


def test_parse_accounts_text() -> None:
    rows = parse_accounts_text(
        """
        # comment
        5001234567
        5009 8765 43 Golomt
        12
        5001234567
        """
    )
    assert rows == [("5001234567", ""), ("5009876543", "Golomt")]


def test_claim_grants_pro_3m(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.core.payment_restore.persist_dir", lambda: tmp_path)
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)

    snap = admin_replace_accounts("5001234567\n50099998888 Note")
    assert snap["count"] == 2
    assert snap["available"] == 2

    public = list_public_accounts()
    assert public["count"] == 2
    assert all("account_number" not in row for row in public["items"])
    assert all(row["masked"].endswith("••••") for row in public["items"])

    upsert_google_user(sub="u-restore-1", email="restore@example.com", name="R")
    target = next(row for row in public["items"] if row["masked"].startswith("500123"))
    result = claim_account(
        account_id=target["id"],
        last_four="4567",
        user_id="u-restore-1",
        email="restore@example.com",
    )
    assert result["ok"] is True
    assert result["plan"] == "pro_3m"
    assert result["user"]["plan"] == "pro_3m"
    assert result["user"]["is_paid"] is True

    row = get_user("u-restore-1")
    assert row is not None
    assert public_user(row)["plan"] == "pro_3m"

    after = list_public_accounts()
    assert after["count"] == 1
    assert target["id"] not in {item["id"] for item in after["items"]}
    assert result["remaining"] == 1
    assert result["enabled"] is True
    assert public_status()["enabled"] is True

    snap = admin_snapshot()
    assert snap["available"] == 1
    assert snap["claimed"] == 1
    assert any(not row["available"] and row["id"] == target["id"] for row in snap["items"])
    assert all(row["id"] != target["id"] or not row["available"] for row in snap["items"])

    try:
        claim_account(
            account_id=target["id"],
            last_four="4567",
            user_id="u-restore-2",
            email="other@example.com",
        )
        raise AssertionError("reuse should fail")
    except ValueError as exc:
        assert "ашиглагдсан" in str(exc) or "нээгдсэн" in str(exc)

    # Claim the last remaining account — restore UI must turn off.
    last = list_public_accounts()["items"][0]
    finished = claim_account(
        account_id=last["id"],
        last_four=last4("50099998888"),
        user_id="u-restore-1",
        email="restore@example.com",
    )
    assert finished["remaining"] == 0
    assert finished["enabled"] is False
    assert list_public_accounts()["count"] == 0
    assert public_status()["enabled"] is False
    assert public_status()["available"] == 0


def test_wrong_last4_rejected(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.core.payment_restore.persist_dir", lambda: tmp_path)
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    admin_replace_accounts("5001234567")
    upsert_google_user(sub="u-bad", email="bad@example.com")
    account_id = list_public_accounts()["items"][0]["id"]
    try:
        claim_account(
            account_id=account_id,
            last_four="0000",
            user_id="u-bad",
            device_id="testdevice01",
        )
        raise AssertionError("wrong last4 should fail")
    except ValueError as exc:
        assert "таарахгүй" in str(exc)
    assert list_public_accounts()["count"] == 1
    assert get_user("u-bad")["plan"] == "trial"


def test_five_wrong_attempts_blocks_device(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.core.payment_restore.persist_dir", lambda: tmp_path)
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    admin_replace_accounts("5001234567")
    upsert_google_user(sub="u-lock", email="lock@example.com")
    account_id = list_public_accounts()["items"][0]["id"]
    device = "lockdevice99"
    for _ in range(4):
        try:
            claim_account(
                account_id=account_id,
                last_four="0000",
                user_id="u-lock",
                device_id=device,
            )
            raise AssertionError("expected fail")
        except ValueError as exc:
            assert "таарахгүй" in str(exc)
    try:
        claim_account(
            account_id=account_id,
            last_four="0000",
            user_id="u-lock",
            device_id=device,
        )
        raise AssertionError("expected block")
    except ValueError as exc:
        assert str(exc) == "Сэргээх боломжгүй."
    assert public_status(device_id=device)["enabled"] is False
    assert public_status(device_id=device)["blocked"] is True
    # Rotating the device header does not reset the user's attempts.
    assert public_status(device_id="otherdevice1")["enabled"] is True
    try:
        claim_account(
            account_id=account_id, last_four="4567", user_id="u-lock", device_id="otherdevice1"
        )
        raise AssertionError("expected block")
    except ValueError as exc:
        assert str(exc) == "Сэргээх боломжгүй."
    upsert_google_user(sub="u-other", email="other@example.com")
    ok = claim_account(
        account_id=account_id,
        last_four="4567",
        user_id="u-other",
        device_id="otherdevice1",
    )
    assert ok["ok"] is True


def test_restore_api_flow(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.core.payment_restore.persist_dir", lambda: tmp_path)
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    monkeypatch.setattr("app.core.auth.settings.admin_username", "admin")
    monkeypatch.setattr("app.core.auth.settings.admin_password", "secret")
    monkeypatch.setattr("app.core.auth.settings.app_env", "development")
    monkeypatch.setattr(
        "app.api.routes_auth.settings.google_client_id",
        "test-client.apps.googleusercontent.com",
    )

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "sub": "api-restore-1",
                "email": "api-restore@example.com",
                "name": "Api",
                "picture": "", "aud": "test-client.apps.googleusercontent.com", "email_verified": True,
            }

    monkeypatch.setattr("app.api.routes_auth.httpx.get", lambda *args, **kwargs: FakeResponse())

    client = TestClient(app)
    login = client.post(
        "/api/v1/auth/google",
        json={"access_token": "ya29.fake"},
        headers={"X-MW-Device-Id": "testdevice99"},
    )
    assert login.status_code == 200

    denied = client.get("/api/v1/admin/payment-restore")
    assert denied.status_code in {401, 403}

    admin_login = client.post(
        "/api/v1/admin/login",
        json={"username": "admin", "password": "secret"},
    )
    assert admin_login.status_code == 200

    imported = client.post(
        "/api/v1/admin/payment-restore",
        json={"accounts_text": "5111222333\n5444555666 Khan", "replace": False},
    )
    assert imported.status_code == 200
    body = imported.json()
    assert body["count"] == 2
    assert body["available"] == 2

    status = client.get("/api/v1/billing/restore/status")
    assert status.status_code == 200
    assert status.json()["enabled"] is True
    assert status.json()["available"] == 2

    listed = client.get(
        "/api/v1/billing/restore/accounts",
        headers={"X-MW-Device-Id": "testdevice99"},
    )
    assert listed.status_code == 200
    items = listed.json()["items"]
    assert len(items) == 2
    target = next(row for row in items if row["masked"].startswith("511122"))

    bad = client.post(
        "/api/v1/billing/restore/claim",
        headers={"X-MW-Device-Id": "testdevice99"},
        json={"account_id": target["id"], "last4": "0000"},
    )
    assert bad.status_code == 400

    ok = client.post(
        "/api/v1/billing/restore/claim",
        headers={"X-MW-Device-Id": "testdevice99"},
        json={"account_id": target["id"], "last4": "2333"},
    )
    assert ok.status_code == 200
    payload = ok.json()
    assert payload["ok"] is True
    assert payload["user"]["plan"] == "pro_3m"
    assert payload["user"]["is_paid"] is True
    assert payload["remaining"] == 1
    assert payload["enabled"] is True

    again = client.post(
        "/api/v1/billing/restore/claim",
        headers={"X-MW-Device-Id": "testdevice99"},
        json={"account_id": target["id"], "last4": "2333"},
    )
    assert again.status_code == 400

    snap = client.get("/api/v1/admin/payment-restore")
    assert snap.status_code == 200
    assert snap.json()["claimed"] == 1
    assert snap.json()["available"] == 1
    # Claimed account is no longer in the live selectable pool.
    live_ids = {
        row["id"] for row in snap.json()["items"] if row.get("available")
    }
    assert target["id"] not in live_ids
