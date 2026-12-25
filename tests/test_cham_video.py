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


MUC = cv.cac_muc(cv.LOI)  # 4 nền + 4 hồn + 1 hài


def _luot(*diem: int, luat: Any = (), loi: tuple[str, ...] = ()) -> cv.Luot:
    return {"diem": dict(zip(MUC, diem)), "luat": None if luat is None else list(luat), "loi": list(loi)}


def _loi(diem: Any = 4, cau: Any = CAU, **them: Any) -> dict[str, Any]:
    return {"diem": {k: {"cau": cau, "diem": diem} for k in MUC}, "co": [], "loi": [], **them}


def _hinh(diem: int = 4, **them: Any) -> dict[str, Any]:
    return {"hinh": {k: diem for k in cv.HINH["Nền"]}, "hon": {k: {"giay": 3, "diem": diem} for k in cv.HINH["Hồn"]},
            "loi": [], "luat": {"khuyen": [], "dung_hinh": []}, "co": [], **them}


def test_gop() -> None:
    k = cv.gop([_luot(4, 4, 5, 3, 4, 4, 4, 4, 1), _luot(4, 4, 5, 4, 4, 4, 5, 4, 1), _luot(5, 4, 5, 4, 4, 3, 4, 4, 2)], cv.LOI)
    assert k["ket"] == "ĐẠT" and k["tb"] == {"Nền": 4.25, "Hồn": 4, "Hài": 1}, k  # hài thấp chỉ in ra, không đánh trượt
    # nền rất cao không che được bài khô, và ngược lại
    k = cv.gop([_luot(5, 5, 5, 5, 3, 3, 3, 3, 5)] * 3, cv.LOI)
    assert k["ket"] == "CHƯA ĐẠT" and k["vi_sao"] == ["nhóm hồn 3 < 4"], k
    assert cv.gop([_luot(4, 4, 4, 3, 5, 5, 5, 5, 5)] * 3, cv.LOI)["vi_sao"] == ["nhóm nền 3.75 < 4"]
    # trung bình cao mà 1 mục dưới 3 vẫn trượt, và nói đúng mục nào
    k = cv.gop([_luot(5, 5, 5, 2, 5, 5, 5, 5, 5)] * 3, cv.LOI)
    assert k["ket"] == "CHƯA ĐẠT" and k["vi_sao"] == ["Ý riêng 2 < 3"], k
    # 2 lượt đủ: lấy điểm thấp hơn, không làm tròn lên
    k = cv.gop([_luot(*[4] * 9), None, _luot(3, 4, 5, 4, 4, 4, 4, 4, 4)], cv.LOI)
    assert k["ket"] == "CHƯA ĐẠT" and k["diem"]["mo_dau"] == 3 and k["so_luot"] == 2, k


def test_hai_chi_bao() -> None:
    """Hài thiếu ở vài lượt hay mọi lượt đều không được chặn kết luận."""
    thieu = _luot(*[5] * 8)
    k = cv.gop([thieu, thieu, _luot(*[5] * 8, 2)], cv.LOI)
    assert k["ket"] == "ĐẠT" and k["tb"]["Hài"] == 2, k
    k = cv.gop([thieu] * 3, cv.LOI)
    assert k["ket"] == "ĐẠT" and "Hài" not in k["tb"], k
    with contextlib.redirect_stdout(io.StringIO()) as ra:
        cv.in_ket("x", k, cv.LOI)
    assert "Hồn 5/5" in ra.getvalue() and "chỉ báo" not in ra.getvalue()


def test_gop_khong_bao_gio_dat_khi_thieu() -> None:
    tot = _luot(*[5] * 9)
    thieu_muc, thieu_co = _luot(*[5] * 7), _luot(*[5] * 9, luat=None)
    for luot in ([None] * 3, [tot, None, None], [tot, thieu_muc, thieu_muc], [tot, thieu_co, thieu_co], []):
        k = cv.gop(luot, cv.LOI)
        assert k["ket"] == "CHƯA CHẤM ĐƯỢC" and k["tb"] == {} and k["vi_sao"] and cv.diem_xep(k) == 0, (luot, k)


def test_gop_co() -> None:
    tot, pham = _luot(*[5] * 9), _luot(*[5] * 9, luat=["giảng đạo: «x»"])
    k = cv.gop([tot, tot, pham], cv.LOI)
    assert k["ket"] == "ĐẠT" and k["luat"], "1 lần nêu thì chỉ in ra để xem lại"
    # lượt thiếu điểm mà nêu cờ thì vẫn đếm
    k = cv.gop([tot, tot, pham, _luot(5, 5, luat=["hình đứng im giây 2–9"])], cv.LOI)
    assert k["ket"] == "CHƯA ĐẠT" and k["vi_sao"] == ["dính cờ: giảng đạo, hình đứng im"] and len(k["luat"]) == 2, k


def test_doc_co() -> None:
    assert cv.doc_co([]) == [] and cv.doc_co([{"loai": "moi", "cau": " Thả tim nha "}, 5]) == ["mồi tương tác: «Thả tim nha»"]
    assert cv.doc_co([{"loai": "la lam", "cau": "x"}, {"cau": "y"}]) == ["cờ khác: «x»", "cờ khác: «y»"], "loại lạ vẫn phải giữ"
    # AI điền cho có, hoặc bịa câu không nằm trong bài: không phải cờ
    assert cv.doc_co([{"loai": "moi", "cau": "Không có."}]) == [] and cv.doc_co([{"loai": "moi", "cau": "..."}]) == []
    assert cv.doc_co([{"loai": "moi", "cau": "thả TIM nha"}, {"loai": "moi", "cau": "câu bịa"}], "Thả tim nha!") == ["mồi tương tác: «thả TIM nha»"]
    for hong in (None, "x", {}, [{"x": 1}], [" "], [{"loai": "moi", "cau": 3}]):
        assert cv.doc_co(hong) is None, hong  # đọc không ra thì không phải là «không phạm»


def test_doc_loi() -> None:
    bai = cv.bo_ten_doan(BAI)
    assert bai == "Hai mươi ba người vào phòng.\nCó ai trùng sinh nhật không?\nHỏi thử xem.", repr(bai)
    got = cv.doc_loi(_loi(4, cau="«hai mươi ba người, VÀO phòng»", loi=[{"cau": "a", "gi": "b", "sua": "c"}, {"cau": "a"}, 5]), bai)
    assert set(got["diem"].values()) == {4} and len(got["diem"]) == 9 and got["luat"] == [] and got["loi"] == ["«a»: b → c"], got
    # câu bằng chứng bịa, rỗng, thiếu, chỉ dấu chấm → bỏ điểm
    for cau in ("Câu này không có trong bài.", "", "...", None):
        assert cv.doc_loi(_loi(5, cau=cau), bai)["diem"] == {}, cau
    assert cv.doc_loi(_loi(5, cau="ba người vào ph"), bai)["diem"] == {}, "phải khớp trọn tiếng"
    for diem in (0, 6, 4.5, "4", True, None):
        assert cv.doc_loi(_loi(diem), bai)["diem"] == {}, diem
    for hong in (None, [], "x", {"diem": []}, {"diem": {"mo_dau": 4}}):
        got = cv.doc_loi(hong, bai)
        assert got["diem"] == {} and got["luat"] is None, hong
    assert cv.doc_loi(_loi(co=[{"loai": "tri_lieu", "cau": "Hỏi thử xem"}, {"loai": "moi", "cau": "Hãy mua vàng"}]), bai)["luat"] == ["khuyên như chuyên gia: «Hỏi thử xem»"]
    assert len(cv.doc_loi(_loi(1, cau=""), bai)["diem"]) == 9, "điểm 1 = không có, không có câu để chép"
    # chữ dấu rời (NFD) và thẻ đọc không được làm mất điểm oan
    roi = cv.bo_ten_doan(unicodedata.normalize("NFD", "Bạn chọn cửa số một <short pause> rồi đổi."))
    assert roi == "Bạn chọn cửa số một rồi đổi.", ascii(roi)
    assert len(cv.doc_loi(_loi(4, cau=unicodedata.normalize("NFD", roi)), roi)["diem"]) == 9


def test_doc_hinh() -> None:
    got = cv.doc_hinh(_hinh(loi=[{"giay": 3, "muc": "nặng", "gi": "trống", "sua": "thêm hình"}, {"giay": 99, "gi": "mờ", "sua": "đậm"}]), 10)
    assert len(got["diem"]) == 7 and got["luat"] == [] and got["loi"] == ["giây 3: trống → thêm hình", "mờ → đậm"], got
    got = cv.doc_hinh(_hinh(luat={"khuyen": [{"giay": 1, "cau": "Hãy mua"}], "dung_hinh": [{"tu": 2, "den": 9}]}, co=[{"loai": "bi_luy", "cau": "Mẹ già"}]), 10)
    assert got["luat"] == ["bi lụy: «Mẹ già»", "khuyên như chuyên gia: «Hãy mua»", "hình đứng im giây 2–9"], got
    for luat in (None, {}, {"khuyen": []}, {"dung_hinh": []}):
        assert cv.doc_hinh(_hinh(luat=luat), 10)["luat"] is None, luat
    # AI trả kiểu cũ (chưa có nhóm hồn, chưa có cờ): không văng lỗi và không bao giờ ĐẠT
    cu = {k: v for k, v in _hinh(5).items() if k not in ("hon", "co")}
    got = cv.doc_hinh(cu, 10)
    assert len(got["diem"]) == 5 and got["luat"] is None and cv.gop([got] * 3, cv.HINH)["ket"] == "CHƯA CHẤM ĐƯỢC", got
    # không có nhân vật thì không có giây để chỉ: phải là CHƯA ĐẠT, không phải «chưa chấm được»
    got = cv.doc_hinh(_hinh(5, hon={"nhan_vat": {"giay": None, "diem": 1}, "khoang_nghi": {"diem": 1}}), 10)
    assert cv.gop([got] * 3, cv.HINH)["ket"] == "CHƯA ĐẠT", got
    # điểm hồn không kèm giây có thật thì bỏ
    for o in (4, {"diem": 4}, {"giay": 99, "diem": 4}, {"giay": True, "diem": 4}, {"giay": 3, "diem": 6}, None):
        assert "nhan_vat" not in cv.doc_hinh(_hinh(hon={"nhan_vat": o}), 10)["diem"], o


def _tung(diem: list[Any], *tut: Any) -> dict[str, Any]:
    return {"cau": [{"so": i, "cuon": d} for i, d in enumerate(diem, 1)], "tut": [{"so": s, "vi_sao": "kể đều"} for s in tut]}


def test_tach_cau() -> None:
    assert cv.tach_cau("Xong. Dọn đồ. Đổi tên.\nQua tỉnh khác sống.") == ["Xong. Dọn đồ. Đổi tên.", "Qua tỉnh khác sống."], "dòng ngắn giữ nguyên"
    # bài dán thô 1 dòng dài: tách theo dấu câu, không cắt số thập phân, mảnh ngắn nhập vào câu trước
    dai = "Bạn vẫy tay chào lại một người ở đầu kia đường. Xong. Chỉ có 3.5 giây thôi mà bạn nhớ tới già! Người ta nói “đi đâu vậy?” rồi quay lưng đi mất… Bạn có thấy không? Con vịt cũng hơi tự ái."
    got = cv.tach_cau(dai)
    assert got == ["Bạn vẫy tay chào lại một người ở đầu kia đường. Xong.", "Chỉ có 3.5 giây thôi mà bạn nhớ tới già!",
                   "Người ta nói “đi đâu vậy?” rồi quay lưng đi mất…", "Bạn có thấy không?", "Con vịt cũng hơi tự ái."], got
    assert " ".join(got) == dai, "không được mất chữ nào"
    assert cv.tach_cau(cv.bo_ten_doan(BAI)) == ["Hai mươi ba người vào phòng.", "Có ai trùng sinh nhật không?", "Hỏi thử xem."], "CRLF, tên đoạn"
    khong_dau = "chữ " * 100
    assert cv.tach_cau(khong_dau) == [khong_dau.strip()]
    assert len(cv.tach_cau((ROOT / "tests" / "mau_cham" / "tung_cau.txt").read_text(encoding="utf-8"))) == 5


def test_doc_tung_cau() -> None:
    assert cv.doc_tung_cau(_tung([4, 2, 3], 2), 3) == {"diem": [4, 2, 3], "tut": {2: "kể đều"}}
    assert cv.doc_tung_cau({**_tung([4, 4]), "cau": _tung([5, 4])["cau"][::-1]}, 2) == {"diem": [5, 4], "tut": {}}, "đảo thứ tự vẫn đọc được"
    for hong in (None, [], {}, {"cau": []}, _tung([4, 4]), _tung([4, 4, 4, 4]), _tung([4, 6, 4]), _tung([4, "4", 4]), _tung([4, True, 4]), _tung([4, 4, 4], 9),
                 {**_tung([4, 4, 4]), "tut": "không"}, _tung([4, 4, 4], [2, 3]), _tung([4, 4, 4], True), {**_tung([4, 4, 4]), "tut": [2]}, {**_tung([4, 4, 4]), "tut": ["câu 2 kể đều"]}, {"cau": [{"so": 1, "cuon": 4}, {"so": 1, "cuon": 4}, {"so": 3, "cuon": 4}], "tut": []}, {"cau": [5], "tut": []}):
        assert cv.doc_tung_cau(hong, 3) is None, hong


def test_gop_tung_cau() -> None:
    cau = ["một", "hai", "ba", "bốn", "năm"]
    def g(*luot: Any) -> dict[str, Any]:
        return cv.gop_tung_cau([x and cv.doc_tung_cau(x, 5) for x in luot], cau)
    k = g(_tung([4, 2, 4, 4, 4]), _tung([4, 2, 4, 4, 4]), _tung([4, 4, 4, 4, 4]))
    assert list(k["chan"]) == [2] and "«hai»" in k["chan"][2], k
    # điểm khá mà bị nêu tụt 2 lần vẫn chặn; 1 lần thì im
    assert list(g(_tung([4] * 5, 3), _tung([4] * 5, 3), _tung([4] * 5))["chan"]) == [3]
    assert g(_tung([4] * 5, 3), _tung([4] * 5), _tung([4] * 5)) == {"so_luot": 3, "chan": {}, "nhac": []}
    assert list(g(_tung([2, 4, 4, 4, 4]), _tung([5, 4, 4, 4, 4]), None)["chan"]) == [1], "2 lượt thì lấy điểm thấp hơn"
    assert g(_tung([1] * 5), None, None) == {"so_luot": 1, "chan": {}, "nhac": []}
    k = g(*[_tung([4, 3, 3, 3, 4])] * 3)
    assert not k["chan"] and len(k["nhac"]) == 1 and "câu 2–4" in k["nhac"][0], k
    assert not g(*[_tung([3, 3, 4, 3, 3])] * 3)["nhac"]
    assert "câu 3–5" in g(*[_tung([3, 4, 3, 3, 3])] * 3)["nhac"][0]


def test_chay_tung_cau() -> None:
    """Bài qua vòng chung mà có câu dở thì trượt và nêu đúng câu; soát không được thì không bao giờ ĐẠT."""
    def ask(tra: Any) -> Any:
        def ham(_agy: str, lenh: str, cho: Path, giay: float = 0) -> Any:
            if '"cuon"' not in lenh:
                return _loi(5)
            assert len(list(cho.parent.glob("*/loi.txt"))) == 3, "đủ thư mục trước khi gọi"
            assert (cho / "loi.txt").read_text(encoding="utf-8").splitlines()[1] == "2. Có ai trùng sinh nhật không?"
            if isinstance(tra, Exception):
                raise tra
            return tra
        return ham

    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "a.txt"
        f.write_bytes(BAI.encode("utf-8"))
        ma, out = _chay("loi", [f], ask(_tung([4, 4, 4])))
        assert ma == 0 and "a.txt: ĐẠT" in out, out
        ma, out = _chay("loi", [f], ask(_tung([4, 2, 4], 2)))
        assert ma == 1 and "CHƯA ĐẠT" in out and "tụt nhịp ở câu 2" in out and "«Có ai trùng sinh nhật không?»: kể đều" in out, out
        for hong in (_tung([4, 4]), RuntimeError("quá 120 giây chưa xong")):
            ma, out = _chay("loi", [f], ask(hong))
            assert ma == 2 and "soát từng câu chỉ 0/3" in out, out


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
        if '"cuon"' in _lenh:
            return _tung([4] * len((cho / "loi.txt").read_text(encoding="utf-8").splitlines()))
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
        # hết lượt Gemini: bỏ các lượt chưa chạy, in nguyên câu có giờ mở lại
        dem: list[int] = []

        def can(*_: Any) -> Any:
            dem.append(1)
            raise RuntimeError("Gemini lỗi: Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 34m31s.")

        with patch.object(cv, "CUNG_LUC", 1):
            ma, out = _chay("loi", [a, b], can)
        assert ma == 2 and len(dem) == 1 and "Resets in 34m31s" in out, (dem, out)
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
        for k in cv.cac_muc(muc):
            assert f"- {k}:" in chu and f'"{k}":' in chu, (ten, k)
        for co in cv.CO:
            assert f'"{co}" (' in chu or (co, ten) == ("tri_lieu", "cham_hinh.txt"), (ten, co)  # hình: «khuyen» trong mục luat đã lo
    assert json.dumps(_hinh())  # mẫu dùng trong test là JSON thật
    for ten in ("do", "vua", "hay", "sen", "vo_duyen", "cham"):
        assert cv.bo_ten_doan((ROOT / "tests" / "mau_cham" / f"{ten}.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
