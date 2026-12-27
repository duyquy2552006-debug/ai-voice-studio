"""Test kho 3D bị sửa trong lúc và sau lúc vẽ: không mất khung, không dùng nhầm hình cũ, khung nháp không lọt vào bản thật. Không cần Blender."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "tap"), str(ROOT / "tests")]

import blender  # noqa: E402
import chung  # noqa: E402
import soat  # noqa: E402
import xuat  # noqa: E402
from test_tap_phim import GIA, _loi, _tap  # noqa: E402

# Blender giả: đang vẽ thì có người sửa file của kho
SUA_KHO = GIA.replace("for c in viec", """if cfg.get("sua"):
    (DAY / "_kho_3d" / cfg["sua"]).write_text("ban moi", encoding="utf-8")
for c in viec""", 1)


def _mon(t: object, ten: str, noi_dung: str) -> None:
    (t.kho / "mon").mkdir(exist_ok=True)
    (t.kho / "mon" / f"{ten}.py").write_text(noi_dung, encoding="utf-8")


def test_sua_kho_luc_dang_ve() -> None:
    assert SUA_KHO != GIA
    with _tap() as t:
        (t.goc / "gia.py").write_text(SUA_KHO, encoding="utf-8")
        _mon(t, "quan_an", "ban cu")
        t.cfg(sua="mon/quan_an.py")
        ra = _loi(blender.lam, ["phim-thu"])
        assert "kho đổi trong lúc đang vẽ" in ra and "tra-loi" in ra and "go-1" not in ra, ra
        anh = list((t.noi / "khung").glob("*/*.jpg"))
        assert len(anh) == 120 and not (t.noi / "khung" / "khung.json").exists(), "không được xóa khung vừa vẽ"
        t.cfg()
        assert set(t.vua_ve()) == {"tra-loi"}, "chạy lại chỉ vẽ cảnh dùng món đã đổi"
    with _tap() as t:
        (t.goc / "gia.py").write_text(SUA_KHO, encoding="utf-8")
        _mon(t, "xe_may", "x")
        t.cfg(sua="mon/xe_may.py")
        assert set(t.vua_ve()) == {"mo-dau", "go-1", "tra-loi"} and t.bang()["canh"], "món không cảnh nào dùng thì vẽ bình thường"
        assert len(list((t.noi / "khung").glob("*/*.jpg"))) == 120
    with _tap() as t:
        (t.goc / "gia.py").write_text(SUA_KHO, encoding="utf-8")
        t.cfg(sua="quay_phim.py", dung_sau=50)
        assert "kho đổi" in _loi(blender.lam, ["phim-thu"]) and len(t.goi()) == 1, "Blender sập mà kho đã đổi thì không vẽ tiếp"


def test_mon_dung_mon() -> None:
    with _tap() as t:
        _mon(t, "quan_an", "from mon.ban_ghe import ban")
        _mon(t, "ban_ghe", "from mon.van_go import van")
        _mon(t, "van_go", "from mon.quan_an import x")  # gọi vòng tròn cũng không được treo
        t.ve()
        _mon(t, "van_go", "from mon.quan_an import x  # doi")
        assert set(t.vua_ve()) == {"tra-loi"}, "món của món đổi thì cảnh cũng phải vẽ lại"


def test_sua_kho_sau_khi_ve() -> None:
    with _tap() as t:
        _mon(t, "quan_an", "a")
        t.ve()
        assert chung.doc_phim(t.noi)
        _mon(t, "xe_may", "x")
        assert chung.doc_phim(t.noi), "thêm món không cảnh nào dùng thì khung vẫn đúng"
        _mon(t, "quan_an", "b")
        ra = _loi(chung.doc_phim, t.noi)
        assert "kho 3D đã đổi" in ra and "mon/quan_an.py" in ra and "blender.py phim-thu" in ra, ra
        t.ve()
        (t.kho / "quay_phim.py").write_text("# khac", encoding="utf-8")
        assert "quay_phim.py" in _loi(chung.doc_phim, t.noi)
        t.ve()
        b = t.bang()
        del b["kho"]
        (t.noi / "khung" / "khung.json").write_text(json.dumps(b), encoding="utf-8")
        assert "bản cũ" in _loi(chung.doc_phim, t.noi)
        assert t.vua_ve() == {} and chung.doc_phim(t.noi), "bảng cũ thì chỉ ghi lại bảng, không vẽ lại"


def test_ve_nhap_luc_dang_xuat() -> None:
    with _tap() as t:
        t.ve()

        def ma_hoa(*_a: object) -> object:
            t.ve("--nhap")
            return None

        with patch.object(soat, "soat", lambda *_: 0), patch.object(xuat, "ma_hoa", ma_hoa), patch.object(xuat.mx, "_video_args", lambda _j: ([], [])), \
                patch.object(xuat, "dung_tieng", lambda *_: Path("x")), patch.object(xuat.mx, "_join", lambda *_: (_ for _ in ()).throw(AssertionError("phải chặn trước khi ghép"))):
            assert "vẽ lại trong lúc đang xuất" in _loi(xuat.lam, ["phim-thu"])
        assert not list(t.noi.glob("video/*.mp4"))


DU = {"dai": 61, "cau": [{"k": "K1", "tu": 0, "den": 60}]}


def test_cham_mat_roi_rac() -> None:
    def khung(gio: list[float]) -> list[dict]:
        return [{"t": g, "chu": [{"s": "một", "co": 60, "o": [450, 600, 550, 660], "ro": 1, "pd": True, "noi": 9}], "mat": [[400, 500, 700, 800]]} for g in gio]

    assert soat.luat_de_mat(khung([1, 30, 60]), DU) == [], "chạm 3 lần rời rạc không phải lỗi"
    ra = soat.luat_de_mat(khung([1, 30, 30.1, 30.2, 30.3]), DU)
    assert len(ra) == 1 and ra[0]["giay"] == 30 and "0.4 giây" in ra[0]["gi"], ra


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
