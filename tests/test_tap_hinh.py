"""Test vẽ thưa hình (canh.json «hinh»: 30, 15, 10 hình mỗi giây): vẽ ít khung hơn mà video vẫn đủ 30 khung/giây, đúng giờ. Không cần Blender."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "tap"), str(ROOT / "tests")]

import blender  # noqa: E402
import chung  # noqa: E402
from edge_cdp import tim_edge  # noqa: E402
from test_tap_phim import GIA, _canh, _loi, _tap  # noqa: E402

# Blender giả vẽ mọi khung; bản này chỉ vẽ khung kho được giao
GIA_THUA = GIA.replace('range(c["khung"])', 'range(0, c["khung"], c.get("buoc", 1))')


def _thua() -> dict:
    d = _canh()
    d["hinh"] = 15
    d["canh"][1]["hinh"] = 30  # cảnh hét, run nhanh thì vẽ đủ
    return d


def test_ve_thua() -> None:
    assert GIA_THUA != GIA
    with _tap(canh=_thua()) as t:
        (t.goc / "gia.py").write_text(GIA_THUA, encoding="utf-8")
        ve = t.vua_ve()
        assert ve["mo-dau"] == list(range(0, 9, 2)) and ve["go-1"] == list(range(45)) and ve["tra-loi"] == list(range(0, 66, 2)), ve
        assert [(c["khung"], c["buoc"]) for c in t.bang()["canh"]] == [(9, 2), (45, 1), (66, 2)], "số khung của video không đổi"
        assert t.vua_ve() == {}, "đủ hình thì không mở Blender"
        cu = {c["ten"]: c["thu_muc"] for c in t.bang()["canh"]}
        (t.noi / "khung" / cu["tra-loi"] / "0004.jpg").unlink()
        assert t.vua_ve() == {"tra-loi": [4]}, "thiếu 1 hình thì vẽ bù đúng hình đó"
        d = _thua()
        d["canh"][2]["hinh"] = 30
        (t.noi / "canh.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        assert set(t.vua_ve()) == {"tra-loi"}, "đổi số hình của 1 cảnh thì chỉ vẽ lại cảnh đó"
        (t.kho / "kiem_kho.py").write_text("x", encoding="utf-8")
        assert t.vua_ve() == {}, "sửa máy kiểm kho không làm đổi hình"


def test_hinh_sai() -> None:
    with _tap() as t:
        for x in (24, 0, "15", True, None):
            d = _canh()
            d["hinh"] = x
            assert "chỉ nhận 30, 15, 10" in _loi(blender.doi_canh, d, t.du), x


def test_trang_ve_giu_hinh() -> None:
    if not tim_edge():
        print("BỎ QUA: máy không có Edge")
        return
    with _tap(canh=_thua()) as t:
        (t.goc / "gia.py").write_text(GIA_THUA, encoding="utf-8")
        t.ve()
        (t.noi / "canh.js").write_text('const CANH = Object.fromEntries(["K1", "K2", "K3"].map((k) => [k, () => phim()]));', encoding="utf-8")
        with chung.mo_trang(t.noi, t.du) as e:
            for f, hinh in ((0, 0), (1, 0), (2, 2), (8, 8), (9, 0), (10, 1), (53, 44), (54, 0), (55, 0), (57, 2), (119, 64)):
                url = chung.js(e, f"viTri({f}/30).url")
                assert url.endswith(f"/{hinh:04}.jpg"), (f, url)
                chung.js(e, f"choKhung({f}/30)")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
