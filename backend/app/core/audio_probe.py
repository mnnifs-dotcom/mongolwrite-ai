"""Read an upload's real duration before paying to transcribe it."""

from __future__ import annotations

import io
import struct

import mutagen


def _webm_duration(audio: bytes) -> float | None:
    head = audio[:65536]
    scale = 1_000_000
    at = head.find(b"\x2a\xd7\xb1")
    if at >= 0 and at + 4 < len(head):
        size = head[at + 3] & 0x7F
        if 0 < size <= 8:
            scale = int.from_bytes(head[at + 4 : at + 4 + size], "big") or scale
    at = head.find(b"\x44\x89")
    if at < 0 or at + 3 >= len(head):
        return None
    size = head[at + 2]
    raw = head[at + 3 :]
    if size == 0x84 and len(raw) >= 4:
        value = struct.unpack(">f", raw[:4])[0]
    elif size == 0x88 and len(raw) >= 8:
        value = struct.unpack(">d", raw[:8])[0]
    else:
        return None
    seconds = value * scale / 1e9
    return seconds if 0 < seconds < 1e7 else None


def probe_duration(audio: bytes) -> float | None:
    if audio.startswith(b"\x1a\x45\xdf\xa3"):
        return _webm_duration(audio)
    try:
        parsed = mutagen.File(io.BytesIO(audio))
        length = float(getattr(getattr(parsed, "info", None), "length", 0) or 0)
    except Exception:  # noqa: BLE001 — malformed media
        return None
    return length if length > 0 else None
