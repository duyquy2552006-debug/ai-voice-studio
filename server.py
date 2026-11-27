"""FastAPI server for the standalone 3-layer AI Voice Studio + Built-in Chat & Pro Bridge."""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import re
import shutil
import subprocess
import time
import urllib.parse
import uuid
import webbrowser
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import colab_gen
import dsp
import tts_engine


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "workspace_data"
UPLOADS_DIR = DATA_DIR / "uploads"
OUTPUTS_DIR = DATA_DIR / "outputs"
PROFILES_FILE = DATA_DIR / "profiles.json"
CHAT_CONFIG_FILE = DATA_DIR / "chat_config.json"
STATIC_DIR = BASE_DIR / "static"

for _d in (DATA_DIR, UPLOADS_DIR, OUTPUTS_DIR, STATIC_DIR):
    _d.mkdir(parents=True, exist_ok=True)

ALLOWED_PRO_TARGETS = {
    "claude": "https://claude.ai/",
    "gemini": "https://gemini.google.com/",
    "aistudio": "https://aistudio.google.com/",
    "colab": "https://colab.research.google.com/",
}

VALID_RESONANCE = {"deep_chest", "balanced_baritone", "warm_mid", "bright_clear"}
VALID_TEXTURE = {"slightly_raspy", "clean_smooth", "soft_breathy", "crisp_articulate", "velvet_authoritative"}
VALID_MIC = {"close_podcast", "broadcast_studio", "modern_creator", "cinema_narration"}
VALID_PACING = {"slow_reflective", "slow_measured", "medium_steady", "medium_dynamic", "fast_punchy"}
VALID_EMOTION = {
    "warm_calm",
    "dramatic_engaging",
    "authoritative_trustworthy",
    "gentle_empathetic",
    "upbeat_energetic",
    "solemn_epic",
}
VALID_REGION = {"north", "south", "central", "standard"}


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


def _load_profiles() -> list[dict[str, Any]]:
    if not PROFILES_FILE.exists():
        return _ensure_starter_profiles()
    try:
        data = json.loads(PROFILES_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_profiles(profiles: list[dict[str, Any]]) -> None:
    PROFILES_FILE.write_text(json.dumps(profiles, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_chat_config() -> dict[str, Any]:
    default_cfg = {
        "gemini_api_key": "",
        "model": "gemini-4-hydrogen",
        "tts_model": "gemini-3.8-flash-tts",
    }
    if not CHAT_CONFIG_FILE.exists():
        return default_cfg
    try:
        data = json.loads(CHAT_CONFIG_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {
                "gemini_api_key": str(data.get("gemini_api_key") or "").strip(),
                "model": str(data.get("model") or "gemini-4-hydrogen").strip() or "gemini-4-hydrogen",
                "tts_model": str(data.get("tts_model") or "gemini-3.8-flash-tts").strip() or "gemini-3.8-flash-tts",
            }
    except Exception:
        pass
    return default_cfg


def _save_chat_config(cfg: dict[str, Any]) -> None:
    CHAT_CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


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


def _clamp(val: Any, lo: float, hi: float, default: float) -> float:
    try:
        num = float(val)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, num))


# On/off DSP switches understood by dsp.apply_vocal_dsp, with their defaults.
_DSP_BOOL_DEFAULTS: dict[str, bool] = {"low_cut": True, "denoise": False, "deess": False, "normalize_lufs": True}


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


def _normalize_voice_dna(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize parsed Voice DNA JSON into safe Voice Studio form + DSP + ref_text payload."""
    gender = str(raw.get("gender") or "male").lower()
    if gender not in ("male", "female"):
        gender = "female" if any(k in gender for k in ("female", "nu", "nữ", "woman")) else "male"

    age = int(round(_clamp(raw.get("age"), 18, 65, 32)))
    region = str(raw.get("region") or "north")
    if region not in VALID_REGION:
        region = "north"

    resonance = str(raw.get("resonance") or "balanced_baritone")
    if resonance not in VALID_RESONANCE:
        resonance = "balanced_baritone"

    texture = str(raw.get("texture") or "clean_smooth")
    if texture not in VALID_TEXTURE:
        texture = "clean_smooth"

    mic_style = str(raw.get("micStyle") or raw.get("mic_style") or "close_podcast")
    if mic_style not in VALID_MIC:
        mic_style = "close_podcast"

    pacing = str(raw.get("pacing") or "medium_steady")
    if pacing not in VALID_PACING:
        pacing = "medium_steady"

    emotion = str(raw.get("emotion") or "warm_calm")
    if emotion not in VALID_EMOTION:
        emotion = "warm_calm"

    raw_dsp = raw.get("dsp") if isinstance(raw.get("dsp"), dict) else {}
    auto_defaults = dsp.compute_auto_dsp_from_form(
        {"age": age, "resonance": resonance, "texture": texture, "pacing": pacing}
    )

    dsp_out = {
        "formant_semitones": round(_clamp(raw_dsp.get("formant_semitones"), -3.5, 3.5, auto_defaults["formant_semitones"]), 2),
        "pitch_semitones": round(_clamp(raw_dsp.get("pitch_semitones"), -4.0, 4.0, auto_defaults["pitch_semitones"]), 2),
        "bass_db": round(_clamp(raw_dsp.get("bass_db"), -6.0, 9.0, auto_defaults["bass_db"]), 1),
        "presence_db": round(_clamp(raw_dsp.get("presence_db"), -6.0, 8.0, auto_defaults["presence_db"]), 1),
        "speed": round(_clamp(raw_dsp.get("speed"), 0.80, 1.25, auto_defaults["speed"]), 2),
        **{key: bool(raw_dsp.get(key, default)) for key, default in _DSP_BOOL_DEFAULTS.items()},
        "target_lufs": round(_clamp(raw_dsp.get("target_lufs"), -23.0, -12.0, auto_defaults.get("target_lufs", -16.0)), 1),
    }

    return {
        "voiceName": str(raw.get("voiceName") or raw.get("voice_name") or "Giọng Mẫu Phân Tích").strip()[:80],
        "gender": gender,
        "age": age,
        "region": region,
        "resonance": resonance,
        "texture": texture,
        "micStyle": mic_style,
        "pacing": pacing,
        "emotion": emotion,
        "role": str(raw.get("role") or "natural Vietnamese narrator").strip(),
        "extraNotes": str(raw.get("extraNotes") or raw.get("extra_notes") or "").strip(),
        "ref_text": str(raw.get("ref_text") or raw.get("transcript") or "").strip(),
        "customStylePrompt": str(raw.get("customStylePrompt") or raw.get("stylePrompt") or "").strip(),
        "dsp": dsp_out,
    }


def _extract_voice_dna_json(text: str) -> dict[str, Any] | None:
    """Extract and validate a Voice DNA JSON object from freeform chat or markdown text."""
    candidate_strings: list[str] = []
    for match in re.finditer(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text, flags=re.IGNORECASE):
        candidate_strings.append(match.group(1))

    stripped = text.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        candidate_strings.append(stripped)
    else:
        first = text.find("{")
        last = text.rfind("}")
        if first != -1 and last > first:
            candidate_strings.append(text[first : last + 1])

    dna_keys = {
        "voiceName",
        "voice_name",
        "gender",
        "resonance",
        "texture",
        "pacing",
        "dsp",
        "ref_text",
        "customStylePrompt",
        "stylePrompt",
    }
    for cand in candidate_strings:
        try:
            parsed = json.loads(cand)
        except Exception:
            continue
        if isinstance(parsed, dict) and (dna_keys & set(parsed.keys())):
            return _normalize_voice_dna(parsed)
    return None


def _build_gemini_dna_prompt_text(acoustic: dict[str, Any] | None = None) -> str:
    acoustic_hint = ""
    if acoustic:
        acoustic_hint = (
            f"\nThông số đo âm học sơ bộ từ máy local: F0 ~ {acoustic.get('estimated_f0_hz')} Hz, "
            f"mức âm {acoustic.get('rms_dbfs')} dBFS, độ sáng {acoustic.get('brightness_ratio')}.\n"
        )
    return (
        "Hãy nghe thật kỹ file giọng nói đính kèm và trích xuất DNA giọng mẫu thành DUY NHẤT 1 khối mã JSON hợp lệ "
        "(không giải thích lan man bên ngoài JSON) theo đúng cấu trúc dưới đây:\n"
        f"{acoustic_hint}"
        "```json\n"
        "{\n"
        '  "voiceName": "Tên gợi nhớ ngắn gọn cho chất giọng này",\n'
        '  "ref_text": "Chép chính xác nguyên văn từng chữ tiếng Việt và dấu câu trong đoạn audio",\n'
        '  "gender": "male hoặc female",\n'
        '  "age": 32,\n'
        '  "region": "north | south | central | standard",\n'
        '  "resonance": "deep_chest | balanced_baritone | warm_mid | bright_clear",\n'
        '  "texture": "slightly_raspy | clean_smooth | soft_breathy | crisp_articulate | velvet_authoritative",\n'
        '  "micStyle": "close_podcast | broadcast_studio | modern_creator | cinema_narration",\n'
        '  "pacing": "slow_reflective | slow_measured | medium_steady | medium_dynamic | fast_punchy",\n'
        '  "emotion": "warm_calm | dramatic_engaging | authoritative_trustworthy | gentle_empathetic | upbeat_energetic | solemn_epic",\n'
        '  "role": "short English persona description",\n'
        '  "extraNotes": "Mô tả cách nhả chữ, độ khàn, hơi thở, điểm nhấn đặc trưng của giọng mẫu",\n'
        '  "customStylePrompt": "English Style Instructions for Google AI Studio to imitate this exact speaker",\n'
        '  "dsp": {\n'
        '    "formant_semitones": 0.0,\n'
        '    "pitch_semitones": 0.0,\n'
        '    "bass_db": 1.5,\n'
        '    "presence_db": 1.5,\n'
        '    "speed": 1.0\n'
        "  }\n"
        "}\n"
        "```\n"
        "Lưu ý: Chỉ đặt formant_semitones và pitch_semitones trong khoảng -1.8 đến +1.8 so với giọng chuẩn để không bị méo tiếng."
    )


async def _call_gemini_api(
    api_key: str,
    model: str,
    prompt_text: str,
    audio_path: Path | None = None,
) -> str:
    """Call Gemini REST Interactions API with optional inline audio file."""
    inputs: list[dict[str, Any]] = [{"type": "text", "text": prompt_text}]
    if audio_path is not None and audio_path.exists():
        raw = audio_path.read_bytes()
        if len(raw) > 19 * 1024 * 1024:
            raise ValueError("File âm thanh vượt quá 19MB cho chế độ gửi trực tiếp qua API.")
        mime, _ = mimetypes.guess_type(str(audio_path))
        if audio_path.suffix.lower() == ".mp3" or mime == "audio/mpeg":
            mime = "audio/mp3"
        elif not mime or not mime.startswith("audio/"):
            mime = "audio/wav" if audio_path.suffix.lower() == ".wav" else "audio/mp3"
        inputs.append(
            {
                "type": "audio",
                "data": base64.b64encode(raw).decode("ascii"),
                "mime_type": mime,
            }
        )

    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json",
        "Api-Revision": "2026-05-20",
    }
    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(
            url,
            headers=headers,
            json={"model": model, "input": inputs},
        )
    if resp.status_code >= 400:
        err_msg = resp.text[:320]
        raise RuntimeError(f"Gemini API lỗi ({resp.status_code}): {err_msg}")
    data = resp.json()
    texts: list[str] = []
    for step in data.get("steps") or []:
        if step.get("type") == "model_output":
            for item in step.get("content") or []:
                if item.get("type") == "text" and item.get("text"):
                    texts.append(str(item["text"]))
    if not texts and data.get("output_text"):
        texts.append(str(data["output_text"]))
    result = "\n".join(texts).strip()
    if not result:
        raise RuntimeError("Gemini API không trả về kết quả văn bản.")
    return result


def _parse_tuning_intent(message: str, current_state: dict[str, Any]) -> tuple[dict[str, Any], list[str], str | None]:
    """Parse natural-language Vietnamese voice tuning & preview commands."""
    lower = message.lower().strip()
    state = json.loads(json.dumps(current_state or {}))
    d = dict(state.get("dsp") or {})
    changes: list[str] = []

    def cur_f(key: str, default: float) -> float:
        try:
            return float(d.get(key, default))
        except (TypeError, ValueError):
            return default

    formant = cur_f("formant_semitones", 0.0)
    pitch = cur_f("pitch_semitones", 0.0)
    bass = cur_f("bass_db", 1.5)
    presence = cur_f("presence_db", 1.0)
    speed = cur_f("speed", 1.0)

    if any(k in lower for k in ("trầm hơn", "tram hon", "họng lớn", "dày hơn", "day hon", "giọng ngực")):
        formant = round(max(-3.5, formant - 0.5), 2)
        pitch = round(max(-4.0, pitch - 0.4), 2)
        bass = round(min(9.0, bass + 1.5), 1)
        changes.append(f"Formant {formant:+.1f}st, Pitch {pitch:+.1f}st, Bass {bass:+.1f}dB")

    if any(k in lower for k in ("cao hơn", "cao hon", "thanh hơn", "thanh hon", "trẻ hơn", "tre hon", "mảnh hơn")):
        formant = round(min(3.5, formant + 0.5), 2)
        pitch = round(min(4.0, pitch + 0.4), 2)
        changes.append(f"Formant {formant:+.1f}st, Pitch {pitch:+.1f}st")

    if any(k in lower for k in ("ấm hơn", "am hon", "mượt hơn", "muot hon")):
        bass = round(min(9.0, bass + 1.5), 1)
        changes.append(f"Bass {bass:+.1f}dB")

    if any(k in lower for k in ("rõ chữ", "ro chu", "sáng hơn", "sang hon", "nét hơn", "net hon")):
        presence = round(min(8.0, presence + 1.5), 1)
        changes.append(f"Presence {presence:+.1f}dB")

    if any(k in lower for k in ("nhanh hơn", "nhanh hon", "tăng tốc", "tang toc")):
        speed = round(min(1.25, speed + 0.06), 2)
        changes.append(f"Tốc độ {speed:.2f}x")

    if any(k in lower for k in ("chậm lại", "cham lai", "chậm hơn", "cham hon", "giảm tốc")):
        speed = round(max(0.80, speed - 0.06), 2)
        changes.append(f"Tốc độ {speed:.2f}x")

    if any(k in lower for k in ("giọng nữ", "giong nu", "chuyển nữ", "chuyen nu")):
        state["gender"] = "female"
        changes.append("Giới tính → Nữ")
    elif any(k in lower for k in ("giọng nam", "giong nam", "chuyển nam", "chuyen nam")):
        state["gender"] = "male"
        changes.append("Giới tính → Nam")

    if any(k in lower for k in ("miền nam", "mien nam", "sài gòn", "sai gon")):
        state["region"] = "south"
        changes.append("Vùng miền → Miền Nam")
    elif any(k in lower for k in ("miền bắc", "mien bac", "hà nội", "ha noi")):
        state["region"] = "north"
        changes.append("Vùng miền → Miền Bắc")

    if any(k in lower for k in ("lọc ồn", "loc on", "khử ồn", "khu on")):
        d["denoise"] = True
        changes.append("Bật lọc ồn FFT")

    if any(k in lower for k in ("chuẩn youtube", "chuan youtube", "-14 lufs", "-14lufs", "tiktok", "shorts")):
        d["target_lufs"] = -14.0
        d["normalize_lufs"] = True
        changes.append("Đích âm lượng -14 LUFS (YouTube/Shorts)")
    elif any(k in lower for k in ("chuẩn podcast", "chuan podcast", "-16 lufs", "-16lufs", "sách nói", "sach noi")):
        d["target_lufs"] = -16.0
        d["normalize_lufs"] = True
        changes.append("Đích âm lượng -16 LUFS (Podcast)")

    d["formant_semitones"] = formant
    d["pitch_semitones"] = pitch
    d["bass_db"] = bass
    d["presence_db"] = presence
    d["speed"] = speed
    if "target_lufs" not in d:
        d["target_lufs"] = -16.0
    state["dsp"] = d

    preview_text: str | None = None
    if any(k in lower for k in ("đọc thử", "doc thu", "nghe thử", "nghe thu", "test giọng", "test giong")):
        colon_idx = message.find(":")
        if colon_idx != -1 and message[colon_idx + 1 :].strip():
            preview_text = message[colon_idx + 1 :].strip()
        else:
            preview_text = str(state.get("script") or "").strip() or (
                "Xin chào, đây là bản nghe thử trực tiếp được tinh chỉnh từ khung chat AI Voice Studio."
            )

    return state, changes, preview_text


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _ensure_starter_profiles()
    _cleanup_temp_files(max_age_sec=86400.0)
    yield


class SynthesizeRequest(BaseModel):
    text: str
    gender: str = "male"
    voice_id: str | None = None
    engine: str = "edge"
    region: str = "north"
    style_prompt: str = ""
    tts_model: str | None = None
    dsp: dict[str, Any] = Field(default_factory=dict)


class DesignVoiceRequest(BaseModel):
    display_name: str = "Custom Vietnamese Voice"
    gender: str = "male"
    prompt_input: str
    base_voice: str | None = None


class PolishRequest(BaseModel):
    file_id: str
    dsp: dict[str, Any] = Field(default_factory=dict)


class PolishBatchRequest(BaseModel):
    file_ids: list[str]
    dsp: dict[str, Any] = Field(default_factory=dict)


class MasterItem(BaseModel):
    file_id: str
    start_sec: float | None = None
    end_sec: float | None = None


class MasterSamplesRequest(BaseModel):
    items: list[MasterItem]
    trim_silence: bool = True
    denoise: bool = True
    normalize_lufs: bool = True
    voice_name: str = "Giong_Doc_Ban"
    script: str = ""
    blend_notes: str = ""
    ref_text: str = ""


class ExportColabRequest(BaseModel):
    voice_name: str = "Giong_Doc_Ban"
    script: str = ""
    blend_notes: str = ""
    ref_text: str = ""


class AutoDspRequest(BaseModel):
    form: dict[str, Any] = Field(default_factory=dict)


class PromoteOutputRequest(BaseModel):
    filename: str


class AnalyzeSampleRequest(BaseModel):
    file_id: str


class CleanupRequest(BaseModel):
    max_age_sec: float = 0.0


class OpenProWindowRequest(BaseModel):
    target: str


class ChatConfigRequest(BaseModel):
    gemini_api_key: str | None = None
    model: str | None = None
    tts_model: str | None = None


class ChatMessageRequest(BaseModel):
    message: str = ""
    state: dict[str, Any] = Field(default_factory=dict)
    file_id: str | None = None
    auto_preview: bool = False


app = FastAPI(title="AI Voice Studio (Standalone + VS Code Chat)", version="2.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    caps = dsp.get_audio_capabilities()
    temp_count, temp_mb = _temp_usage_stats()
    chat_cfg = _load_chat_config()
    return {
        "ok": True,
        "ffmpeg": caps["ffmpeg"],
        "ffprobe": caps["ffprobe"],
        "rubberband": caps["rubberband"],
        "dsp_mode": caps["dsp_mode"],
        "profiles_count": len(_load_profiles()),
        "temp_files_count": temp_count,
        "temp_size_mb": temp_mb,
        "gemini_api_configured": bool(chat_cfg.get("gemini_api_key")),
    }


@app.post("/api/cleanup")
def cleanup_temp(req: CleanupRequest) -> dict[str, Any]:
    return _cleanup_temp_files(max_age_sec=req.max_age_sec)


@app.post("/api/auto-dsp")
def auto_dsp(req: AutoDspRequest) -> dict[str, Any]:
    return dsp.compute_auto_dsp_from_form(req.form)


@app.get("/api/profiles")
def list_profiles() -> dict[str, Any]:
    return {"profiles": _load_profiles()}


@app.post("/api/profiles")
async def save_profile(request: Request) -> dict[str, Any]:
    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Hồ sơ không hợp lệ.")
    profiles = _load_profiles()
    profile_id = payload.get("id") or f"prof_{int(time.time() * 1000)}_{uuid.uuid4().hex[:5]}"
    payload["id"] = profile_id
    profiles = [p for p in profiles if p.get("id") != profile_id]
    profiles.insert(0, payload)
    _save_profiles(profiles)
    return {"profile": payload, "profiles": profiles}


@app.delete("/api/profiles/{profile_id}")
def delete_profile(profile_id: str) -> dict[str, Any]:
    profiles = [p for p in _load_profiles() if p.get("id") != profile_id]
    _save_profiles(profiles)
    return {"profiles": profiles}


@app.post("/api/profiles/import")
async def import_profiles(request: Request) -> dict[str, Any]:
    payload = await request.json()
    if not isinstance(payload, list):
        raise HTTPException(status_code=400, detail="File JSON phải là danh sách hồ sơ.")
    existing = _load_profiles()
    existing_ids = {p.get("id") for p in existing}
    added = 0
    for item in payload:
        if isinstance(item, dict):
            if not item.get("id") or item["id"] in existing_ids:
                item["id"] = f"prof_{int(time.time() * 1000)}_{uuid.uuid4().hex[:5]}"
            existing.insert(0, item)
            existing_ids.add(item["id"])
            added += 1
    _save_profiles(existing)
    return {"added": added, "profiles": existing}


@app.post("/api/synthesize")
async def synthesize(req: SynthesizeRequest) -> dict[str, Any]:
    cfg = _load_chat_config()
    try:
        res = await tts_engine.synthesize_with_dsp(
            text=req.text,
            gender=req.gender,
            voice_id=req.voice_id,
            dsp_params=req.dsp,
            outputs_dir=OUTPUTS_DIR,
            engine=req.engine,
            api_key=cfg.get("gemini_api_key", ""),
            tts_model=req.tts_model or cfg.get("tts_model", "gemini-3.8-flash-tts"),
            style_prompt=req.style_prompt,
            region=req.region,
        )
        return _synth_payload(res, req.engine)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/api/gemini/design-voice")
async def gemini_design_voice(req: DesignVoiceRequest) -> dict[str, Any]:
    cfg = _load_chat_config()
    try:
        return await tts_engine.create_or_remix_gemini_voice(
            api_key=cfg.get("gemini_api_key", ""),
            display_name=req.display_name,
            gender=req.gender,
            prompt_input=req.prompt_input,
            outputs_dir=OUTPUTS_DIR,
            base_voice=req.base_voice,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/api/upload")
async def upload_audio(request: Request) -> dict[str, Any]:
    raw_bytes = await request.body()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="File rỗng.")
    safe_name = _safe_filename(request.headers.get("x-filename", "sample.wav"))
    file_id = f"{uuid.uuid4().hex[:10]}_{safe_name}"
    dest = UPLOADS_DIR / file_id
    dest.write_bytes(raw_bytes)
    try:
        info = dsp.probe_audio_info(dest)
    except Exception as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Không đọc được file âm thanh: {exc}") from exc

    return {
        "file_id": file_id,
        "filename": safe_name,
        "audio_url": f"/media/uploads/{urllib.parse.quote(file_id)}",
        **info,
    }


@app.post("/api/analyze-sample")
def analyze_sample(req: AnalyzeSampleRequest) -> dict[str, Any]:
    src = UPLOADS_DIR / Path(req.file_id).name
    if not src.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy file mẫu đã tải lên.")
    try:
        return dsp.analyze_voice_sample(src)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Lỗi phân tích âm học: {exc}") from exc


@app.post("/api/promote-output")
def promote_output(req: PromoteOutputRequest) -> dict[str, Any]:
    safe_name = Path(req.filename).name
    src = OUTPUTS_DIR / safe_name
    if not src.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy file thành phẩm để chuyển tiếp.")
    file_id = f"{uuid.uuid4().hex[:8]}_{_safe_filename(safe_name)}"
    dest = UPLOADS_DIR / file_id
    shutil.copy2(src, dest)
    try:
        analysis = dsp.analyze_voice_sample(dest)
    except Exception:
        analysis = dsp.probe_audio_info(dest)
    return {
        "file_id": file_id,
        "filename": safe_name,
        "audio_url": f"/media/uploads/{urllib.parse.quote(file_id)}",
        **analysis,
    }


@app.post("/api/polish")
def polish_audio(req: PolishRequest) -> dict[str, Any]:
    src = UPLOADS_DIR / Path(req.file_id).name
    if not src.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy file âm thanh đã tải lên.")
    out_name = f"docban_{uuid.uuid4().hex[:8]}.wav"
    out_path = OUTPUTS_DIR / out_name
    try:
        res = dsp.apply_vocal_dsp(src, out_path, req.dsp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý DSP: {exc}") from exc

    return {
        "audio_url": f"/media/outputs/{out_name}",
        "original_url": f"/media/uploads/{urllib.parse.quote(src.name)}",
        "filename": out_name,
        "duration_sec": res["duration_sec"],
        "dsp_mode": res.get("dsp_mode", "rubberband"),
        "loudnorm_mode": res.get("loudnorm_mode", "two-pass"),
        "target_lufs": res.get("target_lufs", -16.0),
    }


@app.post("/api/polish-batch")
def polish_batch(req: PolishBatchRequest) -> dict[str, Any]:
    if not req.file_ids:
        raise HTTPException(status_code=400, detail="Danh sách file xử lý hàng loạt đang trống.")

    items_out: list[dict[str, Any]] = []
    zip_name = f"Batch_DocBan_{uuid.uuid4().hex[:8]}.zip"
    zip_path = OUTPUTS_DIR / zip_name

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for idx, raw_fid in enumerate(req.file_ids, start=1):
            safe_fid = Path(raw_fid).name
            src = UPLOADS_DIR / safe_fid
            if not src.exists():
                raise HTTPException(status_code=404, detail=f"Không tìm thấy file đã tải lên: {safe_fid}")

            stem = src.stem
            # Strip random 10-char upload prefix if present
            if "_" in stem and len(stem.split("_", 1)[0]) in (8, 10):
                stem = stem.split("_", 1)[1]
            clean_arc_name = f"{idx:02d}_{_safe_filename(stem)}_docban.wav"
            out_name = f"batch_{uuid.uuid4().hex[:8]}.wav"
            out_path = OUTPUTS_DIR / out_name

            try:
                res = dsp.apply_vocal_dsp(src, out_path, req.dsp)
            except Exception as exc:
                raise HTTPException(status_code=500, detail=f"Lỗi xử lý DSP file {safe_fid}: {exc}") from exc

            zf.write(out_path, arcname=clean_arc_name)
            items_out.append(
                {
                    "file_id": safe_fid,
                    "filename": clean_arc_name,
                    "audio_url": f"/media/outputs/{out_name}",
                    "duration_sec": res["duration_sec"],
                    "dsp_mode": res.get("dsp_mode", "rubberband"),
                    "loudnorm_mode": res.get("loudnorm_mode", "two-pass"),
                    "target_lufs": res.get("target_lufs", -16.0),
                }
            )

    return {
        "count": len(items_out),
        "items": items_out,
        "zip_url": f"/media/outputs/{zip_name}",
        "zip_filename": "AI_Voice_Studio_Batch_DocBan.zip",
    }


@app.post("/api/master-samples")
def master_samples(req: MasterSamplesRequest) -> dict[str, Any]:
    if not req.items:
        raise HTTPException(status_code=400, detail="Hãy nạp ít nhất 1 file mẫu.")

    resolved_items: list[dict[str, Any]] = []
    for item in req.items:
        p = UPLOADS_DIR / Path(item.file_id).name
        if not p.exists():
            raise HTTPException(status_code=404, detail=f"Không tìm thấy mẫu: {item.file_id}")
        resolved_items.append(
            {
                "file_path": str(p),
                "start_sec": item.start_sec,
                "end_sec": item.end_sec,
            }
        )

    master_name = f"Master_Voice_Reference_24k_{uuid.uuid4().hex[:6]}.wav"
    master_path = OUTPUTS_DIR / master_name
    try:
        res = dsp.master_multi_samples(
            resolved_items,
            master_path,
            trim_silence=req.trim_silence,
            denoise=req.denoise,
            normalize_lufs=req.normalize_lufs,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý gộp mẫu: {exc}") from exc

    nb_name = f"AI_Voice_Clone_Colab_T4_{uuid.uuid4().hex[:6]}.ipynb"
    nb_path = OUTPUTS_DIR / nb_name
    nb_path.write_text(
        colab_gen.build_colab_notebook(
            voice_name=req.voice_name,
            sample_script=req.script,
            blend_notes=req.blend_notes,
            ref_text=req.ref_text,
        ),
        encoding="utf-8",
    )

    return {
        "master_wav_url": f"/media/outputs/{master_name}",
        "master_filename": "Master_Voice_Reference_24k.wav",
        "duration_sec": res["duration_sec"],
        "segment_count": res["segment_count"],
        "colab_url": f"/media/outputs/{nb_name}",
        "colab_filename": "AI_Voice_Clone_Colab_T4.ipynb",
    }


@app.post("/api/export-colab")
def export_colab(req: ExportColabRequest) -> dict[str, Any]:
    nb_name = f"AI_Voice_Clone_Colab_T4_{uuid.uuid4().hex[:6]}.ipynb"
    nb_path = OUTPUTS_DIR / nb_name
    nb_path.write_text(
        colab_gen.build_colab_notebook(
            voice_name=req.voice_name,
            sample_script=req.script,
            blend_notes=req.blend_notes,
            ref_text=req.ref_text,
        ),
        encoding="utf-8",
    )
    return {
        "colab_url": f"/media/outputs/{nb_name}",
        "colab_filename": "AI_Voice_Clone_Colab_T4.ipynb",
    }


@app.post("/api/open-pro-window")
def open_pro_window(req: OpenProWindowRequest) -> dict[str, Any]:
    url = ALLOWED_PRO_TARGETS.get(req.target)
    if not url:
        raise HTTPException(status_code=400, detail="Mục tiêu cửa sổ không nằm trong danh sách cho phép.")

    if os.name == "nt":
        browser_candidates = [
            shutil.which("msedge"),
            shutil.which("chrome"),
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        ]
        for exe in browser_candidates:
            if exe and Path(exe).is_file():
                try:
                    subprocess.Popen([exe, f"--app={url}", "--window-size=480,780"])
                    return {"opened": True, "mode": "app-window", "url": url}
                except Exception:
                    continue

    webbrowser.open(url)
    return {"opened": True, "mode": "browser-tab", "url": url}


@app.get("/api/chat/config")
def get_chat_config() -> dict[str, Any]:
    cfg = _load_chat_config()
    key = cfg.get("gemini_api_key", "")
    masked = f"{key[:6]}...{key[-4:]}" if len(key) > 12 else ("***" if key else "")
    return {
        "has_api_key": bool(key),
        "masked_key": masked,
        "model": cfg.get("model", "gemini-4-hydrogen"),
        "tts_model": cfg.get("tts_model", "gemini-3.8-flash-tts"),
    }


@app.post("/api/chat/config")
def set_chat_config(req: ChatConfigRequest) -> dict[str, Any]:
    cfg = _load_chat_config()
    if req.gemini_api_key is not None:
        cfg["gemini_api_key"] = req.gemini_api_key.strip()
    if req.model:
        cfg["model"] = req.model.strip()
    if req.tts_model:
        cfg["tts_model"] = req.tts_model.strip()
    _save_chat_config(cfg)
    return get_chat_config()


@app.post("/api/chat/message")
async def chat_message(req: ChatMessageRequest) -> dict[str, Any]:
    msg = (req.message or "").strip()
    cfg = _load_chat_config()
    api_key = cfg.get("gemini_api_key", "")
    model = cfg.get("model", "gemini-4-hydrogen")

    # Case A: User pasted a Voice DNA JSON block (e.g., from Gemini Pro chat)
    if msg:
        dna = _extract_voice_dna_json(msg)
        if dna is not None:
            return {
                "reply": (
                    f"Đã nhận diện DNA giọng mẫu **{dna['voiceName']}** "
                    f"({'Nữ' if dna['gender'] == 'female' else 'Nam'}, {dna['age']} tuổi, "
                    f"Formant {dna['dsp']['formant_semitones']:+.1f}st / Pitch {dna['dsp']['pitch_semitones']:+.1f}st) "
                    "và đồng bộ ngay vào Form + Tủ DSP"
                    + (" + lời thoại mẫu (ref_text)." if dna.get("ref_text") else ".")
                ),
                "action": {"type": "apply_dna", "data": dna},
            }

    # Case B: Attached audio sample analysis
    if req.file_id:
        src = UPLOADS_DIR / Path(req.file_id).name
        if not src.exists():
            raise HTTPException(status_code=404, detail="Không tìm thấy file âm thanh đính kèm.")

        try:
            acoustic = dsp.analyze_voice_sample(src)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Lỗi phân tích âm thanh: {exc}") from exc

        if api_key:
            try:
                gemini_reply = await _call_gemini_api(
                    api_key=api_key,
                    model=model,
                    prompt_text=_build_gemini_dna_prompt_text(acoustic),
                    audio_path=src,
                )
                ai_dna = _extract_voice_dna_json(gemini_reply)
                if ai_dna is not None:
                    return {
                        "reply": (
                            f"Đã nghe & giải mã giọng mẫu bằng Gemini ({model}): "
                            f"**{ai_dna['voiceName']}** ({acoustic['summary_vi']}). "
                            "Đã nạp Form, DSP và `ref_text` vào Studio!"
                        ),
                        "acoustic": acoustic,
                        "action": {"type": "apply_dna", "data": ai_dna},
                    }
            except Exception as exc:
                # Fall back cleanly to local acoustic analysis + Pro copy prompt
                pass

        local_dna = _normalize_voice_dna(
            {
                "voiceName": f"Mẫu {src.stem[:24]}",
                "gender": acoustic["inferred_gender"],
                "age": acoustic["inferred_age"],
                "resonance": acoustic["inferred_resonance"],
                "dsp": acoustic["suggested_dsp"],
            }
        )
        return {
            "reply": (
                f"Đã đo âm học file mẫu: **{acoustic['summary_vi']}**.\n"
                "Đã tự áp thông số gợi ý vào Form & DSP. "
                "Để lấy luôn **`ref_text` chuẩn xác + sắc thái vùng miền/cảm xúc**, hãy bấm copy lệnh bên dưới rồi thả kèm file mẫu này vào **Chat Gemini Pro**, sau đó dán JSON Gemini trả lời ngược lại vào đây!"
            ),
            "acoustic": acoustic,
            "action": {"type": "apply_dna", "data": local_dna},
            "copy_label": "Lệnh Quét DNA (Gemini Pro)",
            "copy_prompt": _build_gemini_dna_prompt_text(acoustic),
        }

    if not msg:
        raise HTTPException(status_code=400, detail="Hãy nhập nội dung chat hoặc đính kèm file giọng mẫu.")

    # Case C: Natural-language Vietnamese tuning and/or instant 0đ / Gemini preview
    updated_state, changes, preview_text = _parse_tuning_intent(msg, req.state)
    if changes or preview_text is not None or req.auto_preview:
        audio_info: dict[str, Any] | None = None
        if preview_text is not None or req.auto_preview:
            text_to_read = preview_text or str(updated_state.get("script") or "").strip() or (
                "Xin chào, đây là bản nghe thử giọng đọc vừa được điều chỉnh."
            )
            req_engine = str(updated_state.get("engine") or "edge").strip().lower()
            use_engine = "gemini" if (req_engine == "gemini" and api_key) else "edge"
            try:
                res = await tts_engine.synthesize_with_dsp(
                    text=text_to_read,
                    gender=str(updated_state.get("gender") or "male"),
                    voice_id=updated_state.get("voiceId"),
                    dsp_params=updated_state.get("dsp") or {},
                    outputs_dir=OUTPUTS_DIR,
                    engine=use_engine,
                    api_key=api_key,
                    tts_model=cfg.get("tts_model", "gemini-3.8-flash-tts"),
                    style_prompt=str(updated_state.get("customStylePrompt") or ""),
                    region=str(updated_state.get("region") or "north"),
                )
                audio_info = _synth_payload(res, use_engine)
            except (ValueError, RuntimeError) as exc:
                return {
                    "reply": f"Đã cập nhật thông số ({', '.join(changes) or 'theo yêu cầu'}), nhưng không phát thử được: {exc}",
                    "action": {"type": "update_state", "data": updated_state},
                }

        change_summary = ", ".join(changes) if changes else "giữ nguyên thông số hiện tại"
        reply_text = f"Đã áp dụng: {change_summary}."
        if audio_info:
            reply_text += f" Đã tạo file nghe thử ({audio_info['duration_sec']}s • {audio_info['engine']}) ngay bên dưới:"
            if audio_info["warnings"]:
                reply_text += " ⚠️ " + " · ".join(audio_info["warnings"])
        return {
            "reply": reply_text,
            "audio": audio_info,
            "action": {"type": "update_state", "data": updated_state},
        }

    # Case D: Optional direct Gemini API chat OR 0đ Claude/Gemini Pro prompt bridge
    if api_key:
        try:
            system_context = (
                "Bạn là Đạo diễn Giọng nói tiếng Việt trong AI Voice Studio. "
                f"Hồ sơ hiện tại: {json.dumps(req.state, ensure_ascii=False)[:1200]}\n\n"
                f"Yêu cầu người dùng: {msg}"
            )
            gemini_reply = await _call_gemini_api(api_key=api_key, model=model, prompt_text=system_context)
            return {"reply": gemini_reply}
        except Exception as exc:
            return {"reply": f"Không gọi được Gemini API ({exc}). Bạn vẫn có thể dùng chế độ 0đ qua Claude Pro / Gemini Pro."}

    script_text = str(req.state.get("script") or "").strip() or msg
    claude_prompt = (
        "Hãy đóng vai Đạo diễn Âm thanh tiếng Việt. Viết lại đoạn kịch bản dưới đây theo đúng văn phong nói tự nhiên, "
        "đặt dấu phẩy/chấm để ngắt nhịp thở mượt mà và phiên âm từ tiếng Anh/con số dễ đọc sai.\n"
        f"Yêu cầu thêm: {msg}\n\n--- KỊCH BẢN ---\n{script_text}"
    )
    return {
        "reply": (
            "Đang ở **Chế độ 0đ (không dùng API trả phí)**. Bạn có thể gõ lệnh chỉnh nhanh như:\n"
            "- `trầm hơn`, `cao hơn`, `ấm hơn`, `rõ chữ hơn`, `nhanh hơn`, `chậm lại`\n"
            "- `đọc thử: Xin chào các bạn...`\n"
            "- Hoặc thả file giọng mẫu / dán khối **JSON từ Chat Gemini Pro** vào đây.\n\n"
            "Mình cũng đã tạo sẵn **Lệnh biên tập cho Claude Pro** để bạn copy dán 1 chạm:"
        ),
        "copy_label": "Lệnh Claude Pro",
        "copy_prompt": claude_prompt,
    }


app.mount("/media", StaticFiles(directory=str(DATA_DIR)), name="media")
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
