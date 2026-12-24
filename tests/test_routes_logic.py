"""Test logic routes/: làm đẹp nhiều file, từ điển viết tắt, nạp video, mở cửa sổ. Tự chạy được, chạy được trên Ubuntu CI."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from fastapi import HTTPException  # noqa: E402

from routes import abbr_store, common, polish, system, video_input  # noqa: E402
from test_studio_e2e import _drive_coro, _inline_threadpool, _make_synthetic_voice_wav, _MockRequest  # noqa: E402

def test_polish_batch_loi_khong_de_rac() -> None:
    fid = "test_routes_logic_batch.wav"
    _make_synthetic_voice_wav(common.UPLOADS_DIR / fid, duration_sec=1.0)
    before = set(p.name for p in common.OUTPUTS_DIR.iterdir())
    calls = {"n": 0}

    def _dsp(src: Path, out: Path, params: dict[str, Any]) -> dict[str, Any]:
        calls["n"] += 1
        out.write_bytes(src.read_bytes())
        if calls["n"] == 2:
            raise RuntimeError("ffmpeg hỏng giả lập")
        return {"duration_sec": 1.0}

    try:
        for file_ids, patched, code in (([fid, "khong_co.wav"], False, 404), ([fid, fid], True, 500)):
            with patch.object(polish.dsp, "apply_vocal_dsp", _dsp if patched else polish.dsp.apply_vocal_dsp):
                try:
                    polish.polish_batch(polish.PolishBatchRequest(file_ids=file_ids, dsp={}))
                    raise AssertionError("phải lỗi")
                except HTTPException as exc:
                    assert exc.status_code == code, exc.detail
            assert set(p.name for p in common.OUTPUTS_DIR.iterdir()) == before
        assert calls["n"] == 2
    finally:
        (common.UPLOADS_DIR / fid).unlink(missing_ok=True)


def test_tu_dien_viet_tat_luu_doc() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="avs_test_abbr_"))
    try:
        with patch.object(abbr_store, "ABBR_FILE", tmp / "abbreviations.json"):
            assert system.get_abbreviations()["abbreviations"] == {}
            assert system.get_abbreviations()["defaults"]["UBND"] == "ủy ban nhân dân"
            saved = system.put_abbreviations(system.AbbreviationsRequest(abbreviations={" GPU ": " gi pi iu ", "": "x", "KOL": "", "N": None}))
            assert saved["abbreviations"] == {"GPU": "gi pi iu"}, saved
            assert system.get_abbreviations()["abbreviations"] == {"GPU": "gi pi iu"}
            for bad in ({"K" * 41: "x"}, {"K": "x" * 121}, {f"K{i}": "x" for i in range(301)}):
                try:
                    system.put_abbreviations(system.AbbreviationsRequest(abbreviations=bad))
                    raise AssertionError("phải lỗi 400")
                except HTTPException as exc:
                    assert exc.status_code == 400, exc.detail
            assert system.get_abbreviations()["abbreviations"] == {"GPU": "gi pi iu"}  # lỗi không ghi đè file
            # Sửa tay vượt giới hạn: bỏ mục sai, giữ mục đúng, cắt ở 300 (không mất cả từ điển).
            big = {"OK": "ô kê", "K" * 41: "x", **{f"K{i}": "y" for i in range(400)}}
            (tmp / "abbreviations.json").write_text(json.dumps(big), encoding="utf-8")
            loaded = abbr_store._load_abbreviations()
            assert len(loaded) == 300 and loaded["OK"] == "ô kê" and "K" * 41 not in loaded
            # Không phải object JSON: sao lưu rồi mới trả {} (lần lưu sau không xóa được bản gốc).
            for bad in ("{hỏng", "[1, 2]"):
                (tmp / "abbreviations.json").write_text(bad, encoding="utf-8")
                assert abbr_store._load_abbreviations() == {}
                backups = list(tmp.glob("abbreviations.corrupt-*.json"))
                assert len(backups) == 1 and backups[0].read_text(encoding="utf-8") == bad, backups
                backups[0].unlink()
            # Lỗi đọc (OSError): TTS vẫn chạy với {}, GET báo lỗi để UI không lưu đè.
            (tmp / "abbreviations.json").mkdir()
            assert abbr_store._load_abbreviations(for_tts=True) == {}
            try:
                system.get_abbreviations()
                raise AssertionError("GET phải báo lỗi")
            except OSError:
                pass
            assert not list(tmp.glob("*.tmp"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class _StreamRequest:
    """Request giả gửi body theo khúc qua stream(), như Starlette khi upload video."""

    def __init__(self, body: bytes, headers: dict[str, str]) -> None:
        self._body = body
        self.headers = headers
        self.streamed = False

    async def stream(self) -> Any:
        self.streamed = True
        for i in range(0, len(self._body), 64 * 1024):
            yield self._body[i : i + 64 * 1024]


def _make_test_video(path: Path, with_audio: bool, duration_sec: float = 3.0) -> bool:
    """mp4 tổng hợp bằng ffmpeg lavfi (hình đen + sóng sin). Máy thiếu ffmpeg → False."""
    try:
        ffmpeg = polish.dsp._require_bin("ffmpeg")
    except RuntimeError:
        return False
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=black:s=64x64:d={duration_sec}"]
    if with_audio:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=220:duration={duration_sec}", "-c:a", "aac", "-shortest"]
    subprocess.run(cmd + ["-c:v", "mpeg4", "-pix_fmt", "yuv420p", str(path)], check=True, capture_output=True)
    return True


def _expect_http(coro: Any, code: int) -> None:
    try:
        _drive_coro(coro)
        raise AssertionError(f"phải lỗi {code}")
    except HTTPException as exc:
        assert exc.status_code == code, (exc.status_code, exc.detail)


@_inline_threadpool()
def test_upload_video() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="test_video_"))
    up = tmp / "uploads"
    up.mkdir()
    try:
        mp4, mute = tmp / "clip.mp4", tmp / "mute.mp4"
        if not (_make_test_video(mp4, True) and _make_test_video(mute, False)):
            print("[BO QUA] test_upload_video: máy chưa có ffmpeg")
            return
        with patch.object(polish, "UPLOADS_DIR", up):
            body = mp4.read_bytes()
            res = _drive_coro(polish.upload_audio(_StreamRequest(body, {"x-filename": "Clip%20TikTok.mp4", "content-length": str(len(body))})))
            assert res["from_video"] is True and res["file_id"].endswith("_Clip_TikTok.wav"), res
            assert [p.name for p in up.iterdir()] == [res["file_id"]], "video gốc phải bị xóa"
            with wave.open(str(up / res["file_id"]), "rb") as wf:
                dur = wf.getnframes() / wf.getframerate()
                assert wf.getnchannels() == 1 and wf.getframerate() == 24000 and 2.8 <= dur <= 3.2, (wf.getparams(), dur)
            (up / res["file_id"]).unlink()

            _expect_http(polish.upload_audio(_StreamRequest(mute.read_bytes(), {"x-filename": "mute.mp4"})), 400)
            big = _StreamRequest(b"x", {"x-filename": "big.mov", "content-length": str(600 * 1024 * 1024)})
            _expect_http(polish.upload_audio(big), 413)
            assert not big.streamed, "phải chặn 413 trước khi đọc body"
            with patch.object(video_input, "MAX_UPLOAD_BYTES", 100):  # không có Content-Length → chặn khi đang đọc
                _expect_http(polish.upload_audio(_StreamRequest(b"x" * 300, {"x-filename": "chunked.webm"})), 413)
            _expect_http(polish.upload_audio(_StreamRequest(b"", {"x-filename": "rong.mp4"})), 400)
            assert list(up.iterdir()) == [], f"còn rác: {list(up.iterdir())}"

            wav = _make_synthetic_voice_wav(tmp / "a.wav", duration_sec=1.0)
            res = _drive_coro(polish.upload_audio(_MockRequest(wav, {"x-filename": "a.wav"})))
            assert res["from_video"] is False and res["file_id"].endswith("_a.wav"), res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_mo_phong_video() -> None:
    """Đích "video" mở đúng cổng đang chạy; test không mở cửa sổ thật."""
    from starlette.requests import Request

    req = Request({"type": "http", "method": "POST", "path": "/api/open-pro-window", "root_path": "", "scheme": "http", "query_string": b"",
                   "headers": [(b"host", b"127.0.0.1:8799")], "server": ("127.0.0.1", 8799)})
    mo: list[Any] = []
    with patch.object(system.subprocess, "Popen", lambda cmd, *a, **k: mo.append(cmd)), patch.object(system.webbrowser, "open", mo.append):
        got = system.open_pro_window(system.OpenProWindowRequest(target="video"), req)
        assert got["url"] == "http://127.0.0.1:8799/video.html" and got["url"] in str(mo), (got, mo)
        assert system.open_pro_window(system.OpenProWindowRequest(target="claude"), req)["url"] == "https://claude.ai/"
        try:
            system.open_pro_window(system.OpenProWindowRequest(target="http://la.example"), req)
        except HTTPException as exc:
            assert exc.status_code == 400
        else:
            raise AssertionError("dich la phai bi chan")
    print("[OK] mo phong video dung cong")


def main() -> None:
    test_polish_batch_loi_khong_de_rac()
    test_tu_dien_viet_tat_luu_doc()
    test_upload_video()
    test_mo_phong_video()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
