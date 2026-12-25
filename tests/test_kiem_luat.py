"""Test scripts/kiem_luat.py: chữ giả, Edge giả, KHÔNG mạng, chạy được trên Ubuntu CI."""

from __future__ import annotations

import contextlib
import datetime as dt
import io
import re
import sys
import tempfile
import urllib.parse
from collections.abc import Callable, Iterator
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import kiem_luat as K  # noqa: E402
import session_brief  # noqa: E402

T = next(t for t in K.TRANG if t.ten == "facebook_noi_dung")
LUAT = [f"Rule number {i} says that creators should follow this part of the policy with care." for i in range(30)]


def trang(t: K.Trang, than: list[str], dau: str = "Menu", cuoi: str = "Footer") -> str:
    return "\n\n".join([dau, "Log in", t.dau.rstrip("$") + (" 1, 2026" if t.dau.endswith(" ") else ""), *t.mo_neo, *than, t.cuoi.rstrip("$"), cuoi])


class EdgeGia:
    """web[link] = các lần đọc; mỗi lần là chữ, hoặc (chữ, link sau khi chuyển), hoặc (chữ trước khi mở mục gập, None, chữ sau), hoặc lỗi."""
    web: dict[str, list] = {}
    dem: dict[str, int] = {}

    def __init__(self, url: str, co: list[str] | None = None) -> None:
        assert url == "about:blank", "mở thẳng link Meta thì Edge báo lỗi vì bị chuyển link"
        assert "--lang=en-US" in (co or [])
        self.sock, self.bam = None, 0

    def __enter__(self) -> "EdgeGia":
        return self

    def __exit__(self, *_: object) -> None:
        pass

    def lenh(self, ten: str, **p: str) -> dict:
        assert ten == "Page.navigate"
        self.link = p["url"]
        lan = self.dem.get(self.link, 0)
        self.dem[self.link] = lan + 1
        ban = self.web[self.link]
        ban = ban[min(lan, len(ban) - 1)]
        if isinstance(ban, Exception):
            raise ban
        if isinstance(ban, dict):
            return ban
        self.chu, self.den, self.sau = (*ban, None, None)[:3] if isinstance(ban, tuple) else (ban, None, None)
        return {}

    def js(self, lenh: str) -> object:
        if lenh == K.MO_MUC:
            self.bam += 1
            if self.sau and self.bam == 1:
                self.chu = self.sau
                return 3
            return 0
        if lenh == K.CUON:
            return None
        return (self.den or self.link) if "location.href" in lenh else self.chu


@contextlib.contextmanager
def san() -> Iterator[Path]:
    with tempfile.TemporaryDirectory() as tmp, patch.multiple(K, KHO=Path(tmp) / "luat", NHIP=0, HAN=0.5, Edge=EdgeGia):
        EdgeGia.web, EdgeGia.dem = {}, {}
        yield Path(tmp) / "luat"


def doc(*ban: object, t: K.Trang = T) -> tuple[str, str]:
    EdgeGia.web[t.link], EdgeGia.dem[t.link] = list(ban), 0
    ket, dong = K.kiem(t)
    assert dong[0].startswith(f"{ket} {t.ten}"), dong
    return ket, "\n".join(dong)


def dat_moc(than: list[str], t: K.Trang = T) -> None:
    assert doc(trang(t, than), t=t)[0] in ("CHUA_CO_MOC", "DA_DOI", "KHONG_DOI")
    assert K.da_cap_nhat(t)[0]


def chay(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        ma = K.main(list(argv))
    return ma, out.getvalue()


def test_doi_that() -> None:
    with san() as kho:
        ket, chu = doc(trang(T, LUAT))
        assert ket == "CHUA_CO_MOC" and "chưa có bản cũ" in chu and str(kho / f"{T.ten}.moi.txt") in chu, chu
        assert not (kho / f"{T.ten}.moc.txt").exists(), "chỉ --da-cap-nhat mới được ghi bản mốc"
        assert K.da_cap_nhat(T)[0]
        moc = (kho / f"{T.ten}.moc.txt").read_bytes()
        assert doc(trang(T, LUAT))[0] == "KHONG_DOI" and EdgeGia.dem[T.link] == 1, "không khác thì khỏi đọc lại"

        sua = [*LUAT[:5], "Rule number 5 now bans text videos.", *LUAT[6:]]
        for _ in range(2):   # chưa --da-cap-nhat thì lần sau vẫn phải báo
            ket, chu = doc(trang(T, sua))
            assert ket == "DA_DOI" and f"  - {LUAT[5]}" in chu and "  + Rule number 5 now bans text videos." in chu and EdgeGia.dem[T.link] == 2, chu
            assert "mất 1 dòng, thêm 1 dòng" in chu and (kho / f"{T.ten}.moc.txt").read_bytes() == moc
        assert doc(trang(T, [*LUAT, "Brand new rule."]))[1].endswith("  + Brand new rule.")
        ket, chu = doc(trang(T, LUAT[:3] + LUAT[8:]))
        assert ket == "DA_DOI" and chu.count("\n  - ") == 5 and "\n  + " not in chu, chu
        ket, chu = doc(trang(T, [*LUAT[1:], LUAT[0]]))
        assert ket == "DA_DOI", "dòng bị chuyển sang mục khác cũng là đổi luật"
        EdgeGia.web[T.link] = [AssertionError("--da-cap-nhat không được đọc mạng")]
        assert K.da_cap_nhat(T)[0] and doc(trang(T, [*LUAT[1:], LUAT[0]]))[0] == "KHONG_DOI"
        dat_moc(LUAT)
        ket, chu = doc(trang(T, [f"Khác hẳn {i} " + "x" * 60 for i in range(100)]))
        assert ket == "DA_DOI" and len(chu.splitlines()) == K.TOI_DA + 2 and "còn 70 dòng" in chu, chu[-300:]
    print("[OK] doi that: 1 dong, them, bot, chuyen cho, bao mai toi khi --da-cap-nhat")


def test_khong_bao_gia() -> None:
    with san() as kho:
        dat_moc([*LUAT, "Videos cannot be monetized at our centre’s “labeled” page", "AI\u2011made\u00a0clips"])
        moi = [*LUAT, "Videos cannot be  monetised at our Center's \"labelled\" page\u200e", "AI-made clips"]
        assert doc(trang(T, moi, dau="Khác đầu trang", cuoi="© 2027 Meta"))[0] == "KHONG_DOI", "chân trang, kiểu chữ Anh/Mỹ, khoảng trắng"
        assert doc(trang(T, moi).replace("\n", "\r\n"))[0] == "KHONG_DOI"
        ket, chu = doc(trang(T, [*moi, "Banner lúc có lúc không"]), trang(T, moi))
        assert ket == "KHONG_DOI" and EdgeGia.dem[T.link] == 3, chu
        assert (kho / f"{T.ten}.moi.txt").read_text(encoding="utf-8") == (kho / f"{T.ten}.moc.txt").read_text(encoding="utf-8"), "chỗ chưa báo thì không được lẻn vào mốc"
        ket, chu = doc(trang(T, [*moi, "Luật mới", "Banner"]), trang(T, [*moi, "Luật mới"]))
        assert ket == "DA_DOI" and "  + Luật mới" in chu and "Banner" not in chu, chu
        assert doc((trang(T, moi), T.link.replace("?", "?id=2520940424820218&")))[0] == "KHONG_DOI", "Facebook tự thêm ?id="
        assert doc((trang(T, moi).replace("Engagement bait", ""), None, trang(T, moi)))[0] == "KHONG_DOI", "phải đọc sau khi mở mục gập"
    assert K.khoa("must disclose") != K.khoa("must not disclose")
    print("[OK] khong bao gia: chan trang, chinh ta Anh/My, lech 1 lan doc, ?id= cua Facebook")


def test_doc_thieu() -> None:
    """Có lần trang tải thiếu mục: luật mới không được bị nuốt, bản mốc không được mất mục."""
    muc = [f"Section S line {i} about voices and labels." for i in range(8)]
    du, thieu = trang(T, [*LUAT, *muc, "NEW: AI voices are banned."]), trang(T, LUAT)
    for ban in ((du, thieu, du), (thieu, du, du), (thieu, du, trang(T, [*LUAT, *muc]), du)):
        with san() as kho:
            dat_moc([*LUAT, *muc])
            ket, chu = doc(*ban)
            assert ket == "DA_DOI" and chu.splitlines()[1:] == ["  + NEW: AI voices are banned."], chu
            assert K.da_cap_nhat(T)[0] and muc[0] in (kho / f"{T.ten}.moc.txt").read_text(encoding="utf-8")
    with san():
        assert doc(thieu, du, du)[0] == "CHUA_CO_MOC" and K.da_cap_nhat(T)[0] and doc(du)[0] == "KHONG_DOI", "bản mốc đầu tiên cũng phải đọc chắc"
        ket, chu = doc(*[trang(T, [*LUAT, *muc, f"Banner {i}"]) for i in range(K.SO_LAN)])
        assert ket == "DOC_HONG" and "mỗi lần một khác" in chu and not K.da_cap_nhat(T)[0], chu
        dau = [*LUAT, "No need to disclose:", "Cloning your own voice for voiceovers.", "Cloning your own voice for dubbing."]
        EdgeGia.web = {}
        dat_moc(dau)
        chuyen = [*LUAT, *dau[-2:], "No need to disclose:"]
        ket, chu = doc(trang(T, [*LUAT, dau[-2], "Banner", dau[-1], "No need to disclose:"]), trang(T, chuyen))
        assert ket == "DA_DOI" and "Banner" not in chu, chu
        with patch.object(K, "HAN", -1):   # mạng chậm: đủ mỏ neo nhưng mục gập chưa kịp mở
            ket, chu = doc(trang(T, dau))
        assert ket == "DOC_HONG" and "chưa tải xong" in chu, chu
    print("[OK] doc thieu: khong nuot luat moi, khong luu moc thieu, het gio thi bao hong")


def test_doc_hong() -> None:
    with san() as kho:
        dat_moc(LUAT)
        moc, tot = (kho / f"{T.ten}.moc.txt").read_bytes(), trang(T, LUAT)
        ca: dict[str, tuple[Callable[[], tuple], str]] = {
            "rỗng": (lambda: ("",), "trang rỗng"),
            "captcha": (lambda: ("Verify you are human\n" * 100,), "mốc đầu"),
            "thiếu mốc cuối": (lambda: (tot.replace(T.cuoi, "x"),), "mốc cuối"),
            "thiếu mỏ neo": (lambda: (tot.replace("Engagement bait", "x"),), "Engagement bait"),
            "ngắn": (lambda: (trang(T, LUAT[:9], dau="menu " * 400),), "ngắn bất thường"),
            "chuyển trang": (lambda: ((tot, "https://www.facebook.com/login/?next=x"),), "bị chuyển"),
            "tên miền khác": (lambda: ((tot, T.link.replace("www.facebook.com", "facebook.la.com")),), "bị chuyển"),
            "mất mạng": (lambda: ({"errorText": "net::ERR_NAME_NOT_RESOLVED"},), "ERR_NAME"),
            "Edge treo": (lambda: (RuntimeError("Edge không trả lời Page.navigate"),), "không trả lời"),
            "không có Edge": (lambda: (FileNotFoundError("máy không có Edge"),), "máy không có Edge"),
            "lần đọc lại hỏng": (lambda: (trang(T, [*LUAT, "mới"]), ""), "trang rỗng"),
        }
        for ten, (ban, cau) in ca.items():
            assert doc(tot)[0] == "KHONG_DOI"
            ket, chu = doc(*ban())
            assert ket == "DOC_HONG" and cau in chu and T.link in chu, (ten, ket, chu)
            duoc, chu = K.da_cap_nhat(T)
            assert not duoc and chu.startswith("TU_CHOI") and (kho / f"{T.ten}.moc.txt").read_bytes() == moc, (ten, chu)
        for hong in (b"", b"\xff\xfe\x00rac", b"nua chung"):
            (kho / f"{T.ten}.moc.txt").write_bytes(hong)
            ket, chu = doc(tot)
            assert ket == "CHUA_CO_MOC" and "bị hỏng" in chu, (hong, chu)
        assert not list(kho.glob("*.tmp"))
    tt = next(t for t in K.TRANG if "tiktok" in t.link)
    assert not K.cung_trang(tt.link, tt.link + "9") and K.cung_trang(tt.link, tt.link + "&lang=en"), "TikTok phân biệt bài bằng ?id="
    print(f"[OK] doc hong: {len(ca)} kieu deu bao DOC_HONG, khong dung toi ban moc")


def test_ca_8_trang() -> None:
    with san():
        assert chay("--da-cap-nhat")[0] == 1, "chưa đọc lần nào thì không có gì để lưu"
        for t in K.TRANG:
            EdgeGia.web[t.link] = [trang(t, LUAT)]
        ma, chu = chay()
        assert ma == 0 and "CHUA_CO_MOC 8 · 8 trang" in chu.splitlines()[-1], chu
        assert chay("--da-cap-nhat")[1].endswith("đã lưu mốc 8/8 trang\n")
        hong, doi = K.TRANG[2], K.TRANG[7]
        EdgeGia.web[hong.link], EdgeGia.web[doi.link] = [ValueError("lỗi lạ")], [trang(doi, [*LUAT, "Điều mới"])]
        ma, chu = chay()
        assert ma == 1 and "KIEM_LUAT: KHONG_DOI 6 · DA_DOI 1 · DOC_HONG 1 · CHUA_CO_MOC 0" in chu and "  + Điều mới" in chu, chu
        assert [ln.split()[1].rstrip(":") for ln in chu.splitlines() if re.match(r"[A-Z_]+ \w", ln)] == [t.ten for t in K.TRANG], chu
        ma, chu = chay("--da-cap-nhat")
        assert ma == 1 and "đã lưu mốc 7/8" in chu and f"TU_CHOI {hong.ten}" in chu, chu
        ma, chu = chay(doi.ten)
        assert ma == 0 and "KHONG_DOI 1 ·" in chu and "1 trang" in chu, chu
        with contextlib.redirect_stderr(io.StringIO()):
            try:
                chay("khong_co")
                raise AssertionError("tên lạ phải báo lỗi")
            except SystemExit as exc:
                assert exc.code == 2
    print("[OK] ca 8 trang: 1 trang hong khong lam chet trang khac, luu moc tung trang")


def _goc(link: str) -> str:
    """Link không kể ngôn ngữ."""
    p = urllib.parse.urlsplit(link)
    hoi = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k not in ("hl", "locale", "lang")]
    return p.netloc + p.path.rstrip("/") + "?" + urllib.parse.urlencode(sorted(hoi))


def test_khop_tai_lieu() -> None:
    tai_lieu = {_goc(x) for x in re.findall(r"https?://[^\s)>\]]+", (ROOT / "docs/KIEM_TIEN.md").read_text(encoding="utf-8"))}
    thieu = [t.link for t in K.TRANG if _goc(t.link) not in tai_lieu]
    assert not thieu, f"link có trong kiem_luat.py nhưng không có trong docs/KIEM_TIEN.md: {thieu}"
    assert len(K.TRANG) == 8 == len({t.ten for t in K.TRANG}) == len({_goc(t.link) for t in K.TRANG})
    for t in K.TRANG:   # mỗi trang giả phải qua được chính mốc của nó
        assert K.cat(trang(t, LUAT), t)[-1] == LUAT[-1], t.ten
    assert K.KHO.relative_to(ROOT).as_posix() + "/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines(), "không đăng lại nguyên văn trang của người khác"
    nay = dt.date(2026, 12, 25)
    assert session_brief.luat_qua_han("Tra ngày 25/11/2026.", nay) == ""
    assert "/cap-nhat-luat" in session_brief.luat_qua_han("Tra ngày 24/11/2026.", nay) and "/cap-nhat-luat" in session_brief.luat_qua_han("", nay)
    print("[OK] link khop KIEM_TIEN.md, .gitignore, nhac /cap-nhat-luat")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test_doi_that()
    test_khong_bao_gia()
    test_doc_thieu()
    test_doc_hong()
    test_ca_8_trang()
    test_khop_tai_lieu()
    print("ALL TESTS PASSED")
