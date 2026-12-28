from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.billing import create_checkout, mark_order_paid, qpay_configured
from app.core.plans import (
    FREE_CHECK_MAX_CHARS,
    GUEST_CHECK_MAX_CHARS,
    PRACTICAL_CHECK_MAX_CHARS,
    effective_check_max_chars,
    get_plan,
    list_paid_plans,
    list_plans,
)
from app.core.users import activate_plan_for_user, plan_is_active, public_user, upsert_google_user
from app.main import app


def test_plans_catalog() -> None:
    plans = list_plans()
    assert {row["id"] for row in plans} == {"free", "pro_3m", "pro_year"}
    assert get_plan("free")["check_max_chars"] == FREE_CHECK_MAX_CHARS
    assert get_plan("pro_3m")["price_mnt"] == 6_000
    assert get_plan("pro_3m")["check_max_chars"] == PRACTICAL_CHECK_MAX_CHARS
    assert get_plan("pro_year")["price_mnt"] == 19_900
    assert get_plan("pro")["id"] == "pro_year"  # legacy alias
    paid = list_paid_plans()
    assert [row["id"] for row in paid] == ["pro_3m", "pro_year"]


def test_tiered_check_limits() -> None:
    assert GUEST_CHECK_MAX_CHARS == 500
    assert FREE_CHECK_MAX_CHARS == 1_500
    assert PRACTICAL_CHECK_MAX_CHARS == 500_000
    assert effective_check_max_chars(None) == 500
    assert effective_check_max_chars({"plan": "free", "entitlements": {"check_max_chars": 1_500}}) == 1_500
    assert (
        effective_check_max_chars(
            {"plan": "pro_year", "entitlements": {"check_max_chars": 500_000}}
        )
        == 500_000
    )
    assert effective_check_max_chars({"plan": "trial", "is_paid": True}) == 500_000


def test_trial_not_purchasable() -> None:
    from app.core.plans import is_purchasable_plan, is_paid_plan

    assert is_paid_plan("trial") is True
    assert is_purchasable_plan("trial") is False
    assert is_purchasable_plan("pro_3m") is True


def test_settings_exposes_guest_char_ceiling() -> None:
    client = TestClient(app)
    settings = client.get("/api/v1/settings")
    assert settings.status_code == 200
    assert settings.json()["check_max_chars"] == GUEST_CHECK_MAX_CHARS

    ok = client.post(
        "/api/v1/check/deterministic",
        json={"text": "сайн байна уу", "document_type": "general", "style": "government_official"},
    )
    assert ok.status_code == 200

    over = client.post(
        "/api/v1/check/deterministic",
        json={
            "text": "а" * (GUEST_CHECK_MAX_CHARS + 1),
            "document_type": "general",
            "style": "government_official",
        },
    )
    assert over.status_code == 413


def test_free_user_check_limit(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    monkeypatch.setattr(
        "app.api.routes_auth.settings.google_client_id",
        "test-client.apps.googleusercontent.com",
    )

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "sub": "free-limit-1",
                "email": "free-limit@example.com",
                "name": "Free",
                "picture": "", "aud": "test-client.apps.googleusercontent.com", "email_verified": True,
            }

    monkeypatch.setattr("app.api.routes_auth.httpx.get", lambda *args, **kwargs: FakeResponse())
    client = TestClient(app)
    login = client.post(
        "/api/v1/auth/google",
        json={"access_token": "ya29.fake"},
        headers={"X-MW-Device-Id": "testdevice01"},
    )
    assert login.status_code == 200
    # New signups start on trial; demote to free to assert free ceilings.
    assert login.json()["user"]["plan"] == "trial"
    from app.core.users import set_user_plan

    set_user_plan("free-limit-1", "free")

    me = client.get("/api/v1/auth/me", headers={"X-MW-Device-Id": "testdevice01"})
    assert me.status_code == 200
    assert me.json()["user"]["entitlements"]["check_max_chars"] == FREE_CHECK_MAX_CHARS

    settings = client.get("/api/v1/settings", headers={"X-MW-Device-Id": "testdevice01"})
    assert settings.json()["check_max_chars"] == FREE_CHECK_MAX_CHARS

    ok = client.post(
        "/api/v1/check/deterministic",
        headers={"X-MW-Device-Id": "testdevice01"},
        json={
            "text": "а" * FREE_CHECK_MAX_CHARS,
            "document_type": "general",
            "style": "government_official",
        },
    )
    assert ok.status_code == 200

    over = client.post(
        "/api/v1/check/deterministic",
        headers={"X-MW-Device-Id": "testdevice01"},
        json={
            "text": "а" * (FREE_CHECK_MAX_CHARS + 1),
            "document_type": "general",
            "style": "government_official",
        },
    )
    assert over.status_code == 413


def test_trial_user_check_limit(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    user = upsert_google_user(sub="trial-limit-1", email="trial-limit@example.com")
    pub = public_user(user)
    assert pub["plan"] == "trial"
    assert pub["is_trial"] is True
    assert pub["entitlements"]["check_max_chars"] == PRACTICAL_CHECK_MAX_CHARS
    assert effective_check_max_chars(pub) == PRACTICAL_CHECK_MAX_CHARS


def test_paid_user_check_limit(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    upsert_google_user(sub="paid-limit-1", email="paid-limit@example.com")
    activate_plan_for_user("paid-limit-1", "pro_year")
    from app.core.users import get_user

    row = get_user("paid-limit-1")
    assert row is not None
    pub = public_user(row)
    assert pub["entitlements"]["check_max_chars"] == PRACTICAL_CHECK_MAX_CHARS
    assert effective_check_max_chars(pub) == PRACTICAL_CHECK_MAX_CHARS


def test_billing_plans_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/billing/plans")
    assert response.status_code == 200
    body = response.json()
    assert body["currency"] == "MNT"
    assert body["provider"] == "qpay"
    assert body["checkout_ready"] is False
    ids = {row["id"] for row in body["plans"]}
    assert ids == {"pro_3m", "pro_year"}


def test_checkout_requires_login(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.core.billing.persist_dir", lambda: tmp_path)
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    client = TestClient(app)
    denied = client.post("/api/v1/billing/checkout", json={"plan_id": "pro_year"})
    assert denied.status_code in {401, 403}


def test_checkout_and_callback_activates_plan(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.core.billing.persist_dir", lambda: tmp_path)
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    monkeypatch.setattr("app.core.config.settings.qpay_client_id", "")
    monkeypatch.setattr("app.core.config.settings.qpay_client_secret", "")
    monkeypatch.setattr("app.core.config.settings.qpay_invoice_code", "")
    assert qpay_configured() is False

    user = upsert_google_user(sub="pay1", email="pay@example.com", name="Pay")
    assert public_user(user)["plan"] == "trial"
    assert public_user(user)["is_trial"] is True
    assert public_user(user)["is_paid"] is True

    result = create_checkout(user_id="pay1", email="pay@example.com", plan_id="pro_3m")
    order = result["order"]
    assert order["amount_mnt"] == 6_000
    assert order["plan_id"] == "pro_3m"
    assert order["status"] in {"pending_provider", "pending", "awaiting_qpay"}

    paid = mark_order_paid(order["id"], qpay_payment_id="test-pay")
    assert paid is not None
    assert paid["status"] == "paid"

    from app.core.users import get_user

    row = get_user("pay1")
    assert row is not None
    assert plan_is_active(row)
    assert public_user(row)["plan"] == "pro_3m"
    assert public_user(row)["is_paid"] is True


def test_activate_year_plan(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    upsert_google_user(sub="y1", email="y@example.com")
    row = activate_plan_for_user("y1", "pro_year")
    assert row is not None
    assert plan_is_active(row)
    assert public_user(row)["plan"] == "pro_year"


def test_activate_stacks_remaining_time(tmp_path, monkeypatch) -> None:
    """Renewal adds duration on top of leftover paid days."""
    from datetime import datetime, timedelta, timezone

    monkeypatch.setattr("app.core.users.persist_dir", lambda: tmp_path)
    upsert_google_user(sub="stack1", email="stack@example.com")
    remaining = datetime.now(timezone.utc) + timedelta(days=30)
    from app.core.users import set_user_plan, get_user

    set_user_plan("stack1", "pro_3m", plan_expires_at=remaining.isoformat())
    before = get_user("stack1")
    assert before is not None
    before_exp = datetime.fromisoformat(str(before["plan_expires_at"]).replace("Z", "+00:00"))

    row = activate_plan_for_user("stack1", "pro_year")
    assert row is not None
    after_exp = datetime.fromisoformat(str(row["plan_expires_at"]).replace("Z", "+00:00"))
    delta = after_exp - before_exp
    # 365 days stacked (±1 day for clock skew)
    assert 364 <= delta.days <= 366
    assert public_user(row)["plan"] == "pro_year"
    assert plan_is_active(row)
