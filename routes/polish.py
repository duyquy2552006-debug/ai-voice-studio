"""Sample upload/analysis, polishing (single + batch), mastering and Colab export."""

from __future__ import annotations

import shutil
import urllib.parse
import uuid
import zipfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

import colab_gen
import dsp

from routes import video_input
from routes.common import OUTPUTS_DIR, UPLOADS_DIR, _safe_filename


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


class PromoteOutputRequest(BaseModel):
    filename: str


class AnalyzeSampleRequest(BaseModel):
    file_id: str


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
        raw_bytes = await request.body()
        if not raw_bytes:
            raise HTTPException(status_code=400, detail="File rỗng.")
        (UPLOADS_DIR / file_id).write_bytes(raw_bytes)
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


@router.post("/api/analyze-sample")
def analyze_sample(req: AnalyzeSampleRequest) -> dict[str, Any]:
    src = UPLOADS_DIR / Path(req.file_id).name
    if not src.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy file mẫu đã tải lên.")
    try:
        return dsp.analyze_voice_sample(src)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Lỗi phân tích âm học: {exc}") from exc


@router.post("/api/promote-output")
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


@router.post("/api/master-samples")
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


@router.post("/api/export-colab")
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
