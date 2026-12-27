"""Health, temp cleanup, abbreviation dictionary and the app-window bridge."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
import webbrowser
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

import dsp
import vi_text

from routes import motion_export, motion_read
from routes.abbr_store import _load_abbreviations, _save_abbreviations
from routes.common import _cleanup_temp_files, _temp_usage_stats


ALLOWED_PRO_TARGETS = {
    "claude": "https://claude.ai/",
    "gemini": "https://gemini.google.com/",
    "video": "/video.html",  # trang của chính app: thêm địa chỉ đang chạy lúc mở
}


class CleanupRequest(BaseModel):
    max_age_sec: float = 0.0


class OpenProWindowRequest(BaseModel):
    target: str


class AbbreviationsRequest(BaseModel):
    abbreviations: dict[str, Any] = Field(default_factory=dict)


router = APIRouter()
EXPORT_IDLE_SEC = 600.0  # lâu vậy không có khúc hình mới: tab đã đóng ngang, không coi là đang xuất nữa


def _dang_xuat() -> bool:
    if motion_export._JOINING:
        return True
    with motion_export._LOCK:
        parts = [job.path for job in motion_export._JOBS.values()]
    for part in parts:
        try:
            if time.time() - part.stat().st_mtime < EXPORT_IDLE_SEC:
                return True
        except OSError:
            continue
    return False


@router.get("/api/health")
def health() -> dict[str, Any]:
    caps = dsp.get_audio_capabilities()
    temp_count, temp_mb = _temp_usage_stats()
    return {
        "ok": True,
        "ffmpeg": caps["ffmpeg"],
        "ffprobe": caps["ffprobe"],
        "rubberband": caps["rubberband"],
        "dsp_mode": caps["dsp_mode"],
        "temp_files_count": temp_count,
        "temp_size_mb": temp_mb,
        # .bat/.sh/extension hỏi trước khi tắt máy chủ: tắt lúc này là mất tiền giọng hoặc mất video đang xuất.
        "busy": bool(motion_read._BUSY) or _dang_xuat(),
    }


@router.post("/api/cleanup")
def cleanup_temp(req: CleanupRequest) -> dict[str, Any]:
    return _cleanup_temp_files(max_age_sec=req.max_age_sec)


@router.get("/api/abbreviations")
def get_abbreviations() -> dict[str, Any]:
    return {"abbreviations": _load_abbreviations(), "defaults": dict(vi_text.DEFAULT_VI_ABBREVIATIONS)}


@router.put("/api/abbreviations")
def put_abbreviations(req: AbbreviationsRequest) -> dict[str, Any]:
    return {"abbreviations": _save_abbreviations(req.abbreviations)}


@router.post("/api/open-pro-window")
def open_pro_window(req: OpenProWindowRequest, request: Request) -> dict[str, Any]:
    url = ALLOWED_PRO_TARGETS.get(req.target)
    if not url:
        raise HTTPException(status_code=400, detail="Mục tiêu cửa sổ không nằm trong danh sách cho phép.")

    size = "480,780"
    if url.startswith("/"):
        url, size = str(request.base_url).rstrip("/") + url, "1440,900"

    if os.name == "nt":
        browser_candidates = [
            shutil.which("msedge"),
            shutil.which("chrome"),
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        ]
        for exe in browser_candidates:
            if exe and Path(exe).is_file():
                try:
                    subprocess.Popen([exe, f"--app={url}", f"--window-size={size}"])
                    return {"opened": True, "mode": "app-window", "url": url}
                except Exception:
                    continue

    webbrowser.open(url)
    return {"opened": True, "mode": "browser-tab", "url": url}
