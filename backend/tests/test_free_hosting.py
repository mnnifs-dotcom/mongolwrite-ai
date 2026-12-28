from __future__ import annotations

import json
import os
import threading

import pytest
from fastapi.testclient import TestClient

from app.core import store
from app.engine.dictionary import hunspell_base_path
from app.engine.native_hunspell import load_native, materialize
from app.engine.runtime import get_engine


def test_native_hunspell_loads() -> None:
    base = materialize(hunspell_base_path())
    assert base is not None
    native = load_native(base)
    assert native is not None
    assert native.lookup("байгууллага")
    assert not native.lookup("щщщщщ")


def test_sealed_lookups_are_per_thread() -> None:
    dictionary = get_engine().dictionary
    dictionary.seal_lookups()
    seen: list[bool] = []
    worker = threading.Thread(target=lambda: seen.append(dictionary.lookups_sealed))
    worker.start()
    worker.join()
    dictionary.unseal_lookups()
    assert seen == [False]


def test_merge_keeps_parallel_users() -> None:
    base = json.dumps({"users": {"a": {"plan": "free"}}})
    local = json.dumps({"users": {"a": {"plan": "free"}, "b": {"plan": "trial"}}})
    remote = json.dumps({"users": {"a": {"plan": "pro_3m"}, "c": {"plan": "trial"}}})
    merged = json.loads(store.merge_content(base, local, remote))["users"]
    assert set(merged) == {"a", "b", "c"}
    assert merged["a"]["plan"] == "pro_3m"


def test_cross_site_write_is_refused() -> None:
    from app.main import app

    response = TestClient(app).post(
        "/api/v1/check/deterministic",
        json={"text": "Сайн"},
        headers={"sec-fetch-site": "cross-site"},
    )
    assert response.status_code == 403


@pytest.mark.skipif(not os.environ.get("MW_TEST_DATABASE_URL"), reason="no test Postgres")
def test_state_round_trips_through_postgres(monkeypatch, tmp_path) -> None:
    from app.main import app

    monkeypatch.setenv("MW_DATABASE_URL", os.environ["MW_TEST_DATABASE_URL"])
    monkeypatch.setenv("MW_PERSIST_DIR", str(tmp_path / "one"))
    store._synced.clear()
    client = TestClient(app)
    response = client.post("/api/v1/feedback", json={"message": "Тест санал хүсэлт байна"})
    assert response.status_code == 200
    item_id = response.json()["id"]

    # A fresh instance with an empty scratch folder sees the same data.
    store._synced.clear()
    monkeypatch.setenv("MW_PERSIST_DIR", str(tmp_path / "two"))
    store.pull(force=True)
    assert item_id in (tmp_path / "two" / "feedback.json").read_text(encoding="utf-8")
    assert store.session_secret() == store.session_secret()
    store._synced.clear()


def test_ai_is_not_used_for_guests(monkeypatch) -> None:
    from app.api import routes_check
    from app.main import app

    monkeypatch.setattr(routes_check, "ai_enabled", lambda: True)
    called: list[str] = []
    monkeypatch.setattr(routes_check._ai, "check_text", lambda *a, **k: called.append("c") or [])
    monkeypatch.setattr(routes_check._ai, "rewrite_text", lambda *a, **k: called.append("r") or "")
    client = TestClient(app)
    assert client.post("/api/v1/check/all", json={"text": "Сайн байна"}).status_code == 200
    assert client.post("/api/v1/check/improve", json={"text": "Сайн байна"}).status_code == 200
    assert client.post("/api/v1/check/ai", json={"text": "Сайн байна"}).status_code == 401
    assert called == []


def test_underpaid_invoice_is_not_accepted() -> None:
    from app.core.billing import payment_covers_order

    order = {"id": "o", "amount_mnt": 6000}
    assert not payment_covers_order(order, {"paid": True, "paid_amount": 100})
    assert payment_covers_order(order, {"paid": True, "paid_amount": 6000})
