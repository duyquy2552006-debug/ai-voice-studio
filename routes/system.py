"""Health, temp cleanup, auto-DSP, voice profiles and the Pro-window bridge."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
import uuid
import webbrowser
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

import dsp
import vi_text

from routes.abbr_store import _load_abbreviations, _save_abbreviations
from routes.common import _cleanup_temp_files, _load_chat_config, _load_profiles, _save_profiles, _temp_usage_stats


ALLOWED_PRO_TARGETS = {
    "claude": "https://claude.ai/",
    "gemini": "https://gemini.google.com/",
    "aistudio": "https://aistudio.google.com/",
    "colab": "https://colab.research.google.com/",
    "video": "/video.html",  # trang của chính app: thêm địa chỉ đang chạy lúc mở
}


class AutoDspRequest(BaseModel):
    form: dict[str, Any] = Field(default_factory=dict)


class CleanupRequest(BaseModel):
    max_age_sec: float = 0.0


class OpenProWindowRequest(BaseModel):
    target: str


class AbbreviationsRequest(BaseModel):
    abbreviations: dict[str, Any] = Field(default_factory=dict)


router = APIRouter()


@router.get("/api/health")
def health() -> dict[str, Any]:
    caps = dsp.get_audio_capabilities()
    temp_count, temp_mb = _temp_usage_stats()
    chat_cfg = _load_chat_config()
    return {
        "ok": True,
        "ffmpeg": caps["ffmpeg"],
        "ffprobe": caps["ffprobe"],
        "rubberband": caps["rubberband"],
        "dsp_mode": caps["dsp_mode"],
        "profiles_count": len(_load_profiles()),
        "temp_files_count": temp_count,
        "temp_size_mb": temp_mb,
        "gemini_api_configured": bool(chat_cfg.get("gemini_api_key")),
    }


@router.post("/api/cleanup")
def cleanup_temp(req: CleanupRequest) -> dict[str, Any]:
    return _cleanup_temp_files(max_age_sec=req.max_age_sec)


@router.post("/api/auto-dsp")
def auto_dsp(req: AutoDspRequest) -> dict[str, Any]:
    return dsp.compute_auto_dsp_from_form(req.form)


@router.get("/api/profiles")
def list_profiles() -> dict[str, Any]:
    return {"profiles": _load_profiles()}


@router.post("/api/profiles")
async def save_profile(request: Request) -> dict[str, Any]:
    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Hồ sơ không hợp lệ.")
    profiles = _load_profiles()
    profile_id = payload.get("id") or f"prof_{int(time.time() * 1000)}_{uuid.uuid4().hex[:5]}"
    payload["id"] = profile_id
    profiles = [p for p in profiles if p.get("id") != profile_id]
    profiles.insert(0, payload)
    _save_profiles(profiles)
    return {"profile": payload, "profiles": profiles}


@router.delete("/api/profiles/{profile_id}")
def delete_profile(profile_id: str) -> dict[str, Any]:
    profiles = [p for p in _load_profiles() if p.get("id") != profile_id]
    _save_profiles(profiles)
    return {"profiles": profiles}


@router.post("/api/profiles/import")
async def import_profiles(request: Request) -> dict[str, Any]:
    payload = await request.json()
    if not isinstance(payload, list):
        raise HTTPException(status_code=400, detail="File JSON phải là danh sách hồ sơ.")
    existing = _load_profiles()
    existing_ids = {p.get("id") for p in existing}
    added = 0
    for item in payload:
        if isinstance(item, dict):
            if not item.get("id") or item["id"] in existing_ids:
                item["id"] = f"prof_{int(time.time() * 1000)}_{uuid.uuid4().hex[:5]}"
            existing.insert(0, item)
            existing_ids.add(item["id"])
            added += 1
    _save_profiles(existing)
    return {"added": added, "profiles": existing}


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
