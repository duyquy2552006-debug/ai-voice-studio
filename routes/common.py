"""Shared paths, storage helpers (profiles, chat config, temp files) and the synth response shape."""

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


PROFILES_FILE = DATA_DIR / "profiles.json"


CHAT_CONFIG_FILE = DATA_DIR / "chat_config.json"


STATIC_DIR = BASE_DIR / "static"


for _d in (DATA_DIR, UPLOADS_DIR, OUTPUTS_DIR, STATIC_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def _starter_profiles() -> list[dict[str, Any]]:
    return [
        {
            "id": "starter_ke_chuyen_dem",
            "voiceName": "Nam Kể Chuyện Đêm Khuya (-16 LUFS)",
            "gender": "male",
            "age": 35,
            "region": "north",
            "resonance": "deep_chest",
            "texture": "slightly_raspy",
            "micStyle": "close_podcast",
            "pacing": "slow_reflective",
            "emotion": "warm_calm",
            "role": "late-night storyteller and psychology podcast host",
            "extraNotes": "Giọng ngực dày, nhấn nhẹ cuối câu, có khoảng lặng tinh tế.",
            "engine": "edge",
            "voiceId": "Charon",
            "dsp": {
                "formant_semitones": -1.1,
                "pitch_semitones": -1.0,
                "bass_db": 4.0,
                "presence_db": 1.5,
                "speed": 0.93,
                "low_cut": True,
                "denoise": False,
                "normalize_lufs": True,
                "target_lufs": -16.0,
            },
        },
        {
            "id": "starter_tam_su_nam",
            "voiceName": "Nữ Tâm Sự Miền Nam (-16 LUFS)",
            "gender": "female",
            "age": 26,
            "region": "south",
            "resonance": "warm_mid",
            "texture": "soft_breathy",
            "micStyle": "close_podcast",
            "pacing": "slow_reflective",
            "emotion": "gentle_empathetic",
            "role": "empathetic wellness guide and audio diary host",
            "extraNotes": "Ngọt ngào tự nhiên, hơi thở nhẹ nhàng gần gũi như trò chuyện bên tai.",
            "engine": "gemini",
            "voiceId": "Sulafat",
            "dsp": {
                "formant_semitones": 0.0,
                "pitch_semitones": 0.0,
                "bass_db": 1.5,
                "presence_db": 0.5,
                "speed": 0.95,
                "low_cut": True,
                "denoise": False,
                "normalize_lufs": True,
                "target_lufs": -16.0,
            },
        },
        {
            "id": "starter_review_yt",
            "voiceName": "Host Review YouTube (-14 LUFS)",
            "gender": "male",
            "age": 24,
            "region": "south",
            "resonance": "bright_clear",
            "texture": "crisp_articulate",
            "micStyle": "modern_creator",
            "pacing": "fast_punchy",
            "emotion": "upbeat_energetic",
            "role": "energetic tech reviewer and content creator",
            "extraNotes": "Tốc độ nhanh gọn, bắt tai ngay 3 giây đầu, phát âm rõ chữ.",
            "engine": "gemini",
            "voiceId": "Puck",
            "dsp": {
                "formant_semitones": 0.3,
                "pitch_semitones": 0.3,
                "bass_db": 1.0,
                "presence_db": 3.0,
                "speed": 1.06,
                "low_cut": True,
                "denoise": False,
                "normalize_lufs": True,
                "target_lufs": -14.0,
            },
        },
    ]


def _ensure_starter_profiles() -> list[dict[str, Any]]:
    if not PROFILES_FILE.exists():
        starters = _starter_profiles()
        _save_profiles(starters)
        return starters
    return []


_PROFILES_LOCK = threading.RLock()  # sync routes run in the threadpool, async ones on the loop


def _retry_locked(fn: Any, tries: int = 6) -> Any:
    """Windows: OneDrive/antivirus or a concurrent replace can briefly lock the file."""
    for i in range(tries):
        try:
            return fn()
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.05 * (i + 1))


def _load_profiles() -> list[dict[str, Any]]:
    with _PROFILES_LOCK:
        if not PROFILES_FILE.exists():
            return _ensure_starter_profiles()
        raw = _retry_locked(PROFILES_FILE.read_bytes)  # other OSErrors propagate: never treat as corrupt
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            data = None
        if isinstance(data, list) and all(isinstance(p, dict) for p in data):
            return data
        _backup_corrupt(PROFILES_FILE)
        return _ensure_starter_profiles()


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


def _save_profiles(profiles: list[dict[str, Any]]) -> None:
    with _PROFILES_LOCK:
        _atomic_write_json(PROFILES_FILE, profiles)


_CHAT_CONFIG_LOCK = threading.RLock()  # routes/chat.py holds it around read-modify-write


def _load_chat_config(strict: bool = False) -> dict[str, Any]:
    """strict=True before saving: a locked file raises, because saving the defaults would wipe the key."""
    default_cfg = {
        "gemini_api_key": "",
        "model": "gemini-4-hydrogen",
        "tts_model": "gemini-3.8-flash-tts",
        "gemini_paid_key": "",  # key trả phí + mã giọng: chỉ routes/motion_read.py dùng, khung chat không đụng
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
            return default_cfg  # read-only callers (health, free edge voice) keep working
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
    return cleaned or "audio.wav"


def _cleanup_temp_files(max_age_sec: float = 86400.0) -> dict[str, Any]:
    """Delete old temporary files in uploads/ and outputs/, preserving profiles.json & chat_config.json."""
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


def _synth_payload(res: dict[str, Any], engine: str) -> dict[str, Any]:
    """Single place that turns a tts_engine.synthesize_with_dsp result into the public API response."""
    return {
        "audio_url": f"/media/outputs/{res['filename']}",
        "filename": res["filename"],
        "duration_sec": res["duration_sec"],
        "elapsed_sec": res.get("elapsed_sec"),
        "base_voice": res["base_voice"],
        "tts_model": res.get("tts_model"),
        "dsp_mode": res.get("dsp_mode", "rubberband"),
        "loudnorm_mode": res.get("loudnorm_mode", "two-pass"),
        "target_lufs": res.get("target_lufs", -16.0),
        "chunks_count": res.get("chunks_count", 1),
        "engine": res.get("engine", engine),
        "normalized_text": res.get("normalized_text", ""),
        "warnings": list(res.get("warnings") or []),
    }
