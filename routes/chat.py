"""Built-in chat: Gemini config and /api/chat/message."""

from __future__ import annotations

import base64
import json
import mimetypes
import shutil
import tempfile
from pathlib import Path
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

import dsp
import tts_engine

from routes.abbr_store import _load_abbreviations
from routes.common import _CHAT_CONFIG_LOCK, OUTPUTS_DIR, UPLOADS_DIR, _load_chat_config, _save_chat_config, _synth_payload
from routes.video_input import gemini_clip
from routes.voice_dna import _build_gemini_dna_prompt_text, _extract_voice_dna_json, _normalize_voice_dna, _parse_tuning_intent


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


class ChatConfigRequest(BaseModel):
    gemini_api_key: str | None = None
    model: str | None = None
    tts_model: str | None = None


class ChatMessageRequest(BaseModel):
    message: str = ""
    state: dict[str, Any] = Field(default_factory=dict)
    file_id: str | None = None
    auto_preview: bool = False


router = APIRouter()


@router.get("/api/chat/config")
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


@router.post("/api/chat/config")
def set_chat_config(req: ChatConfigRequest) -> dict[str, Any]:
    with _CHAT_CONFIG_LOCK:  # two saves at once must not drop each other's fields
        try:
            cfg = _load_chat_config(strict=True)
        except OSError as exc:
            raise HTTPException(status_code=503, detail="File cấu hình đang bị chương trình khác giữ. Đợi vài giây rồi lưu lại.") from exc
        if req.gemini_api_key is not None:
            cfg["gemini_api_key"] = req.gemini_api_key.strip()
        if req.model:
            cfg["model"] = req.model.strip()
        if req.tts_model:
            cfg["tts_model"] = req.tts_model.strip()
        _save_chat_config(cfg)
    return get_chat_config()


@router.post("/api/chat/message")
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
            acoustic = await run_in_threadpool(dsp.analyze_voice_sample, src)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Lỗi phân tích âm thanh: {exc}") from exc

        gemini_note = ""
        if api_key:
            try:
                clip_dir = Path(tempfile.mkdtemp(prefix="gemini_clip_"))
                try:  # file dài → chỉ gửi clip 30 s, tránh vượt giới hạn gửi inline
                    clip = await run_in_threadpool(gemini_clip, src, clip_dir)
                    gemini_reply = await _call_gemini_api(
                        api_key=api_key,
                        model=model,
                        prompt_text=_build_gemini_dna_prompt_text(acoustic),
                        audio_path=clip,
                    )
                finally:
                    shutil.rmtree(clip_dir, ignore_errors=True)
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
                gemini_note = "⚠️ Gemini không trả JSON DNA hợp lệ → dùng phân tích local.\n"
            except Exception as exc:
                # Fall back to local acoustic analysis + Pro copy prompt, but tell the user why.
                gemini_note = f"⚠️ Không dùng được Gemini ({str(exc) or type(exc).__name__}) → dùng phân tích local.\n"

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
                gemini_note
                + f"Đã đo âm học file mẫu: **{acoustic['summary_vi']}**.\n"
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
                    abbreviations=_load_abbreviations(for_tts=True),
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
            if audio_info["warnings"]:
                reply_text += " ⚠️ " + " · ".join(audio_info["warnings"])
            reply_text += f" Đã tạo file nghe thử ({audio_info['duration_sec']}s • {audio_info['engine']}) ngay bên dưới:"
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
