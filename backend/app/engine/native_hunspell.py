"""Native libhunspell binding.

The pure-Python spylls reader needs ~550 MB and several seconds for the
Mongolian dictionary. libhunspell loads the same files in ~75 MB and well
under a second, which keeps the app inside small free hosting tiers.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import gzip
import os
import platform
import tempfile
import threading
from pathlib import Path

_BUNDLED = Path(__file__).resolve().parents[1] / "assets" / "native" / "libhunspell-1.7.so.0"


def _library() -> ctypes.CDLL | None:
    candidates: list[str] = []
    if platform.system() == "Linux" and platform.machine() in {"x86_64", "AMD64"}:
        if _BUNDLED.is_file():
            candidates.append(str(_BUNDLED))
    found = ctypes.util.find_library("hunspell-1.7") or ctypes.util.find_library("hunspell")
    if found:
        candidates.append(found)
    for name in candidates:
        try:
            lib = ctypes.CDLL(name)
            lib.Hunspell_create.restype = ctypes.c_void_p
            lib.Hunspell_create.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
            lib.Hunspell_spell.restype = ctypes.c_int
            lib.Hunspell_spell.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        except (OSError, AttributeError):
            continue
        return lib
    return None


def materialize(base: Path) -> Path | None:
    """Return a base path whose .aff/.dic exist, unpacking bundled .gz copies."""
    aff, dic = base.with_suffix(".aff"), base.with_suffix(".dic")
    if aff.is_file() and dic.is_file():
        return base
    packed = [Path(f"{aff}.gz"), Path(f"{dic}.gz")]
    if not all(item.is_file() for item in packed):
        return None
    target_dir = Path(tempfile.gettempdir()) / "mongolwrite-hunspell"
    target_dir.mkdir(parents=True, exist_ok=True)
    for source in packed:
        target = target_dir / source.name[:-3]
        if target.is_file() and target.stat().st_size > 0:
            continue
        tmp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
        tmp.write_bytes(gzip.decompress(source.read_bytes()))
        os.replace(tmp, target)
    return target_dir / base.name


class NativeHunspell:
    def __init__(self, lib: ctypes.CDLL, base: Path) -> None:
        self._lib = lib
        self._handle = lib.Hunspell_create(
            os.fsencode(base.with_suffix(".aff")),
            os.fsencode(base.with_suffix(".dic")),
        )
        if not self._handle:
            raise RuntimeError("Hunspell failed to load")
        # libhunspell keeps per-instance scratch state during spell().
        self._lock = threading.Lock()

    def lookup(self, word: str) -> bool:
        if not word or "\x00" in word:
            return False
        encoded = word.encode("utf-8")
        with self._lock:
            return bool(self._lib.Hunspell_spell(self._handle, encoded))


def load_native(base: Path) -> NativeHunspell | None:
    lib = _library()
    if lib is None:
        return None
    try:
        return NativeHunspell(lib, base)
    except (OSError, RuntimeError):
        return None
