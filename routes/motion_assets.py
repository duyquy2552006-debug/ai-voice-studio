"""Ảnh của dự án video: tải lên, kiểm là ảnh thật, phát lại cho trang. Tên file trùng cách đặt của mo_types.js (assetName)."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from routes import motion_store


router = APIRouter()
MAX_ASSET = 20 * 2**20
ASSET_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,59}\.(png|jpg|webp)")
TYPES = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}


def asset_name(raw: str) -> str:
    """'Ảnh chụp 1.PNG' → 'anh-chup-1' (không đuôi: đuôi lấy theo nội dung file)."""
    stem = re.sub(r"\.(png|jpe?g|webp)$", "", raw.strip(), flags=re.I)
    text = unicodedata.normalize("NFD", stem).replace("đ", "d").replace("Đ", "D").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", re.sub(r"[\u0300-\u036f]", "", text)).lstrip("-")[:50].rstrip("-")
    return slug or "anh"


def _kind(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def _assets_dir(project_id: str) -> Path:
    return motion_store.project_dir(project_id) / "assets"


def _save(project_id: str, stem: str, ext: str, data: bytes) -> str:
    """Trùng tên mà khác nội dung → thêm -2, -3… để ảnh đang dùng ở cảnh khác không bị thay."""
    folder = _assets_dir(project_id)
    with motion_store._LOCK:
        folder.mkdir(parents=True, exist_ok=True)
        for no in range(1, 1000):
            tail = "" if no == 1 else f"-{no}"   # cả đuôi số vẫn ≤ 50 ký tự, không thì trang cắt mất nó (assetName)
            path = folder / f"{stem[:50 - len(tail)].rstrip('-')}{tail}.{ext}"
            if not path.exists():
                tmp = path.with_suffix(".tmp")
                tmp.write_bytes(data)
                tmp.replace(path)
                return path.name
            if path.stat().st_size == len(data) and path.read_bytes() == data:
                return path.name
    raise HTTPException(status_code=400, detail="Quá nhiều ảnh trùng tên. Hãy đổi tên ảnh.")


@router.post("/api/motion/projects/{project_id}/asset")
async def add_asset(project_id: str, request: Request, name: str = "anh.png") -> dict[str, Any]:
    """Thân yêu cầu = nội dung ảnh. Trả tên để ghi vào kịch bản: [ảnh] <name> | chú thích."""
    motion_store.load_project(project_id)
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_ASSET:
            raise HTTPException(status_code=413, detail=f"Ảnh quá lớn (tối đa {MAX_ASSET // 2**20} MB).")
    ext = _kind(bytes(data[:16]))
    if not ext:
        raise HTTPException(status_code=400, detail="Chỉ nhận ảnh png, jpg hoặc webp.")
    try:
        saved = await run_in_threadpool(_save, project_id, asset_name(name), ext, bytes(data))
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Không ghi được ảnh ra ổ đĩa: {exc.strerror}") from exc
    return {"name": saved}


@router.get("/api/motion/projects/{project_id}/assets/{name}")
def get_asset(project_id: str, name: str) -> FileResponse:
    path = _assets_dir(project_id) / name
    if not ASSET_RE.fullmatch(name) or not path.is_file():
        raise HTTPException(status_code=404, detail="Không có ảnh này.")
    return FileResponse(path, media_type=TYPES[path.suffix[1:]])
