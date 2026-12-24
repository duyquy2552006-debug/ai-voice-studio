"""Nhận file tải lên (trần dung lượng); video → wav, cắt clip ngắn gửi Gemini. Chỉ gọi lõi, không sửa lõi."""

from __future__ import annotations

from pathlib import Path
from typing import AsyncIterator

from fastapi import HTTPException, Request
from fastapi.concurrency import run_in_threadpool

import dsp

VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi")
MAX_UPLOAD_BYTES = 500 * 1024 * 1024  # chung cho âm thanh và video
MAX_VIDEO_SEC = 600.0  # chỉ lấy 10 phút đầu: đủ chọn đoạn mẫu, không phình ổ đĩa
GEMINI_CLIP_SEC = 30.0  # Gemini nghe inline: clip ngắn, luôn dưới giới hạn ~20 MB


def is_video(filename: str) -> bool:
    return Path(filename).suffix.lower() in VIDEO_EXTS


def video_to_wav(src: Path, dest: Path) -> None:
    """Tách tiếng 10 phút đầu ra wav mono 24 kHz, giữ nguyên (không khử ồn/cắt lặng/loudnorm) để Tab gộp mẫu tự xử lý."""
    try:
        dsp.master_multi_samples(
            [{"file_path": str(src), "start_sec": 0.0, "end_sec": MAX_VIDEO_SEC}],
            dest,
            trim_silence=False,
            denoise=False,
            normalize_lufs=False,
        )
    except (RuntimeError, ValueError) as exc:
        raise ValueError(f"Không lấy được tiếng từ video (video không có tiếng hoặc file hỏng): {str(exc)[:240]}") from exc


def gemini_clip(src: Path, tmp_dir: Path) -> Path:
    """File dài hơn 30 s → clip 30 s đầu đã khử ồn + cắt lặng trong tmp_dir; ngắn hơn → trả nguyên src.

    30 s đầu im lặng (vd video mở bằng màn tiêu đề) → cắt lặng ra rỗng → lấy lại 30 s đầu nguyên bản, Gemini vẫn được nghe.
    """
    if dsp.probe_audio_info(src)["duration_sec"] <= GEMINI_CLIP_SEC:
        return src
    clip = tmp_dir / "gemini_clip.wav"
    part = [{"file_path": str(src), "start_sec": 0.0, "end_sec": GEMINI_CLIP_SEC}]
    try:
        dsp.master_multi_samples(part, clip, trim_silence=True, denoise=True, normalize_lufs=False)
    except ValueError:
        dsp.master_multi_samples(part, clip, trim_silence=False, denoise=False, normalize_lufs=False)
    return clip


async def _chunks(request: Request) -> AsyncIterator[bytes]:
    if hasattr(request, "stream"):
        async for chunk in request.stream():
            yield chunk
    else:  # request giả của tests/test_studio_e2e.py chỉ có body()
        yield await request.body()


async def save_body(request: Request, dest: Path, label: str) -> None:
    """Ghi body ra dest theo luồng; quá trần → 413, rỗng → 400. Lỗi hay ngắt giữa chừng không để lại file."""
    too_big = HTTPException(status_code=413, detail=f"{label} quá lớn (tối đa 500 MB). Hãy cắt ngắn trước khi tải lên.")
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > MAX_UPLOAD_BYTES:
        raise too_big
    size = 0
    try:
        with open(dest, "wb") as fh:
            async for chunk in _chunks(request):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise too_big
                fh.write(chunk)
        if size == 0:
            raise HTTPException(status_code=400, detail="File rỗng.")
    except BaseException:
        dest.unlink(missing_ok=True)
        raise


async def receive_video(request: Request, safe_name: str, dest: Path) -> None:
    """Nhận video vào file tạm, đổi sang wav tại dest, luôn xóa file gốc."""
    tmp = dest.parent / f"{dest.stem}.src{Path(safe_name).suffix.lower()}"
    try:
        await save_body(request, tmp, "Video")
        try:
            await run_in_threadpool(video_to_wav, tmp, dest)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    except BaseException:
        dest.unlink(missing_ok=True)
        raise
    finally:
        tmp.unlink(missing_ok=True)
