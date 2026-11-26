"""Zero-cost Edge-TTS & Gemini 3.8 TTS engine with long-script chunking and studio DSP sculpting."""

from __future__ import annotations

import asyncio
import base64
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Any

import edge_tts
import httpx

import dsp
import vi_text


VIETNAMESE_BASE_VOICES = {
    "male": "vi-VN-NamMinhNeural",
    "female": "vi-VN-HoaiMyNeural",
}

GEMINI_PREBUILT_VOICES = {
    "Zephyr",
    "Puck",
    "Charon",
    "Kore",
    "Fenrir",
    "Leda",
    "Orus",
    "Aoede",
    "Callirrhoe",
    "Autonoe",
    "Enceladus",
    "Iapetus",
    "Umbriel",
    "Algieba",
    "Despina",
    "Erinome",
    "Algenib",
    "Rasalgethi",
    "Laomedeia",
    "Achernar",
    "Alnilam",
    "Schedar",
    "Gacrux",
    "Pulcherrima",
    "Achird",
    "Zubenelgenubi",
    "Vindemiatrix",
    "Sadachbia",
    "Sadaltager",
    "Sulafat",
}

_REGION_STYLE_HINTS = {
    "north": "Speak in native Northern Vietnamese (Hanoi accent, clear six tones).",
    "south": "Speak in native Southern Vietnamese (Saigon warm melodic accent).",
    "central": "Speak in native Central Vietnamese accent.",
    "standard": "Speak in standard broadcast Vietnamese.",
}


def _resolve_gemini_voice(voice_id: str | None, gender: str) -> str:
    cand = (voice_id or "").strip()
    if cand.startswith(("voice_", "voicekey_")) or cand in GEMINI_PREBUILT_VOICES:
        return cand
    return "Sulafat" if gender == "female" else "Charon"


def _build_gemini_tts_style(region: str, style_prompt: str) -> str:
    region_hint = _REGION_STYLE_HINTS.get(region, _REGION_STYLE_HINTS["north"])
    extra = (style_prompt or "").strip()
    if not extra:
        return region_hint
    # Keep speech_metadata style concise for Gemini 3.8 TTS
    combined = f"{region_hint} {extra}"
    return combined[:380].strip()


async def _synthesize_edge_chunks(chunks: list[str], chosen_voice: str, tmp_dir: Path) -> list[Path]:
    sem = asyncio.Semaphore(2)
    paths: list[Path | None] = [None] * len(chunks)

    async def _run_one(idx: int, chunk_text: str) -> None:
        out_mp3 = tmp_dir / f"edge_{idx}.mp3"
        async with sem:
            communicate = edge_tts.Communicate(chunk_text, chosen_voice)
            await communicate.save(str(out_mp3))
        paths[idx] = out_mp3

    try:
        await asyncio.gather(*(_run_one(i, ch) for i, ch in enumerate(chunks)))
    except Exception as exc:
        raise RuntimeError(
            "Không kết nối được dịch vụ đọc thử miễn phí (edge-tts). "
            "Kiểm tra mạng Internet, hoặc dùng Google AI Studio Web rồi thả file WAV vào Tab 3 để xử lý DSP offline. "
            f"Chi tiết: {exc}"
        ) from exc

    return [p for p in paths if p is not None]


async def _synthesize_gemini_chunks(
    chunks: list[str],
    chosen_voice: str,
    api_key: str,
    tts_model: str,
    effective_style: str,
    tmp_dir: Path,
) -> list[Path]:
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    headers = {
        "x-goog-api-key": api_key.strip(),
        "Content-Type": "application/json",
    }
    paths: list[Path] = []
    async with httpx.AsyncClient(timeout=60.0) as client:
        for idx, chunk_text in enumerate(chunks):
            payload = {
                "model": tts_model or "gemini-3.8-flash-tts",
                "input": [
                    {
                        "type": "user_input",
                        "content": [
                            {
                                "type": "text",
                                "text": chunk_text,
                                "annotations": [
                                    {
                                        "type": "speech_metadata",
                                        "style": effective_style,
                                    }
                                ],
                            }
                        ],
                    }
                ],
                "response_format": {"type": "audio"},
                "generation_config": {
                    "speech_config": [
                        {"voice": chosen_voice},
                    ]
                },
            }
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code >= 400:
                raise RuntimeError(f"Gemini TTS lỗi ({resp.status_code}): {resp.text[:320]}")
            data = resp.json()
            audio_b64 = ""
            for step in data.get("steps") or []:
                if step.get("type") == "model_output":
                    for item in step.get("content") or []:
                        if item.get("type") == "audio" and item.get("data"):
                            audio_b64 = str(item["data"])
            if not audio_b64:
                raise RuntimeError("Gemini TTS không trả về dữ liệu audio trong phản hồi.")

            out_wav = tmp_dir / f"gemini_{idx}.wav"
            out_wav.write_bytes(base64.b64decode(audio_b64))
            paths.append(out_wav)
    return paths


async def synthesize_with_dsp(
    text: str,
    gender: str,
    voice_id: str | None,
    dsp_params: dict[str, Any] | None,
    outputs_dir: Path,
    engine: str = "edge",
    api_key: str = "",
    tts_model: str = "gemini-3.8-flash-tts",
    style_prompt: str = "",
    region: str = "north",
) -> dict[str, Any]:
    """Synthesize Vietnamese speech (Edge-TTS or Gemini 3.8 TTS), chunk long scripts, and apply DSP."""
    clean_text = (text or "").strip()
    if not clean_text:
        raise ValueError("Vui lòng nhập nội dung kịch bản để đọc thử.")

    selected_engine = (engine or "edge").strip().lower()
    if selected_engine not in ("edge", "gemini"):
        selected_engine = "edge"

    outputs_dir.mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex[:10]
    final_wav = outputs_dir / f"voice_{token}.wav"
    tmp_dir = Path(tempfile.mkdtemp(prefix="voice_synth_"))

    try:
        if selected_engine == "gemini":
            if not (api_key or "").strip():
                raise ValueError(
                    "Chưa cài Gemini API Key miễn phí. Hãy dán key vào biểu tượng ⚙️ ở Khung Chat hoặc chuyển về Edge-TTS 0đ."
                )
            chosen_voice = _resolve_gemini_voice(voice_id, gender)
            effective_style = _build_gemini_tts_style(region, style_prompt)
            chunks = vi_text.split_vietnamese_chunks(clean_text, max_chars=650)
            if not chunks:
                raise ValueError("Nội dung kịch bản không hợp lệ.")
            chunk_paths = await _synthesize_gemini_chunks(
                chunks=chunks,
                chosen_voice=chosen_voice,
                api_key=api_key,
                tts_model=tts_model or "gemini-3.8-flash-tts",
                effective_style=effective_style,
                tmp_dir=tmp_dir,
            )
            gap_sec = 0.20
        else:
            chosen_voice = (
                voice_id
                if voice_id and str(voice_id).startswith("vi-VN-")
                else VIETNAMESE_BASE_VOICES.get(gender, VIETNAMESE_BASE_VOICES["male"])
            )
            prepared = vi_text.prepare_text_for_edge_tts(clean_text)
            chunks = vi_text.split_vietnamese_chunks(prepared, max_chars=260)
            if not chunks:
                raise ValueError("Nội dung kịch bản sau khi lọc thẻ vẫn đang trống.")
            chunk_paths = await _synthesize_edge_chunks(chunks, chosen_voice, tmp_dir)
            gap_sec = 0.22

        if len(chunk_paths) == 1:
            raw_source = chunk_paths[0]
        else:
            raw_source = tmp_dir / "merged_raw.wav"
            dsp.concat_wav_files(chunk_paths, raw_source, gap_sec=gap_sec)

        res = dsp.apply_vocal_dsp(raw_source, final_wav, dsp_params)

        return {
            "filename": final_wav.name,
            "output_path": str(final_wav),
            "duration_sec": res["duration_sec"],
            "base_voice": chosen_voice,
            "dsp_mode": res.get("dsp_mode", "rubberband"),
            "loudnorm_mode": res.get("loudnorm_mode", "two-pass"),
            "target_lufs": res.get("target_lufs", -16.0),
            "chunks_count": len(chunk_paths),
            "engine": selected_engine,
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


async def create_or_remix_gemini_voice(
    api_key: str,
    display_name: str,
    gender: str,
    prompt_input: str,
    outputs_dir: Path,
    base_voice: str | None = None,
) -> dict[str, Any]:
    """Create a persistent Gemini 3.8 Voice Design or Voice Remix persona and save its WAV preview."""
    if not (api_key or "").strip():
        raise ValueError("Cần nhập Gemini API Key miễn phí để dùng tính năng tạo ID giọng cố định.")
    clean_prompt = (prompt_input or "").strip()
    if not clean_prompt:
        raise ValueError("Hãy nhập mô tả chất giọng tiếng Anh/Việt để tạo giọng.")

    voice_obj: dict[str, Any] = {
        "model": "gemini-3.8-flash-tts",
        "type": "prompted",
    }
    clean_base = (base_voice or "").strip()
    if clean_base:
        voice_obj["prompted"] = {
            "base_voice": clean_base,
            "input": clean_prompt,
        }
    else:
        voice_obj["display_name"] = (display_name or "Custom Vietnamese Voice").strip()[:60]
        voice_obj["gender"] = "female" if gender == "female" else "male"
        voice_obj["language_code"] = "vi-VN"
        voice_obj["prompted"] = {"input": clean_prompt}

    url = "https://generativelanguage.googleapis.com/v1beta/voices"
    headers = {
        "x-goog-api-key": api_key.strip(),
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(url, headers=headers, json={"store": True, "voice": voice_obj})
    if resp.status_code >= 400:
        raise RuntimeError(f"Gemini Voice Design lỗi ({resp.status_code}): {resp.text[:320]}")

    data = resp.json()
    voice_id = str(data.get("id") or "")
    if not voice_id:
        raise RuntimeError("API không trả về voice ID.")

    sample_url = None
    sample_filename = None
    sample_audio = data.get("sample_audio") or {}
    if sample_audio.get("data"):
        outputs_dir.mkdir(parents=True, exist_ok=True)
        sample_filename = f"designed_{uuid.uuid4().hex[:8]}.wav"
        (outputs_dir / sample_filename).write_bytes(base64.b64decode(sample_audio["data"]))
        sample_url = f"/media/outputs/{sample_filename}"

    return {
        "voice_id": voice_id,
        "display_name": data.get("display_name") or display_name,
        "sample_audio_url": sample_url,
        "filename": sample_filename,
    }
