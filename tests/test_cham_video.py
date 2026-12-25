"""Test cổng 4 sao (scripts/cham_video.py). AI giả, không gọi mạng."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import cham_video as cv  # noqa: E402

BAI = "[1. MỞ ĐẦU]\r\nHai mươi ba người vào phòng.\r\n\r\n  Có ai trùng sinh nhật không?  \r\n[KẾT]\r\nHỏi thử xem.\r\n"
CAU = "Hai mươi ba người vào phòng."


def _luot(*diem: int, luat: Any = (), muc: dict[str, str] = cv.LOI, loi: tuple[str, ...] = ()) -> cv.Luot:
    return {"diem": dict(zip(muc, diem)), "luat": None if luat is None else list(luat), "loi": list(loi)}


def _loi(diem: int = 4, cau: str = CAU, **them: Any) -> dict[str, Any]:
    return {"diem": {k: {"cau": cau, "diem": diem} for k in cv.LOI}, "khuyen": [], "loi": [], **them}


def _hinh(diem: int = 4, **them: Any) -> dict[str, Any]:
    return {"hinh": {k: diem for k in cv.HINH}, "loi": [], "luat": {"khuyen": [], "dung_hinh": []}, **them}


def test_gop() -> None:
    k = cv.gop([_luot(4, 4, 5, 3, 4), _luot(3, 4, 5, 4, 4), _luot(5, 4, 5, 4, 4)], cv.LOI)
    assert k["ket"] == "ĐẠT" and k["tb"] == 4.2 and list(k["diem"].values()) == [4, 4, 5, 4, 4], k
    # trung bình cao mà 1 mục dưới 3 vẫn trượt, và nói đúng mục nào
    k = cv.gop([_luot(5, 5, 5, 2, 5)] * 3, cv.LOI)
    assert k["ket"] == "CHƯA ĐẠT" and k["tb"] == 4.4 and k["vi_sao"] == ["Ý riêng 2 < 3"], k
    assert cv.gop([_luot(4, 4, 4, 4, 3)] * 3, cv.LOI)["ket"] == "CHƯA ĐẠT"  # 3,8
    # 2 lượt đủ: lấy điểm thấp hơn, không làm tròn lên
    k = cv.gop([_luot(4, 4, 4, 4, 4), None, _luot(3, 4, 5, 4, 4)], cv.LOI)
    assert k["ket"] == "CHƯA ĐẠT" and k["diem"]["mo_dau"] == 3 and k["so_luot"] == 2, k


def test_gop_khong_bao_gio_dat_khi_thieu() -> None:
    tot = _luot(5, 5, 5, 5, 5)
    thieu_muc, thieu_luat = _luot(5, 5, 5, 5), _luot(5, 5, 5, 5, 5, luat=None)
    for luot in ([None] * 3, [tot, None, None], [tot, thieu_muc, thieu_muc], [tot, thieu_luat, thieu_luat], []):
        k = cv.gop(luot, cv.LOI)
        assert k["ket"] == "CHƯA CHẤM ĐƯỢC" and k["tb"] is None and k["vi_sao"], (luot, k)


def test_gop_luat() -> None:
    tot, pham = _luot(5, 5, 5, 5, 5), _luot(5, 5, 5, 5, 5, luat=["khuyên như chuyên gia: «x»"])
    k = cv.gop([tot, tot, pham], cv.LOI)
    assert k["ket"] == "ĐẠT" and k["luat"], "1 lần nêu thì chỉ in ra để xem lại"
    # lượt thiếu điểm mà nêu luật thì vẫn đếm
    k = cv.gop([tot, pham, _luot(5, 5, luat=["khuyên như chuyên gia: «x»"])], cv.LOI)
    assert k["ket"] == "CHƯA ĐẠT" and k["vi_sao"] == ["dính luật kiếm tiền"] and len(k["luat"]) == 2, k
    k = cv.gop([tot, pham, pham], cv.LOI)
    assert k["ket"] == "CHƯA ĐẠT" and k["vi_sao"] == ["dính luật kiếm tiền"], k


def test_doc_loi() -> None:
    bai = cv.bo_ten_doan(BAI)
    assert bai == "Hai mươi ba người vào phòng.\nCó ai trùng sinh nhật không?\nHỏi thử xem.", repr(bai)
    got = cv.doc_loi(_loi(4, cau="«hai mươi ba người, VÀO phòng»", loi=[{"cau": "a", "gi": "b", "sua": "c"}, {"cau": "a"}, 5]), bai)
    assert set(got["diem"].values()) == {4} and len(got["diem"]) == 5 and got["luat"] == [] and got["loi"] == ["«a»: b → c"], got
    # câu bằng chứng bịa, rỗng, thiếu, chỉ dấu chấm → bỏ điểm
    for cau in ("Câu này không có trong bài.", "", "...", None):
        assert cv.doc_loi(_loi(5, cau=cau), bai)["diem"] == {}, cau
    assert cv.doc_loi(_loi(5, cau="ba người vào ph"), bai)["diem"] == {}, "phải khớp trọn tiếng"
    for diem in (0, 6, 4.5, "4", True, None):
        assert cv.doc_loi(_loi(diem), bai)["diem"] == {}, diem
    for hong in (None, [], "x", {"diem": []}, {"diem": {"mo_dau": 4}}):
        got = cv.doc_loi(hong, bai)
        assert got["diem"] == {} and got["luat"] is None, hong
    assert cv.doc_loi(_loi(khuyen=[{"cau": "Hãy mua vàng"}]), bai)["luat"] == ["khuyên như chuyên gia: «Hãy mua vàng»"]
    assert cv.doc_loi(_loi(khuyen=[{"x": 1}, " "]), bai)["luat"] is None, "đọc không ra thì không phải là «không dính»"
    # chữ dấu rời (NFD) và thẻ đọc không được làm mất điểm oan
    roi = cv.bo_ten_doan(unicodedata.normalize("NFD", "Bạn chọn cửa số một <short pause> rồi đổi."))
    assert roi == "Bạn chọn cửa số một rồi đổi.", ascii(roi)
    assert len(cv.doc_loi(_loi(4, cau=unicodedata.normalize("NFD", roi)), roi)["diem"]) == 5
    assert cv.doc_loi(_loi(khuyen=["Hãy mua vàng", " ", 3]), bai)["luat"] == ["khuyên như chuyên gia: «Hãy mua vàng»"]


def test_doc_hinh() -> None:
    got = cv.doc_hinh(_hinh(loi=[{"giay": 3, "muc": "nặng", "gi": "trống", "sua": "thêm hình"}, {"giay": 99, "gi": "mờ", "sua": "đậm"}]), 10)
    assert len(got["diem"]) == 5 and got["luat"] == [] and got["loi"] == ["giây 3: trống → thêm hình", "mờ → đậm"], got
    got = cv.doc_hinh(_hinh(luat={"khuyen": [{"giay": 1, "cau": "Hãy mua"}], "dung_hinh": [{"tu": 2, "den": 9}]}), 10)
    assert got["luat"] == ["khuyên như chuyên gia: «Hãy mua»", "hình đứng im giây 2–9"], got
    for luat in (None, {}, {"khuyen": []}, {"dung_hinh": []}):
        assert cv.doc_hinh(_hinh(luat=luat), 10)["luat"] is None, luat


def _chay(kieu: str, files: list[Path], ask: Any, **gia: Any) -> tuple[int, str]:
    out, err = (io.TextIOWrapper(io.BytesIO(), encoding="utf-8") for _ in range(2))  # main() đổi bảng mã nên cần luồng thật
    with contextlib.ExitStack() as st:
        st.enter_context(patch.object(cv.agy_cli, "find_agy", return_value="agy-gia"))
        st.enter_context(patch.object(cv.motion_review, "_ask", ask))
        for ten, ham in gia.items():
            noi = cv.dsp if ten == "probe_audio_info" else cv.motion_review
            st.enter_context(patch.object(noi, ten, ham))
        st.enter_context(contextlib.redirect_stdout(out))
        st.enter_context(contextlib.redirect_stderr(err))
        ma = cv.main([kieu, *map(str, files)])
    out.flush()
    return ma, out.buffer.getvalue().decode("utf-8")  # type: ignore[attr-defined]


def test_chay_loi() -> None:
    goi: list[Path] = []

    def ask(_agy: str, _lenh: str, cho: Path, giay: float = 0) -> dict[str, Any]:
        # rào chỉ kín khi thư mục của MỌI lượt đã có trước lượt đầu tiên
        assert len([d for d in cho.parent.iterdir() if d.is_dir()]) == 6, "tạo thư mục trễ thì rào hở"
        chu = (cho / "loi.txt").read_text(encoding="utf-8")
        assert "[" not in chu
        goi.append(cho)
        return _loi(5 if "TỐT" in chu else 2, cau=chu.splitlines()[0])

    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "xau.txt", Path(tmp) / "tot.txt"
        a.write_text(BAI, encoding="utf-8-sig")
        b.write_text("[X]\nBài TỐT nhất.\nHết.", encoding="utf-8")
        ma, out = _chay("loi", [a, b], ask)
        assert ma == 0 and len(goi) == 6 and out.index("tot.txt: ĐẠT") < out.index("xau.txt: CHƯA ĐẠT"), out
        assert not goi[0].parent.exists(), "phải dọn thư mục tạm"
        ma, _ = _chay("loi", [a], lambda *_: _loi(2))
        assert ma == 1

        def hong(*_: Any) -> Any:
            raise RuntimeError("quá 60 giây chưa xong")

        ma, out = _chay("loi", [a], hong)
        assert ma == 2 and "CHƯA CHẤM ĐƯỢC" in out and "quá 60 giây chưa xong" in out, out
        # bài rỗng, chỉ có tên đoạn, file không có → dừng trước khi gọi AI
        rong = Path(tmp) / "rong.txt"
        rong.write_text("[1]\n\n[2]\n", encoding="utf-8")
        la = Path(tmp) / "la.txt"
        la.write_bytes("Người lạ".encode("utf-16"))
        for f in (rong, la, Path(tmp) / "khong-co.txt"):
            try:
                _chay("loi", [f], hong)
            except SystemExit as e:
                assert e.code == 2
            else:
                raise AssertionError(f"{f.name} phải bị chặn")


def test_chay_video() -> None:
    def ask(_agy: str, _lenh: str, cho: Path, giay: float = 0) -> dict[str, Any]:
        assert (cho / "video.mp4").read_bytes() == b"nho" and giay == 12
        return _hinh(4)

    def nho(_v: Path, ra: Path, _giay: float) -> None:
        ra.write_bytes(b"nho")

    def loi(cau: str) -> Any:
        def ham(*_: Any) -> Any:
            raise RuntimeError(cau)
        return ham

    dai = {"probe_audio_info": lambda _f: {"duration_sec": 12}}
    nghe = {"diffs": [{"sec": 5, "want": "ba", "got": "bà", "before": ""}], "heard": "x"}
    with tempfile.TemporaryDirectory() as tmp:
        v = Path(tmp) / "a.mp4"
        v.write_bytes(b"goc")
        ma, out = _chay("video", [v], ask, shrink=nho, _hear=lambda *_: nghe, **dai)
        assert ma == 0 and "nghe lại: giây 5: phải là «ba», nghe thành «bà»" in out, out
        ma, out = _chay("video", [v], ask, shrink=nho, _hear=loi("video này không có phụ đề"), **dai)
        assert ma == 2 and "chưa so được lời" in out and "không có phụ đề" in out, out
        ma, out = _chay("video", [v], ask, shrink=loi("video quá nặng"), _hear=lambda *_: nghe, **dai)
        assert ma == 2 and "video quá nặng" in out, out

        # 1 file hỏng không kéo file kia theo; file quá dài không được gửi đi
        x = Path(tmp) / "hong.mp4"
        x.write_bytes(b"do")

        def do(f: Path) -> dict[str, float]:
            if f == x:
                raise RuntimeError("ffprobe không đọc được")
            return {"duration_sec": 12}

        ma, out = _chay("video", [x, v], ask, shrink=nho, _hear=lambda *_: nghe, probe_audio_info=do)
        assert ma == 0 and "a.mp4: ĐẠT" in out and "hong.mp4: CHƯA CHẤM ĐƯỢC" in out and "ffprobe không đọc được" in out, out
        cam = loi("không được gọi")
        ma, out = _chay("video", [v], cam, shrink=cam, _hear=cam, probe_audio_info=lambda _f: {"duration_sec": 1500})
        assert ma == 2 and "dài quá 15 phút" in out and "không được gọi" not in out, out


def test_lenh_va_mau() -> None:
    """Thêm tiêu chí mà quên sửa câu lệnh thì AI không bao giờ trả đủ mục."""
    for ten, muc in (("cham_loi.txt", cv.LOI), ("cham_hinh.txt", cv.HINH)):
        chu = (cv.PROMPTS / ten).read_text(encoding="utf-8")
        for k in muc:
            assert f"- {k}:" in chu and f'"{k}":' in chu, (ten, k)
    assert json.dumps(_hinh())  # mẫu dùng trong test là JSON thật
    for ten in ("do", "vua", "hay"):
        assert cv.bo_ten_doan((ROOT / "tests" / "mau_cham" / f"{ten}.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
