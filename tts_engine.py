"""Gửi chữ cho Google (Gemini TTS) lấy tiếng về. Chỉ routes/motion_read.py dùng, giọng nhân bản của người dùng."""

from __future__ import annotations

import asyncio
import base64
from pathlib import Path

import httpx


GEMINI_TTS_MODELS = ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts")
DEFAULT_GEMINI_TTS_MODEL = "gemini-3.8-flash-tts"
CHO_GOOGLE_SEC = 180.0  # lượt dài đọc hơn 60 giây; thôi chờ sớm là trả tiền mà không nhận được tiếng
GEMINI_CHUNK_MAX_CHARS = 800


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


def _validate_wav_bytes(data: bytes) -> None:
    if len(data) < 44 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise RuntimeError("Gemini TTS trả về dữ liệu audio không phải WAV hợp lệ (thiếu header RIFF/WAVE).")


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
    async with httpx.AsyncClient(timeout=CHO_GOOGLE_SEC) as client:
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
                except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout) as exc:  # chưa gửi được gì
                    last_exc = RuntimeError(f"Lỗi kết nối Gemini TTS: {exc}")
                except (httpx.TimeoutException, httpx.ReadError, httpx.WriteError, httpx.RemoteProtocolError) as exc:
                    # Google có thể đã nhận và tính tiền: không tự gửi lại.
                    raise RuntimeError(f"Gemini TTS quá giờ hoặc đứt giữa chừng (có thể đã bị tính tiền): {exc}") from exc
                except httpx.TransportError as exc:
                    last_exc = RuntimeError(f"Lỗi kết nối Gemini TTS: {exc}")

                if attempt < retries:
                    delay = retry_delays[attempt] if attempt < len(retry_delays) else retry_delays[-1]
                    if delay > 0:
                        await asyncio.sleep(delay)
                else:
                    raise last_exc  # type: ignore[misc]

            assert resp is not None
            data = resp.json()
            audio: list[str] = []
            for step in data.get("steps") or []:
                if step.get("type") == "model_output":
                    for item in step.get("content") or []:
                        if item.get("type") == "audio" and item.get("data"):
                            audio.append(str(item["data"]))
            if len(audio) > 1:  # chưa biết Google chia thế nào nên không đoán: giữ 1 khúc là mất chữ
                raise RuntimeError(f"Gemini TTS trả nhiều khúc tiếng ({len(audio)}), chưa ghép được.")
            if not audio:
                raise RuntimeError("Gemini TTS không trả về dữ liệu audio trong phản hồi.")

            wav_bytes = base64.b64decode(audio[0])
            _validate_wav_bytes(wav_bytes)
            out_wav = tmp_dir / f"gemini_{idx}.wav"
            out_wav.write_bytes(wav_bytes)
            paths.append(out_wav)
    return paths
