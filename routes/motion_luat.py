"""Số liệu cho bảng «📋 Trước khi đăng»: video vừa xuất có bao nhiêu giây máy đọc / tự thu / không rõ nguồn, và các video trước để so giống nhau.

Chỉ đọc file trên máy, không gửi gì ra mạng. Luật và cách soát nằm ở static/motion/mo_luat.js.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

from routes import motion_store
from routes.common import _retry_locked
from routes.motion_export import NAME_RE, _exports_dir
from routes.motion_voice import VOICE_SOURCES, voice_seconds


router = APIRouter()
COMPARE = 10  # số video trước đem so


def _doc(path: Path) -> dict[str, Any]:
    """File thiếu, hỏng, sai kiểu → {}: 1 video hỏng không được làm chết cả bảng."""
    try:
        data = json.loads(_retry_locked(lambda: path.read_text(encoding="utf-8")))
    except (OSError, ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def _chu(key: str, *nguon: dict[str, Any]) -> str:
    """Chữ đầu tiên có thật của khóa key, theo thứ tự nguồn."""
    return next((d[key][: motion_store.MAX_SCRIPT] for d in nguon if isinstance(d.get(key), str) and d[key].strip()), "")


def _so(x: Any) -> float | None:
    return float(x) if isinstance(x, (int, float)) and math.isfinite(x) and x >= 0 else None


def _videos(pattern: str) -> list[tuple[float, Path]]:
    """Video đã xuất, mới nhất đứng đầu."""
    out = []
    for path in motion_store.MOTION_DIR.glob(pattern):
        if NAME_RE.fullmatch(path.name) and motion_store.ID_RE.fullmatch(path.parent.parent.name):
            try:
                out.append((path.stat().st_mtime, path))
            except OSError:  # vừa bị xóa
                pass
    return sorted(out, reverse=True)


def _truoc(project_id: str) -> list[dict[str, str]]:
    """Video mới nhất của từng dự án KHÁC (xuất lại 5 lần vẫn là 1 video), lấy COMPARE video gần nhất."""
    moi: dict[str, Path] = {}
    for _, path in _videos("*/exports/*.mp4"):
        if path.parent.parent.name != project_id:
            moi.setdefault(path.parent.parent.name, path)
    out = []
    for path in list(moi.values())[:COMPARE]:
        goc, du_an = _doc(path.with_suffix(".goc.json")), _doc(path.parent.parent / "project.json")
        script = _chu("script", goc, du_an)
        if script:
            out.append({"title": _chu("title", du_an) or path.name, "script": script, "theme": _chu("theme", goc, du_an)})
    return out


@router.get("/api/motion/projects/{project_id}/luat")
def get_luat(project_id: str, name: str = "") -> dict[str, Any]:
    """name = tên file MP4, bỏ trống thì lấy video xuất gần nhất. uoc = số giây giọng tính theo dự án hiện tại (video của bản cũ)."""
    project = motion_store.load_project(project_id)
    videos = [p for _, p in _videos(f"{project_id}/exports/*.mp4") if name in ("", p.name)]
    if name and not videos:
        raise HTTPException(status_code=404, detail="Không có video này.")
    if not videos:
        return {"video": None, "truoc": []}
    goc = _doc(videos[0].with_suffix(".goc.json"))
    ghi = goc.get("giong") if isinstance(goc.get("giong"), dict) else {}
    giong = {k: _so(ghi.get(k)) for k in VOICE_SOURCES}
    uoc = None in giong.values()
    if uoc:
        giong = voice_seconds(project_id, [(s["take"], s["out"] - s["in"]) for s in project["segments"]])
    video = {"name": videos[0].name, "giong": giong, "uoc": uoc, "giay": _so(goc.get("giay")),
             **{k: _chu(k, goc, project) for k in ("script", "theme", "aspect")}}
    return {"video": video, "truoc": _truoc(project_id)}
