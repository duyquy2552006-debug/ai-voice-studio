"""API dự án video kiến thức (trang static/video.html). Lưu trữ ở routes/motion_store.py."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from routes import motion_store
from routes.motion_store import ProjectIn


router = APIRouter()


@router.get("/api/motion/projects")
def list_motion_projects() -> dict[str, Any]:
    projects, broken = motion_store.scan_projects()
    return {"projects": projects, "broken": broken}


@router.post("/api/motion/projects")
def create_motion_project(req: ProjectIn) -> dict[str, Any]:
    return {"project": motion_store.create_project(req)}


@router.get("/api/motion/projects/{project_id}")
def get_motion_project(project_id: str) -> dict[str, Any]:
    return {"project": motion_store.load_project(project_id)}


@router.put("/api/motion/projects/{project_id}")
def save_motion_project(project_id: str, req: ProjectIn) -> dict[str, Any]:
    return {"project": motion_store.save_project(project_id, req)}
