"""Durable fixed-window counters shared by every instance."""

from __future__ import annotations

import json
import threading
import time

from fastapi import Request

from app.core import store
from app.engine.dictionary import persist_dir

_lock = threading.Lock()


def client_ip(request: Request) -> str:
    """Caller address as set by the hosting proxy, never a client-chosen header."""
    if store.serverless():
        for header in ("x-vercel-forwarded-for", "x-real-ip"):
            value = (request.headers.get(header) or "").split(",")[0].strip()
            if value:
                return value
    return request.client.host if request.client else "unknown"


def take(bucket: str, key: str, limit: int, window: int) -> bool:
    """Count one use; False when the bucket is already full for this window."""
    path = persist_dir() / "limits" / f"{bucket}.json"
    slot = int(time.time() // window)
    with _lock:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
        if not isinstance(data, dict) or data.get("slot") != slot:
            data = {"slot": slot, "counts": {}}
        counts = data.setdefault("counts", {})
        used = int(counts.get(key) or 0)
        if used >= limit:
            return False
        if key not in counts and len(counts) >= 20_000:
            return False
        counts[key] = used + 1
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
        return True


def require_checkout_budget(user_id: str) -> None:
    from fastapi import HTTPException

    from app.core.config import settings

    if settings.app_env == "production" and not take("checkout", user_id, 20, 3600):
        raise HTTPException(status_code=429, detail="Түр хүлээгээд дахин оролдоно уу.")
