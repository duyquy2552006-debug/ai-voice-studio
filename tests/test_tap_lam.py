"""Test 1 lệnh làm tập (scripts/tap/lam_tap.py): chỉ làm lại bước đã cũ, dừng khi có bước hỏng, không bao giờ tự mua giọng.
Các bước thật được thay bằng bản ghi lại lời gọi; mỗi bước có test riêng ở file của nó."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "tap")]

import chung  # noqa: E402
import lam_tap  # noqa: E402


class Gia:
    """Tập giả: tieng/khung = True là còn mới; goi = các bước đã chạy, theo thứ tự."""

    def __init__(self, noi: Path) -> None:
        self.noi, self.goi = noi, []
        self.tieng, self.khung, self.nhap = False, False, False
        self.loi_soat: list[dict[str, Any]] = []
        self.ma: dict[str, int] = {}
        self.gia, self.giong_goc = 270, "x"

    def doc_cau(self, _noi: Path) -> dict[str, Any]:
        if not self.tieng:
            raise chung.Loi("chưa ghép tiếng, chạy: tieng.py thu")
        return {"dai": 5, "cau": [], **({"giong_goc": self.giong_goc} if self.giong_goc else {})}

    def doc_phim(self, noi: Path) -> dict[str, Any] | None:
        if not (noi / "canh.json").is_file():
            return None
        if not self.khung:
            raise chung.Loi("chưa vẽ đủ khung 3D, chạy lại: blender.py thu")
        return {"nhap": self.nhap}

    def buoc(self, ten: str) -> Any:
        def lam(ds: list[str]) -> int:
            self.goi.append(" ".join([ten, *ds[1:]]))
            if ten == "tieng":
                self.tieng = True
            if ten == "blender":
                self.khung, self.nhap = True, "--nhap" in ds
            if ten == "doc" and self.gia > int(ds[2]):  # như doc.py: quá trần thì không bấm, trả 1
                return 1
            return self.ma.get(ten, 0)
        return lam

    def soat(self, _noi: Path, _du: Any, chi_tieng: bool = False) -> list[dict[str, Any]]:
        self.goi.append("soat" + (" tieng" if chi_tieng else ""))
        return self.loi_soat


@contextlib.contextmanager
def _tap(phim: bool = True, giong: bool = True) -> Iterator[Gia]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        noi = Path(tmp) / "thu"
        noi.mkdir()
        (noi / "tap.json").write_text(json.dumps({"ten": "thu", "loi": [["K1", "Chào bạn."]]}), encoding="utf-8")
        for f in ("giong.wav", "tron.wav"):
            (noi / f).write_bytes(b"x")
        if giong:
            (noi / "du_an.txt").write_text("20261227-000000-abcdef", encoding="utf-8")
        if phim:
            (noi / "canh.json").write_text("{}", encoding="utf-8")
        g = Gia(noi)
        with patch.object(chung, "TAP", Path(tmp)), patch.object(lam_tap, "doc_cau", g.doc_cau), patch.object(lam_tap, "doc_phim", g.doc_phim), \
                patch.object(lam_tap.soat, "soat", g.soat), contextlib.ExitStack() as st:
            for ten in ("tieng", "blender", "xuat", "doc", "phac"):
                st.enter_context(patch.object(getattr(lam_tap, ten), "lam", g.buoc(ten)))
            yield g


def _chay(*ds: str) -> tuple[int, str]:
    with contextlib.redirect_stdout(io.StringIO()) as ra:
        ma = lam_tap.lam(list(ds))
    return ma, ra.getvalue()


def _loi(*ds: str) -> str:
    try:
        _chay(*ds)
    except chung.Loi as exc:
        return str(exc)
    raise AssertionError("phải báo lỗi")


def test_nhap_chi_lam_buoc_cu() -> None:
    with _tap() as g:
        ma, ra = _chay("thu", "nhap")
        assert ma == 0 and g.goi == ["tieng", "blender --nhap", "xuat --nhap"], g.goi
        assert "cham_video.py" in ra and "thu-nhap.mp4" in ra, "nhắc bước kế: Claude xem, Gemini chấm"
        g.goi.clear()
        _chay("thu", "nhap")
        assert g.goi == ["xuat --nhap"], "không gì đổi thì chỉ xuất"
        g.goi.clear()
        g.nhap = False
        _chay("thu", "nhap")
        assert g.goi == ["xuat --nhap"] and not g.nhap, "đã có khung thật còn mới thì dùng luôn, không vẽ nháp đè"
        (g.noi / "tron.wav").unlink()
        g.goi.clear()
        _chay("thu", "nhap")
        assert g.goi[0] == "tieng", "mất file tiếng thì ghép lại"


def test_that_soat_tieng_truoc_khi_ve() -> None:
    with _tap() as g:
        _chay("thu", "that")
        assert g.goi == ["tieng", "soat tieng", "blender", "xuat"], g.goi
        g.goi.clear()
        g.nhap = True
        _chay("thu", "that")
        assert g.goi == ["soat tieng", "blender", "xuat"], "khung đang là nháp thì vẽ lại bản thật"
        g.goi.clear()
        g.khung, g.loi_soat = False, [{"ma": "voi:K1"}]
        ma, ra = _chay("thu", "that")
        assert ma == 1 and g.goi == ["soat tieng"] and "chưa vẽ" in ra, "tiếng còn lỗi thì không tốn giờ vẽ"


def test_tap_2d_va_buoc_hong() -> None:
    with _tap(phim=False) as g:
        _chay("thu", "that")
        assert g.goi == ["tieng", "xuat"], g.goi
    with _tap() as g:
        g.ma["blender"] = 1
        assert _chay("thu", "nhap")[0] == 1 and g.goi == ["tieng", "blender --nhap"], "bước hỏng thì dừng"
    with _tap() as g:
        g.ma["xuat"] = 1
        ma, ra = _chay("thu", "that")
        assert ma == 1 and "XONG" not in ra
    with _tap(giong=False) as g:
        assert "chưa có giọng" in _loi("thu", "nhap") and "gia" in _loi("thu", "that") and not g.goi


def test_doi_loi_ma_chua_doc_lai() -> None:
    """Đổi lời xong mà giọng còn của lời cũ: nhắc xem giá, không ghép giọng cũ vào lời mới."""
    du_an = lambda *nhip, giong="chào bạn": {"scenes": [{"beats": [{"text": t, "say": s} for t, s in nhip]}], "segments": [{"key": giong}]}  # noqa: E731
    with _tap() as g:
        with patch.object(lam_tap.motion_store, "load_project", lambda _m: du_an(("Chào bạn cũ.", ""))):
            bao = _loi("thu", "nhap")
            assert "K1" in bao and "lam_tap.py thu gia" in bao and not g.goi, bao
            assert "lam_tap.py thu gia" in _chay("thu")[1]
        for con in (du_an(("Chào  bạn.", "")), du_an(("x", "Chào bạn."))):  # khác khoảng trắng, hoặc lời đọc ghi riêng: vẫn khớp
            with patch.object(lam_tap.motion_store, "load_project", lambda _m, con=con: con):
                assert _chay("thu", "nhap")[0] == 0
        # «bo_cum»: lời đã bỏ cụm mà dự án còn nguyên cụm là đúng cách dùng, không phải lời cũ.
        cu = (g.noi / "tap.json").read_text(encoding="utf-8")
        (g.noi / "tap.json").write_text(json.dumps({**json.loads(cu), "bo_cum": {"K1": "thân mến"}}), encoding="utf-8")
        with patch.object(lam_tap.motion_store, "load_project", lambda _m: du_an(("Chào bạn thân mến.", ""), giong="chào bạn thân mến")):
            assert _chay("thu", "nhap")[0] == 0
            g.tieng = False
            assert "chưa có giọng" not in _chay("thu")[1]
        (g.noi / "tap.json").write_text(cu, encoding="utf-8")
        g.tieng = True
        # Lời mới đã lưu vào dự án nhưng chưa mua giọng: bước ghép tiếng tự chặn, ở đây chỉ bước kế cho đúng.
        with patch.object(lam_tap.motion_store, "load_project", lambda _m: du_an(("Chào bạn.", ""), giong="lời cũ")):
            assert "chưa có giọng" not in _chay("thu")[1], "tiếng đã ghép còn mới thì không nghi oan"
            g.tieng = False
            ra = _chay("thu")[1]
            assert "chưa có giọng" in ra and "K1" in ra and "lam_tap.py thu gia" in ra, ra
            g.goi.clear()
            with patch.object(lam_tap.tieng, "lam", side_effect=chung.Loi("câu K1 chưa có giọng")):
                bao = _loi("thu", "nhap")
            assert "câu K1 chưa có giọng" in bao and "lam_tap.py thu gia" in bao and not g.goi


def test_khong_bao_gio_tu_mua() -> None:
    with _tap(giong=False) as g:
        assert _chay("thu", "gia")[0] == 0, "có giá để xem là xong việc, không phải lỗi"
        assert len(g.goi) == 1 and g.goi[0].startswith("doc --tran") and "--bam" not in g.goi[0]
        g.goi.clear()
        with patch.object(lam_tap, "_hoi", lambda _c: None):  # không có người gõ (Claude chạy)
            ma, ra = _chay("thu", "giong")
        assert ma == 1 and not any("--bam" in x for x in g.goi) and "CHƯA MUA" in ra and "--dong-y" in ra, ra
        for go, mua in (("", None), ("không", None), ("0", None), ("5000", "doc --tran 5000 --bam"), ("5.000", "doc --tran 5000 --bam")):
            g.goi.clear()
            with patch.object(lam_tap, "_hoi", lambda _c, go=go: go):
                ma, ra = _chay("thu", "giong")
            assert [x for x in g.goi if "--bam" in x] == ([mua] if mua else []), (go, g.goi)
            assert ma == (0 if mua else 1)
        g.goi.clear()
        _chay("thu", "giong", "--dong-y", "3000")
        assert g.goi == ["doc --tran 3000 --bam"]
        for sai in (("--dong-y",), ("--dong-y", "nhiều"), ("--dong-y", "0"), ("--bam",)):
            assert _loi("thu", "giong", *sai)
        assert len(g.goi) == 1
        # Chỉ đổi thứ tự câu: 0đ thì lưu luôn, không hỏi tiền; trần 0 nên không thể mất tiền.
        g.gia = 0
        g.goi.clear()
        with patch.object(lam_tap, "_hoi", side_effect=AssertionError("0đ thì khỏi hỏi")):
            assert _chay("thu", "giong")[0] == 0 and g.goi == ["doc --tran 0", "doc --tran 0 --bam"], g.goi
        assert "lam_tap.py thu giong" in _chay("thu", "gia")[1], "chỉ cách lưu lời mới"
    with _tap() as g:
        for buoc in ("nhap", "that", "phac"):
            _chay("thu", buoc)
        assert not any(x.startswith("doc") for x in g.goi), "các bước khác không đụng tới phần trả tiền"


def test_phac_va_tinh_trang() -> None:
    with _tap() as g:
        _chay("thu", "phac", "3", "7")
        assert g.goi == ["phac 3 7"]
        g.goi.clear()
        ma, ra = _chay("thu")
        assert ma == 0 and not g.goi and "CŨ" in ra and "lam_tap.py thu nhap" in ra, ra
        g.tieng = g.khung = g.nhap = True
        ra = _chay("thu")[1]
        assert "nháp" in ra and "CŨ" not in ra and "lam_tap.py thu nhap" in ra, ra
        (g.noi / "video").mkdir()
        (g.noi / "video" / "thu-nhap.mp4").write_bytes(b"x")
        assert "lam_tap.py thu that" in _chay("thu")[1]
        os.utime(g.noi / "canh.json", (4e9, 4e9))
        ra = _chay("thu")[1]
        assert "cũ hơn canh.json" in ra and "lam_tap.py thu nhap" in ra, ra
        # Đã vẽ khung thật, máy soát chặn lúc xuất: chạy tiếp «that», đừng quay về nháp.
        g.nhap = False
        assert "lam_tap.py thu that" in _chay("thu")[1]
        g.giong_goc = ""
        assert "không biết có đúng giọng mới nhất không" in _chay("thu")[1] and "không biết" in _chay("thu", "nhap")[1]
        assert "không có bước «xuat»" in _loi("thu", "xuat") and "không hiểu" in _loi("thu", "nhap", "--gi-do")
    with _tap(giong=False):
        assert "lam_tap.py thu gia" in _chay("thu")[1]


def test_lenh_that() -> None:
    """Chạy bằng Python nào cũng ra chữ Việt, tự đổi sang Python của dự án; tập không có thì báo 1 dòng, mã 1."""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    chay = lambda *a: subprocess.run([sys.executable, str(ROOT / "scripts" / "tap" / "lam_tap.py"), *a], env=env, capture_output=True, timeout=60, check=False)  # noqa: E731
    p = chay()
    assert p.returncode == 2 and "chỉ «giong» tốn tiền" in p.stdout.decode("utf-8"), p
    p = chay("khong-co-tap-nay", "nhap")
    assert p.returncode == 1 and p.stderr.decode("utf-8").startswith("LOI: không thấy tập"), p.stderr


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
