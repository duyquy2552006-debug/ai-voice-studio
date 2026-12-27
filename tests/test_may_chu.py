"""Lỗi phía máy chủ đã soát 27/12/2026 (docs/specs/loi_toan_app.md mục 2): BOM, tên file dài, «đang bận»,
tiếng Google, khóa dự án giữa 2 chương trình, PYTHONUTF8, pr.py chạy thử app. Không gọi mạng."""

from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import httpx  # noqa: E402

import pr  # noqa: E402
import tts_engine  # noqa: E402
from routes import abbr_store, common, motion_export, motion_read, motion_store, system  # noqa: E402
from test_motion_read import _cai, _doc, _files, _loi, _ok, _sandbox, _wav24  # noqa: E402

BOM = b"\xef\xbb\xbf"


def test_json_co_bom() -> None:
    with tempfile.TemporaryDirectory(prefix="avs_bom_") as td:
        tmp = Path(td)
        with patch.object(abbr_store, "ABBR_FILE", tmp / "viet_tat.json"), \
                patch.object(motion_store, "MOTION_DIR", tmp / "motion"):
            abbr_store.ABBR_FILE.write_bytes(BOM + json.dumps({"GPU": "gi pi iu"}).encode())
            assert abbr_store._load_abbreviations() == {"GPU": "gi pi iu"}
            assert abbr_store.ABBR_FILE.is_file() and not list(tmp.glob("*corrupt*")), "tu dien bi coi la hong"
            pid = motion_store.create_project(motion_store.ProjectIn(title="Sửa tay"))["id"]
            f = tmp / "motion" / pid / "project.json"
            f.write_bytes(BOM + f.read_bytes())
            assert [p["id"] for p in motion_store.list_projects()] == [pid]
            assert motion_store.load_project(pid)["title"] == "Sửa tay"
    print("[OK] JSON co BOM: tu dien va du an van doc duoc")


def test_ten_file_dai() -> None:
    ten = common._safe_filename("a" * 250 + ".wav")
    assert ten == "a" * 100 + ".wav", ten
    assert common._safe_filename("b" * 300).startswith("b") and len(common._safe_filename("b" * 300)) == 100
    assert len(common._safe_filename("x." + "y" * 300)) <= 120
    assert common._safe_filename("bai noi.mp3") == "bai_noi.mp3"
    # Bắt đầu bằng dấu chấm, không có đuôi, chỉ có dấu chấm: vẫn ra tên dùng được.
    for vao, ra in ((".mp3", "audio.mp3"), ("...wav", "audio.wav"), (".bai.m4a", "bai.m4a"), ("ghi_am", "ghi_am"),
                    ("..", "audio.wav"), (".", "audio.wav"), ("", "audio.wav"), ("ten.", "ten"), ("%2E%2E%2Fx", "x")):
        assert common._safe_filename(vao) == ra, (vao, common._safe_filename(vao))
    with tempfile.TemporaryDirectory(prefix="avs_ten_") as td:
        (Path(td) / f"0123456789_{ten}").write_bytes(b"x")  # tên đã cắt thì ghi được ra đĩa
    print("[OK] ten file dai: cat con 100 ky tu, giu duoi")


def test_health_bao_ban() -> None:
    health = system.health()
    assert health["busy"] is False and {"ok", "ffmpeg", "ffprobe", "rubberband", "dsp_mode",
                                         "temp_files_count", "temp_size_mb"} <= set(health)
    motion_read._BUSY.add("p")
    try:
        assert system.health()["busy"] is True, "dang doc giong tra phi"
    finally:
        motion_read._BUSY.discard("p")
    motion_export._JOINING.add("p")
    try:
        assert system.health()["busy"] is True, "dang ghep video"
    finally:
        motion_export._JOINING.discard("p")
    with tempfile.TemporaryDirectory(prefix="avs_ban_") as td:
        part = Path(td) / "_tmp-x.h264"
        part.write_bytes(b"x")
        motion_export._JOBS[("p", "j")] = motion_export._Job(part, "h264")
        try:
            assert system.health()["busy"] is True, "dang nhan khuc hinh"
            cu = time.time() - 3600
            __import__("os").utime(part, (cu, cu))
            assert system.health()["busy"] is False, "tab dong ngang: khong ban mai"
            part.unlink()
            assert system.health()["busy"] is False
        finally:
            motion_export._JOBS.clear()
    print("[OK] health bao ban khi doc giong / xuat video, tu nha")


def test_qua_gio_nhac_tien() -> None:
    thay: list[float] = []
    that = httpx.AsyncClient.__init__

    def _init(self: Any, *a: Any, **kw: Any) -> None:
        thay.append(kw.get("timeout"))
        that(self, *a, **kw)

    with _sandbox() as (google, pid, tmp):
        _cai()
        with patch.object(httpx.AsyncClient, "__init__", _init):
            _doc(pid, [["Xin chào"]])
        assert thay == [180.0], thay
        for loi in (httpx.ReadTimeout("x"), httpx.ReadError("x"), httpx.RemoteProtocolError("x")):
            google.reply = lambda: loi
            google.calls.clear()
            detail = _loi(lambda: _doc(pid, [["Câu khác"]])).detail
            assert "tính tiền" in detail, (type(loi).__name__, detail)
            assert len(google.calls) == 1, f"tu gui lai {len(google.calls)} lan: tra tien 2 lan"
        for loi in (httpx.ConnectError("x"), httpx.ConnectTimeout("x")):  # chưa gửi được gì
            google.reply = lambda: loi
            detail = _loi(lambda: _doc(pid, [["Câu khác"]])).detail
            assert "mạng" in detail and "tính tiền" not in detail, (type(loi).__name__, detail)
        # Hàm lõi để mặc định (tự thử lại 3 lần) cũng không được gửi lại khi Google có thể đã nhận và tính tiền.
        for loi in (httpx.ReadTimeout("x"), httpx.WriteTimeout("x"), httpx.ReadError("x"), httpx.WriteError("x"),
                    httpx.RemoteProtocolError("x")):
            google.reply = lambda: loi
            google.calls.clear()
            try:
                asyncio.run(tts_engine._synthesize_gemini_chunks(["xin chào"], "voice_x", "k", "lite", "s", tmp))
            except RuntimeError:
                pass
            assert len(google.calls) == 1, (type(loi).__name__, len(google.calls))
    print("[OK] cho Google 180 giay; qua gio / dut giua chung thi nhac co the da bi tinh tien")


def test_nhieu_khuc_tieng() -> None:
    khuc = {"type": "audio", "data": base64.b64encode(_wav24()).decode("ascii")}
    for steps in ([{"type": "model_output", "content": [khuc, khuc]}],
                  [{"type": "model_output", "content": [khuc]}] * 2):
        with _sandbox() as (google, pid, tmp):
            _cai()
            google.reply = lambda: httpx.Response(200, json={"steps": steps})
            exc = _loi(lambda: _doc(pid, [["Xin chào"]]))
            assert exc.status_code == 502 and "nhiều khúc" in exc.detail, exc.detail
            assert len(google.calls) == 1 and _files(tmp) == []
    print("[OK] Google tra nhieu khuc tieng: bao loi ro, khong doan")


_GIU = """
import sys, time
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from routes.khoa_du_an import khoa_du_an
with khoa_du_an(Path(sys.argv[2])):
    print("giu", flush=True)
    time.sleep(60)
"""


def test_khoa_giua_hai_chuong_trinh() -> None:
    """scripts/tap/doc.py chạy máy chủ riêng: cùng dự án thì bên sau không được mua nữa; bên kia chết thì khóa tự nhả."""
    with _sandbox() as (google, pid, tmp):
        _cai()
        khac = subprocess.Popen([sys.executable, "-c", _GIU, str(ROOT), str(tmp / "motion" / pid)],
                                stdout=subprocess.PIPE, text=True)
        try:
            assert khac.stdout.readline().strip() == "giu"
            exc = _loi(lambda: _doc(pid, [["Xin chào"]]))
            assert exc.status_code == 409 and google.calls == [], (exc.status_code, exc.detail)
            assert not motion_read._BUSY
        finally:
            khac.kill()  # chính tiến trình test vừa mở
            khac.wait(20)
            khac.stdout.close()
        _doc(pid, [["Xin chào"]])
        assert len(google.calls) == 1
        _doc(pid, [["Xin chào"]])  # đọc xong là nhả
        assert len(google.calls) == 2
        google.reply = lambda: httpx.Response(500, text="x")
        _loi(lambda: _doc(pid, [["Lỗi"]]))
        google.reply = _ok
        _doc(pid, [["Lỗi"]])  # lỗi cũng phải nhả
    print("[OK] khoa du an giua 2 chuong trinh: khong mua trung, tu nha")


def test_cach_chay_bat_utf8() -> None:
    for ten, mau in (("chay_voice_studio.bat", 'set "PYTHONUTF8=1"'), ("chay_voice_studio.sh", "export PYTHONUTF8=1"),
                     ("vscode-voice-studio/extension.js", 'PYTHONUTF8 = "1"')):
        assert mau in (ROOT / ten).read_text(encoding="utf-8"), ten
    for ten in ("chay_voice_studio.bat", "chay_voice_studio.sh"):
        text = (ROOT / ten).read_text(encoding="utf-8")
        assert "/api/health" in text and "busy" in text, f"{ten} phai hoi may chu co dang ban khong"
        assert text.index("/api/health") < text.index("Stop-Process" if ten.endswith("bat") else "pkill"), ten
    print("[OK] .bat/.sh/extension bat PYTHONUTF8; .bat/.sh hoi «dang ban» truoc khi tat")


def test_pr_chay_thu_app() -> None:
    for f in ("static/app.js", "routes/system.py", "routes/motion_read.py", "routes/common.py", "server.py",
              "vi_text.py", "tts_engine.py", "dsp.py", "agy_cli.py"):
        assert pr.can_smoke([f]), f
    for f in ("docs/a.md", "tests/test_x.py", "scripts/pr.py", "README.md"):
        assert not pr.can_smoke([f]), f
    print("[OK] pr.py bat chay thu app khi doi may chu")


if __name__ == "__main__":
    loi = 0
    with contextlib.suppress(AttributeError):
        sys.stdout.reconfigure(errors="replace")
    for ten, ham in list(globals().items()):
        if ten.startswith("test_") and callable(ham):
            try:
                ham()
            except Exception as exc:  # chạy hết để thấy mọi lỗi 1 lần
                loi += 1
                print(f"[LOI] {ten}: {type(exc).__name__}: {str(exc)[:300]}")
    if loi:
        sys.exit(1)
    print("ALL TESTS PASSED")
