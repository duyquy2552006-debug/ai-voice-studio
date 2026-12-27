"""Test phim phác (phac.py), tờ soi (soi_phim.py), giới hạn số Blender. Kho giả, Blender giả là 1 script Python; cần ffmpeg, không cần mạng."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "tap"), str(ROOT / "tests")]

import blender  # noqa: E402
import chung  # noqa: E402
import phac  # noqa: E402
import soi_phim  # noqa: E402
from test_tap_phim import GIA, _canh, _loi, _tap  # noqa: E402

BMP = GIA[GIA.index("def bmp("):GIA.index("ghi, tong")]
# Kho giả có đủ tên mà phac_ve.py cần; phac_ve.py thật chạy bằng Python thường.
KHO = {
    "chung.py": "BLENDER = (4, 5, 10)\n",
    "truong_quay.py": "import os, struct\nfrom pathlib import Path\nMAU = [0]\n" + BMP + "\ndef chup(f):\n    bmp(Path(f), MAU[0], 80, 128, 72, 128)\n",
    "quay_phim.py": """import json, os
from pathlib import Path
import truong_quay as tq
class Noi:
    DEN = {"toi": 1}
class Phim:
    def __init__(self, r, c): assert (r, c) == (720, 1280)
    def vao(self, ten): return Noi()
    def den(self, d): pass
    def dat(self, c, noi, t):
        if c["dien"].get("sap"):
            os._exit(11)
        if c["dien"].get("loi"):
            raise ValueError("không có động tác «bay»")
        tq.MAU[0] = c["dien"]["mau"]
def kiem_canh(noi, c): return "toi"
""",
}
GIA_PHAC = """import runpy, sys
sys.stdout.reconfigure(encoding="utf-8")
if "--version" in sys.argv:
    print("Blender 4.5.10 LTS"); sys.exit(0)
runpy.run_path(sys.argv[sys.argv.index("-P") + 1], run_name="__main__")
"""
BANG = """O = [
  {"cau": "Đám cưới tui, có đứa lục thùng tiền mừng.", "nghi": .3, "tieng": [["giay", .2, 1], ["guoc", .5, 1]], "canh": {"noi": "phong", "dien": {"mau": 10}}},
  {"cau": "", "nghi": .8, "t": .5, "canh": {"noi": "phong", "dien": {"mau": 90}}},
  {"cau": "«Ủa?»", "nghi": .5, "tieng": [["bung", .1, 1], ["tach", .3, 1]], "canh": {"noi": "phong", "dien": {"mau": 200}}},
]
"""


@contextlib.contextmanager
def _phim() -> Iterator[Path]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        goc = Path(tmp)
        (goc / "_kho_3d").mkdir()
        (goc / "thu").mkdir()
        for ten, chu in KHO.items():
            (goc / "_kho_3d" / ten).write_text(chu, encoding="utf-8")
        (goc / "gia.py").write_text(GIA_PHAC, encoding="utf-8")
        (goc / "thu" / "phac.py").write_text(BANG, encoding="utf-8")
        with patch.object(chung, "TAP", goc), patch.object(blender, "lenh_blender", lambda _b: [sys.executable, str(goc / "gia.py")]):
            yield goc / "thu"


def _lam(ham: Any, *ds: str) -> str:
    with contextlib.redirect_stdout(io.StringIO()) as ra:
        assert ham(list(ds)) == 0
    return ra.getvalue()


def test_phu_de_va_gio() -> None:
    dong = phac.cat_phu_de("Tui nhìn kỹ cái đứa đó. Trời đất. Là Ngơ, thằng bạn thân nhất của tui.")
    assert dong[0] == "Tui nhìn kỹ cái đứa đó." and dong[1] == "Trời đất." and " ".join(dong).endswith("của tui."), dong
    assert all(2 <= len(x.split()) <= 8 for x in dong) and phac.cat_phu_de("") == []
    o = lambda cau, nghi=.5: {"cau": cau, "nghi": nghi, "tieng": [["guoc", .1, 1]]}  # noqa: E731
    khung, phu, am = phac.xep([o("một hai ba"), o("", 0), o("bốn")])
    assert khung[1] == 24, "ô im tối thiểu 0,8 giây"
    assert [x[2] for x in phu] == ["một hai ba", "bốn"] and all(a < b for a, b, _ in phu) and phu[1][0] > sum(khung[:2]) / 30
    assert [round(t, 2) for t, *_ in am] == [.1, round(khung[0] / 30 + .1, 2), round(sum(khung[:2]) / 30 + .1, 2)]


def test_ve_va_ghep() -> None:
    with _phim() as noi:
        ra = _lam(phac.lam, "thu")
        assert "DAT" in ra and "3 ô" in ra, ra
        mp4 = noi / "thu.mp4"
        out = json.loads(subprocess.run([phac.dsp._require_bin("ffprobe"), "-v", "error", "-show_entries", "stream=codec_type,width,height,duration", "-of", "json", str(mp4)],
                                        capture_output=True, check=True, text=True).stdout)["streams"]
        s = {x["codec_type"]: x for x in out}
        dai = sum(phac.xep(phac.doc_bang(noi)[1])[0]) / 30
        assert (s["video"]["width"], s["video"]["height"]) == (720, 1280) and all(abs(float(x["duration"]) - dai) < .15 for x in s.values()), (s, dai)
        cu = {f.name: f.stat().st_mtime_ns for f in (noi / "o").glob("*.jpg")}
        time.sleep(.02)
        _lam(phac.lam, "thu", "1")
        moi = {f.name: f.stat().st_mtime_ns for f in (noi / "o").glob("*.jpg")}
        assert [k for k in cu if cu[k] != moi[k]] == ["01.jpg"], "chỉ vẽ lại ô được chọn"


def test_chen_o_thi_khong_ghep_tranh_lech() -> None:
    """Chèn 1 ô giữa bảng: các ô sau dồn số, tranh cũ nay thuộc ô khác nên phải vẽ lại, không được ghép."""
    with _phim() as noi:
        _lam(phac.lam, "thu")
        (noi / "phac.py").write_text(BANG.replace('  {"cau": "", ', '  {"cau": "chen vào", "canh": {"noi": "phong", "dien": {"mau": 50}}},\n  {"cau": "", '), encoding="utf-8")
        assert "tranh ô 2, 3" in _loi(phac.lam, ["thu", "1"])
        assert "4 ô" in _lam(phac.lam, "thu", "2", "3")
        (noi / "phac.py").write_text((noi / "phac.py").read_text(encoding="utf-8").replace("chen vào", "đổi lời thôi"), encoding="utf-8")
        assert "4 ô" in _lam(phac.lam, "thu", "--ghep"), "chỉ đổi lời thì tranh vẫn dùng được"


def test_o_loi_thi_dung_va_bo_tranh_cu() -> None:
    with _phim() as noi:
        _lam(phac.lam, "thu")
        cu = (noi / "thu.mp4").read_bytes()
        (noi / "phac.py").write_text(BANG.replace('"mau": 90', '"loi": 1').replace('"mau": 200', '"loi": 1'), encoding="utf-8")
        ra = _loi(phac.lam, ["thu"])
        assert "ô 1" in ra and "ô 2" in ra and "bay" in ra, "báo hết các ô lỗi 1 lần"
        assert sorted(f.name for f in (noi / "o").glob("*.jpg")) == ["00.jpg"], "tranh cũ của ô lỗi phải mất"
        assert "thiếu tranh ô 1, 2" in _loi(phac.lam, ["thu", "--ghep"]) and (noi / "thu.mp4").read_bytes() == cu
        p = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import chung, phac; from pathlib import Path; chung.TAP = Path(sys.argv[2]); sys.argv = ['phac.py', 'thu', '--ghep']; sys.exit(chung.chay(phac.lam, ''))",
                            str(ROOT / "scripts" / "tap"), str(noi.parent)], capture_output=True, text=True, encoding="utf-8")
        assert p.returncode == 1 and "thiếu tranh" in p.stderr, "lệnh hỏng phải thoát mã 1"
        (noi / "phac.py").write_text(BANG.replace('"mau": 200', '"sap": 1'), encoding="utf-8")
        assert "mã 11" in _loi(phac.lam, ["thu"]) and len(list((noi / "o").glob("*.jpg"))) == 2, "sập mãi 1 chỗ thì dừng"
        (noi / "phac.py").write_text("O = [", encoding="utf-8")
        assert "SyntaxError" in _loi(phac.lam, ["thu"])
        (noi / "phac.py").write_text(BANG.replace('"guoc"', '"trống"'), encoding="utf-8")
        assert "trống" in _loi(phac.lam, ["thu"])
        assert "không có ô 9" in (lambda: ((noi / "phac.py").write_text(BANG, encoding="utf-8"), _loi(phac.lam, ["thu", "9"]))[1])()


def test_soi_phim() -> None:
    with _tap() as t:
        # Blender giả của test_tap_phim vẽ mọi khung; ở đây chỉ vẽ khung được dặn, như quay_phim.py thật.
        gia = GIA.replace("    for j in range(c[\"khung\"]):", "    for j in [int(x) for x in sys.argv[sys.argv.index(\"--\") + 2:]] or range(c[\"khung\"]):")
        assert gia != GIA
        (t.goc / "gia.py").write_text(gia, encoding="utf-8")
        lenh: list[list[str]] = []
        that = soi_phim.subprocess.run
        with patch.object(soi_phim.subprocess, "run", lambda x, **k: (lenh.append(x) if "-filter_complex" in x else None, that(x, **k))[1]):
            ra = _lam(soi_phim.lam, "phim-thu", "4")
        assert "3 cảnh x 4 ảnh" in ra and (t.noi / "soi_phim.jpg").stat().st_size > 500, ra
        assert [len(v) for g in t.goi() for v in g["ve"].values()] == [4, 4, 4] and t.goi()[1]["viec"]["canh"][0]["mieng"]["ke"]
        dai = max(len(" ".join(map(str, x))) for x in lenh)
        assert len(lenh) == 4 and dai < 32000 / 8, f"mỗi hàng 1 lệnh ngắn, không dồn hết vào 1 lệnh: {len(lenh)} lệnh, dài {dai}"
        d = _canh()
        d["canh"] = d["canh"][1:2]
        del d["canh"][0]["dien"]["cuc_lo"]
        d["ket"] = ["K1", "$"]
        (t.noi / "canh_pho.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        _lam(soi_phim.lam, "phim-thu", "2", "--tep", "pho")
        v = t.goi()[-1]["viec"]["canh"][0]
        assert v["khung"] == 36 and (t.noi / "soi_phim_pho.jpg").is_file(), v["khung"]  # 0,3 → 1,5 giây
        t.cfg(loi="không có góc «bay»")
        assert "bay" in _loi(soi_phim.lam, ["phim-thu"]) and not (t.noi / "soi_phim.jpg").exists(), "lỗi thì không để tờ cũ"
        t.cfg(treo=30)
        with patch.object(blender, "TREO", 2):
            assert "treo" in _loi(soi_phim.lam, ["phim-thu", "2", "go-1"])
        with blender.cho_luot(t.kho), blender.cho_luot(t.kho):
            pass  # treo xong phải nhả chỗ
        assert "không có cảnh: la" in _loi(soi_phim.lam, ["phim-thu", "la"])


def test_toi_da_2_blender() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        kho, vao = Path(tmp), []

        def thu_ba() -> None:
            with blender.cho_luot(kho):
                vao.append(time.monotonic())

        with contextlib.redirect_stdout(io.StringIO()) as ra, blender.cho_luot(kho):
            with blender.cho_luot(kho):
                luong = threading.Thread(target=thu_ba)
                luong.start()
                time.sleep(1.3)
                assert not vao and "chờ tới lượt" in ra.getvalue()
            luong.join(5)
            assert vao, "có người xong thì người chờ vào"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
