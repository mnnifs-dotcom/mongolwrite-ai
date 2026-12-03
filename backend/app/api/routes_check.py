from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from app.ai.keys import ai_enabled
from app.ai.provider import OpenAIProvider
from app.ai.validate import filter_bad_suggestions
from app.core.devices import DEVICE_HEADER, enforce_device
from app.core.plans import effective_check_max_chars
from app.core.user_auth import optional_user
from app.core.users import touch_last_check
from app.engine.improve import improve_text
from app.engine.models import Correction
from app.engine.ranker import rank_corrections
from app.engine.runtime import CheckBusyError, get_engine, run_engine_check

router = APIRouter(prefix="/api/v1/check", tags=["check"])
_ai = OpenAIProvider()
_log = logging.getLogger(__name__)


def _run_or_busy(text: str, style: str) -> list[Correction]:
    """Run the engine; queue until a slot is free (no user-facing busy reject)."""
    try:
        return run_engine_check(text, style)
    except CheckBusyError as exc:
        # Only reachable if CHECK_QUEUE_WAIT_SECONDS > 0; keep quiet retryable 503.
        _log.warning("check busy: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Шалгалт түр саатав.",
        ) from exc

UserDep = Annotated[dict | None, Depends(optional_user)]
DeviceHeader = Annotated[str | None, Header(alias=DEVICE_HEADER)]


class CheckRequest(BaseModel):
    # Hard pydantic ceiling (payload safety). Practical plan limit is enforced below.
    text: str = Field(default="", max_length=1_000_000)
    document_type: str = "general"
    style: str = "government_official"


class CheckResponse(BaseModel):
    corrections: list[Correction]
    word_count: int
    character_count: int
    ai_enabled: bool = False


def _assert_char_limit(text: str, user: dict | None) -> None:
    limit = effective_check_max_chars(user)
    if len(text) > limit:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Нэг дор {limit} тэмдэгт хүртэл шалгана. "
                "Бичвэрийг хувааж (бүлэг/хэсгээр) оруулна уу."
            ),
        )


def _note_user_check(user: dict | None, device_id: str | None) -> None:
    """Enforce device limit and stamp last_check_at for signed-in users."""
    if not user:
        return
    user_id = str(user.get("id") or "")
    if not user_id:
        return
    enforce_device(user_id, device_id)
    touch_last_check(user_id)


def _word_count(text: str) -> int:
    return len([part for part in text.split() if part])


def _ai_corrections(text: str, style: str) -> list[Correction]:
    if not text.strip() or not ai_enabled():
        return []
    try:
        return filter_bad_suggestions(
            _ai.check_text(text, style=style),
            get_engine().dictionary,
        )
    except Exception:
        return []


def run_check(text: str, style: str) -> list[Correction]:
    try:
        rules = _run_or_busy(text, style)
    except HTTPException:
        raise
    except Exception:
        _log.exception("check failed")
        rules = []
    extra = _ai_corrections(text, style)
    return rank_corrections([*rules, *extra])


@router.post("/deterministic", response_model=CheckResponse)
def check_deterministic(
    body: CheckRequest,
    user: UserDep,
    x_mw_device_id: DeviceHeader = None,
) -> CheckResponse:
    _assert_char_limit(body.text, user)
    _note_user_check(user, x_mw_device_id)
    try:
        corrections = _run_or_busy(body.text, body.style)
    except HTTPException:
        raise
    except Exception:
        _log.exception("check failed")
        corrections = []
    return CheckResponse(
        corrections=corrections,
        word_count=_word_count(body.text),
        character_count=len(body.text),
        ai_enabled=ai_enabled(),
    )


@router.post("/all", response_model=CheckResponse)
def check_all(
    body: CheckRequest,
    user: UserDep,
    x_mw_device_id: DeviceHeader = None,
) -> CheckResponse:
    _assert_char_limit(body.text, user)
    _note_user_check(user, x_mw_device_id)
    corrections = run_check(body.text, body.style)
    return CheckResponse(
        corrections=corrections,
        word_count=_word_count(body.text),
        character_count=len(body.text),
        ai_enabled=ai_enabled(),
    )


@router.post("/spelling", response_model=CheckResponse)
def check_spelling(
    body: CheckRequest,
    user: UserDep,
    x_mw_device_id: DeviceHeader = None,
) -> CheckResponse:
    result = check_deterministic(body, user, x_mw_device_id)
    result.corrections = [c for c in result.corrections if c.category == "SPELLING"]
    return result


@router.post("/grammar", response_model=CheckResponse)
def check_grammar(
    body: CheckRequest,
    user: UserDep,
    x_mw_device_id: DeviceHeader = None,
) -> CheckResponse:
    result = check_deterministic(body, user, x_mw_device_id)
    result.corrections = [
        c for c in result.corrections if c.category in {"GRAMMAR", "REDUNDANCY"}
    ]
    return result


@router.post("/style", response_model=CheckResponse)
def check_style(
    body: CheckRequest,
    user: UserDep,
    x_mw_device_id: DeviceHeader = None,
) -> CheckResponse:
    result = check_deterministic(body, user, x_mw_device_id)
    result.corrections = [
        c for c in result.corrections if c.category in {"STYLE", "FORMALITY", "CLARITY"}
    ]
    return result


class ImproveResponse(CheckResponse):
    text: str
    applied_count: int


@router.post("/improve", response_model=ImproveResponse)
def improve_document(
    body: CheckRequest,
    user: UserDep,
    x_mw_device_id: DeviceHeader = None,
) -> ImproveResponse:
    _assert_char_limit(body.text, user)
    _note_user_check(user, x_mw_device_id)
    engine = get_engine()
    text = body.text
    applied = 0
    if ai_enabled() and text.strip():
        try:
            rewritten = _ai.rewrite_text(text, style=body.style)
            if rewritten != text:
                text = rewritten
                applied = 1
        except Exception as exc:
            raise HTTPException(status_code=502, detail="Ойлголт холбогдсонгүй") from exc
    else:
        text, applied = improve_text(engine, text, style=body.style)
    corrections = run_check(text, body.style)
    return ImproveResponse(
        text=text,
        applied_count=applied,
        corrections=corrections,
        word_count=_word_count(text),
        character_count=len(text),
        ai_enabled=ai_enabled(),
    )


@router.post("/ai", response_model=CheckResponse)
def check_ai(
    body: CheckRequest,
    user: UserDep,
    x_mw_device_id: DeviceHeader = None,
) -> CheckResponse:
    _assert_char_limit(body.text, user)
    _note_user_check(user, x_mw_device_id)
    if not ai_enabled():
        raise HTTPException(
            status_code=503,
            detail="Ойлголт ажиллахын тулд OpenAI түлхүүр оруулна уу.",
        )
    corrections = _ai_corrections(body.text, body.style)
    return CheckResponse(
        corrections=corrections,
        word_count=_word_count(body.text),
        character_count=len(body.text),
        ai_enabled=True,
    )
