import asyncio
import logging
import os
import re
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from app.api import api_router
from app.core import limits, qpay, store
from app.core.config import GENERATED_SECRET, settings
from app.engine.warmup import keep_warm_loop, warm_now

_log = logging.getLogger(__name__)
_CALLBACK = "/api/v1/billing/qpay/callback"
# Durable budgets for login and anonymous writes.
_LIMITS = {
    "/api/v1/feedback": ("feedback", 10, 600),
    "/api/v1/dictionary/skip": ("skip", 120, 600),
    "/api/v1/admin/login": ("admin_login", 10, 600),
}
# Cheap per-instance budget for the rest of the API.
_hits: dict[str, deque[float]] = defaultdict(deque)

# Money and account writes run one at a time across instances.
_SERIAL_PREFIXES = ("/api/v1/billing/", "/api/v1/auth/", "/api/v1/admin/", "/api/v1/stt/checkout",
                    "/api/v1/stt/orders/")

PUBLIC_HOST = "mongolwrite.com"
# Serve fly.dev directly (cheap shared VM). Only www → apex.
LEGACY_HOSTS = frozenset(
    {
        "www.mongolwrite.com",
    }
)


class CanonicalHostMiddleware(BaseHTTPMiddleware):
    """Send www to the public mongolwrite.com URL."""

    async def dispatch(self, request: Request, call_next):
        host = (request.headers.get("host") or "").split(":")[0].lower()
        if host in LEGACY_HOSTS:
            path = request.url.path or "/"
            query = f"?{request.url.query}" if request.url.query else ""
            return RedirectResponse(
                url=f"https://{PUBLIC_HOST}{path}{query}",
                status_code=301,
            )
        return await call_next(request)


def _frontend_dir() -> Path | None:
    env = settings.frontend_dir.strip()
    if env:
        path = Path(env)
        return path if (path / "index.html").is_file() else None
    if settings.app_env == "production":
        path = Path(__file__).resolve().parents[2] / "frontend" / "out"
        if (path / "index.html").is_file():
            return path
    return None


def _rate_limited(request: Request) -> bool:
    if settings.app_env != "production":
        return False
    ip = limits.client_ip(request)
    if len(_hits) > 10_000:
        _hits.clear()
    bucket = _hits[ip]
    now = time.monotonic()
    while bucket and now - bucket[0] > 60:
        bucket.popleft()
    if len(bucket) >= 240:
        return True
    bucket.append(now)
    return False


def _over_budget(request: Request) -> bool:
    limit = _LIMITS.get(request.url.path)
    if limit is None or request.method != "POST" or settings.app_env != "production":
        return False
    name, count, window = limit
    if not limits.take(name, limits.client_ip(request), count, window):
        return True
    # Global ceiling bounds storage growth from many addresses.
    return not limits.take(f"{name}_all", "all", count * 50, window)


_secret_loaded = threading.Event()


def _load_secret() -> None:
    if GENERATED_SECRET and store.enabled():
        settings.secret_key = store.session_secret()
    _secret_loaded.set()


class ApiGuardMiddleware(BaseHTTPMiddleware):
    """Same-origin writes, light rate limits, and database-backed state sync."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if not path.startswith("/api/"):
            return await call_next(request)
        if request.method not in {"GET", "HEAD", "OPTIONS"} and path != _CALLBACK:
            site = request.headers.get("sec-fetch-site")
            if site is not None and site not in {"same-origin", "none"}:
                return JSONResponse({"detail": "Forbidden"}, status_code=403)
        if store.serverless():
            origin = request.headers.get("origin") or ""
            if re.fullmatch(r"https://[a-z0-9.-]+", origin):
                qpay.request_origin.set(origin)
        if _rate_limited(request):
            return JSONResponse({"detail": "Түр хүлээгээд дахин оролдоно уу."}, status_code=429)
        if not store.enabled():
            if os.environ.get("CURSOR_APP_ID"):
                return JSONResponse({"detail": "Өгөгдлийн сан холбогдоогүй."}, status_code=503)
            if await asyncio.to_thread(_over_budget, request):
                return JSONResponse({"detail": "Түр хүлээгээд дахин оролдоно уу."}, status_code=429)
            return await call_next(request)
        serial = path.startswith(_SERIAL_PREFIXES) and (
            request.method not in {"GET", "HEAD", "OPTIONS"} or path == _CALLBACK
        )
        handle = None
        try:
            try:
                if not _secret_loaded.is_set():
                    await asyncio.to_thread(_load_secret)
                if serial:
                    handle = await asyncio.to_thread(store.exclusive)
                await asyncio.to_thread(store.pull, force=serial)
            except Exception:
                _log.exception("state pull failed")
                return JSONResponse({"detail": "Шалгалт түр саатав."}, status_code=503)
            if await asyncio.to_thread(_over_budget, request):
                response = JSONResponse(
                    {"detail": "Түр хүлээгээд дахин оролдоно уу."}, status_code=429
                )
            else:
                response = await call_next(request)
            try:
                await asyncio.to_thread(store.push)
            except Exception:
                _log.exception("state push failed")
                return JSONResponse({"detail": "Хадгалж чадсангүй."}, status_code=503)
            return response
        finally:
            if handle is not None:
                await asyncio.to_thread(store.release, handle)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    from app.engine.legal_bot import legal_ingest_loop

    if store.enabled():
        await asyncio.to_thread(store.pull, force=True)
        await asyncio.to_thread(_load_secret)
    if store.serverless():
        from app.engine.metrics import mark_ready
        from app.engine.runtime import get_engine

        t0 = time.perf_counter()
        await asyncio.to_thread(get_engine)
        mark_ready(warmup_ms=(time.perf_counter() - t0) * 1000)
        yield
        return
    # Load Hunspell and run sample checks before traffic — no admin button needed.
    await asyncio.to_thread(warm_now)
    stop = asyncio.Event()
    warm_task = asyncio.create_task(keep_warm_loop(stop))
    legal_task = asyncio.create_task(legal_ingest_loop(stop))
    try:
        yield
    finally:
        stop.set()
        await warm_task
        await legal_task


_production = settings.app_env == "production"
app = FastAPI(
    title="MongolWrite AI",
    version="0.1.0",
    lifespan=lifespan,
    docs_url=None if _production else "/docs",
    redoc_url=None if _production else "/redoc",
    openapi_url=None if _production else "/openapi.json",
)
_frontend = None if store.serverless() else _frontend_dir()
_origins = {
    settings.frontend_origin,
    "https://mongolwrite.com",
    "https://www.mongolwrite.com",
}
if not _production:
    _origins |= {"http://localhost:3000", "http://127.0.0.1:3000"}
app.add_middleware(ApiGuardMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(_origins),
    allow_origin_regex=None
    if _production
    else r"http://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+)(:\d+)?",
    allow_credentials=not _production,
    allow_methods=["*"],
    allow_headers=["*"],
)
if _production and not store.serverless():
    app.add_middleware(CanonicalHostMiddleware)
app.include_router(api_router)

if _frontend is None:

    @app.get("/")
    def root() -> dict[str, str]:
        return {
            "name": "MongolWrite AI",
            "status": "ok",
            "app": settings.frontend_origin,
            "docs": "/docs",
            "health": "/health",
        }

else:
    # Next static export writes page.html; Starlette StaticFiles(html=True) does not
    # map /page → page.html, so register explicit page routes before the mount.
    # Include HEAD so crawlers probing with HEAD do not fall through to 404.html.
    def _html_page(file_path: Path, *paths: str):
        if not file_path.is_file():
            return

        async def _serve() -> FileResponse:
            return FileResponse(file_path)

        for route in paths:
            app.add_api_route(route, _serve, methods=["GET", "HEAD"])

    _html_page(_frontend / "admin.html", "/admin", "/admin/")
    _html_page(
        _frontend / "aldaa-shalgah.html",
        "/aldaa-shalgah",
        "/aldaa-shalgah/",
    )
    _html_page(
        _frontend / "ugiin-aldaga-shalgah.html",
        "/ugiin-aldaga-shalgah",
        "/ugiin-aldaga-shalgah/",
    )
    # Old slug → exact «алдаа шалгах» landing (aldaa = алдаа).
    @app.api_route("/aldaga-shalgah", methods=["GET", "HEAD"])
    @app.api_route("/aldaga-shalgah/", methods=["GET", "HEAD"])
    async def _redirect_aldaga_shalgah() -> RedirectResponse:
        return RedirectResponse(url="/aldaa-shalgah", status_code=301)

    _html_page(
        _frontend / "uilchilgeenii-nokhtsol.html",
        "/uilchilgeenii-nokhtsol",
        "/uilchilgeenii-nokhtsol/",
    )
    _html_page(
        _frontend / "aldaa-medegdeh.html",
        "/aldaa-medegdeh",
        "/aldaa-medegdeh/",
    )
    _html_page(_frontend / "tolbor.html", "/tolbor", "/tolbor/")
    _html_page(
        _frontend / "yaria-bichver.html",
        "/yaria-bichver",
        "/yaria-bichver/",
    )

    app.mount("/", StaticFiles(directory=_frontend, html=True), name="frontend")
