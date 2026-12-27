"""Test máy soát tập video (scripts/tap/soat.py): cài lỗi cố ý thì phải bắt, bản sạch thì phải im. Không gọi mạng."""

from __future__ import annotations

import contextlib
import io
import json
import math
import sys
import tempfile
from array import array
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "tap")]

import chung  # noqa: E402
import soat  # noqa: E402
import tieng  # noqa: E402
import xuat  # noqa: E402
from edge_cdp import tim_edge  # noqa: E402

HZ = tieng.HZ


def _chu(s: str, tu: float, den: float, co: float = 60, o: tuple[int, ...] = (200, 300, 600, 360), ro: float = 1, pd: bool = False, noi: float = 9) -> dict[str, Any]:
    return {"s": s, "tu": tu, "den": den, "co": co, "o": list(o), "ro": ro, "pd": pd, "noi": noi}


def _khung(*chu: dict[str, Any], dai: float = 8) -> list[dict[str, Any]]:
    """Danh sách chữ kèm lúc hiện → từng khung 0,1 giây như soat.js trả về."""
    return [{"t": round(i * .1, 2), "chu": [{k: c[k] for k in ("s", "co", "o", "ro", "pd", "noi")} for c in chu if c["tu"] <= i * .1 + 1e-9 < c["den"]]} for i in range(round(dai * 10))]


def _ma(loi: list[dict[str, Any]]) -> list[str]:
    return [x["ma"] for x in loi]


def _bao_loi(ham: Any, *a: Any) -> str:
    try:
        ham(*a)
    except chung.Loi as exc:
        return str(exc)
    raise AssertionError("phải báo lỗi")


def test_luat_chu() -> None:
    assert soat.luat_chu(_khung(_chu("TẠP HÓA", 1, 3), _chu("?", 0, .4))) == [], "bản sạch phải im"
    assert _ma(soat.luat_chu(_khung(_chu("bạn ấy đoán", 0, 4, co=30)))) == ["nho:bạn ấy đoán"]
    chat = "Dạo này sao rồi?"
    o = lambda s: (200, 700, 200 + 25 * len(s), 750)  # noqa: E731
    go = [_chu(chat[:i], round(1 + .1 * (i - 1), 2), round(1 + .1 * i, 2), o=o(chat[:i])) for i in range(1, len(chat))]
    xoa = [_chu(chat[:i], round(5 + .05 * (len(chat) - i), 2), round(5.1 + .05 * (len(chat) - i), 2), o=o(chat[:i])) for i in range(len(chat), 0, -2)]
    assert soat.luat_chu(_khung(*go, _chu(chat, 2.5, 2.7, o=o(chat)), *xoa)) == [], "gõ dần rồi xóa dần: người xem đọc theo"
    assert _ma(soat.luat_chu(_khung(_chu(chat, 2.5, 2.7, o=o(chat))))) == [f"ngan:{chat}"], "hiện nguyên câu rồi tắt thì vẫn báo"
    nhanh = [_chu(chat[:8], 1, 1.1, o=o(chat[:8])), _chu(chat, 1.1, 1.3, o=o(chat))]
    assert _ma(soat.luat_chu(_khung(*nhanh))) == [f"ngan:{chat}"], "gõ quá nhanh, đọc không kịp"
    # hiện nguyên câu 0,2 giây rồi xóa từng chữ, hoặc gõ vụt xong là xóa ngay: câu đủ chữ vẫn phải kịp đọc
    xoa_ngay = [_chu(chat[:i], round(2.7 + .1 * (len(chat) - 1 - i), 2), round(2.8 + .1 * (len(chat) - 1 - i), 2), o=o(chat[:i])) for i in range(len(chat) - 1, 0, -1)]
    assert _ma(soat.luat_chu(_khung(_chu(chat, 2.5, 2.7, o=o(chat)), *xoa_ngay))) == [f"ngan:{chat}"], "tin hiện quá nhanh rồi bị xóa"
    assert _ma(soat.luat_chu(_khung(_chu(chat[:8], 2.4, 2.5, o=o(chat[:8])), _chu(chat, 2.5, 2.7, o=o(chat)), *xoa_ngay))) == [f"ngan:{chat}"]
    assert soat.luat_chu(_khung(_chu("M", 0, 4, co=14))) == [], "1 chữ cái trên nhãn áo là trang trí"
    # chữ dài hiện 0,5 giây; hiện 2 đợt, mỗi đợt đều ngắn thì báo cả 2
    dai = "THẺ CĂN CƯỚC CÔNG DÂN MỚI"
    assert _ma(soat.luat_chu(_khung(_chu(dai, 1, 1.5)))) == [f"ngan:{dai}"]
    assert len(soat.luat_chu(_khung(_chu(dai, 1, 1.5), _chu(dai, 4, 4.5)))) == 2
    # mờ hoặc đang phóng to từ bé tí thì chưa đọc được
    assert _ma(soat.luat_chu(_khung(_chu("Người Khác", 0, 2, co=20), _chu("Người Khác", 2, 2.4, co=80)))) == ["ngan:Người Khác"]
    assert soat.luat_chu(_khung(_chu("mờ tịt", 0, .3, ro=.2))) == []
    # ngoài khung: lòi hẳn thì báo, xe chạy ngang qua rồi dừng trong khung đủ lâu thì thôi
    assert _ma(soat.luat_chu(_khung(_chu("TỈNH KHÁC", 0, 3, o=(900, 300, 1300, 360))))) == ["ngoai:TỈNH KHÁC"]
    assert _ma(soat.luat_chu(_khung(_chu("ĐÁY", 0, 3, o=(300, 1890, 500, 1950))))) == ["ngoai:ĐÁY"]
    assert soat.luat_chu(_khung(_chu("XE BUÝT", 0, 1, o=(1000, 300, 1400, 360)), _chu("XE BUÝT", 1, 3))) == []


def test_chu_trung_va_so_dang_dem() -> None:
    # cùng 1 chữ hiện 2 chỗ: chữ to không được che chữ nhỏ, chữ trong khung không che chữ ngoài khung
    assert _ma(soat.luat_chu(_khung(_chu("Người Khác", 0, 3, co=80), _chu("Người Khác", 0, 3, co=20)))) == ["nho:Người Khác"]
    assert _ma(soat.luat_chu(_khung(_chu("BÁN", 0, 3), _chu("BÁN", 0, 3, o=(1100, 300, 1300, 360))))) == ["ngoai:BÁN"]
    # bản vẽ trước mất trước: bản còn lại vẫn là đợt cũ của nó, không bị cắt đôi
    assert soat.luat_chu(_khung(_chu("THẺ MỚI", 0, .9, co=90), _chu("THẺ MỚI", .5, 3, co=50, o=(200, 900, 500, 950)))) == []
    # số nhảy 0,1 giây một lần chỉ cần số cuối đủ giờ; chữ thường thay nhau thì vẫn bắt
    dem = [_chu(str(i), i * .1, (i + 1) * .1) for i in range(1, 20)]
    assert soat.luat_chu(_khung(*dem, _chu("20", 2, 4))) == []
    assert _ma(soat.luat_chu(_khung(*dem, _chu("20", 2, 2.2)))) == ["ngan:20"]
    assert _ma(soat.luat_chu(_khung(_chu("một hai", 0, .3), _chu("ba bốn năm", .3, 3)))) == ["ngan:một hai"]


def test_danh_so() -> None:
    loi = soat.danh_so([{"ma": "ngan:x", "giay": 40, "gi": ""}, {"ma": "ngan:x", "giay": 1, "gi": ""}])
    assert _ma(loi) == ["ngan:x", "ngan:x#2"] and loi[0]["giay"] == 1
    assert [x["giay"] for x in soat.bo_qua(loi, {"ngan:x": "cố ý cho hài"})[0]] == [40], "bỏ qua 1 chỗ không được che chỗ kia"


def test_luat_chim() -> None:
    assert _ma(soat.luat_chim(_khung(_chu("Nguồn", 0, 3, noi=1.6), _chu("rõ", 0, 3, noi=2.4)))) == ["chim:Nguồn"]
    hien_dan = [_chu("TẠP HÓA", i * .1, (i + 1) * .1, ro=.1 + i * .1, noi=1.2 + i * .1) for i in range(6)]
    assert soat.luat_chim(_khung(*hien_dan, _chu("TẠP HÓA", .6, 3))) == [], "hiện dần rồi rõ thì không phải chìm"
    assert _ma(soat.luat_chim(_khung(*hien_dan, _chu("TẠP HÓA", .6, .8)))) == ["chim:TẠP HÓA"]
    lap = [_chu("BÁN", t, t + .2, noi=1.2) for t in (0, 2, 4)] + [_chu("BÁN", t + .2, t + 1.5) for t in (0, 2, 4)]
    assert soat.luat_chim(_khung(*lap)) == [], "mờ vào mờ ra nhiều lần không được cộng dồn"
    assert soat.luat_chim(_khung(_chu("thoáng", 0, .4, noi=1.1), _chu("phụ", 0, 3, noi=1, pd=True))) == []


def test_luat_de() -> None:
    a = _chu("BÌNH LUẬN", 0, 3)
    assert _ma(soat.luat_de(_khung(a, _chu("9,8", 1, 2, o=(500, 310, 700, 380))))) == ["de:BÌNH LUẬN|9,8"]
    assert soat.luat_de(_khung(a, _chu("9,8", 1, 1.2, o=(500, 310, 700, 380)))) == [], "lướt qua 0,2 giây thì thôi"
    assert soat.luat_de(_khung(a, _chu("9,8", 0, 3, o=(590, 340, 900, 420)))) == [], "chạm mép thì thôi"
    assert soat.luat_de(_khung(a, a, _chu("mờ", 0, 3, ro=.1))) == []
    hai = soat.luat_de(_khung(_chu("BÌNH LUẬN", 0, 7), _chu("9,8", 1, 2, o=(500, 310, 700, 380)), _chu("9,8", 5, 6, o=(500, 310, 700, 380))))
    assert _ma(hai) == ["de:BÌNH LUẬN|9,8"] * 2 and [x["giay"] for x in hai] == [1, 5], "đè ở 2 chỗ là 2 lỗi"
    pd = [_chu(s, 0, 3, o=(200, 310, 600, 370), pd=True) for s in ("Bạn", "vẫy")]
    assert _ma(soat.luat_de(_khung(a, *pd))) == ["de:BÌNH LUẬN|phụ đề"], "phụ đề không tính là đè lên nhau"


DU = {"dai": 64.0, "cau": [{"k": "K1", "tu": .25, "den": 5, "loi": "Một hai", "chu": [["Một", .3], ["hai", 2.0]]}, {"k": "K2", "tu": 6, "den": 9, "loi": "ba", "chu": [["ba", 6.1]]}]}


def test_luat_dung_hinh_va_do_dai() -> None:
    deu = [i * 4.0 for i in range(16)]
    assert soat.luat_dung_hinh(deu, DU) == []
    assert _ma(soat.luat_dung_hinh([0, 6.5, *deu[3:]], DU)) == ["dung:K1", "dung:K2"], "6,5 giây ở K1 và 5,5 giây ở K2"
    assert soat.luat_dung_hinh([0, 3.3, 8.3, *[8.3 + i * 4 for i in range(1, 14)]], DU) == [], "đúng 5 giây (8.3 - 3.3 > 5 vì số lẻ) thì không phải lỗi"
    assert _ma(soat.luat_dung_hinh(deu[:-2], DU)) == ["dung:K2"], "đứng hình ở cuối bài cũng phải bắt"
    assert soat.luat_do_dai(DU) == [] and _ma(soat.luat_do_dai({"dai": 60.4})) == ["dai"] and _ma(soat.luat_do_dai({"dai": 181})) == ["dai"]
    assert not any(soat.luat_do_dai({"dai": x}) for x in (61, 90, 180))
    assert "video_dai" in soat.luat_do_dai({"dai": 600})[0]["gi"]
    assert not any(soat.luat_do_dai({"dai": x}, True) for x in (61, 600, 3600)) and _ma(soat.luat_do_dai({"dai": 3601}, True)) == ["dai"]


def test_luat_voi() -> None:
    def du(tieng_: int, giay: float) -> dict[str, Any]:
        return {"dai": 20.0, "cau": [{"k": "K1", "tu": .25, "den": .25 + giay, "loi": " ".join(["a"] * tieng_), "chu": []}]}

    ra = soat.luat_voi(du(10, 2.0), {})
    assert _ma(ra) == ["voi:K1"] and "5.00" in ra[0]["gi"] and '"toi_da": 3.6' in ra[0]["gi"], ra
    assert soat.luat_voi(du(7, 1.0), {}) == [], "câu 7 tiếng thì thôi"
    assert _ma(soat.luat_voi(du(8, 1.0), {})) == ["voi:K1"]
    assert soat.luat_voi(du(21, 5.0), {}) == [], "đúng 4,2 thì im"
    assert soat.luat_voi(du(10, 2.0), {"cuc-lo": {"cau": ["K1"], "cao": 5}}) == []
    assert _ma(soat.luat_voi(du(10, 2.0), {"chot": {"cau": ["K1"], "cao": -1.2}})) == ["voi:K1"]
    assert soat.bo_qua(soat.luat_voi(du(10, 2.0), {}), {"voi:K1": "cố ý đọc dồn"})[0] == []
    so = {"dai": 20.0, "cau": [{"k": "K1", "tu": 0, "den": 2.0, "loi": "Tui nợ 1.500.000 đồng – trời ơi", "chu": []}]}
    assert _ma(soat.luat_voi(so, {})) == ["voi:K1"], "số phải tính theo số tiếng đọc ra"
    hai = {"dai": 10.0, "cau": [{"k": "K1", "tu": 0, "den": 2, "loi": "a b c d"}, {"k": "K2", "tu": 3, "den": 4, "loi": "a b c d e f g h i"}]}
    ra_ = soat.nhip_doc(hai, {"v": {"cau": ["K2"], "cao": 5}})
    assert "2.00 tiếng/giây" in ra_ and "10% thời lượng" in ra_, ra_


def _pcm(to: int, giay: float = 9.5) -> array[int]:
    return array("h", [round(to * math.sin(i * .05)) for i in range(int(giay * HZ))])


def test_luat_tieng_dong() -> None:
    giong = _pcm(6000)

    def them(tu: float, dai: float, to: int) -> array[int]:
        ra = array("h", giong)
        for i in range(int(tu * HZ), int((tu + dai) * HZ)):
            ra[i] = max(-32767, min(32767, ra[i] + round(to * math.sin(i * .21))))
        return ra

    assert soat.luat_tieng_dong(giong, giong, HZ, DU) == []
    assert _ma(soat.luat_tieng_dong(giong, them(2.2, .4, 6000), HZ, DU)) == ["dong:K1:hai"], "tiếng «vút» đè chữ"
    assert soat.luat_tieng_dong(giong, them(2.2, .4, 1500), HZ, DU) == [], "nhỏ hơn hẳn giọng"
    assert soat.luat_tieng_dong(giong, them(2.2, .05, 9000), HZ, DU) == [], "tiếng tách ngắn"
    assert soat.luat_tieng_dong(giong, them(5.2, .6, 9000), HZ, DU) == [], "nằm trong quãng nghỉ"


def test_luat_nghe() -> None:
    def x(sec: float, want: str, got: str) -> dict[str, Any]:
        return {"sec": sec, "want": want, "got": got, "before": ""}

    assert soat.luat_nghe([[x(5, "chào", "cho")], []]) == [], "1/2 lượt thì im"
    ra = soat.luat_nghe([[x(5, "chào", "cho"), x(9, "này", "nè")], [x(5.4, "chào", "chò"), x(30, "này", "nè")]])
    assert _ma(ra) == ["nghe:chào"] and "«cho», «chò»" in ra[0]["gi"], ra
    assert _ma(soat.luat_nghe([[x(5, "vịt", "vít")], [x(5, "vịt đang bơi", "vít đang bay")]])) == ["nghe:vịt"], "lượt kia gộp thêm chữ sai kế bên"
    assert soat.luat_nghe([[x(5, "vịt", "vít")], [x(5.2, "bơi", "bay")]]) == []
    assert _ma(soat.luat_nghe([[x(16, "", "á")], [x(16.3, "", "á")]])) == ["nghe:+á"], "tiếng thừa phải có mã riêng để bỏ qua được"
    assert soat.luat_nghe([[x(16, "", "á")], [x(16.3, "", "ừ")]]) == []
    assert soat.luat_nghe([[x(5, "tui", "tôi")], [x(5, "tui", "ờ tôi")]]) == [], "tiếng miền Nam, AI tự viết thành chữ phổ thông"
    assert soat.luat_nghe([[x(5, "tui tui", "tôi tôi")], [x(5, "tui tui", "tôi tôi")]]) == []
    assert soat.luat_nghe([[x(5, "", "á")], [x(5, "", "á")]]) != [], "tiếng thừa không được coi là tiếng miền"
    assert _ma(soat.luat_nghe([[x(5, "tui", "tôi")], [x(5, "tui", "túi")]])) == ["nghe:tui"], "đọc sai dấu thật thì vẫn báo"
    for want, got in (("tui", "tôi không"), ("tui", "không tôi"), ("tui đi", "tôi"), ("tui tui", "tôi"), ("ừ tui", "tôi")):
        assert _ma(soat.luat_nghe([[x(5, want, got)], [x(5, want, got)]])) == [f"nghe:{want}"], f"«{want}» nghe thành «{got}» là đọc thừa hoặc thiếu chữ"
    for a, b in (("tôi", "tôi không"), ("tôi không", "tôi")):
        assert soat.luat_nghe([[x(5, "tui", a)], [x(5, "tui", b)]]) == [], "1 lượt nghe nhầm thêm chữ, lượt kia nghe đúng thì thôi"
    assert soat.luat_nghe([[x(5, "ờ tui", "ờ tôi")], [x(5, "ờ tui", "ờ tôi")]]) == []


def test_bo_qua() -> None:
    loi = [{"ma": "dung:K1", "giay": 1, "gi": ""}, {"ma": "nho:x", "giay": 2, "gi": ""}]
    con, ghi = soat.bo_qua(loi, {"dung:K1": "đứng yên cho hài", "cu": "lỗi của bản trước"})
    assert _ma(con) == ["nho:x"] and len(ghi) == 2 and "thừa: cu" in ghi[1], ghi
    for hong in ({"dung:K1": ""}, {"dung:K1": "ok"}, {"dung:K1": 5}, ["dung:K1"]):
        assert "lý do" in _bao_loi(soat.bo_qua, loi, hong), hong


@contextlib.contextmanager
def _tap() -> Any:
    """1 tập giả: tiếng thật (sóng), tap.json, cau.json."""
    with tempfile.TemporaryDirectory() as tmp:
        noi = Path(tmp)
        (noi / "tap.json").write_text(json.dumps({"ten": "a", "loi": [["K1", "Một hai"], ["K2", "ba"]]}), encoding="utf-8")
        (noi / "cau.json").write_text(json.dumps({"goc": chung.dau_tap(noi), **DU}), encoding="utf-8")
        for f in ("giong.wav", "tron.wav"):
            tieng.ghi_wav(noi / f, _pcm(6000))
        yield noi


def test_nghe_nho_ket_qua() -> None:
    goi: list[Path] = []

    def hear(_agy: str, media: Path, cues: list[Any], cho: Path, giay: float) -> dict[str, Any]:
        assert media.name == "tron.wav" and cues[0] == (.25, 5, "Một hai") and len([d for d in cho.parent.iterdir() if d.is_dir()]) == 2
        goi.append(cho)
        return {"diffs": [], "heard": "một hài ba"}

    def hong(*_: Any) -> Any:
        raise RuntimeError("Individual quota reached")

    with _tap() as noi, patch.object(soat.agy_cli, "find_agy", return_value="agy-gia"):
        with patch.object(soat.motion_review, "hear_audio", hong):
            ra = soat.nghe(noi, DU)
            assert _ma(ra) == ["chua-nghe"] and "quota" in ra[0]["gi"] and not (noi / "nghe.json").exists(), "chưa nghe được thì không được cho qua, cũng không được nhớ"
        with patch.object(soat.motion_review, "hear_audio", hear):
            assert _ma(soat.nghe(noi, DU)) == ["nghe:hai"] and len(goi) == 2 and not goi[0].parent.exists()
            assert _ma(soat.nghe(noi, DU)) == ["nghe:hai"] and len(goi) == 2, "tiếng không đổi thì không hỏi lại"
            with patch.object(soat.review_text, "compare", lambda *_: []):
                assert soat.nghe(noi, DU) == [] and len(goi) == 2, "đổi từ điển hoặc luật so thì có tác dụng ngay"
            tieng.ghi_wav(noi / "tron.wav", _pcm(5000))
            soat.nghe(noi, DU)
            assert len(goi) == 4, "tiếng đổi thì phải nghe lại"
        with patch.object(soat.agy_cli, "find_agy", return_value=None):
            tieng.ghi_wav(noi / "tron.wav", _pcm(4000))
            assert _ma(soat.nghe(noi, DU)) == ["chua-nghe"]


def test_con_loi_thi_khong_xuat() -> None:
    sach = {"khung": _khung(_chu("TẠP HÓA", 0, 3)), "doi": [i * 4.0 for i in range(16)]}
    ban = {**sach, "khung": _khung(_chu("bé tí", 0, 3, co=30))}
    with _tap() as noi, patch.object(xuat, "doc_tap", lambda _t: (noi, {"ten": "a"})), patch.object(soat, "nghe", lambda *_: []):
        def chay(hinh: dict[str, Any]) -> tuple[Any, str]:
            ve: list[int] = []

            def ma_hoa(*_: Any) -> Any:
                ve.append(1)
                raise chung.Loi("tới bước vẽ")

            with patch.object(soat, "do_hinh", lambda *_: hinh), patch.object(xuat, "ma_hoa", ma_hoa), patch.object(xuat, "dung_tieng", lambda *_: None), \
                    contextlib.redirect_stdout(io.StringIO()) as ra:
                try:
                    ma = xuat.lam(["a"])
                except chung.Loi as exc:
                    ma = str(exc)
            assert bool(ve) == (ma == "tới bước vẽ")
            return ma, ra.getvalue()

        ma, ra = chay(ban)
        assert ma == 1 and "KHÔNG XUẤT" in ra and "[nho:bé tí]" in ra, ra
        assert chay(sach)[0] == "tới bước vẽ"
        (noi / "bo_qua.json").write_text('{"nho:bé tí": "chữ nhỏ là miếng cười"}', encoding="utf-8")
        ma, ra = chay(ban)
        assert ma == "tới bước vẽ" and "bỏ qua nho:bé tí" in ra, ra


def test_do_hinh_that() -> None:
    """Cả đường từ cảnh vẽ thật tới luật: cảnh cài lỗi phải bị bắt đúng, chữ trên phông nền không tính."""
    if not tim_edge():
        print("BO QUA: máy không có Edge")
        return
    canh = """const CANH = {
      K1(t) { pho(1); chu("chữ bé tí", 540, 300, 30); chu("LÒI RA NGOÀI", 1000, 500, 80); if (t > 2 && t < 2.5) chu("chữ dài mà lướt nhanh quá", 540, 700, 60); chu("ĐÈ PHỤ ĐỀ", 540, 1550, 80); o(0, 900, 1080, 300, 0, "#241c3d"); chu("chìm nghỉm", 540, 1000, 60, "#3a3052"); chuVien("có viền", 540, 1150, 60, "#241c3d"); chu("mờ như sương", 540, 940, 60, "#ffffff11");
        chu("bị thẻ che", 540, 1300, 30); o(200, 1240, 680, 120, 0, "#fff"); chu("thẻ mới", 540, 1320, 60); trong(() => { g.beginPath(); g.rect(0, 0, 10, 10); g.clip(); chu("bị cắt mất", 540, 1250, 30, "#000"); }); phong(540, 600, 2, () => chu("vừa", 0, 0, 30)); },
      K2(t) { o(0, 0, 1080, 1920, 0, t < 9 ? "#f00" : "#00f"); },
    };"""
    with _tap() as noi:
        (noi / "canh.js").write_text(canh, encoding="utf-8")
        h = soat.do_hinh(noi, {**DU, "dai": 13.0})
        with patch.object(soat, "KHUC", 7):
            assert soat.do_hinh(noi, {**DU, "dai": 13.0}) == h, "chia khúc không được đổi kết quả"
    assert sorted(_ma(soat.luat_chu(h["khung"]))) == ["ngan:chữ dài mà lướt nhanh quá", "ngoai:LÒI RA NGOÀI", "nho:chữ bé tí"], soat.luat_chu(h["khung"])
    assert sorted(_ma(soat.luat_chim(h["khung"]))) == ["chim:chìm nghỉm", "chim:mờ như sương"], soat.luat_chim(h["khung"])
    assert {x.split("|")[1] for x in _ma(soat.luat_de(h["khung"]))} == {"phụ đề"}, soat.luat_de(h["khung"])
    assert h["doi"][0] == 0 and 5.9 <= h["doi"][1] <= 6.1 and abs(h["doi"][-1] - 9) < .11 and _ma(soat.luat_dung_hinh(h["doi"], DU | {"dai": 13.0})) == ["dung:K1"], h["doi"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
