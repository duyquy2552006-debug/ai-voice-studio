"""Voice DNA parsing/normalization and natural-language tuning intents (pure helpers, no router)."""

from __future__ import annotations

import json
import re
from typing import Any

import dsp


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


def _clamp(val: Any, lo: float, hi: float, default: float) -> float:
    try:
        num = float(val)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, num))


# On/off DSP switches understood by dsp.apply_vocal_dsp, with their defaults.
_DSP_BOOL_DEFAULTS: dict[str, bool] = {"low_cut": True, "denoise": False, "deess": False, "normalize_lufs": True}


def _as_bool(val: Any, default: bool) -> bool:
    """Parse a switch from JSON/chat: bool("false") would be True, so read strings explicitly."""
    if isinstance(val, (bool, int, float)):
        return bool(val)
    text = str(val).strip().lower() if val is not None else None
    if text in ("true", "1", "yes", "on", "có", "bật"):
        return True
    return False if text in ("false", "0", "no", "off", "không", "tắt", "") else default


def _has_kw(text: str, keys: tuple[str, ...]) -> bool:
    """Whole-phrase match: "am hon" must not hit inside "tram hon"/"cham hon"."""
    return any(re.search(rf"(?<!\w){re.escape(k)}(?!\w)", text) for k in keys)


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
        **{key: _as_bool(raw_dsp.get(key), default) for key, default in _DSP_BOOL_DEFAULTS.items()},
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


def _parse_tuning_intent(message: str, current_state: dict[str, Any]) -> tuple[dict[str, Any], list[str], str | None]:
    """Parse natural-language Vietnamese voice tuning & preview commands."""
    lower = message.lower().strip()
    state = json.loads(json.dumps(current_state or {}))
    # "đọc thử: <văn bản>" splits at ":" only if the keyword is before it ("Yêu cầu: trầm hơn rồi đọc thử" = lệnh).
    preview_kws = ("đọc thử", "doc thu", "nghe thử", "nghe thu", "test giọng", "test giong")
    wants_preview, colon_idx = _has_kw(lower, preview_kws), message.find(":")
    head = message[:colon_idx].lower() if colon_idx != -1 else ""
    inline_text = message[colon_idx + 1 :].strip() if colon_idx != -1 and _has_kw(head, preview_kws) else ""
    if inline_text:
        lower = head.strip()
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

    if _has_kw(lower, ("trầm hơn", "tram hon", "họng lớn", "dày hơn", "day hon", "giọng ngực")):
        formant = round(max(-3.5, formant - 0.5), 2)
        pitch = round(max(-4.0, pitch - 0.4), 2)
        bass = round(min(9.0, bass + 1.5), 1)
        changes.append(f"Formant {formant:+.1f}st, Pitch {pitch:+.1f}st, Bass {bass:+.1f}dB")

    if _has_kw(lower, ("cao hơn", "cao hon", "thanh hơn", "thanh hon", "trẻ hơn", "tre hon", "mảnh hơn")):
        formant = round(min(3.5, formant + 0.5), 2)
        pitch = round(min(4.0, pitch + 0.4), 2)
        changes.append(f"Formant {formant:+.1f}st, Pitch {pitch:+.1f}st")

    if _has_kw(lower, ("ấm hơn", "am hon", "mượt hơn", "muot hon")):
        bass = round(min(9.0, bass + 1.5), 1)
        changes.append(f"Bass {bass:+.1f}dB")

    if _has_kw(lower, ("rõ chữ", "ro chu", "sáng hơn", "sang hon", "nét hơn", "net hon")):
        presence = round(min(8.0, presence + 1.5), 1)
        changes.append(f"Presence {presence:+.1f}dB")

    if _has_kw(lower, ("nhanh hơn", "nhanh hon", "tăng tốc", "tang toc")):
        speed = round(min(1.25, speed + 0.06), 2)
        changes.append(f"Tốc độ {speed:.2f}x")

    if _has_kw(lower, ("chậm lại", "cham lai", "chậm hơn", "cham hon", "giảm tốc")):
        speed = round(max(0.80, speed - 0.06), 2)
        changes.append(f"Tốc độ {speed:.2f}x")

    if _has_kw(lower, ("giọng nữ", "giong nu", "chuyển nữ", "chuyen nu")):
        state["gender"] = "female"
        changes.append("Giới tính → Nữ")
    elif _has_kw(lower, ("giọng nam", "giong nam", "chuyển nam", "chuyen nam")):
        state["gender"] = "male"
        changes.append("Giới tính → Nam")

    if _has_kw(lower, ("miền nam", "mien nam", "sài gòn", "sai gon")):
        state["region"] = "south"
        changes.append("Vùng miền → Miền Nam")
    elif _has_kw(lower, ("miền bắc", "mien bac", "hà nội", "ha noi")):
        state["region"] = "north"
        changes.append("Vùng miền → Miền Bắc")

    if _has_kw(lower, ("lọc ồn", "loc on", "khử ồn", "khu on")):
        d["denoise"] = True
        changes.append("Bật lọc ồn FFT")

    if _has_kw(lower, ("chuẩn youtube", "chuan youtube", "-14 lufs", "-14lufs", "tiktok", "shorts")):
        d["target_lufs"] = -14.0
        d["normalize_lufs"] = True
        changes.append("Đích âm lượng -14 LUFS (YouTube/Shorts)")
    elif _has_kw(lower, ("chuẩn podcast", "chuan podcast", "-16 lufs", "-16lufs", "sách nói", "sach noi")):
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
    if wants_preview:
        preview_text = inline_text or str(state.get("script") or "").strip() or (
            "Xin chào, đây là bản nghe thử trực tiếp được tinh chỉnh từ khung chat AI Voice Studio."
        )

    return state, changes, preview_text
