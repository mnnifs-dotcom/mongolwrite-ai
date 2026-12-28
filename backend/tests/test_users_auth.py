from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.plans import get_plan, list_plans
from app.core.users import public_user, upsert_google_user
from app.main import app


def test_plans_catalog() -> None:
    plans = list_plans()
    assert {row["id"] for row in plans} == {"free", "pro_3m", "pro_year"}
    assert get_plan("pro_year")["price_mnt"] == 19_900
    assert get_plan("pro_3m")["price_mnt"] == 6_000


def test_upsert_google_user(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    first = upsert_google_user(sub="abc", email="a@example.com", name="A", picture="")
    assert first["plan"] == "trial"
    assert first["trial_used"] is True
    assert first["plan_expires_at"]
    pub = public_user(first)
    assert pub["plan"] == "trial"
    assert pub["is_paid"] is True
    assert pub["is_trial"] is True
    assert pub["entitlements"]["check_max_chars"] == 500_000
    second = upsert_google_user(sub="abc", email="a@example.com", name="A2", picture="")
    assert second["name"] == "A2"
    assert second["plan"] == "trial"  # login again does not reset trial
    assert public_user(second)["email"] == "a@example.com"


def test_upsert_merges_restored_email_placeholder(tmp_path, monkeypatch) -> None:
    """After volume loss, restored rows may use restore:<email> ids — keep plan on Google login."""
    import json

    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    placeholder = "restore:paid@example.com"
    (tmp_path / "users.json").write_text(
        json.dumps(
            {
                "users": {
                    placeholder: {
                        "id": placeholder,
                        "email": "paid@example.com",
                        "name": "Paid User",
                        "picture": "",
                        "plan": "pro_3m",
                        "plan_expires_at": "2099-06-01T00:00:00+00:00",
                        "trial_used": True,
                        "created_at": "2026-09-01T00:00:00+00:00",
                        "last_login_at": "2026-09-01T00:00:00+00:00",
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    merged = upsert_google_user(
        sub="google-real-sub",
        email="paid@example.com",
        name="Paid User",
        picture="",
    )
    assert merged["id"] == "google-real-sub"
    assert merged["plan"] == "pro_3m"
    assert merged["plan_expires_at"].startswith("2099-06-01")
    raw = json.loads((tmp_path / "users.json").read_text(encoding="utf-8"))
    assert placeholder not in raw["users"]
    assert "google-real-sub" in raw["users"]
    again = upsert_google_user(sub="google-real-sub", email="paid@example.com", name="Paid User")
    assert again["plan"] == "pro_3m"


def test_trial_expires_to_free(tmp_path, monkeypatch) -> None:
    from datetime import datetime, timedelta, timezone

    from app.core.users import set_user_plan

    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    upsert_google_user(sub="t1", email="t@example.com", name="T")
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    set_user_plan("t1", "trial", plan_expires_at=past)
    from app.core.users import get_user

    row = get_user("t1")
    assert row is not None
    pub = public_user(row)
    assert pub["plan"] == "free"
    assert pub["is_paid"] is False
    assert pub["is_trial"] is False
    assert pub["entitlements"]["check_max_chars"] == 1_500
    # Re-login must not re-grant trial
    again = upsert_google_user(sub="t1", email="t@example.com", name="T")
    assert again["plan"] == "trial"  # stored plan id stays, but…
    assert again["trial_used"] is True
    assert public_user(again)["plan"] == "free"


def test_google_login_requires_token(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    monkeypatch.setattr("app.api.routes_auth.settings.google_client_id", "test-client.apps.googleusercontent.com")
    client = TestClient(app)
    empty = client.post("/api/v1/auth/google", json={})
    assert empty.status_code == 400


def test_google_login_access_token(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    monkeypatch.setattr("app.api.routes_auth.settings.google_client_id", "test-client.apps.googleusercontent.com")

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "sub": "google-sub-1",
                "email": "user@example.com",
                "name": "Test User",
                "picture": "https://example.com/a.png",
                "aud": "test-client.apps.googleusercontent.com", "email_verified": True,
            }

    monkeypatch.setattr("app.api.routes_auth.httpx.get", lambda *args, **kwargs: FakeResponse())
    client = TestClient(app)
    response = client.post(
        "/api/v1/auth/google",
        json={"access_token": "ya29.fake-token-value"},
        headers={"X-MW-Device-Id": "testdevice01"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["user"]["email"] == "user@example.com"
    assert "mw_user" in response.cookies


def test_admin_users_list_and_plan(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    monkeypatch.setattr("app.core.config.settings.admin_username", "admin")
    monkeypatch.setattr("app.core.config.settings.admin_password", "test-pass")
    monkeypatch.setattr("app.core.config.settings.secret_key", "test-secret")
    monkeypatch.setattr("app.core.config.settings.app_env", "development")

    from app.core.users import set_user_plan, update_user_fields, upsert_google_user

    upsert_google_user(sub="u1", email="free@example.com", name="Free User")
    set_user_plan("u1", "free")  # demote so we can assert free vs paid filters
    upsert_google_user(sub="u2", email="pro@example.com", name="Pro User")
    set_user_plan("u2", "pro_year", plan_expires_at="2099-12-31")
    update_user_fields("u2", last_check_at="2099-01-01T00:00:00+00:00")

    client = TestClient(app)
    assert client.get("/api/v1/admin/users").status_code == 401
    login = client.post(
        "/api/v1/admin/login",
        json={"username": "admin", "password": "test-pass"},
    )
    assert login.status_code == 200

    listed = client.get("/api/v1/admin/users").json()
    assert listed["counts"]["total"] == 2
    assert listed["counts"]["paid"] == 1
    assert listed["counts"]["free"] == 1
    emails = {row["email"] for row in listed["items"]}
    assert emails == {"free@example.com", "pro@example.com"}
    pro = next(row for row in listed["items"] if row["email"] == "pro@example.com")
    assert pro["last_check_at"]

    paid = client.get("/api/v1/admin/users?plan=paid").json()
    assert paid["total"] == 1
    assert paid["items"][0]["email"] == "pro@example.com"
    assert paid["items"][0]["is_paid"] is True
    assert paid["items"][0]["plan_expires_at"]

    patched = client.patch(
        "/api/v1/admin/users/u1/plan",
        json={"plan": "pro_3m", "plan_expires_at": "2099-01-15"},
    )
    assert patched.status_code == 200
    assert patched.json()["user"]["is_paid"] is True
    assert patched.json()["user"]["plan"] == "pro_3m"
