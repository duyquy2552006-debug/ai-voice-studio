"""Zero-cost Edge-TTS & Gemini 3.8 TTS engine with long-script chunking and studio DSP sculpting."""

from __future__ import annotations

import argparse
import asyncio
import base64
import os
import shutil
import sys
import tempfile
import time
import uuid
import wave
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

GEMINI_TTS_MODELS = ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts")
DEFAULT_GEMINI_TTS_MODEL = "gemini-3.8-flash-tts"
GEMINI_STYLE_MAX_CHARS = 380
GEMINI_CHUNK_MAX_CHARS = 800

_REGION_STYLE_HINTS = {
    "north": "Speak in native Northern Vietnamese (Hanoi accent, clear six tones).",
    "south": "Speak in native Southern Vietnamese (Saigon warm melodic accent).",
    "central": "Speak in native Central Vietnamese accent.",
    "standard": "Speak in standard broadcast Vietnamese.",
}


def _resolve_gemini_model(tts_model: str | None) -> str:
    cand = (tts_model or "").strip().lower()
    if not cand:
        return DEFAULT_GEMINI_TTS_MODEL
    aliases = {
        "flash": "gemini-3.8-flash-tts",
        "lite": "gemini-3.8-flash-lite-tts",
    }
    resolved = aliases.get(cand, cand)
    if resolved not in GEMINI_TTS_MODELS:
        supported = ", ".join(GEMINI_TTS_MODELS)
        raise ValueError(f"Model Gemini TTS không hợp lệ: '{tts_model}'. Hỗ trợ: {supported}.")
    return resolved


def _resolve_gemini_voice(voice_id: str | None, gender: str) -> str:
    cand = (voice_id or "").strip()
    if cand.startswith(("voice_", "voicekey_")) or cand in GEMINI_PREBUILT_VOICES:
        return cand
    return "Sulafat" if gender == "female" else "Charon"


def _build_gemini_tts_style_with_warning(region: str, style_prompt: str) -> tuple[str, str | None]:
    region_hint = _REGION_STYLE_HINTS.get(region, _REGION_STYLE_HINTS["north"])
    extra = (style_prompt or "").strip()
    if not extra:
        return region_hint, None
    # Keep speech_metadata style concise for Gemini 3.8 TTS
    combined = f"{region_hint} {extra}"
    if len(combined) > GEMINI_STYLE_MAX_CHARS:
        warning = (
            f"Style prompt sau khi ghép vùng miền dài {len(combined)} ký tự "
            f"(vượt {GEMINI_STYLE_MAX_CHARS}), đã cắt bớt phần cuối."
        )
        return combined[:GEMINI_STYLE_MAX_CHARS].strip(), warning
    return combined.strip(), None


def _build_gemini_tts_style(region: str, style_prompt: str) -> str:
    style, _ = _build_gemini_tts_style_with_warning(region, style_prompt)
    return style


def _validate_wav_bytes(data: bytes) -> None:
    if len(data) < 44 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise RuntimeError("Gemini TTS trả về dữ liệu audio không phải WAV hợp lệ (thiếu header RIFF/WAVE).")


def _is_target_pcm_wav(path: Path, sample_rate: int = dsp.TARGET_SAMPLE_RATE) -> bool:
    try:
        with wave.open(str(path), "rb") as wf:
            return wf.getnchannels() == 1 and wf.getsampwidth() == 2 and wf.getframerate() == sample_rate
    except Exception:
        return False


def _wav_duration_sec(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        rate = wf.getframerate() or 1
        return round(wf.getnframes() / float(rate), 2)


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
    store: bool = False,
    max_retries: int = 3,
    retry_delays: tuple[float, ...] = (2.0, 5.0, 10.0),
) -> list[Path]:
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    headers = {
        "x-goog-api-key": api_key.strip(),
        "Content-Type": "application/json",
    }
    resolved_model = _resolve_gemini_model(tts_model)
    retries = max(0, int(max_retries))
    paths: list[Path] = []
    async with httpx.AsyncClient(timeout=60.0) as client:
        for idx, chunk_text in enumerate(chunks):
            payload = {
                "model": resolved_model,
                "store": bool(store),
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

            resp: httpx.Response | None = None
            last_exc: Exception | None = None
            for attempt in range(retries + 1):
                try:
                    resp = await client.post(url, headers=headers, json=payload)
                    if resp.status_code < 400:
                        break
                    if resp.status_code == 429 or resp.status_code >= 500:
                        last_exc = RuntimeError(f"Gemini TTS lỗi ({resp.status_code}): {resp.text[:320]}")
                    else:
                        raise RuntimeError(f"Gemini TTS lỗi ({resp.status_code}): {resp.text[:320]}")
                except (httpx.TimeoutException, httpx.TransportError) as exc:
                    last_exc = RuntimeError(f"Lỗi kết nối Gemini TTS: {exc}")

                if attempt < retries:
                    delay = retry_delays[attempt] if attempt < len(retry_delays) else retry_delays[-1]
                    if delay > 0:
                        await asyncio.sleep(delay)
                else:
                    raise last_exc  # type: ignore[misc]

            assert resp is not None
            data = resp.json()
            audio_b64 = ""
            for step in data.get("steps") or []:
                if step.get("type") == "model_output":
                    for item in step.get("content") or []:
                        if item.get("type") == "audio" and item.get("data"):
                            audio_b64 = str(item["data"])
            if not audio_b64:
                raise RuntimeError("Gemini TTS không trả về dữ liệu audio trong phản hồi.")

            wav_bytes = base64.b64decode(audio_b64)
            _validate_wav_bytes(wav_bytes)
            out_wav = tmp_dir / f"gemini_{idx}.wav"
            out_wav.write_bytes(wav_bytes)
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
    tts_model: str = DEFAULT_GEMINI_TTS_MODEL,
    style_prompt: str = "",
    region: str = "north",
    normalize_text: bool = True,
    abbreviations: dict[str, str] | None = None,
    apply_dsp: bool = True,
    store: bool = False,
    output_filename: str | None = None,
) -> dict[str, Any]:
    """Synthesize Vietnamese speech (Edge-TTS or Gemini 3.8 TTS), chunk long scripts, and apply DSP."""
    t0 = time.perf_counter()
    clean_text = (text or "").strip()
    if not clean_text:
        raise ValueError("Vui lòng nhập nội dung kịch bản để đọc thử.")

    working_text = (
        vi_text.normalize_vietnamese_for_tts(clean_text, abbreviations=abbreviations)
        if normalize_text
        else clean_text
    )
    if not working_text.strip():
        raise ValueError("Nội dung kịch bản sau khi chuẩn hóa đang trống.")

    selected_engine = (engine or "edge").strip().lower()
    if selected_engine not in ("edge", "gemini"):
        selected_engine = "edge"

    outputs_dir.mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex[:10]
    safe_name = Path(output_filename).name if output_filename else f"voice_{token}.wav"
    final_wav = outputs_dir / safe_name
    tmp_dir = Path(tempfile.mkdtemp(prefix="voice_synth_"))
    warnings: list[str] = []

    try:
        if selected_engine == "gemini":
            if not (api_key or "").strip():
                raise ValueError(
                    "Chưa cài Gemini API Key miễn phí. Hãy dán key vào biểu tượng ⚙️ ở Khung Chat hoặc chuyển về Edge-TTS 0đ."
                )
            resolved_model = _resolve_gemini_model(tts_model)
            chosen_voice = _resolve_gemini_voice(voice_id, gender)
            effective_style, style_warning = _build_gemini_tts_style_with_warning(region, style_prompt)
            if style_warning:
                warnings.append(style_warning)
            chunks = vi_text.split_vietnamese_chunks(
                working_text,
                max_chars=GEMINI_CHUNK_MAX_CHARS,
                pack_paragraphs=True,
            )
            if not chunks:
                raise ValueError("Nội dung kịch bản không hợp lệ.")
            chunk_paths = await _synthesize_gemini_chunks(
                chunks=chunks,
                chosen_voice=chosen_voice,
                api_key=api_key,
                tts_model=resolved_model,
                effective_style=effective_style,
                tmp_dir=tmp_dir,
                store=store,
            )
            gap_sec = 0.20
        else:
            chosen_voice = (
                voice_id
                if voice_id and str(voice_id).startswith("vi-VN-")
                else VIETNAMESE_BASE_VOICES.get(gender, VIETNAMESE_BASE_VOICES["male"])
            )
            resolved_model = chosen_voice
            prepared = vi_text.prepare_text_for_edge_tts(working_text)
            chunks = vi_text.split_vietnamese_chunks(prepared, max_chars=260)
            if not chunks:
                raise ValueError("Nội dung kịch bản sau khi lọc thẻ vẫn đang trống.")
            chunk_paths = await _synthesize_edge_chunks(chunks, chosen_voice, tmp_dir)
            gap_sec = 0.22

        if apply_dsp:
            if len(chunk_paths) == 1:
                raw_source = chunk_paths[0]
            else:
                raw_source = tmp_dir / "merged_raw.wav"
                dsp.concat_wav_files(chunk_paths, raw_source, gap_sec=gap_sec, trim_edge_silence=True)

            res = dsp.apply_vocal_dsp(raw_source, final_wav, dsp_params)
            duration_sec = res["duration_sec"]
            dsp_mode = res.get("dsp_mode", "rubberband")
            loudnorm_mode = res.get("loudnorm_mode", "two-pass")
            target_lufs = res.get("target_lufs", -16.0)
        else:
            if len(chunk_paths) == 1 and _is_target_pcm_wav(chunk_paths[0], dsp.TARGET_SAMPLE_RATE):
                tmp_out = final_wav.with_name(f".{final_wav.name}.{uuid.uuid4().hex[:6]}.tmp")
                tmp_out.write_bytes(chunk_paths[0].read_bytes())
                os.replace(tmp_out, final_wav)
                duration_sec = _wav_duration_sec(final_wav)
            else:
                multi = len(chunk_paths) > 1
                concat_res = dsp.concat_wav_files(
                    chunk_paths,
                    final_wav,
                    gap_sec=(gap_sec if multi else 0.0),
                    trim_edge_silence=multi,
                )
                duration_sec = concat_res["duration_sec"]
            dsp_mode = "raw"
            loudnorm_mode = "off"
            target_lufs = None

        elapsed_sec = round(time.perf_counter() - t0, 3)
        return {
            "filename": final_wav.name,
            "output_path": str(final_wav),
            "duration_sec": duration_sec,
            "elapsed_sec": elapsed_sec,
            "base_voice": chosen_voice,
            "tts_model": resolved_model,
            "dsp_mode": dsp_mode,
            "loudnorm_mode": loudnorm_mode,
            "target_lufs": target_lufs,
            "chunks_count": len(chunk_paths),
            "engine": selected_engine,
            "normalized_text": working_text,
            "warnings": warnings,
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


def _write_text_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{uuid.uuid4().hex[:6]}.tmp")
    tmp_path.write_text(content, encoding="utf-8")
    os.replace(tmp_path, path)


def main(argv: list[str] | None = None) -> int:
    """CLI xuất WAV thô hoặc chạy thử tiền xử lý kịch bản tiếng Việt."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    parser = argparse.ArgumentParser(description="AI Voice Studio — TTS & Vietnamese Text Normalizer CLI")
    parser.add_argument("--input", required=True, help="Đường dẫn file kịch bản UTF-8.")
    parser.add_argument("--out", default="workspace_data/outputs/tts_raw.wav", help="Đường dẫn file WAV đầu ra.")
    parser.add_argument("--normalized-out", default="", help="Đường dẫn lưu text đã chuẩn hóa.")
    parser.add_argument("--engine", choices=("gemini", "edge"), default="gemini", help="Engine TTS.")
    parser.add_argument("--model", default=DEFAULT_GEMINI_TTS_MODEL, help="Model Gemini 3.8 TTS (flash/lite).")
    parser.add_argument("--voice", default="", help="Voice ID hoặc tên giọng.")
    parser.add_argument("--gender", choices=("male", "female"), default="male", help="Giới tính giọng mặc định.")
    parser.add_argument("--region", choices=("north", "south", "central", "standard"), default="north", help="Vùng miền.")
    parser.add_argument("--style", default="", help="Style prompt cho speech_metadata.")
    parser.add_argument("--dsp", action="store_true", help="Áp dụng hậu kỳ DSP thay vì xuất WAV thô.")
    parser.add_argument("--no-normalize", action="store_true", help="Bỏ qua bước chuẩn hóa ký hiệu tiếng Việt.")
    parser.add_argument("--qa", action="store_true", help="Kiểm định lỗi âm thanh offline sau khi xuất WAV.")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ chạy tiền xử lý văn bản, không gọi TTS API.")
    args = parser.parse_args(argv)

    in_path = Path(args.input)
    if not in_path.is_file():
        print(f"Lỗi: không tìm thấy file kịch bản {in_path}", file=sys.stderr)
        return 1

    raw_text = in_path.read_text(encoding="utf-8-sig")
    out_path = Path(args.out)
    norm_path = Path(args.normalized_out) if args.normalized_out else out_path.with_name(f"{out_path.stem}_normalized.txt")

    if args.dry_run:
        t0 = time.perf_counter()
        norm_text = raw_text.strip() if args.no_normalize else vi_text.normalize_vietnamese_for_tts(raw_text)
        _write_text_atomic(norm_path, norm_text)
        elapsed_sec = round(time.perf_counter() - t0, 3)
        print(f"[DRY-RUN] Đã chuẩn hóa ({elapsed_sec}s) -> {norm_path}")
        print(norm_text)
        return 0

    api_key = os.environ.get("GEMINI_API_KEY", "").strip() if args.engine == "gemini" else ""
    try:
        res = asyncio.run(
            synthesize_with_dsp(
                text=raw_text,
                gender=args.gender,
                voice_id=args.voice or None,
                dsp_params=None,
                outputs_dir=out_path.parent,
                engine=args.engine,
                api_key=api_key,
                tts_model=args.model,
                style_prompt=args.style,
                region=args.region,
                normalize_text=not args.no_normalize,
                apply_dsp=args.dsp,
                store=False,
                output_filename=out_path.name,
            )
        )
    except Exception as exc:
        print(f"Lỗi TTS: {exc}", file=sys.stderr)
        return 1

    _write_text_atomic(norm_path, res["normalized_text"])
    for warn in res.get("warnings") or []:
        print(f"Cảnh báo: {warn}", file=sys.stderr)
    print(
        f"OK: {res['output_path']} | {res['duration_sec']}s audio | "
        f"xử lý {res['elapsed_sec']}s | {res['chunks_count']} đoạn | model={res['tts_model']}"
    )
    if args.qa:
        qa = dsp.inspect_audio_quality(
            res["output_path"],
            target_lufs=(-16.0 if args.dsp else None),
        )
        verdict = "QA: DAT" if qa["ok"] else "QA: CANH_BAO"
        print(
            f"{verdict} | LUFS={qa['integrated_lufs']} | TP={qa['true_peak_dbtp']} dBTP | "
            f"clip={qa['clip_samples']} | hook_delay={qa['leading_silence_sec']}s | "
            f"long_pauses={len(qa['long_pauses'])}"
        )
        for issue in qa["issues"]:
            print(f"  - {issue}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
