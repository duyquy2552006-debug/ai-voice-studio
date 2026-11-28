"""User abbreviation dictionary ({"GPU": "gi pi iu"}) passed to vi_text normalization on every synthesis."""

from __future__ import annotations

import json
import threading
from typing import Any

from fastapi import HTTPException

from routes.common import DATA_DIR, _atomic_write_json, _retry_locked


ABBR_FILE = DATA_DIR / "abbreviations.json"
MAX_ENTRIES, MAX_KEY_LEN, MAX_VALUE_LEN = 300, 40, 120
_ABBR_LOCK = threading.RLock()


def _clean_abbreviations(raw: Any) -> dict[str, str]:
    """Strip keys/values, drop empty ones; HTTP 400 when the dictionary breaks a size limit."""
    if not isinstance(raw, dict):
        raise HTTPException(status_code=400, detail="Từ điển viết tắt phải là object {viết tắt: cách đọc}.")
    out: dict[str, str] = {}
    for k, v in raw.items():
        key = str(k).strip()
        val = "" if v is None else str(v).strip()
        if not key or not val:
            continue
        if len(key) > MAX_KEY_LEN or len(val) > MAX_VALUE_LEN:
            raise HTTPException(
                status_code=400,
                detail=f"'{key[:MAX_KEY_LEN]}': viết tắt tối đa {MAX_KEY_LEN} ký tự, cách đọc tối đa {MAX_VALUE_LEN} ký tự.",
            )
        out[key] = val
    if len(out) > MAX_ENTRIES:
        raise HTTPException(status_code=400, detail=f"Từ điển tối đa {MAX_ENTRIES} mục (đang có {len(out)}).")
    return out


def _load_abbreviations() -> dict[str, str]:
    """Damaged/missing file → {}: the dictionary is small and easy to re-enter, so no backup."""
    with _ABBR_LOCK:
        if not ABBR_FILE.exists():
            return {}
        try:
            return _clean_abbreviations(json.loads(_retry_locked(ABBR_FILE.read_bytes).decode("utf-8")))
        except (UnicodeDecodeError, json.JSONDecodeError, HTTPException):
            return {}


def _save_abbreviations(raw: Any) -> dict[str, str]:
    cleaned = _clean_abbreviations(raw)
    with _ABBR_LOCK:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        _atomic_write_json(ABBR_FILE, cleaned)
    return cleaned
