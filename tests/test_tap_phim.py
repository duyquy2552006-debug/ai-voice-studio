"""Test đường khung 3D của bộ làm tập (scripts/tap/blender.py → trang vẽ → soát → xuất). Không mạng, không cần Blender:
Blender giả là 1 script Python ghi ảnh thật (BMP đổi đuôi .jpg, trình duyệt nhận theo nội dung), mỗi khung 1 màu.
Phần cần Edge tự bỏ qua khi máy không có."""

from __future__ import annotations

import contextlib
import io
import json
import math
import os
import subprocess
import sys
import tempfile
from array import array
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "tap")]

import blender  # noqa: E402
import chung  # noqa: E402
import soat  # noqa: E402
import soi  # noqa: E402
import tieng  # noqa: E402
import xuat  # noqa: E402
from edge_cdp import tim_edge  # noqa: E402

HZ = tieng.HZ
GIA = r'''import json, os, struct, sys, time
from pathlib import Path
DAY = Path(__file__).parent
cfg = json.loads((DAY / "gia.json").read_text(encoding="utf-8"))
sys.stdout.reconfigure(encoding="utf-8")
if "--version" in sys.argv:
    print("Blender " + cfg.get("ban", "4.5.10") + " LTS")
    sys.exit(0)
viec = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
if cfg.get("treo"):
    time.sleep(cfg["treo"])
if cfg.get("loi"):
    print("LOI: " + cfg["loi"])
    sys.exit(1)

def bmp(f, r, g, b, w=54, h=96):
    hang = bytes([b, g, r]) * w + bytes((-3 * w) % 4)
    d = hang * h
    tam = f.with_suffix(".tam")
    tam.write_bytes(b"BM" + struct.pack("<IHHIIiiHHIIiiII", 54 + len(d), 0, 0, 54, 40, w, h, 1, 24, 0, len(d), 0, 0, 0, 0) + d)
    os.replace(tam, f)

ghi, tong = {"argv": sys.argv[1:], "viec": viec, "ve": {}}, 0
def luu():
    with open(DAY / "goi.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(ghi, ensure_ascii=False) + "\n")

for c in viec["canh"]:
    thu, ve = Path(c["thu_muc"]), ghi["ve"].setdefault(c["ten"], [])
    for j in range(c["khung"]):
        f = thu / f"{j:04}.jpg"
        if f.exists():
            continue
        if cfg.get("dung_sau") is not None and tong >= cfg["dung_sau"]:
            luu()
            print("Error: tắt ngang")
            sys.exit(cfg.get("ma", 3))
        bmp(f, 60 if c.get("dung_yen") else j * 3 % 256, c.get("mau", 40), 128)
        ve.append(j)
        tong += 1
        print(f"KHUNG {c['ten']} {j + 1}/{c['khung']}", flush=True)
    (thu / "mat.json").write_text(json.dumps([c.get("o_mat", [[100, 200, 300, 400]])] * c["khung"]), encoding="utf-8")
luu()
'''


def _canh() -> dict[str, Any]:
    return {"kho": "_kho_3d", "canh": [
        {"ten": "mo-dau", "tu": ["K1", "", -0.4], "noi": "phong_ngu", "mau": 20},
        {"ten": "go-1", "tu": ["K1", "", -0.2], "noi": "phong_ngu", "mau": 80, "dien": {
            "ngo": [{"tai": ["K1", "bạn", 0.1], "net": "ngai"}], "cuc_lo": [{"tai": ["K2"], "den": ["K2", "$"], "gi": "la"}], "may_quay": [{"tai": ["K1"]}]}},
        {"ten": "tra-loi", "tu": ["K2", "", -0.2], "noi": "quan_an", "mau": 140},
    ]}


LOI = [["K1", "Khỏe không bạn"], ["K2", "Tui ổn mà"], ["K3", "Ừ"]]


def _tieng(tre: float, dai: float, noi_1: tuple[float, float] = (.5, 1.2), to: float = 1) -> array[int]:
    """K1 kêu to ở noi_1, K2 (cục lo) kêu nhỏ hơn, K3 to; 1,6–1,9 giây là tiếng ồn ngoài mọi câu."""
    pcm = array("h", [0]) * round((dai + tre) * HZ)
    for a, b, bien in ((*noi_1, 8000), (1.6, 1.9, 9000), (2.0, 3.0, 3000), (3.2, 3.8, 8000)):
        for i in range(round((a + tre) * HZ), min(len(pcm), round((b + tre) * HZ))):
            pcm[i] = round(bien * to * math.sin((i - round(tre * HZ)) * .06))
    return pcm


def _ghi(noi: Path, tre: float = 0, dai: float = 4.0, canh: Any = None, **tieng_: Any) -> dict[str, Any]:
    """tap.json, cau.json, giong.wav, tron.wav, canh.json của tập giả; mọi câu lùi lại `tre` giây."""
    (noi / "tap.json").write_text(json.dumps({"ten": "a", "loi": LOI, "vai": {"cuc-lo": {"cau": ["K2"], "cao": 5}}}), encoding="utf-8")
    cau = [{"k": k, "tu": round(a + tre, 3), "den": round(b + tre, 3), "loi": loi, **({"vai": "cuc-lo"} if k == "K2" else {}),
            "chu": [[c, round(a + tre + i * .3, 3)] for i, c in enumerate(loi.split())]}
           for (k, loi), (a, b) in zip(LOI, ((.5, 1.5), (2.0, 3.0), (3.2, 3.8)))]
    du = {"dai": round(dai + tre, 3), "cau": cau}
    (noi / "cau.json").write_text(json.dumps({"goc": chung.dau_tap(noi), **du}), encoding="utf-8")
    for f in ("giong.wav", "tron.wav"):
        tieng.ghi_wav(noi / f, _tieng(tre, dai, **tieng_))
    (noi / "canh.json").write_text(json.dumps(canh or _canh(), ensure_ascii=False), encoding="utf-8")
    return chung.doc_cau(noi)


class Tap:
    def __init__(self, goc: Path, **them: Any) -> None:
        self.goc, self.noi, self.kho = goc, goc / "phim-thu", goc / "_kho_3d"
        self.noi.mkdir()
        self.kho.mkdir()
        (self.kho / "chung.py").write_text("BLENDER = (4, 5, 10)\n", encoding="utf-8")
        (self.kho / "quay_phim.py").write_text("# gia\n", encoding="utf-8")
        (goc / "gia.py").write_text(GIA, encoding="utf-8")
        self.cfg()
        self.du = _ghi(self.noi, **them)

    def cfg(self, **x: Any) -> None:
        (self.goc / "gia.json").write_text(json.dumps(x), encoding="utf-8")

    def goi(self) -> list[dict[str, Any]]:
        f = self.goc / "goi.jsonl"
        return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.is_file() else []

    def ve(self, *them: str) -> str:
        with contextlib.redirect_stdout(io.StringIO()) as ra:
            assert blender.lam([self.noi.name, *them]) == 0
        return ra.getvalue()

    def vua_ve(self, *them: str) -> dict[str, list[int]]:
        """Chạy blender.py → {cảnh: các khung Blender vừa vẽ}; không gọi Blender thì rỗng."""
        truoc = len(self.goi())
        self.ve(*them)
        moi = self.goi()[truoc:]
        assert len(moi) <= 1
        return {k: v for k, v in moi[0]["ve"].items()} if moi else {}

    def bang(self) -> dict[str, Any]:
        return json.loads((self.noi / "khung" / "khung.json").read_text(encoding="utf-8"))


@contextlib.contextmanager
def _tap(**them: Any) -> Any:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        t = Tap(Path(tmp), **them)
        lenh = [sys.executable, str(t.goc / "gia.py")]
        with patch.object(chung, "TAP", t.goc), patch.object(blender, "lenh_blender", lambda _ban: lenh):
            yield t


def _loi(ham: Any, *a: Any) -> str:
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            ham(*a)
    except chung.Loi as exc:
        return str(exc)
    raise AssertionError("phải báo lỗi")


def test_canh_sai() -> None:
    with _tap() as t:
        def sai(sua: Any) -> str:
            d = _canh()
            sua(d)
            return _loi(blender.doi_canh, d, t.du)

        c = lambda d, i=1: d["canh"][i]  # noqa: E731
        assert "kho" in sai(lambda d: d.pop("kho"))
        assert "kho" in sai(lambda d: d.update(kho="../x"))
        assert "ít nhất 1 cảnh" in sai(lambda d: d.update(canh=[]))
        assert "thứ 2" in sai(lambda d: c(d).update(ten="Gõ 1"))
        assert "cùng tên go-1" in sai(lambda d: c(d, 2).update(ten="go-1"))
        for sua, co in ((lambda d: c(d).pop("tu"), "thiếu «tu»"),
                        (lambda d: c(d).update(tu="K1"), "mốc phải là"),
                        (lambda d: c(d).update(tu=["K1", "", "0.2"]), "mốc phải là"),
                        (lambda d: c(d).update(tu=["K9"]), "không có câu «K9»"),
                        (lambda d: c(d).update(tu=["K1", "con mèo"]), "không thấy «con mèo» trong câu K1"),
                        (lambda d: c(d).update(tu=["K1", "", -2]), "phải sau cảnh mo-dau"),
                        (lambda d: c(d).update(tu=["K3", "$", 1]), "video đã hết"),
                        (lambda d: c(d)["dien"]["ngo"][0].pop("tai"), "thiếu «tai»"),
                        (lambda d: c(d)["dien"]["ngo"][0].update(tai=["K1", "mèo"]), "không thấy «mèo»"),
                        (lambda d: c(d)["dien"].update(ngo={"tai": ["K1"]}), "«dien» phải là")):
            ra = sai(sua)
            assert co in ra and "go-1" in ra and ra.startswith("canh.json") and "tiếng động" not in ra and "\n" not in ra, ra
        (t.noi / "canh.json").write_text("{", encoding="utf-8")
        assert "không đọc được canh.json" in _loi(blender.lam, ["phim-thu"])
        (t.noi / "canh.json").unlink()
        assert "không có canh.json" in _loi(blender.lam, ["phim-thu"])
        assert not t.goi()


def test_moc_va_mieng() -> None:
    with _tap() as t:
        ra = t.ve()
        assert "go-1: " in ra and "DAT" in ra and ra.count("go-1:") <= 11, ra
        goi = t.goi()[0]
        assert goi["argv"][:6] == ["-b", "--factory-startup", "--gpu-backend", "vulkan", "--python-exit-code", "1"] and goi["argv"][6] == "-P"
        v = goi["viec"]
        assert (v["rong"], v["cao"], v["fps"]) == (1080, 1920, 30)
        mo, go, tl = v["canh"]
        assert [c["khung"] for c in v["canh"]] == [9, 45, 66] and "tu" not in go and go["noi"] == "phong_ngu" and Path(go["thu_muc"]).is_absolute()
        assert go["dien"] == {"ngo": [{"net": "ngai", "t": .9}], "cuc_lo": [{"gi": "la", "den": 2.7, "t": 1.7}], "may_quay": [{"t": .2}]}, go["dien"]
        assert mo["mieng"] == {} and set(go["mieng"]) == {"ke"} and set(tl["mieng"]) == {"cuc-lo", "ke"}, "vai không nói trong cảnh thì không ghi"
        ke = go["mieng"]["ke"]  # cảnh từ giây 0,3; K1 đọc 0,5–1,5, kêu 0,5–1,2
        assert len(ke) == 45 and ke[:5] == [0] * 5 and min(ke[8:26]) > .8 and max(ke) <= 1 and ke[29:] == [0] * 16, ke
        lo, ke = tl["mieng"]["cuc-lo"], tl["mieng"]["ke"]  # cảnh từ giây 1,8: ồn 1,8–1,9 không tính; K2 2,0–3,0; K3 3,2–3,8
        assert lo[:6] == [0] * 6 and min(lo[8:34]) > .8 and lo[36:] == [0] * 30, "nhỏ tiếng vẫn mở miệng hết cỡ theo mức của chính vai đó"
        assert ke[:42] == [0] * 42 and min(ke[44:58]) > .8 and ke[60:] == [0] * 6, ke
        b = t.bang()
        assert b["nhap"] is False and b["fps"] == 30 and b["goc"] == chung.dau_phim(t.noi)
        assert [(c["ten"], c["bat"], c["khung"]) for c in b["canh"]] == [("mo-dau", 0, 9), ("go-1", 9, 45), ("tra-loi", 54, 66)]
        assert all(c["thu_muc"].startswith(c["ten"] + "-") and len(c["thu_muc"]) == len(c["ten"]) + 13 for c in b["canh"])


def test_chi_ve_lai_cho_doi() -> None:
    with _tap() as t:
        assert set(t.vua_ve()) == {"mo-dau", "go-1", "tra-loi"}
        assert t.vua_ve() == {}, "đủ khung thì không mở Blender"
        cu = {c["ten"]: c["thu_muc"] for c in t.bang()["canh"]}
        d = _canh()
        d["canh"][1]["dien"]["ngo"][0]["net"] = "vui"
        (t.noi / "canh.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        assert set(t.vua_ve()) == {"go-1"}
        assert not (t.noi / "khung" / cu["go-1"]).exists() and (t.noi / "khung" / cu["tra-loi"]).is_dir(), "dọn thư mục cũ, giữ thư mục còn dùng"
        # xê giờ mọi câu: cảnh sau không vẽ lại, chỉ vẽ khung thiếu (cảnh đầu dài thêm, cảnh cuối lệch do làm tròn)
        _ghi(t.noi, tre=.517, canh=d)
        cu = [c["thu_muc"] for c in t.bang()["canh"]]
        ve = t.vua_ve()
        assert [c["thu_muc"] for c in t.bang()["canh"]] == cu, "xê giờ không được đổi thư mục cảnh"
        assert ve.get("mo-dau") == list(range(9, 25)) and ve.get("go-1", []) == [] and all(j >= 66 for j in ve.get("tra-loi", [])), ve
        # tiếng to nhỏ đi đều: miệng không đổi. Đổi chỗ kêu trong câu: chỉ cảnh đó vẽ lại cả.
        _ghi(t.noi, tre=.517, canh=d, to=.5)
        assert t.vua_ve() == {}
        _ghi(t.noi, tre=.517, canh=d, noi_1=(.8, 1.5))
        ve = t.vua_ve()
        assert set(ve) == {"go-1"} and ve["go-1"] == list(range(45)), ve
        (t.kho / "thu").mkdir()
        (t.kho / "thu" / "nhap.py").write_text("x", encoding="utf-8")
        assert t.vua_ve() == {}, "file thử trong kho không tính"
        (t.kho / "nguoi").mkdir()
        (t.kho / "nguoi" / "ngo.py").write_text("x", encoding="utf-8")
        assert set(t.vua_ve()) == {"mo-dau", "go-1", "tra-loi"}, "đổi mô hình trong kho thì vẽ lại"
        # món: chỉ cảnh có gọi tên mới phải vẽ lại; món phần lõi dùng thì mọi cảnh
        (t.kho / "mon").mkdir()
        (t.kho / "mon" / "xe_may.py").write_text("x", encoding="utf-8")
        assert t.vua_ve() == {}, "thêm món chưa cảnh nào dùng"
        (t.kho / "mon" / "quan_an.py").write_text("x", encoding="utf-8")
        assert set(t.vua_ve()) == {"tra-loi"}
        (t.kho / "quay_phim.py").write_text('nap("dien_thoai")', encoding="utf-8")
        t.ve()
        (t.kho / "mon" / "dien_thoai.py").write_text("x", encoding="utf-8")
        assert set(t.vua_ve()) == {"mo-dau", "go-1", "tra-loi"}
        assert set(t.vua_ve("--nhap")) == {"mo-dau", "go-1", "tra-loi"}
        assert t.goi()[-1]["viec"]["rong"] == 540 and t.bang()["nhap"] is True
        assert t.vua_ve() == {} and t.bang()["nhap"] is False, "xem nháp không được làm mất khung thật"


def _doi(du: dict[str, Any], mau: int) -> dict[str, Any]:
    """Mọi câu lùi `mau` mẫu tiếng, làm tròn 3 số lẻ đúng như tieng.py ghi cau.json."""
    t = lambda x: round(x + .0004 + mau / HZ, 3)  # noqa: E731
    return {"dai": t(du["dai"]), "cau": [{**c, "tu": t(c["tu"]), "den": t(c["den"]), "chu": [[w, t(x + i * .00037)] for i, (w, x) in enumerate(c["chu"])]} for c in du["cau"]]}


def test_xe_gio_le_khong_ve_lai() -> None:
    """Đọc lại 1 câu đầu làm mọi câu sau xê một số lẻ: làm tròn lệch 1–2 phần nghìn giây không được coi là cảnh đổi."""
    with _tap() as t:
        file, khung = blender.doc_kho(t.kho), t.noi / "khung"
        ten = lambda du, co=blender.CO: [blender.nhan_canh(khung, c, co, file)["thu"].name for c in blender.doi_canh(_canh(), du)[1]]  # noqa: E731
        goc = [blender.nhan_canh(khung, c, blender.CO, file) for c in blender.doi_canh(_canh(), _doi(t.du, 0))[1]]
        assert len({json.dumps(blender.doi_canh(_canh(), _doi(t.du, m))[1][1]["viec"]) for m in range(0, 2001, 7)}) > 1, "mẫu thử phải có lệch lẻ thật"
        for c in goc:
            blender.ghi_viec(c, blender.CO, file)
        cu = [c["thu"].name for c in goc]
        for m in range(0, 2001, 7):
            assert ten(_doi(t.du, m)) == cu, f"dời {m} mẫu mà tên thư mục đổi"
        assert not set(ten(t.du, blender.NHAP)) & set(cu), "khung nháp không được nhận nhầm khung thật"
        d = _canh()
        d["canh"][1]["dien"]["ngo"][0]["tai"][2] += .01
        assert blender.nhan_canh(khung, blender.doi_canh(d, _doi(t.du, 0))[1][1], blender.CO, file)["thu"].name != cu[1], "dời mốc 0,01 giây là đổi thật"
    with _tap() as t:
        t.ve("--nhap")
        t.ve()
        cu = [c["thu_muc"] for c in t.bang()["canh"]]
        for m in (5, 11, 17, 23, 1999):
            du = _doi(t.du, m)
            (t.noi / "cau.json").write_text(json.dumps({"goc": chung.dau_tap(t.noi), **du}), encoding="utf-8")
            tieng.ghi_wav(t.noi / "giong.wav", array("h", [0] * m) + _tieng(.0004, 4))
            ve = t.vua_ve()
            assert [c["thu_muc"] for c in t.bang()["canh"]] == cu and sum(map(len, ve.values())) <= 9, (m, ve)
        assert sum(map(len, t.vua_ve("--nhap").values())) <= 9, "khung nháp cũng phải được giữ"


def test_tat_giua_chung_va_chon_canh() -> None:
    with _tap() as t:
        t.cfg(dung_sau=0)
        assert "mã 3" in _loi(blender.lam, ["phim-thu"]) and len(t.goi()) == 1, "sập mà không vẽ được khung nào thì báo, không chạy lại mãi"
        t.cfg(dung_sau=20, ma=1)
        ra = _loi(blender.lam, ["phim-thu"])
        assert len(t.goi()) == 2, "lỗi Python trong kho thì không chạy lại"
        assert "mã 1" in ra and "tắt ngang" in ra and not (t.noi / "khung" / "khung.json").exists(), ra
        t.cfg()
        assert t.vua_ve() == {"go-1": list(range(11, 45)), "tra-loi": list(range(66))}, "chỉ vẽ phần thiếu"
        assert t.bang()["canh"]
    with _tap() as t:
        t.cfg(dung_sau=50)
        assert t.ve().count("tự vẽ tiếp") == 2 and len(t.goi()) == 3, "sập giữa chừng thì tự vẽ tiếp"
        ve = [(ten, j) for x in t.goi() for ten, ds in x["ve"].items() for j in ds]
        assert len(ve) == len(set(ve)) == 120 and t.bang()["canh"], "đủ khung, không khung nào vẽ 2 lần"
    with _tap() as t:
        ra = t.ve("--canh", "go-1")
        assert "còn thiếu cảnh: mo-dau, tra-loi" in ra and not (t.noi / "khung" / "khung.json").exists(), ra
        assert set(t.goi()[0]["ve"]) == {"go-1"}
        assert set(t.vua_ve("--canh", "mo-dau", "tra-loi")) == {"mo-dau", "tra-loi"} and t.bang()["canh"]
        assert "không có cảnh: la" in _loi(blender.lam, ["phim-thu", "--canh", "la"])
        assert "--xem" in _loi(blender.lam, ["phim-thu", "--xem"])


def test_loi_cua_kho_va_blender() -> None:
    with _tap() as t:
        t.cfg(loi="không có động tác «bay»")
        assert _loi(blender.lam, ["phim-thu"]) == "không có động tác «bay»"
        t.cfg(ban="4.2.0")
        ra = _loi(blender.lam, ["phim-thu"])
        assert "4.5.10" in ra and "4.2.0" in ra, ra
        t.cfg(treo=30)
        with patch.object(blender, "TREO", 3):
            assert "treo" in _loi(blender.lam, ["phim-thu"])
        (t.kho / "chung.py").write_text("", encoding="utf-8")
        assert "BLENDER = (x, y, z)" in _loi(blender.lam, ["phim-thu"])
        (t.kho / "quay_phim.py").unlink()
        assert "thiếu kho «_kho_3d»" in _loi(blender.lam, ["phim-thu"])
        assert not t.goi()
    with patch.dict(os.environ, {"BLENDER_EXE": str(ROOT / "khong-co" / "blender.exe")}):
        ra = _loi(blender.lenh_blender, "4.5.10")
        assert "không thấy Blender 4.5.10" in ra and "khong-co" in ra, ra
    with patch.dict(os.environ, {"LOCALAPPDATA": "X:/la"}, clear=False):
        os.environ.pop("BLENDER_EXE", None)
        assert "Blender-4.5.10" in _loi(blender.lenh_blender, "4.5.10")


def test_khung_cu_va_nhap() -> None:
    assert chung.doc_phim(ROOT / "tests") is None, "tập không có canh.json là tập 2D"
    with _tap() as t:
        assert "blender.py phim-thu" in _loi(chung.doc_phim, t.noi)
        t.ve("--nhap")
        assert chung.doc_phim(t.noi)["nhap"] is True
        with patch.object(soat, "soat", lambda *_: (_ for _ in ()).throw(AssertionError("không được soát rồi mới chặn"))):
            ra = _loi(xuat.lam, ["phim-thu"])
        assert "nháp" in ra and "--nhap" in ra, ra
        t.ve()
        # khung thật bị thay bằng khung nháp trong lúc máy soát chạy: không được xuất ra file phim thật
        with patch.object(soat, "soat", lambda *_: t.ve("--nhap") and []), patch.object(xuat, "ma_hoa", lambda *_: (_ for _ in ()).throw(AssertionError("đã đi mã hóa khung nháp"))), \
                patch.object(xuat, "dung_tieng", lambda *_: None):
            assert "vẽ lại trong lúc" in _loi(xuat.lam, ["phim-thu"])
        assert not list(t.noi.glob("video/*.mp4"))
        t.ve()
        p = chung.doc_phim(t.noi)
        assert p["goc_anh"].startswith("file:") and len(p["canh"][1]["mat"]) == 45
        for doi in (lambda: (t.noi / "canh.json").write_text(json.dumps(_canh()), encoding="utf-8"),
                    lambda: tieng.ghi_wav(t.noi / "giong.wav", _tieng(0, 4, to=.7))):
            t.ve()
            doi()
            assert "đã đổi sau lần vẽ khung cuối" in _loi(chung.doc_phim, t.noi)


def test_luat_de_mat() -> None:
    def khung(o: list[int], pd: bool = False, n: int = 5, ro: float = 1, s: str = "Chào") -> list[dict[str, Any]]:
        return [{"t": round(i * .1, 2), "chu": [{"s": s, "co": 60, "o": o, "ro": ro, "pd": pd, "noi": 9}], "mat": [[400, 500, 700, 800]]} for i in range(n)]

    du = {"dai": 40, "cau": [{"k": "K1", "tu": .2, "den": 9}, {"k": "K2", "tu": 10, "den": 39}]}
    ra = soat.luat_de_mat(khung([350, 600, 750, 660]), du)
    assert [x["ma"] for x in ra] == ["mat:Chào:K1"] and "0.5 giây" in ra[0]["gi"], ra
    assert soat.luat_de_mat(khung([0, 600, 450, 660]), du) == [], "lấn dưới 15%"
    assert soat.luat_de_mat(khung([350, 600, 750, 660], n=2), du) == [] and soat.luat_de_mat(khung([350, 600, 750, 660], ro=.3), du) == []
    pd = khung([450, 600, 550, 660], pd=True, s="một") + khung([450, 600, 550, 660], pd=True, s="hai")
    assert [x["ma"] for x in soat.luat_de_mat(pd, du)] == ["mat:phụ đề:K1"]
    dau = khung([450, 600, 550, 660], pd=True)
    nhieu = [{**k, "t": round(k["t"] + t, 2)} for t in (1, 4, 30) for k in dau]
    ra = soat.danh_so(soat.luat_de_mat(nhieu, du))
    assert [(x["ma"], x["giay"]) for x in ra] == [("mat:phụ đề:K1", 1), ("mat:phụ đề:K1#2", 4), ("mat:phụ đề:K2", 30)], ra
    assert len(soat.bo_qua(ra, {"mat:phụ đề:K1": "cố ý che mặt"})[0]) == 2, "bỏ qua 1 chỗ không được che chỗ khác"
    assert soat.luat_de_mat([{"t": 0, "chu": []}], du) == [], "tập 2D"


CANH_JS = """const ve = (t) => { phim(); chu("TRÊN MẶT", 540, 680, 80, "#fff"); chu("thoải mái", 540, 1100, 80, "#fff"); chu("chìm nghỉm", 540, 1300, 80, "#3c5080"); };
const CANH = { K1: ve, K2: ve, K3: ve };"""


def _dung_yen(yen: bool) -> dict[str, Any]:
    d = _canh()
    for c in d["canh"]:
        c.update(dung_yen=yen, mau=80, o_mat=[[350, 550, 750, 750]])
    return d


def test_trang_ve_va_may_soat_that() -> None:
    if not tim_edge():
        print("BO QUA: máy không có Edge")
        return
    with _tap(dai=12.0, canh=_dung_yen(False)) as t:
        t.ve()
        (t.noi / "canh.js").write_text(CANH_JS, encoding="utf-8")
        diem = "(async () => {{ await choKhung({0}); render({0}); return [...ctx.getImageData(5, 5, 1, 1).data].join(); }})()"
        with chung.mo_trang(t.noi, t.du) as e:
            for giay, j in ((0, 0), (.2, 6), (1.0, 21), (1.8, 0), (2.5, 21), (11.99, 305)):
                assert e.js(diem.format(giay)) == f"{j * 3 % 256},80,128,255", (giay, e.js(diem.format(giay)))
            assert e.js("ANH.size") <= 2 and e.js("JSON.stringify(matTai(1))") == "[[350,550,750,750]]"
            assert "chưa nạp ảnh khung" in _loi(chung.js, e, "render(5)"), "không được âm thầm vẽ khung cũ"
            (t.noi / "khung" / t.bang()["canh"][1]["thu_muc"] / "0030.jpg").unlink()
            ra = _loi(chung.js, e, "choKhung(1.3).then(() => 1)")
            assert "go-1" in ra and "khung 30" in ra, ra
        t.vua_ve()
        dong = soat.do_hinh(t.noi, t.du)
        assert soat.luat_dung_hinh(dong["doi"], t.du) == [], "cảnh đang động không được báo đứng hình"
        assert [x["ma"] for x in soat.luat_de_mat(dong["khung"], t.du)] == ["mat:TRÊN MẶT:K1"], soat.luat_de_mat(dong["khung"], t.du)
        with contextlib.redirect_stdout(io.StringIO()) as ra_soi:
            assert soi.lam(["phim-thu", "0.5", "2.5"]) == 0, ra_soi.getvalue()
        _ghi(t.noi, dai=12.0, canh=_dung_yen(True))
        t.ve("--nhap")
        yen = soat.do_hinh(t.noi, t.du)
        assert [x["ma"] for x in soat.luat_chim(yen["khung"])] == ["chim:chìm nghỉm"], soat.luat_chim(yen["khung"])
        assert soat.luat_dung_hinh(yen["doi"], t.du), "phim đứng yên 12 giây thì phải báo"
        with patch.object(soat, "nghe", lambda *_: []), contextlib.redirect_stdout(io.StringIO()) as ra_soat:
            con = soat.soat(t.noi, t.du)
        assert "khung nháp" in ra_soat.getvalue() and any(x["ma"].startswith("mat:TRÊN MẶT:K1@") for x in con), ra_soat.getvalue()


def test_khung_chat() -> None:
    if not tim_edge():
        print("BO QUA: máy không có Edge")
        return
    chat = """const CHAT = { ngay: "04/02/2022", tin: [{ s: "Hôm nào rảnh" }, { s: "Ê.", toi: true, tu: 3 }], cham: [[3.4, 3.8]],
      go: [[1, 2, "Ê, khỏe không?"], [2.2, 2.6, "Ê, khỏe không?", "xoa"]] };
    const ve = (t) => { g.fillStyle = "#304070"; g.fillRect(0, 0, W, H); khungChat(t, CHAT, { hien: t < 3.9 ? 1 : 0 }); }, CANH = { K1: ve, K2: ve, K3: ve };"""
    with _tap() as t:
        (t.noi / "canh.json").unlink()
        (t.noi / "canh.js").write_text(chat, encoding="utf-8")
        with chung.mo_trang(t.noi, t.du) as e:
            go = lambda x: e.js(f"chuDangGo({x}, CHAT.go)")  # noqa: E731
            assert [go(x) for x in (.5, 1.5, 2.1, 2.4, 2.7)] == ["", "Ê, khỏe", "Ê, khỏe không?", "Ê, khỏe", ""]
            assert "đã đổi" not in e.js("render(3.5); render(3.95); 'ok'")
        do = soat.do_hinh(t.noi, t.du)
        assert soat.luat_chim(do["khung"]) == [] and soat.luat_de(do["khung"]) == [], (soat.luat_chim(do["khung"]), soat.luat_de(do["khung"]))
        thay_luc = lambda a, b: {c["s"] for k in do["khung"] if a < k["t"] < b for c in k["chu"] if not c["pd"]}  # noqa: E731
        assert {"Hôm nào rảnh", "04/02/2022"} <= thay_luc(1, 2.9)
        thay = thay_luc(3.4, 3.7)  # 3 hàng: ngày trôi lên khuất, không được đè lên thanh tên
        assert {"Ê.", "Hôm nào rảnh"} <= thay and "04/02/2022" not in thay, thay
        assert not [c for k in do["khung"] if k["t"] > 3.92 for c in k["chu"] if not c["pd"]], "hien = 0 thì không vẽ gì"


def test_xuat_ghi_gio_luc_bat_dau() -> None:
    """Sửa canh.js lúc đang xuất: video phải mang giờ lúc bắt đầu để lam_tap.py thấy nó cũ hơn canh.js."""
    chu = (ROOT / "scripts" / "tap" / "xuat.py").read_text(encoding="utf-8")
    assert chu.index("bat_dau = time.time()") < chu.index("doc_cau(noi)") and chu.index("shutil.move(mp4, ra_mp4)") < chu.index("os.utime(ra_mp4, (bat_dau, bat_dau))")


def test_xuat_that() -> None:
    if not tim_edge():
        print("BO QUA: máy không có Edge")
        return
    d = _dung_yen(False)
    d["canh"] = d["canh"][:2]  # video 1,5 giây chỉ có câu K1: bỏ cảnh và mục neo vào câu sau
    del d["canh"][1]["dien"]
    with _tap(dai=1.5, canh=d) as t:
        (t.noi / "canh.js").write_text("const ve = () => phim(); const CANH = { K1: ve, K2: ve, K3: ve };", encoding="utf-8")
        du = {"dai": 1.5, "cau": t.du["cau"][:1]}
        (t.noi / "cau.json").write_text(json.dumps({"goc": chung.dau_tap(t.noi), **du}), encoding="utf-8")
        t.ve()
        with patch.object(soat, "soat", lambda *_: []), contextlib.redirect_stdout(io.StringIO()) as ra:
            assert xuat.lam(["phim-thu"]) == 0, ra.getvalue()
        assert "45 khung" in ra.getvalue(), ra.getvalue()
        assert "không hiểu" in _loi(xuat.lam, ["phim-thu", "--nhah"])
        t.ve("--nhap")
        with patch.object(soat, "soat", lambda *_: [{"ma": "x", "giay": 0, "gi": "x"}]), contextlib.redirect_stdout(io.StringIO()) as ra:
            assert xuat.lam(["phim-thu", "--nhap"]) == 0, "bản nháp còn lỗi vẫn xuất để chấm"
        assert (t.noi / "video" / "a-nhap.mp4").is_file() and (t.noi / "video" / "a-nhap.srt").is_file()
        mp4 = t.noi / "video" / "a.mp4"
        p = subprocess.run([xuat.dsp._require_bin("ffmpeg"), "-v", "error", "-i", str(mp4), "-vf", r"select=eq(n\,30),scale=1:1,format=rgb24", "-frames:v", "1",
                            "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=60)
        # khung 30 là khung 21 của cảnh go-1: (63, 80, 128), trừ phần phụ đề đã tắt
        assert all(abs(a - b) <= 8 for a, b in zip(p.stdout, (63, 80, 128))), list(p.stdout)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
