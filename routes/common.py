"""Shared paths and storage helpers (key + voice config, atomic JSON, temp files)."""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.parse
import uuid
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent


DATA_DIR = BASE_DIR / "workspace_data"


UPLOADS_DIR = DATA_DIR / "uploads"


OUTPUTS_DIR = DATA_DIR / "outputs"


CHAT_CONFIG_FILE = DATA_DIR / "chat_config.json"


STATIC_DIR = BASE_DIR / "static"


for _d in (DATA_DIR, UPLOADS_DIR, OUTPUTS_DIR, STATIC_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def _retry_locked(fn: Any, tries: int = 6) -> Any:
    """Windows: OneDrive/antivirus or a concurrent replace can briefly lock the file."""
    for i in range(tries):
        try:
            return fn()
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.05 * (i + 1))


def _backup_corrupt(path: Path) -> None:
    """Damaged file: keep it as a backup instead of letting the next save overwrite it with defaults."""
    # Full name first: rules that block reading the chat config by name also cover its backup (it may hold the key).
    backup = path.with_name(f"{path.name}.corrupt-{int(time.time())}-{uuid.uuid4().hex[:6]}.json")
    try:
        _retry_locked(lambda: path.replace(backup))
    except FileNotFoundError:
        pass


def _atomic_write_json(path: Path, data: Any) -> None:
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        _retry_locked(lambda: tmp.replace(path))  # atomic: never a half-written file
    finally:
        tmp.unlink(missing_ok=True)


_CHAT_CONFIG_LOCK = threading.RLock()  # routes/motion_read.py holds it around read-modify-write


def _load_chat_config(strict: bool = False) -> dict[str, Any]:
    """strict=True before saving: a locked file raises, because saving the defaults would wipe the key."""
    default_cfg = {
        # 3 ô của khung chat cũ (đã gỡ): vẫn đọc/ghi lại nguyên để lưu giọng không làm mất key cũ của người dùng.
        "gemini_api_key": "",
        "model": "gemini-4-hydrogen",
        "tts_model": "gemini-3.8-flash-tts",
        "gemini_paid_key": "",  # key trả phí + mã giọng: chỉ routes/motion_read.py dùng
        "my_voice_id": "",
    }
    with _CHAT_CONFIG_LOCK:
        try:
            raw = _retry_locked(CHAT_CONFIG_FILE.read_bytes)
        except FileNotFoundError:
            return default_cfg
        except OSError:
            if strict:
                raise
            return default_cfg  # read-only callers keep working
        try:
            data = json.loads(raw.decode("utf-8-sig"))  # -sig: Notepad may add a BOM
        except (UnicodeDecodeError, json.JSONDecodeError):
            data = None
        if not isinstance(data, dict):
            _backup_corrupt(CHAT_CONFIG_FILE)
            return default_cfg
        return {
            key: str(data.get(key) or "").strip() or fallback
            for key, fallback in default_cfg.items()
        }


def _save_chat_config(cfg: dict[str, Any]) -> None:
    with _CHAT_CONFIG_LOCK:
        _atomic_write_json(CHAT_CONFIG_FILE, cfg)


def _safe_filename(raw_name: str) -> str:
    decoded = urllib.parse.unquote(raw_name or "audio.wav")
    base = Path(decoded).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    stem, dot, ext = cleaned.rpartition(".")
    if not dot:
        stem, ext = ext, ""
    stem = stem.lstrip(".")[:100]  # tên 250 ký tự làm ghi file lỗi; «.mp3» vẫn phải còn đuôi
    if ext:
        return f"{stem or 'audio'}.{ext[:19]}"
    return stem or "audio.wav"


def _cleanup_temp_files(max_age_sec: float = 86400.0) -> dict[str, Any]:
    """Delete old temporary files in uploads/ and outputs/, nothing else in workspace_data."""
    now = time.time()
    deleted = 0
    freed_bytes = 0
    for directory in (UPLOADS_DIR, OUTPUTS_DIR):
        if not directory.is_dir():
            continue
        for item in directory.iterdir():
            if not item.is_file():
                continue
            try:
                stat = item.stat()
                if max_age_sec <= 0 or (now - stat.st_mtime) >= max_age_sec:
                    freed_bytes += stat.st_size
                    item.unlink(missing_ok=True)
                    deleted += 1
            except Exception:
                continue
    return {
        "deleted_files": deleted,
        "freed_mb": round(freed_bytes / (1024.0 * 1024.0), 2),
    }


def _temp_usage_stats() -> tuple[int, float]:
    count = 0
    total_bytes = 0
    for directory in (UPLOADS_DIR, OUTPUTS_DIR):
        if not directory.is_dir():
            continue
        for item in directory.iterdir():
            if item.is_file():
                count += 1
                try:
                    total_bytes += item.stat().st_size
                except Exception:
                    pass
    return count, round(total_bytes / (1024.0 * 1024.0), 2)
