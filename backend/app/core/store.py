"""Durable storage for hosts with an ephemeral disk.

The app keeps its state as JSON/text files under ``persist_dir``. When a
Postgres ``DATABASE_URL`` is configured, those files live in a scratch folder
and are mirrored to one table: pulled before each API request and pushed after
it. Conflicting writes from parallel instances are merged three ways.
"""

from __future__ import annotations

import json
import logging
import os
import secrets
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

_log = logging.getLogger(__name__)
_lock = threading.RLock()

_TABLE_SQL = """
create table if not exists mw_files (
  path text primary key,
  content text not null,
  version bigint not null default 1,
  updated_at timestamptz not null default now()
)
"""
_SECRET_PATH = "__secret_key"

_conn: Any = None
_ready = False
# path -> (version, content) last seen in the database
_synced: dict[str, tuple[int, str]] = {}
_last_pull = 0.0
_PULL_TTL = 1.0


def serverless() -> bool:
    return bool(os.environ.get("VERCEL") or os.environ.get("CURSOR_APP_ID"))


def database_url() -> str:
    url = (os.environ.get("MW_DATABASE_URL") or os.environ.get("DATABASE_URL") or "").strip()
    if url.startswith(("postgres://", "postgresql://")):
        return url
    return ""


def enabled() -> bool:
    return bool(database_url())


def scratch_dir() -> Path | None:
    """Writable state folder when the app directory itself is read-only."""
    override = os.environ.get("MW_PERSIST_DIR", "").strip()
    if override:
        return Path(override)
    if enabled() or serverless():
        return Path(tempfile.gettempdir()) / "mongolwrite-persist"
    return None


def _connect() -> Any:
    global _conn, _ready
    import psycopg

    if _conn is None or _conn.closed:
        _conn = psycopg.connect(
            database_url(), autocommit=True, connect_timeout=10, prepare_threshold=None
        )
    if not _ready:
        _conn.execute(_TABLE_SQL)
        _ready = True
    return _conn


def _query(sql: str, params: tuple = ()) -> list[tuple]:
    global _conn
    import psycopg

    for attempt in range(2):
        try:
            cur = _connect().execute(sql, params)
            return cur.fetchall() if cur.description else []
        except (psycopg.OperationalError, psycopg.InterfaceError):
            try:
                if _conn is not None:
                    _conn.close()
            finally:
                _conn = None
            if attempt:
                raise
    return []


def _root() -> Path:
    root = scratch_dir()
    assert root is not None
    root.mkdir(parents=True, exist_ok=True)
    return root


def _safe(path: str) -> Path | None:
    root = _root().resolve()
    target = (root / path).resolve()
    if root not in target.parents:
        return None
    return target


def _read(target: Path) -> str | None:
    try:
        return target.read_text(encoding="utf-8")
    except (FileNotFoundError, IsADirectoryError):
        return None


def _write(target: Path, content: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{target.name}.sync")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, target)


def _local_files() -> dict[str, str]:
    root = _root()
    out: dict[str, str] = {}
    for item in root.rglob("*"):
        if not item.is_file() or item.name.endswith(".sync"):
            continue
        try:
            out[item.relative_to(root).as_posix()] = item.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
    return out


def _merge(base: Any, local: Any, remote: Any) -> Any:
    if local == base:
        return remote
    if remote == base or local == remote:
        return local
    if isinstance(local, dict) and isinstance(remote, dict):
        base_map = base if isinstance(base, dict) else {}
        merged: dict[str, Any] = {}
        for key in list(remote) + [k for k in local if k not in remote]:
            in_l, in_r, in_b = key in local, key in remote, key in base_map
            if in_l and in_r:
                merged[key] = _merge(base_map.get(key), local[key], remote[key])
            elif in_l:
                # Deleted remotely and untouched locally -> stays deleted.
                if not (in_b and base_map[key] == local[key]):
                    merged[key] = local[key]
            elif not (in_b and base_map[key] == remote[key]):
                merged[key] = remote[key]
        return merged
    if isinstance(local, list) and isinstance(remote, list):
        base_list = base if isinstance(base, list) else []
        removed = [item for item in base_list if item not in local]
        merged_list = [item for item in remote if item not in removed]
        for item in local:
            if item not in base_list and item not in merged_list:
                merged_list.append(item)
        return merged_list
    return local


def merge_content(base: str | None, local: str, remote: str) -> str:
    try:
        b = json.loads(base) if base else {}
        lft, rgt = json.loads(local), json.loads(remote)
    except json.JSONDecodeError:
        base_lines = set((base or "").splitlines())
        local_lines = local.splitlines()
        removed = base_lines - set(local_lines)
        lines = [line for line in remote.splitlines() if line not in removed]
        seen = set(lines)
        lines += [line for line in local_lines if line not in base_lines and line not in seen]
        return "\n".join(lines) + ("\n" if lines else "")
    return json.dumps(_merge(b, lft, rgt), ensure_ascii=False, indent=2)


def pull(*, force: bool = False) -> None:
    global _last_pull
    if not enabled():
        return
    with _lock:
        now = time.monotonic()
        if not force and now - _last_pull < _PULL_TTL:
            return
        rows = _query("select path, version from mw_files where path <> %s", (_SECRET_PATH,))
        remote = {path: int(version) for path, version in rows}
        changed = [p for p, v in remote.items() if _synced.get(p, (0, ""))[0] != v]
        if changed:
            for path, version, content in _query(
                "select path, version, content from mw_files where path = any(%s)", (changed,)
            ):
                target = _safe(path)
                if target is None:
                    continue
                base = _synced.get(path, (0, None))[1]
                local = _read(target)
                if local is not None and local != base:
                    _write(target, merge_content(base, local, content))
                else:
                    _write(target, content)
                _synced[path] = (int(version), content)
        for path in [p for p in _synced if p not in remote]:
            target = _safe(path)
            if target is not None and _read(target) == _synced[path][1]:
                target.unlink(missing_ok=True)
            _synced.pop(path)
        _last_pull = time.monotonic()


def push() -> None:
    if not enabled():
        return
    with _lock:
        local_files = _local_files()
        for path, content in local_files.items():
            version, base = _synced.get(path, (0, None))
            if content == base:
                continue
            for _ in range(5):
                if version == 0:
                    done = _query(
                        "insert into mw_files (path, content) values (%s, %s) "
                        "on conflict (path) do nothing returning version",
                        (path, content),
                    )
                else:
                    done = _query(
                        "update mw_files set content = %s, version = version + 1, "
                        "updated_at = now() where path = %s and version = %s returning version",
                        (content, path, version),
                    )
                if done:
                    _synced[path] = (int(done[0][0]), content)
                    target = _safe(path)
                    if target is not None and _read(target) == local_files[path] != content:
                        _write(target, content)
                    break
                current = _query("select version, content from mw_files where path = %s", (path,))
                if current:
                    version, remote = int(current[0][0]), current[0][1]
                    content = merge_content(base, content, remote)
                    base = remote
                else:
                    version, base = 0, None
            else:
                _log.error("could not persist %s after repeated conflicts", path)
                raise RuntimeError("storage conflict")
        for path in [p for p in _synced if p not in local_files]:
            _query(
                "delete from mw_files where path = %s and version = %s", (path, _synced[path][0])
            )
            _synced.pop(path)


def exclusive() -> Any:
    """Hold a cross-instance lock for one request; returns a handle for release()."""
    import psycopg

    conn = psycopg.connect(database_url(), connect_timeout=10, prepare_threshold=None)
    try:
        conn.execute("set local lock_timeout = '20s'")
        conn.execute("select pg_advisory_xact_lock(7272742)")
    except Exception:
        conn.close()
        raise
    return conn


def release(conn: Any) -> None:
    try:
        conn.rollback()
    finally:
        conn.close()


def session_secret() -> str:
    """Stable signing key shared by every instance, generated once."""
    with _lock:
        _query(
            "insert into mw_files (path, content) values (%s, %s) on conflict (path) do nothing",
            (_SECRET_PATH, secrets.token_urlsafe(48)),
        )
        return _query("select content from mw_files where path = %s", (_SECRET_PATH,))[0][0]


def import_files(files: dict[str, str]) -> list[str]:
    written: list[str] = []
    with _lock:
        pull(force=True)
        for path, content in files.items():
            target = _safe(path)
            if target is None or path.startswith("__"):
                continue
            _write(target, content)
            written.append(path)
        push()
    return written
