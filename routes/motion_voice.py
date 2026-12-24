"""Giọng tự đọc của dự án video: nhận bản thu → làm sạch (dsp) → phát lại cho trang. Không chuẩn âm lượng ở đây
(đoạn thu lại ngắn chuẩn riêng dễ sai): âm lượng chuẩn 1 lần cho cả bài lúc xuất."""

from __future__ import annotations

import re
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

import dsp
from routes import motion_store
from routes.video_input import VIDEO_EXTS


router = APIRouter()
AUDIO_EXTS = (".wav", ".mp3", ".m4a", ".aac", ".ogg", ".opus", ".flac", ".webm", ".amr", ".3gp")
MAX_TAKE_BYTES = 200 * 1024 * 1024
MAX_TAKE_SEC = 20 * 60  # trang phải giải nén cả bản thu trong bộ nhớ
TAKE_RATE = 48000
KEEP_UNUSED = 5
TAKE_RE = re.compile(r"\d{8}-\d{6}-[0-9a-f]{6}\.wav")
CLEAN = {"low_cut": True, "denoise": True, "deess": True, "normalize_lufs": False}


def _takes_dir(project_id: str) -> Path:
    return motion_store.project_dir(project_id) / "takes"


def _prune(project_id: str, keep_recorded: bool = False) -> None:
    """Chỉ xóa lượt thu không cảnh nào dùng, và luôn giữ KEEP_UNUSED lượt mới nhất trong số đó.
    keep_recorded: chừa lượt bạn tự thu (có file .goc): máy đọc nhiều lô liền không được đẩy chúng đi."""
    with motion_store._LOCK:
        used = {s["take"] for s in motion_store.load_project(project_id)["segments"]}
        names = sorted((p.name for p in _takes_dir(project_id).glob("*.wav") if TAKE_RE.fullmatch(p.name)), reverse=True)
        if keep_recorded:
            names = [n for n in names if not any(_takes_dir(project_id).glob(f"{Path(n).stem}.goc.*"))]
        for name in [n for n in names if n not in used][KEEP_UNUSED:]:
            for path in _takes_dir(project_id).glob(f"{Path(name).stem}.*"):
                try:
                    path.unlink(missing_ok=True)
                except OSError:  # Windows: file đang phát → để lần sau
                    pass


def _clean(raw: Path, dest: Path) -> float:
    try:
        duration = float(dsp.probe_audio_info(raw)["duration_sec"])
        if duration <= MAX_TAKE_SEC:  # 0 = file không ghi độ dài (WebM do trình duyệt thu): biết sau khi đổi
            duration = float(dsp.apply_vocal_dsp(raw, dest, CLEAN, sample_rate=TAKE_RATE)["duration_sec"])
        if duration > MAX_TAKE_SEC:
            raise HTTPException(status_code=400, detail=f"Bản thu dài quá {MAX_TAKE_SEC // 60} phút. Hãy chia thành nhiều video.")
        return duration
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Không đọc được bản thu: {str(exc)[-240:]}") from exc


@router.post("/api/motion/projects/{project_id}/take")
async def add_take(project_id: str, request: Request, ext: str = "wav") -> dict[str, Any]:
    """Thân yêu cầu = nội dung file. Giữ cả bản gốc (<lượt>.goc.<đuôi>) lẫn bản sạch (<lượt>.wav, 48 kHz mono)."""
    motion_store.load_project(project_id)
    suffix = "." + ext.lower().lstrip(".")
    if suffix not in AUDIO_EXTS + VIDEO_EXTS:
        raise HTTPException(status_code=400, detail=f"Không nhận file đuôi '{suffix[:12]}'. Dùng wav, mp3, m4a hoặc mp4.")
    folder = _takes_dir(project_id)
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    raw, dest = folder / f"{stem}.goc{suffix}", folder / f"{stem}.wav"
    size = 0
    try:
        with open(raw, "wb") as fh:
            async for chunk in request.stream():
                size += len(chunk)
                if size > MAX_TAKE_BYTES:
                    raise HTTPException(status_code=413, detail=f"Bản thu quá lớn (tối đa {MAX_TAKE_BYTES // 2**20} MB).")
                fh.write(chunk)
        if size == 0:
            raise HTTPException(status_code=400, detail="Bản thu rỗng.")
        duration = await run_in_threadpool(_clean, raw, dest)
    except BaseException:
        raw.unlink(missing_ok=True)
        dest.unlink(missing_ok=True)
        raise
    await run_in_threadpool(_prune, project_id)
    return {"take": dest.name, "duration_sec": duration}


@router.get("/api/motion/projects/{project_id}/takes/{name}")
def get_take(project_id: str, name: str) -> FileResponse:
    path = _takes_dir(project_id) / name
    if not TAKE_RE.fullmatch(name) or not path.is_file():
        raise HTTPException(status_code=404, detail="Không có bản thu này.")
    return FileResponse(path, media_type="audio/wav")
