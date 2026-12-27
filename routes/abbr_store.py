"""User abbreviation dictionary ({"GPU": "gi pi iu"}) passed to vi_text normalization on every synthesis."""

from __future__ import annotations

import json
import threading
import time
import uuid
from typing import Any

from fastapi import HTTPException

from routes.common import DATA_DIR, _atomic_write_json, _retry_locked


ABBR_FILE = DATA_DIR / "abbreviations.json"
MAX_ENTRIES, MAX_KEY_LEN, MAX_VALUE_LEN = 300, 40, 120
_ABBR_LOCK = threading.RLock()


def _clean_abbreviations(raw: Any, strict: bool = True) -> dict[str, str]:
    """Strip keys/values, drop empty ones. strict (PUT): HTTP 400 on a broken limit; else skip bad entries."""
    if not isinstance(raw, dict):
        raise HTTPException(status_code=400, detail="Từ điển viết tắt phải là object {viết tắt: cách đọc}.")
    out: dict[str, str] = {}
    for k, v in raw.items():
        key = str(k).strip()
        val = "" if v is None else str(v).strip()
        if not key or not val:
            continue
        if len(key) > MAX_KEY_LEN or len(val) > MAX_VALUE_LEN:
            if not strict:
                continue
            raise HTTPException(
                status_code=400,
                detail=f"'{key[:MAX_KEY_LEN]}': viết tắt tối đa {MAX_KEY_LEN} ký tự, cách đọc tối đa {MAX_VALUE_LEN} ký tự.",
            )
        if len(out) >= MAX_ENTRIES:
            if not strict:
                break
            raise HTTPException(status_code=400, detail=f"Từ điển tối đa {MAX_ENTRIES} mục.")
        out[key] = val
    return out


def _load_abbreviations(for_tts: bool = False) -> dict[str, str]:
    """Hand-edited entries over a limit are skipped, never dropped wholesale. A file that is not a JSON object
    is backed up (like profiles) so the next save cannot erase it. for_tts: a read error must not break
    synthesis → {}; GET still raises, so the UI never loads an empty box and saves it over the real file."""
    with _ABBR_LOCK:
        if not ABBR_FILE.exists():
            return {}
        try:
            raw = _retry_locked(ABBR_FILE.read_bytes)
        except OSError:
            if for_tts:
                return {}
            raise
        try:
            return _clean_abbreviations(json.loads(raw.decode("utf-8-sig")), strict=False)  # -sig: sửa tay bằng Notepad có BOM
        except (UnicodeDecodeError, json.JSONDecodeError, HTTPException):
            backup = ABBR_FILE.with_name(f"abbreviations.corrupt-{int(time.time())}-{uuid.uuid4().hex[:6]}.json")
            try:
                _retry_locked(lambda: ABBR_FILE.replace(backup))
            except OSError:
                pass
            return {}


def _save_abbreviations(raw: Any) -> dict[str, str]:
    cleaned = _clean_abbreviations(raw)
    with _ABBR_LOCK:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        _atomic_write_json(ABBR_FILE, cleaned)
    return cleaned
