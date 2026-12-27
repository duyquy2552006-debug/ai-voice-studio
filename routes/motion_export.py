"""Xuất MP4: nhận hình đã mã hóa từ trình duyệt theo từng khúc, dựng đường tiếng từ các bản thu, ghép bằng FFmpeg.

Video xuất nằm ở workspace_data/motion/<id>/exports/ (không để ở outputs/: chỗ đó tự dọn sau 24 giờ).
"""

from __future__ import annotations

import re
import subprocess
import threading
import time
import unicodedata
import wave
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import dsp
from routes import motion_store
from routes.am_thanh import chuan_do_to, lech_do_to
from routes.common import _atomic_write_json
from routes.motion_voice import TAKE_RATE, TAKE_RE, _takes_dir, voice_seconds


router = APIRouter()
FPS = 30
TARGET_LUFS = -14.0  # mức của YouTube
MAX_CHUNK = 64 * 2**20
MAX_VIDEO = 6 * 2**30  # đủ cho 1 giờ ở 10 Mbps
MAX_FRAMES = 60 * 60 * FPS
JOB_RE = re.compile(r"[0-9a-f]{16}")
NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,99}\.(mp4|srt)")


@dataclass
class _Job:
    path: Path
    codec: str
    next: int = 0
    size: int = 0


_JOBS: dict[tuple[str, str], _Job] = {}
_JOINING: set[str] = set()  # dự án đang ghép: file tạm của nó không được đụng
TMP = "_tmp-"  # NAME_RE không cho "_" ở đầu nên không bao giờ trùng tên video đã xuất
_LOCK = threading.Lock()


class Part(BaseModel):
    """1 đoạn tiếng: [in, out] giây của bản thu take, đặt vào giây at của video."""

    take: str = Field(max_length=80)
    in_: float = Field(alias="in", ge=0, allow_inf_nan=False)
    out: float = Field(ge=0, allow_inf_nan=False)
    gain: float = Field(default=1.0, ge=0, le=8)
    at: float = Field(ge=0, allow_inf_nan=False)


class FinishRequest(BaseModel):
    job: str
    frames: int = Field(ge=1, le=MAX_FRAMES)
    title: str = Field(default="", max_length=200)
    parts: list[Part] = Field(default_factory=list, max_length=motion_store.MAX_SCENES)
    srt: str = Field(default="", max_length=2_000_000)  # phụ đề do trang dựng, cất cạnh video cùng tên
    script: str = Field(default="", max_length=motion_store.MAX_SCRIPT)  # kịch bản đã tạo ra video: «AI chấm» cần đúng bản này
    mark: str = Field(default="", max_length=2_000_000)  # dấu của lời + giọng lúc xuất: trang so để biết dự án đã sửa chưa
    theme: str = Field(default="", max_length=32, pattern=r"^[A-Za-z0-9_-]*$")  # kiểu hình và khung lúc xuất, cho bảng «Trước khi đăng»
    aspect: str = Field(default="", max_length=8, pattern=r"^[0-9:]*$")


def _exports_dir(project_id: str) -> Path:
    return motion_store.project_dir(project_id) / "exports"


def _drop(project_id: str, job: str | None = None) -> None:
    """Bỏ phần hình đang nhận dở của 1 lần xuất (job=None: mọi lần của dự án, kể cả rác từ lần chạy trước)."""
    with _LOCK:
        for key in [k for k in _JOBS if k[0] == project_id and job in (None, k[1])]:
            _JOBS.pop(key)
    for path in _exports_dir(project_id).glob(f"{TMP}{job or '*'}.*"):
        try:
            path.unlink(missing_ok=True)
        except OSError:  # Windows: FFmpeg còn giữ file → lần xuất sau dọn tiếp
            pass


@router.post("/api/motion/projects/{project_id}/export/chunk")
async def export_chunk(project_id: str, request: Request, job: str, no: int,
                       codec: Literal["h264", "vp9"] = "h264") -> dict[str, Any]:
    """Khúc hình thứ no (bắt đầu từ 0, phải đúng thứ tự). Khúc 0 mở lần xuất mới và bỏ lần dở trước đó."""
    if not JOB_RE.fullmatch(job):
        raise HTTPException(status_code=400, detail="Mã lần xuất không hợp lệ.")
    motion_store.load_project(project_id)
    body = bytearray()
    async for part in request.stream():
        body += part
        if len(body) > MAX_CHUNK:
            raise HTTPException(status_code=413, detail="Khúc hình quá lớn.")
    if no == 0:
        if project_id in _JOINING:
            raise HTTPException(status_code=409, detail="Dự án này đang ghép một video khác. Đợi xong rồi xuất lại.")
        _drop(project_id)
        folder = _exports_dir(project_id)
        folder.mkdir(parents=True, exist_ok=True)
        with _LOCK:
            _JOBS[(project_id, job)] = _Job(folder / f"{TMP}{job}.{'h264' if codec == 'h264' else 'ivf'}", codec)
    with _LOCK:
        cur = _JOBS.get((project_id, job))
        if not cur:
            raise HTTPException(status_code=404, detail="Lần xuất này không còn. Hãy xuất lại.")
        if no != cur.next or not body:
            raise HTTPException(status_code=400, detail=f"Khúc hình sai thứ tự (chờ {cur.next}, nhận {no}).")
        cur.next += 1
        cur.size += len(body)
    if cur.size > MAX_VIDEO:
        _drop(project_id, job)
        raise HTTPException(status_code=413, detail="Video quá lớn (tối đa 6 GB).")

    def write() -> None:
        with open(cur.path, "ab") as fh:
            fh.write(body)

    try:
        await run_in_threadpool(write)
    except OSError as exc:
        _drop(project_id, job)
        raise HTTPException(status_code=500, detail=f"Không ghi được video ra ổ đĩa: {exc.strerror}") from exc
    return {"next": cur.next}


@router.delete("/api/motion/projects/{project_id}/export/{job}")
def export_cancel(project_id: str, job: str) -> dict[str, Any]:
    if not JOB_RE.fullmatch(job):
        raise HTTPException(status_code=400, detail="Mã lần xuất không hợp lệ.")
    _drop(project_id, job)
    return {"ok": True}


def _voice_track(project_id: str, parts: list[Part], seconds: float, dest: Path) -> None:
    """WAV 48 kHz mono dài đúng seconds: im lặng, đè từng đoạn thu vào giây at (bù to/nhỏ, mờ 10 ms ở 2 mép)."""
    track = bytearray(2 * round(seconds * TAKE_RATE))
    for p in parts:
        path = _takes_dir(project_id) / p.take
        if not TAKE_RE.fullmatch(p.take) or not path.is_file():
            raise HTTPException(status_code=400, detail=f"Không còn bản thu {p.take[:40]}. Hãy thu lại cảnh đó.")
        with wave.open(str(path), "rb") as wf:
            if (wf.getnchannels(), wf.getsampwidth(), wf.getframerate()) != (1, 2, TAKE_RATE):
                raise HTTPException(status_code=400, detail=f"Bản thu {p.take} sai định dạng. Hãy thu lại cảnh đó.")
            first = min(wf.getnframes(), round(p.in_ * TAKE_RATE))
            wf.setpos(first)
            raw = wf.readframes(max(0, round(p.out * TAKE_RATE) - first))
        if abs(p.gain - 1) > 1e-3:
            louder = bytearray()  # từng giây một: list số của cả bài 15 phút tốn hơn 1 GB
            for i in range(0, len(raw), 2 * TAKE_RATE):
                louder += array("h", [max(-32768, min(32767, round(x * p.gain))) for x in array("h", raw[i:i + 2 * TAKE_RATE])]).tobytes()
            raw = bytes(louder)
        raw = dsp._apply_linear_fade_pcm16(raw, TAKE_RATE, fade_ms=10)
        at = 2 * round(p.at * TAKE_RATE)
        raw = raw[:max(0, len(track) - at)]
        track[at:at + len(raw)] = raw
    with wave.open(str(dest), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(TAKE_RATE)
        wf.writeframes(bytes(track))


def _join(args: list[str], seconds: float) -> None:
    """Chạy FFmpeg ghép video, có giới hạn giờ: FFmpeg treo thì báo lỗi, không khóa dự án mãi."""
    limit = 120 + 10 * seconds
    try:
        proc = subprocess.run([dsp._require_bin("ffmpeg"), *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", check=False, timeout=limit)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"FFmpeg chạy quá {limit / 60:.0f} phút nên đã dừng. Hãy xuất lại.") from exc
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip())


def _video_args(job: _Job) -> tuple[list[str], list[str]]:
    """(tham số đọc hình, tham số ghi hình). Hình thô không mang giờ đúng: luôn tự đánh giờ theo số thứ tự khung
    (để FFmpeg đoán thì hình đứng sau vài giây)."""
    source = ["-f", job.codec if job.codec == "h264" else "ivf", "-i", str(job.path)]
    info = dsp._run_subprocess(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_range",
                                "-of", "csv=p=0", *source]).stdout
    if job.codec == "h264" and "pc" not in info:
        return ["-framerate", str(FPS), *source], ["-c:v", "copy", "-bsf:v", f"setts=pts=N/{FPS}/TB:dts=N/{FPS}/TB:duration=1/{FPS}/TB"]
    # VP9, hoặc H.264 dải màu đầy đủ (Edge hay tạo): vài điện thoại/app hiện sai độ tương phản → đổi về dải màu chuẩn của video.
    convert = f"setpts=N/{FPS}/TB,scale=out_range=tv:out_color_matrix=bt709,format=yuv420p"
    return source, ["-vf", convert, "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-g", str(FPS * 2),
                    "-x264-params", "aq-mode=3",  # nền tối chuyển màu: bớt vệt sọc
                    "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]


def _file_name(title: str) -> str:
    """'3 mẹo học' → '3-meo-hoc-20261223-101500.mp4': tên chỉ có a-z, 0-9 để máy nào cũng mở được."""
    text = unicodedata.normalize("NFD", title.lower().replace("đ", "d"))
    slug = re.sub(r"[^a-z0-9]+", "-", "".join(c for c in text if not unicodedata.combining(c))).strip("-")[:60].strip("-")
    return f"{slug or 'video'}-{time.strftime('%Y%m%d-%H%M%S')}.mp4"


@router.post("/api/motion/projects/{project_id}/export/finish")
def export_finish(project_id: str, req: FinishRequest) -> dict[str, Any]:
    with _LOCK:
        cur = _JOBS.pop((project_id, req.job), None)
        if cur:
            _JOINING.add(project_id)
    if not cur:
        raise HTTPException(status_code=404, detail="Lần xuất này không còn. Hãy xuất lại.")
    seconds = req.frames / FPS
    folder = _exports_dir(project_id)
    tmp = folder / f"{TMP}{req.job}"
    track, loud, out = tmp.with_suffix(".goc.wav"), tmp.with_suffix(".wav"), tmp.with_suffix(".mp4")
    try:
        _voice_track(project_id, req.parts, seconds, track)
        giong = voice_seconds(project_id, [(p.take, min(p.out - p.in_, seconds - p.at)) for p in req.parts])
        if req.parts:  # chuẩn âm lượng 1 lần cho cả bài; bài câm thì không có gì để chuẩn
            chuan_do_to(track, loud, TARGET_LUFS, TAKE_RATE)
        video, encode = _video_args(cur)
        # AAC 1 kênh đừng để 192k: FFmpeg 9.1 quay vô tận với vài đoạn tiếng. 128k đã dư cho giọng nói.
        _join(["-y", "-hide_banner", "-loglevel", "error", *video,
               "-i", str(loud if req.parts else track), "-map", "0:v:0", "-map", "1:a:0", *encode,
               "-c:a", "aac", "-b:a", "128k", "-t", f"{seconds:.3f}", "-movflags", "+faststart", str(out)], seconds)
        frames = dsp._run_subprocess(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames",
                                      "-of", "csv=p=0", str(out)]).stdout.strip()
        if frames != str(req.frames):  # đếm khung hình: độ dài file theo tiếng nên thiếu hình vẫn "đủ giây"
            raise HTTPException(status_code=500, detail=f"Video chỉ có {frames or 0}/{req.frames} khung hình. Hãy xuất lại.")
        lech = lech_do_to(out, TARGET_LUFS) if req.parts else ""
        final = folder / _file_name(req.title)
        if req.srt.strip():
            tmp.with_suffix(".srt").write_text(req.srt, encoding="utf-8")
        out.replace(final)
        if req.srt.strip():
            tmp.with_suffix(".srt").replace(final.with_suffix(".srt"))
        if req.script:
            try:
                _atomic_write_json(final.with_suffix(".goc.json"), {"script": req.script, "mark": req.mark, "theme": req.theme,
                                                                    "aspect": req.aspect, "giay": seconds, "giong": giong})
            except OSError:
                pass  # chỉ để «AI chấm» và bảng «Trước khi đăng» biết bản gốc: thiếu nó thì video vẫn dùng được
    except (RuntimeError, OSError) as exc:
        raise HTTPException(status_code=500, detail=f"Không ghép được video: {str(exc)[-300:]}") from exc
    finally:
        _drop(project_id, req.job)
        with _LOCK:
            _JOINING.discard(project_id)
    url = f"/api/motion/projects/{project_id}/exports/{final.name}"
    return {"name": final.name, "url": url, "srt_url": re.sub(r"mp4$", "srt", url) if req.srt.strip() else None,
            "path": str(final), "duration_sec": seconds, "warning": lech}


@router.get("/api/motion/projects/{project_id}/exports/{name}")
def get_export(project_id: str, name: str) -> FileResponse:
    path = _exports_dir(project_id) / name
    if not NAME_RE.fullmatch(name) or not path.is_file():
        raise HTTPException(status_code=404, detail="Không có video này.")
    return FileResponse(path, media_type="video/mp4" if path.suffix == ".mp4" else "application/x-subrip")
