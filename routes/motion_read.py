"""Phòng video đọc bằng giọng của chính người dùng: cấu hình (key trả phí + mã giọng) và đọc 1 lô cảnh.

1 lần gọi /read = nhiều nhất 1 lượt gọi Google (tốn tiền), nên mọi thứ được chặn TRƯỚC khi gọi lõi.
Key và mã giọng không bao giờ được trả ra, ghi log hay chép từ chữ báo lỗi của Google.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, field_validator

import dsp
import tts_engine
import vi_text

from routes import motion_store
from routes.abbr_store import _load_abbreviations
from routes.khoa_du_an import khoa_du_an
from routes.common import _CHAT_CONFIG_LOCK, _load_chat_config, _retry_locked, _save_chat_config
from routes.motion_voice import KEEP_UNUSED, TAKE_RATE, _prune, _takes_dir, mark_source


router = APIRouter()
MAX_CHARS = 750  # tính SAU chuẩn hóa; lõi cắt lượt ở 800 nên mỗi lần bấm chỉ gọi Google 1 lần
VOICE_RE = re.compile(r"(?:voice|voicekey)_[A-Za-z0-9_-]+")
KEY_RE = re.compile(r"[!-~]+")  # ký tự lạ trong header làm httpx chép nguyên key vào chữ báo lỗi
PAD_HEAD_MS, PAD_TAIL_SEC = 300, 0.5
# Câu dặn lấy từ app ghép video (chủ dự án nghe mù chọn 17/12). Không dặn vùng miền: đo 14/12 dặn thì kém giống (0,78 so với 0,84).
STYLE = ("Vietnamese short-video narration, one continuous flowing talk. "
         "Keep the voice clean: no added laughs, chuckles, giggles or breaths.")
# Lời dặn theo kiểu đoạn. Thêm kiểu mới = thêm 1 dòng ở đây.
KIEU: dict[str, str] = {
    "nen": STYLE,
    "hai": "Direction: Quick comic timing, a tiny pause right before each punchline.\n" + STYLE,
}
_BUSY: set[str] = set()  # dự án đang đọc: bấm đúp không trả tiền 2 lần


class VoiceConfigRequest(BaseModel):
    gemini_paid_key: str | None = None
    my_voice_id: str | None = None


class ReadRequest(BaseModel):
    scenes: list[list[str]]
    kieu: str = "nen"

    @field_validator("kieu")
    @classmethod
    def _kieu_co_that(cls, value: str) -> str:
        if value not in KIEU:
            raise ValueError("kiểu đọc không có")
        return value


@router.get("/api/motion/voice-config")
def get_voice_config() -> dict[str, bool]:
    cfg = _load_chat_config()
    return {
        "has_paid_key": bool(cfg["gemini_paid_key"]),
        "has_my_voice": bool(VOICE_RE.fullmatch(cfg["my_voice_id"])),
    }


@router.post("/api/motion/voice-config")
def set_voice_config(req: VoiceConfigRequest) -> dict[str, bool]:
    key = None if req.gemini_paid_key is None else req.gemini_paid_key.strip()
    voice = None if req.my_voice_id is None else req.my_voice_id.strip()
    if key and not KEY_RE.fullmatch(key):
        raise HTTPException(status_code=400, detail="Key trả phí có khoảng trắng hoặc ký tự lạ. Hãy chép lại nguyên key.")
    if voice and not VOICE_RE.fullmatch(voice):
        raise HTTPException(status_code=400, detail="Mã giọng phải bắt đầu bằng voice_ hoặc voicekey_ và không có khoảng trắng.")
    busy = "File cấu hình đang bị chương trình khác giữ. Đợi vài giây rồi lưu lại."
    with _CHAT_CONFIG_LOCK:  # đọc rồi ghi lại cả file: hai lần lưu không được chen nhau
        try:
            cfg = _load_chat_config(strict=True)
            if key is not None:
                cfg["gemini_paid_key"] = key
            if voice is not None:
                cfg["my_voice_id"] = voice
            _save_chat_config(cfg)
        except OSError as exc:
            raise HTTPException(status_code=503, detail=busy) from exc
    return get_voice_config()


def _build_text(scenes: list[list[str]]) -> str:
    """Chuẩn hóa TỪNG nhịp (số, viết tắt nở dài ra) rồi mới ghép thẻ nghỉ: giữa nhịp ngắn, giữa cảnh dài."""
    abbreviations = _load_abbreviations(for_tts=True)
    parts: list[str] = []
    for scene in scenes:
        beats: list[str] = []
        for beat in scene:
            plain = vi_text.normalize_vietnamese_for_tts(" ".join(beat.split()), abbreviations=abbreviations)
            if re.search(r"\w", vi_text.INLINE_TAG_PATTERN.sub(" ", plain)):
                beats.append(" ".join(plain.split()))
        if beats:
            parts.append(" <short pause> ".join(beats))
    return " <long pause> ".join(parts)


def _upstream_error(exc: Exception) -> HTTPException:
    """Chữ lỗi của Google có thể chép lại mã giọng/key: chỉ lấy mã HTTP, câu báo do mình viết."""
    message = str(exc) if isinstance(exc, RuntimeError) else ""
    found = re.match(r"Gemini TTS lỗi \((\d{3})\)", message)
    status = 502
    if message.startswith("Gemini TTS quá giờ"):
        detail = ("Google chưa trả lời xong mà đã mất liên lạc (quá giờ hoặc đứt mạng giữa chừng). Có thể bạn đã bị "
                  "tính tiền cho lượt này: xem trang tính tiền của Google trước khi bấm đọc lại.")
    elif message.startswith("Gemini TTS trả nhiều khúc"):
        detail = ("Google trả về nhiều khúc tiếng, app chưa ghép được nên không lấy khúc nào. Lượt này có thể đã bị "
                  "tính tiền, đừng bấm lại nhiều lần mà hãy báo lỗi này.")
    elif found:
        code = int(found.group(1))
        if code in (400, 404):
            detail = "Google không nhận yêu cầu: mã giọng không đúng hoặc đã hết hạn, hoặc nội dung bị từ chối"
        elif code in (401, 403):
            detail = "Key trả phí không dùng được. Kiểm tra lại key và mã giọng trong ô cài"
        elif code == 429:
            detail, status = "Key trả phí đã hết lượt hoặc hết tiền. Đợi một lúc hoặc kiểm tra tài khoản Google", 429
        elif code >= 500:
            detail = "Máy chủ Google đang lỗi. Thử lại sau ít phút"
        else:
            detail = "Google báo lỗi khi đọc"
        detail = f"{detail} (mã {code})."
    elif message.startswith("Lỗi kết nối Gemini TTS"):
        detail = "Không nhận được trả lời từ Google (mất mạng hoặc quá giờ). Kiểm tra mạng rồi thử lại."
    else:
        detail = "Không lấy được tiếng từ Google. Thử lại sau."
    return HTTPException(status_code=status, detail=detail)


def _pad(raw: Path, dest: Path) -> float:
    """24 → 48 kHz mono 16-bit, đệm lặng đầu/cuối. Không lọc gì thêm: tiếng máy đã sạch."""
    dsp._run_subprocess([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw),
        "-af", f"adelay={PAD_HEAD_MS}:all=1,apad=pad_dur={PAD_TAIL_SEC}",
        "-ar", str(TAKE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(dest),
    ])
    return dsp._wav_duration(dest)


def _keep(src: Path, raw: Path) -> None:
    """Cất tiếng vừa mua. Trình diệt virus/OneDrive hay giữ file mới ghi một lát: thử lại, đừng vứt tiếng đã trả tiền."""
    part = raw.with_suffix(".tam")
    try:
        _retry_locked(lambda: shutil.copyfile(src, part))
        _retry_locked(lambda: os.replace(part, raw), 10)
    except OSError:
        try:
            part.unlink(missing_ok=True)
        except OSError:
            pass
        raise


async def _buy(text: str, api_key: str, voice_id: str, raw: Path, style: str) -> None:
    """Đúng 1 lượt gọi Google. Gọi thẳng hàm của lõi vì synthesize_with_dsp luôn tự gọi lại 3 lần (có thể trả tiền 4 lần)."""
    tmp_dir = Path(tempfile.mkdtemp(prefix="avs_doc_"))
    try:
        try:
            paths = await tts_engine._synthesize_gemini_chunks(
                chunks=[text], chosen_voice=voice_id, api_key=api_key, tts_model="lite",
                effective_style=style, tmp_dir=tmp_dir, max_retries=0,
            )
        except Exception as exc:
            raise _upstream_error(exc) from None
        try:
            await run_in_threadpool(_keep, paths[0], raw)
        except OSError:
            raise HTTPException(status_code=500, detail="Google đã đọc nhưng không cất được file tiếng (ổ đĩa đầy hoặc file bị khóa). "
                                "Đọc lại sẽ tốn tiền lần nữa, hãy kiểm tra ổ đĩa trước.") from None
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


async def _speak(project_id: str, text: str, api_key: str, voice_id: str, kieu: str) -> dict[str, Any]:
    folder = _takes_dir(project_id)
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}.wav"
    # Tiếng thô vừa mua đặt tên theo lời + giọng: bước sau hỏng thì lần bấm lại dùng luôn, không mua nữa.
    # Kiểu khác "nen" tính thêm tên kiểu + câu dặn; "nen" giữ công thức cũ để tiếng mua dở bản trước còn dùng được.
    style = KIEU[kieu]
    seed = f"{voice_id}|{text}" + ("" if kieu == "nen" else f"|{kieu}|{style}")
    raw = folder / f"mua-{hashlib.sha256(seed.encode()).hexdigest()[:24]}.wav"
    reused = raw.is_file()
    if not reused:
        await _buy(text, api_key, voice_id, raw, style)
    try:
        duration = await run_in_threadpool(_pad, raw, dest)
    except BaseException as exc:  # cả khi bị hủy giữa chừng
        dest.unlink(missing_ok=True)
        if not isinstance(exc, Exception):
            raise
        if reused:  # hỏng 2 lần liền: chính file thô có thể hỏng, đừng kẹt mãi ở nó
            raw.unlink(missing_ok=True)
        keep = "" if reused else " Tiếng đã mua vẫn còn: bấm lại đúng nút vừa bấm, chưa sửa lời, thì không mất tiền."
        raise HTTPException(
            status_code=500, detail="Đã đọc xong nhưng FFmpeg không xử lý được file tiếng. Kiểm tra FFmpeg và ổ đĩa." + keep
        ) from None
    mark_source(dest, "may")
    # Tiếng mua dở của lần khác (đã sửa lời nên không khớp nữa): chỉ giữ vài file mới nhất.
    old = sorted((p for p in folder.glob("mua-*.wav") if p != raw), key=lambda p: p.stat().st_mtime, reverse=True)
    for path in [raw, *old[KEEP_UNUSED:]]:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
    return {"take": dest.name, "duration_sec": duration}


@router.post("/api/motion/projects/{project_id}/read")
async def read_scenes(project_id: str, req: ReadRequest) -> dict[str, Any]:
    motion_store.load_project(project_id)
    cfg = _load_chat_config()
    api_key, voice_id = cfg["gemini_paid_key"], cfg["my_voice_id"]  # không bao giờ mượn key miễn phí của khung chat cũ
    if not api_key:
        raise HTTPException(status_code=400, detail="Chưa có key trả phí. Mở ô cài giọng của tôi để dán key.")
    if not VOICE_RE.fullmatch(voice_id):
        raise HTTPException(status_code=400, detail="Chưa có mã giọng của bạn (dạng voice_… hoặc voicekey_…). Mở ô cài để dán mã.")
    text = _build_text(req.scenes)
    if not text:
        raise HTTPException(status_code=400, detail="Không có lời nào để đọc.")
    chunks = vi_text.split_vietnamese_chunks(text, max_chars=tts_engine.GEMINI_CHUNK_MAX_CHARS, pack_paragraphs=True)
    if len(text) > MAX_CHARS or len(chunks) != 1:
        raise HTTPException(
            status_code=413,  # trang gặp mã này thì chẻ đôi lô rồi gửi lại
            detail=f"Lời quá dài cho 1 lượt đọc (tối đa {MAX_CHARS} ký tự, tính cả số, chữ viết tắt đọc ra và chỗ nghỉ). "
            "Bấm «✂ Tự chia cảnh» hoặc tách cảnh đó thành 2 rồi đọc lại.",
        )
    if not dsp.resolve_media_bin("ffmpeg"):  # thiếu thì mua xong cũng không dùng được
        raise HTTPException(status_code=400, detail="Máy chưa có FFmpeg nên chưa đọc được. Mở lại chay_voice_studio.bat để cài.")
    if project_id in _BUSY:
        raise HTTPException(status_code=409, detail="Dự án này đang được đọc. Đợi lượt trước xong.")
    _BUSY.add(project_id)  # không có await giữa kiểm và thêm
    try:
        with khoa_du_an(motion_store.project_dir(project_id)):  # lấy khóa TRƯỚC khi gọi Google
            result = await _speak(project_id, chunks[0], api_key, voice_id, req.kieu)
        try:
            await run_in_threadpool(_prune, project_id, True)
        except Exception:
            pass  # tiếng đã mua và đã lưu: dọn lượt cũ hỏng thì để lần sau
        return result
    finally:
        _BUSY.discard(project_id)
