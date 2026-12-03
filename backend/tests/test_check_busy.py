from __future__ import annotations

import threading
import time

import pytest
from fastapi.testclient import TestClient

from app.engine import runtime
from app.main import app


def test_check_legacy_busy_maps_quiet_503(monkeypatch) -> None:
    """If a timeout path still raises CheckBusyError, API stays retryable/quiet."""

    def _busy(_text: str, _style: str):
        raise runtime.CheckBusyError("slots full")

    import app.api.routes_check as routes

    monkeypatch.setattr(routes, "run_engine_check", _busy)

    client = TestClient(app)
    response = client.post(
        "/api/v1/check/deterministic",
        json={"text": "Сайн байна уу", "style": "government_official"},
    )
    assert response.status_code == 503
    assert response.json().get("detail") == "Шалгалт түр саатав."


def test_zero_wait_blocks_until_slot_free(monkeypatch) -> None:
    """CHECK_QUEUE_WAIT_SECONDS<=0 must wait — never reject as busy."""
    monkeypatch.setattr(runtime.settings, "check_queue_wait_seconds", 0.0)
    slots = max(1, int(runtime.settings.check_concurrency or 3))
    for _ in range(slots):
        assert runtime._check_slots.acquire(blocking=False)

    released = threading.Event()

    def _release_soon() -> None:
        time.sleep(0.15)
        for _ in range(slots):
            runtime._check_slots.release()
        released.set()

    threading.Thread(target=_release_soon, daemon=True).start()
    try:
        result = runtime.run_engine_check("Сайн", "government_official")
        assert isinstance(result, list)
    finally:
        if not released.is_set():
            for _ in range(slots):
                try:
                    runtime._check_slots.release()
                except ValueError:
                    pass


def test_positive_wait_can_still_timeout(monkeypatch) -> None:
    monkeypatch.setattr(runtime.settings, "check_queue_wait_seconds", 0.05)
    slots = max(1, int(runtime.settings.check_concurrency or 3))
    for _ in range(slots):
        assert runtime._check_slots.acquire(blocking=False)

    try:
        with pytest.raises(runtime.CheckBusyError):
            runtime.run_engine_check("Сайн", "government_official")
    finally:
        for _ in range(slots):
            runtime._check_slots.release()
