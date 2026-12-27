"""Video kiến thức: dự án lưu ở workspace_data/motion/<id>/project.json (spec docs/specs/video_kien_thuc.md).

Cảnh/nhịp do static/motion/mo_core.js (parseScript) dựng từ kịch bản; server chỉ kiểm hình dạng + giới hạn.
"""

from __future__ import annotations

import json
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from routes.common import DATA_DIR, _atomic_write_json, _retry_locked


MOTION_DIR = DATA_DIR / "motion"
ID_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")  # luôn dùng fullmatch: "$" cho lọt "\n" ở cuối
MAX_SCRIPT, MAX_SCENES, MAX_BEATS, MAX_SEGMENTS = 100_000, 300, 200, 2000
_LOCK = threading.RLock()


class Beat(BaseModel):
    model_config = ConfigDict(extra="allow")  # mỗi loại cảnh có trường riêng (value, left, right, level…)
    kind: str = Field(min_length=1, max_length=32)
    text: str = ""
    say: str = ""


class Scene(BaseModel):
    model_config = ConfigDict(extra="allow")
    type: str = Field(min_length=1, max_length=32)
    title: str = ""
    beats: list[Beat] = Field(default_factory=list, max_length=MAX_BEATS)


class Segment(BaseModel):
    """Giọng của 1 cảnh: đoạn [in, out] giây trong 1 lượt thu. Khớp với cảnh bằng key (static/motion/mo_align.js)."""

    model_config = ConfigDict(populate_by_name=True)
    take: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
    in_: float = Field(alias="in", ge=0, allow_inf_nan=False)
    out: float = Field(ge=0, allow_inf_nan=False)
    gain: float = Field(default=1.0, ge=0, le=8)
    key: str = Field(default="", max_length=MAX_SCRIPT)  # lời đọc của cảnh lúc thu
    beats: list[Annotated[float, Field(ge=0, allow_inf_nan=False)]] = Field(default_factory=list, max_length=MAX_BEATS)  # giây bắt đầu nhịp, tính từ in
    weak: list[Annotated[int, Field(ge=0)]] = Field(default_factory=list, max_length=MAX_BEATS)  # nhịp máy chia chưa chắc

    @model_validator(mode="after")
    def _order(self) -> "Segment":
        if self.out < self.in_:
            raise ValueError("out phải ≥ in")
        return self


class ProjectIn(BaseModel):
    title: str = Field(default="Video mới", max_length=200)
    aspect: Literal["16:9", "9:16"] = "16:9"
    theme: Literal["bang", "vo", "sang", "toi", "khoi"] = "bang"  # khóa trong THEMES của mo_draw.js; dự án cũ thiếu khóa này giữ «Bảng phấn»
    subs: bool = False  # vẽ phụ đề lên hình
    script: str = Field(default="", max_length=MAX_SCRIPT)
    scenes: list[Scene] = Field(default_factory=list, max_length=MAX_SCENES)
    segments: list[Segment] = Field(default_factory=list, max_length=MAX_SEGMENTS)
    rev: int | None = None  # bản đã đọc; None = ghi đè không so


class Project(ProjectIn):
    rev: int = 1
    id: str
    created: str
    updated: str


def project_dir(project_id: str) -> Path:
    if not ID_RE.fullmatch(project_id):
        raise HTTPException(status_code=400, detail="Mã dự án chỉ gồm chữ thường a-z, số và dấu '-'.")
    return MOTION_DIR / project_id


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def _write(proj: Project) -> dict[str, Any]:
    data = proj.model_dump(by_alias=True)
    folder = project_dir(proj.id)
    folder.mkdir(parents=True, exist_ok=True)
    _atomic_write_json(folder / "project.json", data)
    return data


def _read(path: Path) -> dict[str, Any]:
    raw = json.loads(_retry_locked(lambda: path.read_text(encoding="utf-8-sig")))  # -sig: sửa tay có BOM
    return Project.model_validate(raw).model_dump(by_alias=True)


def load_project(project_id: str) -> dict[str, Any]:
    path = project_dir(project_id) / "project.json"
    with _LOCK:
        if not path.is_file():
            raise HTTPException(status_code=404, detail=f"Không có dự án '{project_id}'.")
        try:
            return _read(path)
        except (OSError, ValueError) as exc:  # ValueError gồm cả JSON hỏng lẫn pydantic ValidationError
            raise HTTPException(
                status_code=500, detail=f"Không đọc được dự án '{project_id}' ({type(exc).__name__})."
            ) from exc


def list_projects() -> list[dict[str, Any]]:
    """Tóm tắt mọi dự án đọc được, mới sửa lên đầu."""
    return scan_projects()[0]


def scan_projects() -> tuple[list[dict[str, Any]], int]:
    """(dự án đọc được, số dự án hỏng). Dự án hỏng không làm hỏng cả danh sách."""
    out: list[dict[str, Any]] = []
    broken = 0
    with _LOCK:
        for path in MOTION_DIR.glob("*/project.json"):
            if not ID_RE.fullmatch(path.parent.name):
                continue
            try:
                p = _read(path)
            except (OSError, ValueError):
                broken += 1
                continue
            out.append({"id": path.parent.name, "title": p["title"], "aspect": p["aspect"],
                        "scenes": len(p["scenes"]), "updated": p["updated"]})
    return sorted(out, key=lambda p: (p["updated"], p["id"]), reverse=True), broken


def create_project(data: ProjectIn) -> dict[str, Any]:
    now = _now()
    project_id = f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    with _LOCK:
        return _write(Project(**data.model_dump(by_alias=True, exclude={"rev"}), id=project_id,
                              created=now, updated=now))


def save_project(project_id: str, data: ProjectIn) -> dict[str, Any]:
    with _LOCK:
        old = load_project(project_id)
        if data.rev is not None and data.rev != old["rev"]:
            raise HTTPException(status_code=409, detail="Dự án này vừa được lưu ở một cửa sổ khác.")
        return _write(Project(**data.model_dump(by_alias=True, exclude={"rev"}), id=project_id, rev=old["rev"] + 1,
                              created=old["created"], updated=_now()))
