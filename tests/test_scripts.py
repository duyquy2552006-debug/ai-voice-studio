"""Test các script quy trình (scripts/pr.py, scripts/do_token.py). Chỉ thư viện chuẩn, chạy được trên Ubuntu CI."""

from __future__ import annotations

import contextlib
import datetime as dt
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import do_token  # noqa: E402
import hoi_gemini  # noqa: E402
import pr  # noqa: E402
import session_brief  # noqa: E402

PLAN = """# Kế hoạch thử
Trạng thái: Đang làm · Người làm: Claude
Nhánh: chore/thu · PR: <#> · Tạo: 2026-11-28 · Cập nhật: 2026-11-28

## Nhật ký
- 2026-11-28: Trạng thái: không đụng dòng này · PR: #5 · Cập nhật: 2026-01-01 · Bước tiếp: x
"""

README = """| Kế hoạch | Người làm | Trạng thái | Nhánh / PR |
|---|---|---|---|
| [2026-11-27-khac](2026-11-27-khac.md) | Gemini | Đang làm | feat/khac |
| [2026-11-28-chore-thu](2026-11-28-chore-thu.md) (C9) | Claude | Đang làm | chore/thu |
"""


LOG = "- 2026-11-28: Trạng thái: không đụng dòng này · PR: #5 · Cập nhật: 2026-01-01 · Bước tiếp: x"


def test_ghi_pr_ke_hoach() -> None:
    ten = "2026-11-28-chore-thu.md"
    # mo: chỉ ghi số PR, trạng thái giữ nguyên
    plan, readme = pr.ghi_pr_ke_hoach(PLAN, README, ten, 12, xong=False, ngay="2026-11-29")
    assert "Trạng thái: Đang làm · Người làm: Claude" in plan, plan
    assert "Nhánh: chore/thu · PR: #12 · Tạo: 2026-11-28 · Cập nhật: 2026-11-29" in plan, plan
    assert LOG in plan, "chỉ sửa dòng header, không đụng Nhật ký"
    assert "(C9) | Claude | Đang làm | PR #12 |" in readme, readme
    # xong: thêm Xong #N
    plan, readme = pr.ghi_pr_ke_hoach(plan, readme, ten, 12, xong=True, ngay="2026-11-29")
    assert "Trạng thái: Xong #12 · Người làm: Claude" in plan, plan
    assert LOG in plan
    assert "| [2026-11-28-chore-thu](2026-11-28-chore-thu.md) (C9) | Claude | Xong | PR #12 |" in readme, readme
    assert "| Gemini | Đang làm | feat/khac |" in readme, "không đụng dòng khác"
    # Idempotent
    assert pr.ghi_pr_ke_hoach(plan, readme, ten, 12, xong=True, ngay="2026-11-29") == (plan, readme)
    # Header thiếu "· PR:" → không sửa nhầm "PR: #5" trong Nhật ký
    no_pr = PLAN.replace(" · PR: <#>", "")
    assert LOG in pr.ghi_pr_ke_hoach(no_pr, README, ten, 12, xong=True)[0]
    # Giữ CRLF
    _, readme_crlf = pr.ghi_pr_ke_hoach(PLAN, README.replace("\n", "\r\n"), ten, 3, xong=True)
    assert "| Xong | PR #3 |\r\n" in readme_crlf
    for bad_plan, bad_readme, name in ((PLAN, README, "2026-01-01-khong-co.md"),
                                       ("# Không có trạng thái\n", README, ten)):
        try:
            pr.ghi_pr_ke_hoach(bad_plan, bad_readme, name, 1, xong=True)
        except ValueError:
            pass
        else:
            raise AssertionError(f"phải báo lỗi: {name}")
    print("[OK] pr.ghi_pr_ke_hoach")


def test_tim_ke_hoach() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "README.md").write_text("Nhánh: x · PR: #12\n", encoding="utf-8")
        (d / "a.md").write_text(PLAN.replace("PR: <#>", "PR: #120"), encoding="utf-8")
        (d / "b.md").write_text(PLAN + "\n" + LOG.replace("#5", "#12") + "\n", encoding="utf-8")
        assert pr.tim_ke_hoach(12, d) is None, "không khớp #120, README, hay Nhật ký"
        (d / "c.md").write_text(PLAN.replace("PR: <#>", "PR: #12"), encoding="utf-8")
        assert pr.tim_ke_hoach(12, d) == d / "c.md"
    print("[OK] pr.tim_ke_hoach")


def _muc(n: int) -> str:
    """BUOI_THU giả có n mục chờ, lẫn thứ không được đếm (đã tick, gạch thường, nhắc `- [ ]` giữa câu)."""
    muc = "".join(f"- [ ] **Muc {i}** · thử\r\n" for i in range(1, n + 1))
    return "Đếm mọi mục `- [ ]`.\r\n## A\r\n" + muc + "- [x] **Xong** · rồi\r\n  - ghi chú\r\n"


def _chay_mo(title: str, *them: str, muc: int = 0, files: str = "docs/a.md",
             smoke: tuple[int, str] = (0, "PASS    edge        ok\nSMOKE_OK"), muc_main: int | None = None,
             than: str = "Kiếm tiền: không liên quan – thử", ma: str = "utf-8") -> tuple[int, str, list[str]]:
    """Chạy `pr.py mo` thật, chỉ giả lệnh ngoài (`_run`). Trả (mã thoát, chữ in ra, các lệnh đã gọi)."""
    goi: list[str] = []

    def gia(args, timeout=None, chi_stdout=False):
        lenh = " ".join(["python" if x == pr.PY else x for x in args])
        goi.append(lenh)
        if lenh.startswith("git merge ") and muc_main is not None:   # main vừa đổi danh sách chờ thử
            f.write_bytes(_muc(muc_main).encode("utf-8"))
        if lenh == "git branch --show-current":
            return 0, "feat/thu"
        if "diff --name-only" in lenh:
            return 0, files
        if "kiem_tra.py" in lenh:
            return 0, "KIEM_TRA: DAT"
        if "smoke_studio.py" in lenh:
            return smoke
        if lenh.startswith("gh pr create"):
            return 0, "https://github.com/x/y/pull/7"
        if lenh.startswith("gh pr view"):
            return 1, ""
        return 0, ""

    cu = pr._run, pr._ngu_canh, pr.BUOI_THU
    out = io.StringIO()
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "BUOI_THU.md"
        f.write_bytes(_muc(muc).encode("utf-8"))
        body = Path(tmp) / "pr.md"
        body.write_text(than, encoding=ma)
        pr._run, pr._ngu_canh, pr.BUOI_THU = gia, lambda: None, f
        try:
            with contextlib.redirect_stdout(out):
                code = pr.main(["mo", "--title", title, "--body-file", str(body), *them])
        finally:
            pr._run, pr._ngu_canh, pr.BUOI_THU = cu
    return code, out.getvalue(), goi


def _da_push(goi: list[str]) -> bool:
    return any(c.startswith("git push") for c in goi)


def test_cong_buoi_thu() -> None:
    for title in ("feat: a", "feat(ui): a", "feat!: a", "feat(ui)!: a"):
        code, out, goi = _chay_mo(title, muc=6)
        assert code == 1 and "PR: DUNG" in out, (title, out)
        assert all(f"Muc {i}" in out for i in range(1, 7)) and "Xong" not in out, out
        assert goi == [], f"phải dừng trước mọi lệnh (fetch, kiem_tra, push): {goi}"
    for title, muc, them in (("fix: a", 6, ()), ("fix(ui): feat: a", 6, ()), ("feat: a", 5, ()),
                             ("feat: a", 6, ("--van-lam", "bạn đồng ý"))):
        code, out, goi = _chay_mo(title, *them, muc=muc)
        assert code == 0 and "PR_MO: #7" in out and _da_push(goi), (title, muc, out)
        assert ("bạn đồng ý" in out) == bool(them), out
    code, out, goi = _chay_mo("feat: a", muc=5, muc_main=6)
    assert code == 1 and "Muc 6" in out and not _da_push(goi) and not any("kiem_tra" in c for c in goi), (out, goi)
    for title in ("feat: a", "fix: a"):
        code, out, goi = _chay_mo(title, "--van-lam", "  ", muc=6)
        assert code == 1 and "--van-lam" in out and goi == [], (out, goi)
    print("[OK] pr.mo cong buoi thu")


NAM_CAU = "Kiếm tiền: 1) khác nhau thật; 2) của bạn; 3) đi theo lời; 4) không có người giả; 5) cả hai"


def test_cong_kiem_tien() -> None:
    for title, than, them in (("feat: a", NAM_CAU, ()), ("feat: a", "Kiếm tiền: không liên quan – công cụ nội bộ", ()),
                              ("fix: a", "không có dòng nào", ()), ("chore(scripts): a", "", ()),
                              ("feat: a", "không có dòng nào", ("--ke-hoach", "docs/specs/video_kien_thuc.md"))):
        dung = them and patch.object(pr, "_ghi_ke_hoach")   # chỉ thử cổng, không ghi vào file thật
        with dung or contextlib.nullcontext():
            code, out, goi = _chay_mo(title, *them, than=than)
        assert code == 0 and _da_push(goi), (title, than, out)
    for title, than, them in (("feat(ui): a", "không có dòng nào", ()), ("feat!: a", "Kiếm tiền: tốt", ()),
                              ("feat: a", NAM_CAU, ("--ke-hoach", "docs/plans/_MAU.md"))):   # có kế hoạch thì xét kế hoạch
        code, out, goi = _chay_mo(title, *them, than=than)
        assert code == 1 and "- kiem tien:" in out and goi == [], (title, than, out, goi)
    for ma, dat in (("utf-8-sig", True), ("utf-16", False)):   # file do PowerShell ghi
        code, out, goi = _chay_mo("feat: a", than=NAM_CAU, ma=ma)
        assert (code == 0) == dat and ("- kiem tien: khong doc duoc" in out) == (not dat), (ma, out)
    print("[OK] pr.mo cong kiem tien")


def test_han_luat() -> None:
    nay = dt.date(2026, 12, 25)
    for dat in ("Tra ngày 25/12/2026. Luật", "Tra ngày 25/11/2026.", "Tra ngày 5/12/2026", "Tra ngày 26/12/2026"):
        assert session_brief.luat_qua_han(dat, nay) == "", dat
    assert "31 ngày" in session_brief.luat_qua_han("Tra ngày 24/11/2026.", nay)
    for hong in ("", "Tra ngày 31/02/2026", "Tra ngày 2026-12-25", "Tra ngày 25/12/2027", "Tra ngày 00/00/0000"):
        assert "không rõ ngày" in session_brief.luat_qua_han(hong, nay), hong
    that = (session_brief.ROOT / "docs/KIEM_TIEN.md").read_text(encoding="utf-8")
    assert re.search(r"Tra ngày \d{1,2}/\d{1,2}/\d{4}", that), "KIEM_TIEN.md mất ngày tra"
    print("[OK] session_brief han luat")


def test_cong_smoke() -> None:
    for f in ("static/motion/mo_core.js", "static/video.html", "static/app.js", "routes/polish.py", "routes/motion.py", "routes/motion_store.py",
              "server.py", "routes/system.py", "vi_text.py", "tts_engine.py"):
        code, out, goi = _chay_mo("fix: a", files=f"docs/a.md\n{f}")
        assert code == 0 and "- smoke --edge: SMOKE_OK" in out, out
        smoke = goi.index("python scripts/smoke_studio.py --edge")
        kiem = goi.index("python scripts/kiem_tra.py")
        push = next(i for i, c in enumerate(goi) if c.startswith("git push"))
        assert kiem < smoke < push, goi
    code, out, goi = _chay_mo("fix: a", files="docs/static/video.html\ntests/test_x.py\nscripts/pr.py")
    assert code == 0 and "- smoke: bo qua" in out, out
    assert not any("smoke_studio" in c for c in goi), goi
    for ket_qua in ((0, "BLOCKED edge        máy không có Edge\nSMOKE_OK"),
                    (1, "FAIL    edge        hỏng\nSMOKE_FAIL\n" + "log\n" * 100),
                    (1, "SMOKE_OK"),
                    (0, "chưa SMOKE_OK đâu"),
                    (124, "timeout sau 900s")):
        code, out, goi = _chay_mo("fix: a", files="static/motion/mo_core.js", smoke=ket_qua)
        assert code == 1 and "smoke --edge: KHONG DAT" in out and "PR: DUNG" in out, (ket_qua, out)
        assert not _da_push(goi) and not any(c.startswith("gh ") for c in goi), goi
        dau = ket_qua[1].splitlines()[0]
        assert dau in out, "dòng hỏng phải còn trong báo cáo dù log server dài"
    print("[OK] pr.mo cong smoke")


def test_buoi_thu_that() -> None:
    """File thật: mọi ô `- [ ]` đều đếm được và đều có tên in đậm (không mục nào còn ở dạng cũ)."""
    text = (ROOT / "docs" / "BUOI_THU.md").read_text(encoding="utf-8")
    muc = pr.muc_cho_thu(text)
    o_trong = [ln for ln in text.splitlines() if ln.lstrip().startswith("- [ ]")]
    assert len(muc) == len(o_trong), (muc, len(o_trong))
    assert all(f"- [ ] **{t}**" in text for t in muc), muc
    # Gạch đầu dòng / đánh số mở bằng chữ đậm = mục chờ thử quên ô tick → máy đếm sót.
    sot = [ln for ln in text.splitlines() if re.match(r"(?:-|\d+\.) \*\*", ln)]
    assert not sot, sot
    print(f"[OK] BUOI_THU that: {len(muc)} muc cho thu")


def _line(mid: str, inp: int, read: int, write: int) -> str:
    return json.dumps({"type": "assistant", "message": {"id": mid, "usage": {
        "input_tokens": inp, "cache_read_input_tokens": read,
        "cache_creation_input_tokens": write, "output_tokens": 5}}})


def test_do_token() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        assert do_token.ngu_canh_hien_tai(d) is None, "thư mục rỗng → None"
        old = d / "cu.jsonl"
        old.write_text(_line("a", 1, 999_000, 0) + "\n", encoding="utf-8")
        past = time.time() - 100
        os.utime(old, (past, past))
        new = d / "moi.jsonl"
        new.write_text("\n".join([
            _line("m1", 10, 1000, 0),
            _line("m1", 10, 1000, 0),          # cùng id → chỉ tính 1 lượt
            "{dong hong",
            "null", "123", "[1, 2]",           # JSON hợp lệ nhưng không phải object → bỏ qua
            json.dumps({"type": "user", "message": {"content": "x"}}),
            _line("", 1, 100, 0),              # không có id → mỗi dòng 1 lượt riêng
            _line("", 1, 100, 0),
            _line("m2", 3, 50_000, 7_000),
        ]) + "\n", encoding="utf-8")
        assert do_token.ngu_canh_hien_tai(d) == 57_003, "lấy lượt cuối của file mới nhất"
        s = do_token.thong_ke(new)
        assert s == {"luot": 4, "dinh": 57_003, "cache_read": 51_200, "output": 20}, s
        new.write_text("{hong\n" + json.dumps({"type": "user"}) + "\n", encoding="utf-8")
        assert do_token.ngu_canh_hien_tai(d) is None, "không có usage → None"
    assert do_token.ngu_canh_hien_tai(Path(tmp) / "khong-ton-tai") is None
    print("[OK] do_token")


def test_hoi_gemini() -> None:
    # 3 chế độ: lệnh agy đủ cờ, chữ lệnh điền đúng chỗ, không còn {…} chưa điền
    p1 = hoi_gemini.build_prompt("plan", target="docs/specs/x.md")
    p2 = hoi_gemini.build_prompt("diff", diff="workspace_data/.hoi_gemini/diff.patch", about="thử")
    p3 = hoi_gemini.build_prompt("ideas", brief="de_bai.md")
    assert "docs/specs/x.md" in p1 and "diff.patch" in p2 and "thử" in p2 and "de_bai.md" in p3
    for p in (p1, p2, p3):
        assert "{" not in p and "}" not in p, p
        assert "CHỈ ĐỌC" in p, "mọi chế độ phải dặn không sửa file"
    args = hoi_gemini.build_agy_args("agy", p1)
    assert args[:3] == ["agy", "-p", p1] and "--disable-slash-commands" in args and "--model" not in args, args
    args = hoi_gemini.build_agy_args("agy", p3, model="m1", add_dirs=["D:/ngoai"])
    assert args[args.index("--model") + 1] == "m1" and args[args.index("--add-dir") + 1] == "D:/ngoai", args
    # file trong repo → đường dẫn tương đối; ngoài repo → chép riêng file đó vào chỗ tạm
    assert hoi_gemini.plan_target(hoi_gemini.ROOT / "docs" / "plans" / "_MAU.md") == "docs/plans/_MAU.md"
    with tempfile.TemporaryDirectory() as td:   # file ngoài repo: chỉ chép đúng file đó
        ngoai = Path(td) / "ke_hoach.md"
        ngoai.write_text("# Kế hoạch", encoding="utf-8")
        ban = Path(hoi_gemini.plan_target(ngoai, Path(td) / "cho"))
        assert ban.read_text(encoding="utf-8") == "# Kế hoạch" and ban.parent.name == "cho" and [p.name for p in ban.parent.iterdir()] == ["ngoai-repo.md"]
    # phát hiện file đổi trên repo git thật ở thư mục tạm
    repo = Path(tempfile.mkdtemp(prefix="avs_hg_"))
    try:
        g = lambda *a: hoi_gemini.git("-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=", *a, root=repo)  # noqa: E731
        g("init", "-q")
        for f in ("sach.txt", "do_dang.txt"):
            (repo / f).write_text("goc", encoding="utf-8")
        g("add", ".")
        g("commit", "-q", "-m", "goc")
        (repo / "do_dang.txt").write_text("nguoi dung sua", encoding="utf-8")
        (repo / "kế hoạch.md").write_text("nhap", encoding="utf-8")
        before = hoi_gemini.snapshot(repo)
        doi = lambda: hoi_gemini.changed_between(before, hoi_gemini.snapshot(repo))  # noqa: E731
        assert doi() == []
        (repo / "do_dang.txt").write_text("gemini de len", encoding="utf-8")
        (repo / "kế hoạch.md").write_text("gemini de len", encoding="utf-8")
        assert doi() == ["do_dang.txt", "kế hoạch.md"], "file đang sửa dở / chưa track bị ghi đè phải bị bắt"
        (repo / "do_dang.txt").write_text("goc", encoding="utf-8")
        (repo / "kế hoạch.md").write_text("nhap", encoding="utf-8")
        assert doi() == ["do_dang.txt"], "bản sửa dở bị trả về như cũ cũng là mất việc"
        (repo / "do_dang.txt").write_text("nguoi dung sua", encoding="utf-8")
        (repo / "sach.txt").unlink()
        assert doi() == ["sach.txt"]
        (repo / "sach.txt").write_text("goc", encoding="utf-8")
        g("add", "do_dang.txt")
        assert doi() == ["(index)"], "chỉ đổi vùng chờ commit cũng phải bị bắt"
    finally:
        for p in repo.rglob("*"):  # Windows: file trong .git chỉ đọc, rmtree không xóa được
            p.chmod(0o777)
        shutil.rmtree(repo, ignore_errors=True)
    # --help in được khi đầu ra qua ống với bảng mã cp1258
    r = subprocess.run([sys.executable, str(hoi_gemini.ROOT / "scripts" / "hoi_gemini.py"), "--help"],
                       capture_output=True, env={**os.environ, "PYTHONIOENCODING": "cp1258"}, check=False)
    assert r.returncode == 0, r.stderr[-300:]
    # đọc câu trả lời JSON của agy
    with tempfile.TemporaryDirectory() as td:
        for ten in ("uploads", ".hoi_gemini", "motion"):
            (Path(td) / "workspace_data" / ten).mkdir(parents=True)
        (Path(td) / ".claude" / "worktrees" / "a").mkdir(parents=True)
        assert sorted(p.name for p in hoi_gemini.private_paths(Path(td))) == ["motion", "uploads", "worktrees"] and hoi_gemini.private_paths(Path(td) / "x") == []
    assert hoi_gemini.parse_answer('log\n{"status": "SUCCESS", "response": "ổn"}') == ("ổn", True)
    assert hoi_gemini.parse_answer('{"status": "ERROR", "error": "hết hạn mức"}') == ("Gemini lỗi: hết hạn mức", False)
    assert hoi_gemini.parse_answer("không phải json") == ("không phải json", False)
    # chốt «Tra ngoài»: có link hoặc lý do cho phép mới được gọi Gemini
    for dat in ("# A\r\nTra ngoài: API nhận mã giọng (https://example.com/a)\r\n", "- Tra ngoài: không cần – sửa lỗi", "Tra ngoài: Không cần - dọn code"):
        assert hoi_gemini.thieu_tra_ngoai(dat) == "", dat
    mau = (hoi_gemini.ROOT / "docs/plans/_MAU.md").read_text(encoding="utf-8")
    for hong in ("# A\nkhông có dòng nào", "Tra ngoài:\nhttps://example.com", "Tra ngoài: không cần", "Tra ngoài: không cần – việc gấp", mau):
        assert hoi_gemini.thieu_tra_ngoai(hong), hong[:60]
    # chốt «Kiếm tiền»: kế hoạch nào cũng phải xét mục tiêu của app
    for dat in (f"# A\r\n{NAM_CAU}\r\n", "- Kiếm tiền: không liên quan – sửa test", "**Kiếm tiền:** không liên quan – nội bộ",
                NAM_CAU + " (xem câu 1)", "Kiếm tiền: 1. câu dẫn 1) a 2) b 3) (c) 4) d 5) 9:16"):
        assert hoi_gemini.thieu_kiem_tien(dat) == "", dat
    for hong in ("# A", "Kiếm tiền:", "Kiếm tiền: không liên quan", "Kiếm tiền: không liên quan –", "Kiếm tiền: thêm kiểu hình", "Kiếm tiền: không liên quanh", mau,
                 NAM_CAU.replace("3) đi theo lời; ", ""), NAM_CAU.replace("5) cả hai", "5)"), NAM_CAU.replace("đi theo lời", "<…>")):
        assert hoi_gemini.thieu_kiem_tien(hong), hong[:60]
    assert hoi_gemini.thieu_kiem_tien(NAM_CAU.replace("3) đi theo lời; ", "")).endswith("câu 3")
    # đếm token + nhật ký mỗi lượt
    assert hoi_gemini.count_tokens('log\n{"status": "SUCCESS", "usage": {"total_tokens": 205496}}') == 205496
    for hong in ("", "không phải json", '{"status": "ERROR"}', '{"usage": null}', '{hỏng'):
        assert hoi_gemini.count_tokens(hong) == 0, hong
    tam = Path(tempfile.mkdtemp(prefix="avs_hg_log_"))
    try:
        log = tam / "con" / "luot.jsonl"
        hoi_gemini.log_run("plan", hoi_gemini.MODEL, 205496, 190.4, True, log)
        hoi_gemini.log_run("ideas", "m1", 0, 3, False, log)
        rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
        assert [(x["mode"], x["model"], x["tokens"], x["secs"], x["ok"]) for x in rows] == [
            ("plan", "gemini-4-neon-high", 205496, 190, True), ("ideas", "m1", 0, 3, False)], rows
        hoi_gemini.log_run("plan", "m1", 1, 1, True, tam)  # đường dẫn là thư mục: chỉ báo, không văng lỗi
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    print("[OK] hoi_gemini")


def test_cu_phap() -> None:
    """Script chỉ chạy tay (smoke_edge…) không được test nào import: ít nhất phải đúng cú pháp ở Python 3.10 (CI)."""
    files = sorted((ROOT / "scripts").glob("*.py"))
    for path in files:
        compile(path.read_text(encoding="utf-8"), str(path), "exec")
    print(f"[OK] cu phap {len(files)} script")


def main() -> None:
    test_cu_phap()
    test_ghi_pr_ke_hoach()
    test_tim_ke_hoach()
    test_cong_buoi_thu()
    test_cong_kiem_tien()
    test_han_luat()
    test_cong_smoke()
    test_buoi_thu_that()
    test_do_token()
    test_hoi_gemini()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
