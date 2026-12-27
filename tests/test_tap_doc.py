"""Test lệnh đọc giọng cho tập (scripts/tap/doc.py). Google giả, mọi dữ liệu ở thư mục tạm; phần cần Edge tự bỏ qua khi máy không có."""

from __future__ import annotations

import asyncio
import contextlib
import io
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "scripts" / "tap")]

import chung  # noqa: E402
import doc  # noqa: E402
import httpx  # noqa: E402
import tieng  # noqa: E402
import tts_engine  # noqa: E402
import uvicorn  # noqa: E402
from fastapi import HTTPException  # noqa: E402
from edge_cdp import tim_edge  # noqa: E402
from routes import motion_read, motion_store  # noqa: E402
from test_motion_read import _cai, _ok, _sandbox  # noqa: E402

NGU = asyncio.sleep  # _sandbox bỏ mọi quãng chờ, mà máy chủ thật cần chờ để nhường lượt
LOI = [["K1", "Nó tên Ngơ."], ["K2", "Nó gõ: «Ê, khỏe không?»"], ["K3", "Hết chuyện rồi nha."]]
LUOT = [{"cau": ["K1", "K2"], "kieu": "hai"}, {"cau": ["K3"]}]


def _tap(**them: Any) -> dict[str, Any]:
    return chung.kiem_tap({"ten": "thu", "loi": LOI, "luot": LUOT, **them})


def test_phan_tinh() -> None:
    assert doc.kich_ban(LOI[:1]) == "**Câu K1**\nNó tên Ngơ.\n"
    assert doc.bang_lo(_tap()) == [{"lo": 0, "kieu": "hai"}, {"lo": 0, "kieu": "hai"}, {"lo": 1, "kieu": "nen"}]
    assert doc.bang_lo(_tap(luot=[])) is None, "không khai lượt thì để phòng video tự chia"
    assert [doc.gia_nut(s) for s in ("🔊 Đọc bằng giọng của tôi (≈ 1.370đ)", "🔊 Đọc bằng giọng của tôi")] == [1370, 0]
    try:
        doc.gia_nut("Đọc (≈ miễn phí)")
    except chung.Loi:
        return
    raise AssertionError("không đọc được giá thì phải dừng, không được coi là 0đ")


@contextlib.contextmanager
def _phong() -> Iterator[str]:
    """Phòng video thật, chạy trong chính tiến trình này để dùng chung Google giả và thư mục tạm."""
    import server
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        cong = s.getsockname()[1]
    may = uvicorn.Server(uvicorn.Config(server.app, host="127.0.0.1", port=cong, log_level="error"))
    luong = threading.Thread(target=may.run, daemon=True)
    luong.start()
    try:
        han = time.monotonic() + 20
        while not may.started:
            assert time.monotonic() < han, "phòng video không khởi động"
            time.sleep(.05)
        yield f"http://127.0.0.1:{cong}"
    finally:
        may.should_exit = True
        luong.join(10)


def _chay(noi: Path, d: dict[str, Any], goc: str, tran: int, bam: bool) -> tuple[int, str]:
    ra = io.StringIO()
    with contextlib.redirect_stdout(ra):
        ma = doc.doc(noi, d, goc, tran, bam)
    return ma, ra.getvalue()


def _hong(ham: Any, *a: Any) -> str:
    try:
        ham(*a)
    except chung.Loi as exc:
        return str(exc)
    raise AssertionError("phải báo lỗi")


def test_cho_lau_hon_google() -> None:
    assert doc.CHO_MOI_LUOT >= getattr(tts_engine, "CHO_GOOGLE_SEC", 180) + 30, "tắt máy chủ giữa lúc Google còn đọc là mất tiền"


def test_doc_that_voi_google_gia() -> None:
    """Xem giá 0đ → quá trần không bấm → mua, lượt 2 hỏng → chạy lại chỉ mua phần thiếu → đủ thì không mua → sửa lời chỉ mua câu sửa."""
    if not tim_edge():
        print("BO QUA: máy không có Edge")
        return
    with _sandbox() as (google, _, tmp), patch.object(asyncio, "sleep", NGU), _phong() as goc:
        _cai()
        noi, d = tmp / "thu", _tap()
        noi.mkdir()
        loi = lambda: [c["json"]["input"][0]["content"][0]["text"] for c in google.calls]  # noqa: E731
        dan = lambda: [c["json"]["input"][0]["content"][0]["annotations"][0]["style"] for c in google.calls]  # noqa: E731

        ma, ra = _chay(noi, d, goc, 1000, False)
        assert ma == 0 and "chưa bấm" in ra and not google.calls, ra
        ma, ra = _chay(noi, d, goc, 1, True)
        assert ma == 1 and "KHÔNG BẤM" in ra and not google.calls, ra
        assert not (noi / "du_an.txt").exists() and len(motion_store.list_projects()) == 1, "chỉ xem giá thì không tạo, không ghi gì"

        google.reply = lambda: _ok() if len(google.calls) == 1 else httpx.Response(503, text="bận")
        ma, ra = _chay(noi, d, goc, 1000, True)
        assert ma == 1 and "CÒN THIẾU" in ra and len(google.calls) == 2, ra
        du_an = (noi / "du_an.txt").read_text(encoding="utf-8")
        assert len(motion_store.list_projects()) == 2 and motion_store.load_project(du_an)["title"] == "Tập thu, máy đọc" and motion_store.load_project(du_an)["aspect"] == "9:16"
        assert "Ngơ" in loi()[0] and "khỏe" in loi()[0] and "Hết chuyện" in loi()[1], loi()
        assert dan() == [motion_read.KIEU["hai"], motion_read.KIEU["nen"]], "mỗi lượt đúng kiểu dặn của nó"

        google.calls.clear()
        google.reply = _ok
        ma, ra = _chay(noi, d, goc, 1000, True)
        assert ma == 0 and "ĐỦ GIỌNG" in ra and len(loi()) == 1 and "Hết chuyện" in loi()[0], (ra, loi())
        ma, ra = _chay(noi, d, goc, 1000, True)
        assert ma == 0 and "không mua gì" in ra and len(google.calls) == 1, ra

        google.calls.clear()
        d["loi"] = [LOI[0], ["K2", "Nó gõ: «Dạo này sao rồi?»"], LOI[2]]
        cu = (motion_store.project_dir(du_an) / "project.json").read_bytes()
        ma, ra = _chay(noi, d, goc, 1000, False)
        assert ma == 0 and "chưa bấm" in ra and (motion_store.project_dir(du_an) / "project.json").read_bytes() == cu, "xem giá lời mới không được đè lời cũ"
        ma, ra = _chay(noi, d, goc, 1000, True)
        assert ma == 0 and len(loi()) == 1 and "Dạo này" in loi()[0] and "Ngơ" not in loi()[0], (ra, loi())
        assert (noi / "du_an.txt").read_text(encoding="utf-8") == du_an, "chạy lại vẫn đúng dự án cũ"
        ma, ra = _chay(noi, _tap(), goc, 1000, True)
        assert ma == 0 and "không mua gì" in ra and len(google.calls) == 1, "viết lại lời cũ thì dùng lại giọng cũ"

        # Xóa câu, đổi thứ tự: không mua gì nhưng dự án phải lưu lời mới, tieng.py đọc ở đó.
        ma, ra = _chay(noi, _tap(loi=[LOI[2], LOI[0]], luot=[]), goc, 1000, True)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
            nhip = tieng.doc_du_an(du_an, Path(tam))[1]
        assert ma == 0 and "không mua gì" in ra and [n["chu"][0][0] for n in nhip] == ["Hết", "Nó"] and all(n["co"] and not n["cu"] for n in nhip), (ra, nhip)

        # Tập khác trỏ vào cùng dự án: xem giá được, không được mua hay ghi vào đó.
        google.calls.clear()
        khac = tmp / "tap-khac"
        khac.mkdir()
        (khac / "du_an.txt").write_text(du_an, encoding="utf-8")
        cu = (motion_store.project_dir(du_an) / "project.json").read_bytes()
        d2 = _tap(loi=[["K1", "Lời của tập khác."]], luot=[])
        assert _chay(khac, d2, goc, 1000, False)[0] == 0
        try:
            _chay(khac, d2, goc, 1000, True)
        except chung.Loi as exc:
            assert "«thu»" in str(exc) and "du_an.txt" in str(exc), exc
        else:
            raise AssertionError("tập sau không được đè lời tập trước")
        assert not google.calls and (motion_store.project_dir(du_an) / "project.json").read_bytes() == cu
        # Dự án cũ chưa ghi tên tập mà 2 tập cùng trỏ vào: không đoán là của ai.
        (motion_store.project_dir(du_an) / "tap.txt").unlink()
        for x in (noi, khac):
            assert "tap-khac" in _hong(doc.giu_du_an, noi, du_an) and "thu" in _hong(doc.giu_du_an, khac, du_an)
        (khac / "du_an.txt").unlink()
        doc.giu_du_an(noi, du_an)
        # Đổi tên thư mục tập: tên cũ không còn trỏ vào dự án thì tên mới nhận, khỏi mua lại cả bài.
        (motion_store.project_dir(du_an) / "tap.txt").write_text("ten-cu-da-doi", encoding="utf-8")
        doc.giu_du_an(noi, du_an)
        assert (motion_store.project_dir(du_an) / "tap.txt").read_text(encoding="utf-8") == "thu"

        # Trang còn đang lưu (nút bị khóa) thì chờ mở khóa mới bấm, không bấm hụt rồi báo «còn thiếu».
        google.calls.clear()
        that_mo = doc._luu_du_an

        def mo_ma_con_ban(e: Any, *a: Any) -> str:
            ma_ = that_mo(e, *a)
            e.js("""(() => { const n = document.getElementById("moDocHet"); n.disabled = true; setTimeout(() => { n.disabled = false; }, 2500); })(); 0""")
            return ma_

        with patch.object(doc, "_luu_du_an", mo_ma_con_ban):
            ma, ra = _chay(noi, _tap(loi=[["K1", "Câu này mua lúc trang còn bận."]], luot=[]), goc, 1000, True)
        assert ma == 0 and "ĐỦ GIỌNG" in ra and len(google.calls) == 1, (ra, loi())

        # Mua xong mà lưu hỏng 1 lần: bấm thử lại, không mua lượt đó lần nữa.
        google.calls.clear()
        that, hong = motion_store.save_project, []

        def luu(*a: Any) -> Any:
            if google.calls and not hong:
                hong.append(1)
                raise HTTPException(status_code=500, detail="đĩa đầy")
            return that(*a)

        with patch.object(motion_store, "save_project", luu):
            ma, ra = _chay(noi, _tap(loi=[["K1", "Một câu hoàn toàn khác hẳn."]], luot=[]), goc, 1000, True)
        assert hong and ma == 0 and "ĐỦ GIỌNG" in ra and "đĩa đầy" in ra and len(google.calls) == 1, ra
        with patch.object(motion_store, "save_project", lambda *a: that(*a) if len(google.calls) < 2 else (_ for _ in ()).throw(HTTPException(status_code=500, detail="đĩa đầy"))):
            try:
                _chay(noi, _tap(loi=[["K1", "Lại thêm lời mới toanh nữa nè."]], luot=[]), goc, 1000, True)
            except chung.Loi as exc:
                assert "đã mua" in str(exc) and len(google.calls) == 2, exc
            else:
                raise AssertionError("lưu hỏng mãi thì phải báo tiếng đã mua nằm ở đâu")

        try:
            doc.doc(noi, _tap(giong=[{"du_an": "du-an-khac", "cau": ["K1", "K2", "K3"]}]), goc, 1000, True)
        except chung.Loi as exc:
            assert "giong" in str(exc) and len(google.calls) == 2, exc
        else:
            raise AssertionError("tập lấy giọng từ dự án khác thì không được mua vào dự án này")

        google.calls.clear()
        try:
            _chay(noi, _tap(loi=[["K1", "[sơ đồ] Học -> Thi"]], luot=[]), goc, 1000, True)
        except chung.Loi as exc:
            assert "K1" in str(exc) or "cảnh" in str(exc), exc
        else:
            raise AssertionError("lời mang ký hiệu dựng cảnh phải bị chặn trước khi mua")
        assert not google.calls


def test_trang_ban_thi_khong_dung_vao_du_an_khac() -> None:
    """Trang bận mãi hoặc đang mở dự án khác: dừng, không đưa lời vào, không bấm Lưu."""
    class Trang:
        def __init__(self) -> None:
            self.lenh: list[str] = []

        def cho(self, dk: str, _giay: float) -> bool:
            return "option" in dk

        def js(self, x: str) -> Any:
            self.lenh.append(x)
            return "du-an-khac"

    with tempfile.TemporaryDirectory() as tmp, patch.object(doc, "js", lambda e, x: e.js(x)), patch.object(doc.time, "sleep", lambda _s: None):
        noi = Path(tmp) / "thu"
        noi.mkdir()
        e = Trang()
        assert "bận" in _hong(doc._mo_du_an, e, noi, "lời tập")
        assert not any("lời tập" in x for x in e.lenh), "chưa mở đúng dự án thì không đưa lời vào"
        e = Trang()
        assert "du-an-khac" in _hong(doc._luu_du_an, e, noi, "lời tập", "")
        assert not any("moSave" in x for x in e.lenh) and not (noi / "du_an.txt").exists()


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
