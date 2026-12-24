"""Làm đẹp file giọng thu: nạp file (âm thanh hoặc video), xử lý 1 file, xử lý nhiều file."""

from __future__ import annotations

import urllib.parse
import uuid
import zipfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

import dsp

from routes import video_input
from routes.common import OUTPUTS_DIR, UPLOADS_DIR, _safe_filename


class PolishRequest(BaseModel):
    file_id: str
    dsp: dict[str, Any] = Field(default_factory=dict)


class PolishBatchRequest(BaseModel):
    file_ids: list[str]
    dsp: dict[str, Any] = Field(default_factory=dict)


router = APIRouter()


@router.post("/api/upload")
async def upload_audio(request: Request) -> dict[str, Any]:
    safe_name = _safe_filename(request.headers.get("x-filename", "sample.wav"))
    file_id = f"{uuid.uuid4().hex[:10]}_{safe_name}"
    from_video = video_input.is_video(safe_name)
    if from_video:  # lưu wav đã tách tiếng, không giữ video gốc
        file_id = f"{Path(file_id).stem}.wav"
        await video_input.receive_video(request, safe_name, UPLOADS_DIR / file_id)
    else:
        await video_input.save_body(request, UPLOADS_DIR / file_id, "File âm thanh")
    dest = UPLOADS_DIR / file_id
    try:
        info = await run_in_threadpool(dsp.probe_audio_info, dest)
    except Exception as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Không đọc được file âm thanh: {exc}") from exc

    return {
        "file_id": file_id,
        "filename": safe_name,
        "audio_url": f"/media/uploads/{urllib.parse.quote(file_id)}",
        "from_video": from_video,
        **info,
    }


@router.post("/api/polish")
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


@router.post("/api/polish-batch")
def polish_batch(req: PolishBatchRequest) -> dict[str, Any]:
    if not req.file_ids:
        raise HTTPException(status_code=400, detail="Danh sách file xử lý hàng loạt đang trống.")

    safe_fids = [Path(raw_fid).name for raw_fid in req.file_ids]
    for safe_fid in safe_fids:  # fail before creating any output file
        if not (UPLOADS_DIR / safe_fid).exists():
            raise HTTPException(status_code=404, detail=f"Không tìm thấy file đã tải lên: {safe_fid}")

    items_out: list[dict[str, Any]] = []
    zip_name = f"Batch_DocBan_{uuid.uuid4().hex[:8]}.zip"
    zip_path = OUTPUTS_DIR / zip_name
    created: list[Path] = [zip_path]

    try:
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for idx, safe_fid in enumerate(safe_fids, start=1):
                src = UPLOADS_DIR / safe_fid
                stem = src.stem
                # Strip random 10-char upload prefix if present
                if "_" in stem and len(stem.split("_", 1)[0]) in (8, 10):
                    stem = stem.split("_", 1)[1]
                clean_arc_name = f"{idx:02d}_{_safe_filename(stem)}_docban.wav"
                out_name = f"batch_{uuid.uuid4().hex[:8]}.wav"
                out_path = OUTPUTS_DIR / out_name
                created.append(out_path)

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
    except BaseException:
        # The zip is closed here (Windows cannot delete an open file): drop the partial batch.
        for path in created:
            path.unlink(missing_ok=True)
        raise

    return {
        "count": len(items_out),
        "items": items_out,
        "zip_url": f"/media/outputs/{zip_name}",
        "zip_filename": "AI_Voice_Studio_Batch_DocBan.zip",
    }
