"""Test nhạc nền, dấu giọng và máy soát nhạc của bộ làm tập (scripts/tap/nhac.py, tieng.py, soat.py). Không mạng, không Edge."""

from __future__ import annotations

import contextlib
import io
import json
import math
import sys
import tempfile
from array import array
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "tap")]

import chung  # noqa: E402
import nhac  # noqa: E402
import soat  # noqa: E402
import tieng  # noqa: E402
from routes import motion_store  # noqa: E402

HZ = tieng.HZ
LOI = [["K1", "Bạn vẫy nhầm người."], ["K2", "Con vịt cũng quê, thật đấy."]]
NHAC = [{"kieu": "tram", "tu": ["K1"], "den": ["K1", "$"], "not": [40, None, 43], "cach": .4},
        {"kieu": "dan", "tu": ["K2", "thật", -.1], "not": [43, 55, 59], "cach": .05, "to": .05},
        {"kieu": "guoc", "tu": ["K2", "$", .1], "lap": 3, "cach": .4, "to": .1, "to_cuoi": .3}]


def _loi(ham: Any, *a: Any) -> str:
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            ham(*a)
    except chung.Loi as exc:
        return str(exc)
    raise AssertionError("phải báo lỗi")


def _keu(giay: float, to: int = 6000) -> array[int]:
    return array("h", [round(to * math.sin(i * .06)) for i in range(int(giay * HZ))])


def _doan(x: array[int], a: float, b: float) -> float:
    k = x[int(a * HZ):int(b * HZ)]
    return math.sqrt(sum(v * v for v in k) / max(1, len(k)))


class Tap:
    """Tập thật trên đĩa + dự án giọng thật trong kho tạm; chỉ thay bước cắt giọng (cần Edge) bằng tiếng sóng."""

    def __init__(self, goc: Path) -> None:
        self.goc, self.noi = goc, goc / "tap" / "thu"
        self.noi.mkdir(parents=True)
        self.ma = motion_store.create_project(motion_store.ProjectIn(title="Tập thu, máy đọc", scenes=self.canh()))["id"]
        self.tap()

    def canh(self) -> list[Any]:
        return [motion_store.Scene.model_validate({"type": "chu", "title": k, "beats": [{"kind": "text", "text": t}]}) for k, t in LOI]

    def tap(self, **them: Any) -> None:
        (self.noi / "tap.json").write_text(json.dumps({"ten": "thu", "loi": LOI, "nghi_thuong": .5, **them}, ensure_ascii=False), encoding="utf-8")
        (self.noi / "du_an.txt").write_text(self.ma, encoding="utf-8")

    def doc_lai(self) -> None:
        """Người dùng đọc lại giọng: dự án có bản thu mới."""
        self.so = getattr(self, "so", 0) + 1
        f = motion_store.project_dir(self.ma) / "project.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        d["segments"] = [{"take": f"20260101-{self.so:06}-abc123.wav", "in": 0, "out": 2, "key": "k"}]
        f.write_text(json.dumps(d), encoding="utf-8")

    def ghep(self) -> str:
        with contextlib.redirect_stdout(io.StringIO()) as ra:
            tieng.lam(["thu"])
        return ra.getvalue()

    def cau(self) -> dict[str, Any]:
        return json.loads((self.noi / "cau.json").read_text(encoding="utf-8"))


@contextlib.contextmanager
def _tap() -> Iterator[Tap]:
    def du_an(_ma: str, _tam: Path) -> tuple[array[int], list[dict[str, Any]]]:
        pcm, nhip = array("h"), []
        for _, loi in LOI:
            t = len(pcm) / HZ
            chu = loi.split()
            pcm.extend(_keu(.35 * len(chu)))
            nhip.append({"tu": t, "dai": .35 * len(chu), "chu": [[c, t + .35 * i] for i, c in enumerate(chu)], "co": True, "cu": False, "ngo": False})
        return pcm, nhip

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        goc = Path(tmp)
        with patch.object(chung, "TAP", goc / "tap"), patch.object(motion_store, "MOTION_DIR", goc / "motion"), patch.object(tieng, "doc_du_an", du_an):
            yield Tap(goc)


def test_ghep_lai_khong_mat_nhac() -> None:
    """Ghép tiếng bao nhiêu lần cũng có nhạc, và nhạc không chồng đôi."""
    with _tap() as t:
        t.ghep()
        tron = lambda: tieng.doc_wav(t.noi / "tron.wav")  # noqa: E731
        khong = tron()
        t.tap(nhac=NHAC)
        ra = t.ghep()
        co = tron()
        assert "NHẠC" in ra and "dB" in ra, ra
        assert len(co) == len(khong) == len(tieng.doc_wav(t.noi / "giong.wav"))
        lech = array("h", [a - b for a, b in zip(co, khong)])
        c = {x["k"]: x for x in t.cau()["cau"]}
        assert _doan(lech, c["K1"]["tu"], c["K1"]["den"]) > 30 and _doan(lech, c["K2"]["den"] + .1, c["K2"]["den"] + .2) > 100, "nhạc và tiếng guốc phải nghe được"
        t.ghep()
        assert tron() == co, "chạy 2 lần ra y hệt, không chồng đôi"
        assert tieng.doc_wav(t.noi / "giong.wav") != co, "giong.wav chỉ có giọng"


def test_nhac_nhuong_giong_va_cho_im() -> None:
    cau = [{"k": "K1", "tu": 1, "den": 3, "loi": "a", "chu": [["a", 1]]}, {"k": "K2", "tu": 5, "den": 6, "loi": "b", "chu": [["b", 5]]}]
    du = {"dai": 10.0, "cau": cau}
    giong = array("h", [0]) * (10 * HZ)
    giong[HZ:3 * HZ] = _keu(2)
    keo = {"kieu": "tram", "tu": ["K1", "", -1], "den": ["K2", "$", 3], "not": [52], "cach": .25, "to": .05}
    im = [0] * len(giong)
    chi = lambda ds: array("h", [a - b for a, b in zip(nhac.tron(giong, giong, HZ, ds, du), giong)])  # noqa: E731
    x = chi([keo])
    assert _doan(x, 1.4, 2.8) < .75 * _doan(x, 3.6, 4.8), "có giọng thì nhạc nhỏ lại"
    y = chi([keo, {"kieu": "im", "tu": ["K2"], "den": ["K2", "$"]}])
    assert _doan(y, 5.3, 5.8) < .2 * _doan(x, 5.3, 5.8) and abs(_doan(y, 3.6, 4.6) / _doan(x, 3.6, 4.6) - 1) < .02
    to = chi([{**keo, "to": .02, "to_cuoi": .08}])
    assert _doan(to, 8, 9) > 2 * _doan(to, 0, 1), "to dần từ đầu tới cuối khoảng"
    nho = array("h", [v // 2 for v in giong])
    z = array("h", [a - b for a, b in zip(nhac.tron(nho, nho, HZ, [keo], du), nho)])
    assert abs(_doan(z, 3.6, 4.8) / _doan(x, 3.6, 4.8) - .5) < .05, "giọng nhỏ thì nhạc nhỏ theo"
    assert nhac.tron(giong, giong, HZ, [], du) == giong and not any(im)
    for k in nhac.MAU:
        assert any(nhac.mau(HZ, k, 60, None)), k
    for k in ("on_xa", "on_gan"):
        assert _doan(chi([{"kieu": k, "tu": ["K1", "", -1], "den": ["K2", "$", 3]}]), 3.5, 4.5) > 5, k


def test_nhac_khai_sai() -> None:
    with _tap() as t:
        def sai(**x: Any) -> str:
            t.tap(nhac=[{"kieu": "dan", "tu": ["K1"], "not": [60], **x}])
            return _loi(tieng.lam, ["thu"])

        assert "«sáo»" in sai(kieu="sáo") and "dan" in sai(kieu="sáo")
        assert "mục lạ" in sai(tai="K1")
        assert "K9" in sai(tu=["K9"]) and "con mèo" in sai(tu=["K1", "con mèo"])
        assert "not" in sai(**{"not": []}) and "not" in sai(**{"not": ["la"]})
        assert "sau" in sai(den=["K1", "", -1], cach=.4)
        assert "cach" in sai(den=["K2"]) and "cach" in sai(den=["K2"], cach=0), "có «den» thì phải biết cách nhau bao lâu"
        assert "to" in sai(to=5)
        assert "ngoài video" in sai(tu=["K2", "$", 60])
        t.tap(nhac=[{"kieu": "on_xa", "tu": ["K1"]}])
        assert "den" in _loi(tieng.lam, ["thu"])
        t.tap(nhac="x")
        assert "nhac" in _loi(tieng.lam, ["thu"])


def test_may_soat_nhac() -> None:
    with _tap() as t:
        def ma() -> list[str]:
            return [x["ma"] for x in soat.luat_nhac(t.noi, chung.doc_cau(t.noi), chung.doc_tap_tai(t.noi))]

        t.ghep()
        assert ma() == [], "tập không khai nhạc thì thôi"
        t.tap(nhac=NHAC)
        t.ghep()
        assert ma() == []
        d = t.cau()
        d.pop("nhac")
        (t.noi / "cau.json").write_text(json.dumps(d), encoding="utf-8")
        assert ma() == ["thieu-nhac"], "ghép bằng bản cũ, chưa có nhạc"
        # tập cũ trộn nhạc bằng nhap/tieng_nen.py: ghép lại là mất nhạc, phải nhắc; chạy lệnh cũ xong thì thôi
        t.tap()
        t.ghep()
        (t.noi / "nhap").mkdir()
        (t.noi / "nhap" / "tieng_nen.py").write_text("x", encoding="utf-8")
        assert ma() == ["thieu-nhac"]
        tieng.ghi_wav(t.noi / "tron.wav", _keu(3))
        assert ma() == []


def test_doc_lai_giong_ma_quen_ghep() -> None:
    with _tap() as t:
        t.doc_lai()
        t.ghep()
        assert chung.doc_cau(t.noi)["dai"] > 1
        f = motion_store.project_dir(t.ma) / "project.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        f.write_text(json.dumps({**d, "title": "tên khác", "rev": 9}), encoding="utf-8")
        assert chung.doc_cau(t.noi), "đổi tên dự án thì tiếng không đổi"
        t.doc_lai()
        assert "tieng.py thu" in _loi(chung.doc_cau, t.noi) and "đọc lại" in _loi(chung.doc_cau, t.noi)
        t.ghep()
        # tập cũ chưa có dấu giọng: vẫn mở được, chỉ nhắc
        d = t.cau()
        d.pop("giong_goc")
        (t.noi / "cau.json").write_text(json.dumps(d), encoding="utf-8")
        t.doc_lai()
        du = chung.doc_cau(t.noi)
        assert "tieng.py" in chung.nhac_dau_giong(t.noi, du)
        t.ghep()
        assert chung.nhac_dau_giong(t.noi, chung.doc_cau(t.noi)) == ""
        (motion_store.project_dir(t.ma) / "project.json").unlink()
        assert chung.doc_cau(t.noi), "dự án đã xóa thì tiếng đã ghép vẫn dùng được"


def test_bo_qua_kem_dau_loi() -> None:
    def du(loi: str) -> dict[str, Any]:
        return {"dai": 20, "cau": [{"k": "K1", "tu": 0, "den": 1, "loi": loi}, {"k": "K2", "tu": 2, "den": 9, "loi": "ba"}]}

    loi = [{"ma": "voi:K1", "giay": 0, "gi": "", "k": "K1"}, {"ma": "nho:x", "giay": 1, "gi": ""}, {"ma": "nghe:chào", "giay": 0.4, "gi": "", "k": "K1"}]
    ma = lambda s: [x["ma"] for x in soat.gan_dau(loi, du(s))]  # noqa: E731
    cu = ma("Một hai")
    assert cu[1] == "nho:x" and cu[0].startswith("voi:K1@") and cu[2].startswith("nghe:chào@") and cu == ma("Một hai")
    bang = {cu[0]: "cố ý đọc dồn", cu[2]: "giọng miền nghe vậy"}
    assert [x["ma"] for x in soat.bo_qua(soat.gan_dau(loi, du("Một hai")), bang)[0]] == ["nho:x"]
    con, ghi = soat.bo_qua(soat.gan_dau(loi, du("Một ba")), bang)
    assert len(con) == 3 and sum("thừa" in g for g in ghi) == 2, "đổi lời mà giữ mã câu thì không được che lỗi mới"
    assert "chua-nghe" in _loi(soat.bo_qua, [], {"chua-nghe": "AI hết lượt hôm nay"}), "chưa nghe thì không được bỏ qua"
    for luat, x in ((soat.luat_voi, {"dai": 9, "cau": [{"k": "K1", "tu": 0, "den": 1, "loi": "a b c d e f g h i", "chu": []}]}),):
        assert [y["k"] for y in luat(x, {})] == ["K1"]
    assert soat.luat_dung_hinh([0], du("a"))[0]["k"] == "K1"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
