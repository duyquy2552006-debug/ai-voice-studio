"""Gộp đoạn cuối mỗi task thành 2 lệnh (chỉ thư viện chuẩn + git/gh). Mỗi bước in 1 dòng.

    python scripts/pr.py mo --title "type(scope): ..." --body-file <file> [--ke-hoach docs/plans/<file>.md] [--van-lam "lý do"]
    python scripts/pr.py xong [SO_PR]

mo   : (title `feat…`) docs/BUOI_THU.md còn > 5 mục `- [ ]` → dừng ngay, trừ khi có --van-lam;
       chưa trả lời 5 câu «Kiếm tiền:» trong kế hoạch (không có kế hoạch thì trong mô tả PR) → dừng
       → cây sạch, không ở main → merge origin/main → kiem_tra.py phải DAT
       → chạm trang web (static/, routes/motion*, routes/polish.py) thì smoke_studio.py --edge
         phải SMOKE_OK, không dòng BLOCKED → push → mở PR (hoặc lấy PR đang mở)
       → (--ke-hoach) ghi "PR: #N" vào file kế hoạch + dòng docs/plans/README.md (trạng thái giữ nguyên), commit, push
       → in số PR và ngữ cảnh phiên hiện tại (≥ NGUONG_CLEAR → nên /clear trước khi review/merge).
xong : PR phải OPEN → về nhánh PR (gh pr checkout nếu cần) → push commit local (vd. bản sửa sau review)
       → kế hoạch có "PR: #N" ở header thì ghi "Xong #N" + README, commit, push (trước CI để khỏi chạy CI 2 lần;
         CI đỏ thì "Xong" chỉ nằm trên nhánh chưa merge, main không đổi)
       → chờ CI của HEAD xanh → merge squash đúng HEAD đó (--match-head-commit), xóa nhánh → main, pull --ff-only.
       Điều kiện "/code-review không còn lỗi important" do Claude bảo đảm trước khi gọi.
Không bao giờ force/reset/clean. Xung đột merge được để nguyên để giải bằng tay.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
README = ROOT / "docs" / "plans" / "README.md"
BUOI_THU = ROOT / "docs" / "BUOI_THU.md"
TOI_DA_CHO_THU = 5
CORE_FILES = {"dsp.py", "tests/test_dsp.py"}
NGUONG_CLEAR = 100_000
TAIL = 30


def _run(args: list[str], timeout: int | None = None, chi_stdout: bool = False) -> tuple[int, str]:
    """chi_stdout=True cho truy vấn `gh --jq`: gh có thể in `hint:` ra stderr làm hỏng giá trị."""
    try:
        p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, f"timeout sau {timeout}s: {' '.join(args)}"
    out = p.stdout or ""
    return p.returncode, (out if chi_stdout else out + (p.stderr or "")).strip()


def _tail(text: str) -> str:
    return "\n".join(text.splitlines()[-TAIL:])


class Dung(Exception):
    """Dừng có kiểm soát: in thông báo, mã thoát 1."""


def _must(args: list[str], buoc: str, timeout: int | None = None, chi_stdout: bool = False) -> str:
    code, out = _run(args, timeout, chi_stdout)
    if code != 0:
        raise Dung(f"- {buoc}: LOI (ma {code})\n{_tail(out)}")
    return out


# ---------- hàm thuần (có test trong tests/test_scripts.py) ----------

def _thay_o(line: str, idx: int, value: str) -> str:
    cells = line.split("|")
    cells[idx] = f" {value} "
    return "|".join(cells)


def _sua_dong_nhanh(m: re.Match, so_pr: int, ngay: str) -> str:
    """Chỉ sửa trong dòng header `Nhánh: … · PR: … · Cập nhật: …`."""
    ln = re.sub(r"(·[ \t]*PR:[ \t]*)[^·]*?([ \t]*·|[ \t]*$)", rf"\g<1>#{so_pr}\g<2>", m.group(0), count=1)
    return re.sub(r"(Cập nhật:[ \t]*)(\d{4}-\d{2}-\d{2}|<YYYY-MM-DD>)", rf"\g<1>{ngay}", ln, count=1)


def ghi_pr_ke_hoach(text_ke_hoach: str, text_readme: str, ten: str, so_pr: int, xong: bool,
                    ngay: str | None = None) -> tuple[str, str]:
    """Ghi `PR: #N` (header kế hoạch + cột PR của dòng README); `xong=True` thêm `Xong #N` / cột `Xong`.

    `mo` gọi với xong=False (trạng thái giữ nguyên), `xong` gọi với xong=True ngay trước khi merge.
    Idempotent. Không có dòng trạng thái hoặc không có dòng README → ValueError.
    """
    ngay = ngay or _dt.date.today().isoformat()
    if not re.search(r"^Trạng thái:", text_ke_hoach, flags=re.M):
        raise ValueError("file ke hoach khong co dong 'Trạng thái:'")
    plan = text_ke_hoach
    if xong:
        plan = re.sub(r"^(Trạng thái:[ \t]*)[^·\n]*?([ \t]*·|[ \t]*$)",
                      rf"\g<1>Xong #{so_pr}\g<2>", plan, count=1, flags=re.M)
    plan = re.sub(r"^Nhánh:.*$", lambda m: _sua_dong_nhanh(m, so_pr, ngay), plan, count=1, flags=re.M)

    stem = Path(ten).stem
    lines = text_readme.splitlines(keepends=True)
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith(f"| [{stem}]") and ln.count("|") >= 5:
            body = ln.rstrip("\r\n")
            body = _thay_o(body, 4, f"PR #{so_pr}")
            if xong:
                body = _thay_o(body, 3, "Xong")
            lines[i] = body + ln[len(ln.rstrip("\r\n")):]
            return plan, "".join(lines)
    raise ValueError(f"docs/plans/README.md khong co dong cho {stem}")


def muc_cho_thu(text: str) -> list[str]:
    """Tên các mục `- [ ]` trong BUOI_THU.md: chữ đậm đầu dòng, không có thì cả dòng."""
    ten = []
    for m in re.finditer(r"^[ \t]*- \[ \][ \t]*(.*)$", text, flags=re.M):
        dong = m.group(1).strip()
        dam = re.match(r"\*\*(.+?)\*\*", dong)
        ten.append(dam.group(1) if dam else dong)
    return ten


def la_feat(title: str) -> bool:
    return re.match(r"\s*feat(\([^)]*\))?!?:", title) is not None


def can_smoke(files: list[str]) -> bool:
    app = ("server.py", "vi_text.py", "tts_engine.py", "dsp.py", "agy_cli.py")  # file gốc mà máy chủ nạp
    return any(f.startswith(("static/", "routes/")) or f in app for f in files)


def smoke_dat(code: int, out: str) -> bool:
    lines = out.splitlines()
    return code == 0 and "SMOKE_OK" in lines and not any(ln.startswith("BLOCKED") for ln in lines)


# ---------- lệnh ----------

def _canh_buoi_thu(title: str, van_lam: str | None) -> None:
    """PR `feat` khi còn quá nhiều mục chờ thử → dừng (luật ở đầu docs/BUOI_THU.md)."""
    if van_lam is not None and not van_lam.strip():
        raise Dung("- tham so: --van-lam can ly do (khong duoc rong)")
    if not la_feat(title):
        return
    try:
        muc = muc_cho_thu(_doc(BUOI_THU))
    except OSError as e:
        raise Dung(f"- buoi thu: LOI {e}")
    if len(muc) <= TOI_DA_CHO_THU:
        return
    if van_lam is None:
        lines = [f"- buoi thu: con {len(muc)} muc cho thu (> {TOI_DA_CHO_THU}), khong mo PR feat"]
        lines += [f"  - {t}" for t in muc]
        lines.append('  Thu bot roi xoa muc trong docs/BUOI_THU.md, hoac ban dong y thi them --van-lam "ly do"')
        raise Dung("\n".join(lines))
    print(f"- buoi thu: con {len(muc)} muc, van lam vi: {van_lam.strip()}")


def _canh_kiem_tien(title: str, body_file: str, ke_hoach: str | None) -> None:
    """PR `feat` phải trả lời 5 câu hỏi kiếm tiền (docs/KIEM_TIEN.md): trong kế hoạch, không có kế hoạch thì trong mô tả PR."""
    if not la_feat(title):
        return
    sys.path.insert(0, str(ROOT / "scripts"))
    from hoi_gemini import thieu_kiem_tien
    f = ke_hoach or body_file
    try:
        text = (ROOT / f).read_text(encoding="utf-8-sig")  # PowerShell ghi kèm BOM
    except (OSError, UnicodeDecodeError) as e:
        raise Dung(f"- kiem tien: khong doc duoc {f} (can UTF-8): {e}")
    if thieu := thieu_kiem_tien(text):
        raise Dung(f"- kiem tien: {f}: {thieu}. Doc docs/KIEM_TIEN.md roi ghi «Kiếm tiền: 1) … 5) …» "
                   "hoac «Kiếm tiền: không liên quan – <ly do>»")
    print("- kiem tien: da tra loi")


def _smoke_phong_video() -> None:
    """Chạy sau kiem_tra, không song song: cả hai dùng chung workspace_data.

    900 giây chỉ là lưới cuối: smoke tự dừng ở 600 giây và tự dọn; bị giết từ ngoài thì server thử còn sống.
    """
    files = _must(["git", "-c", "core.quotepath=false", "diff", "--name-only", "--no-renames",
                   "origin/main...HEAD"], "git diff", chi_stdout=True).splitlines()
    if not can_smoke(files):
        print("- smoke: bo qua")
        return
    code, out = _run([PY, "scripts/smoke_studio.py", "--edge"], 900)
    if not smoke_dat(code, out):
        xau = [ln for ln in out.splitlines() if ln.startswith(("FAIL", "BLOCKED", "SMOKE_"))]
        raise Dung("\n".join([f"- smoke --edge: KHONG DAT (ma {code})", *xau, "...", _tail(out)]))
    print("- smoke --edge: SMOKE_OK")


def _branch_sach() -> str:
    branch = _must(["git", "branch", "--show-current"], "nhanh")
    if branch in ("", "main"):
        raise Dung(f"- nhanh: dang o '{branch or 'detached'}' — tao nhanh rieng truoc")
    dirty = _must(["git", "status", "--porcelain"], "trang thai cay")
    if dirty:
        raise Dung(f"- cay: BAN ({len(dirty.splitlines())} file) — commit truoc\n{_tail(dirty)}")
    return branch


def _so_pr_hien_tai() -> int | None:
    """PR đang OPEN của nhánh hiện tại (gh pr view trả cả PR đã đóng/merge → phải lọc state)."""
    code, out = _run(["gh", "pr", "view", "--json", "number,state",
                      "--jq", 'select(.state == "OPEN") | .number'], 30, chi_stdout=True)
    return int(out) if code == 0 and out.isdigit() else None


def tim_ke_hoach(so_pr: int, thu_muc: Path | None = None) -> Path | None:
    """File kế hoạch có `PR: #N` ở dòng header `Nhánh:` (5 dòng đầu), do `mo --ke-hoach` ghi."""
    pat = re.compile(rf"^Nhánh:.*·[ \t]*PR:[ \t]*#{so_pr}\b", re.M)
    for f in sorted((thu_muc or README.parent).glob("*.md")):
        if f.name in ("README.md", "_MAU.md"):
            continue
        try:
            head = "".join(f.read_text(encoding="utf-8").splitlines(keepends=True)[:5])
        except OSError:
            continue
        if pat.search(head):
            return f
    return None


def _doc(p: Path) -> str:
    """Đọc giữ nguyên CRLF/LF (read_text() đổi CRLF → LF)."""
    with open(p, encoding="utf-8", newline="") as fh:
        return fh.read()


def _ghi_ke_hoach(plan_path: Path, num: int, xong: bool) -> None:
    try:
        plan, readme = ghi_pr_ke_hoach(_doc(plan_path), _doc(README), plan_path.name, num, xong)
    except (OSError, ValueError) as e:
        raise Dung(f"- ke hoach: LOI {e}")
    plan_path.write_text(plan, encoding="utf-8", newline="")
    README.write_text(readme, encoding="utf-8", newline="")
    _must(["git", "add", str(plan_path), str(README)], "git add ke hoach")
    if _run(["git", "diff", "--cached", "--quiet"])[0] != 0:
        msg = f"docs(plans): đánh dấu Xong #{num}" if xong else f"docs(plans): ghi PR #{num}"
        _must(["git", "commit", "-m", msg], "commit ke hoach")
        _must(["git", "push"], "push ke hoach", 180)
    print(f"- ke hoach: {plan_path.name} → " + (f"Xong #{num}" if xong else f"PR #{num}"))


def _ngu_canh() -> int | None:
    try:
        sys.path.insert(0, str(ROOT / "scripts"))
        import do_token
        return do_token.ngu_canh_hien_tai()
    except Exception:
        return None


def cmd_mo(a: argparse.Namespace) -> int:
    for f in filter(None, (a.body_file, a.ke_hoach)):
        if not (ROOT / f).is_file():
            raise Dung(f"- tham so: khong thay file {f}")
    _canh_buoi_thu(a.title, a.van_lam)
    _canh_kiem_tien(a.title, a.body_file, a.ke_hoach)
    branch = _branch_sach()
    print(f"- nhanh: {branch} (sach)")
    _must(["git", "fetch", "origin"], "fetch", 120)
    code, out = _run(["git", "merge", "origin/main", "--no-edit"])
    if code != 0:
        _, files = _run(["git", "diff", "--name-only", "--diff-filter=U"])
        conflicts = [f for f in files.splitlines() if f.strip()]
        if not conflicts:
            raise Dung(f"- merge origin/main: LOI (ma {code})\n{_tail(out)}")
        lines = ["- merge origin/main: XUNG_DOT (de nguyen de giai bang tay)"]
        lines += [f"  {f}" + ("  [LOI AM THANH → tra Gemini]" if f in CORE_FILES else "") for f in conflicts]
        raise Dung("\n".join(lines))
    print("- merge origin/main: " + ("da cap nhat" if "Already up to date" in out else "da merge"))
    if "Already up to date" not in out:
        _canh_buoi_thu(a.title, a.van_lam)   # main có thể vừa thêm mục chờ thử

    code, out = _run([PY, "scripts/kiem_tra.py"])
    first = out.splitlines()[0] if out else ""
    if code != 0 or first.strip() != "KIEM_TRA: DAT":
        raise Dung(f"- kiem_tra: {first or 'LOI'}\n{_tail(out)}")
    print("- kiem_tra: KIEM_TRA: DAT")
    _smoke_phong_video()

    _must(["git", "push", "-u", "origin", "HEAD"], "push", 180)
    num = _so_pr_hien_tai()
    if num:
        print(f"- PR: #{num} dang mo, da push them")
    else:
        out = _must(["gh", "pr", "create", "--base", "main", "--title", a.title,
                     "--body-file", a.body_file], "gh pr create", 120)
        m = re.search(r"/pull/(\d+)", out)
        if not m:
            raise Dung(f"- gh pr create: khong doc duoc so PR\n{_tail(out)}")
        num = int(m.group(1))
        print(f"- PR: #{num} da mo")

    if a.ke_hoach:
        _ghi_ke_hoach((ROOT / a.ke_hoach).resolve(), num, xong=False)

    ctx = _ngu_canh()
    note = ""
    if ctx is not None and ctx >= NGUONG_CLEAR:
        note = f" → nen /clear roi noi 'review va merge PR #{num}'"
    print(f"PR_MO: #{num} · ngu canh ~{ctx // 1000 if ctx else '?'}k{note}")
    return 0


def cmd_xong(a: argparse.Namespace) -> int:
    num = a.so_pr or _so_pr_hien_tai()
    if not num:
        raise Dung("- PR: khong tim thay PR dang mo cua nhanh hien tai — truyen SO_PR")
    if _run(["git", "status", "--porcelain"])[1]:
        raise Dung("- cay: BAN — commit truoc khi merge")
    out = _must(["gh", "pr", "view", str(num), "--json", "state,headRefName",
                 "--jq", '.state + " " + .headRefName'], "gh pr view", 30, chi_stdout=True)
    state, _, head_ref = out.partition(" ")
    if state != "OPEN":
        raise Dung(f"- PR: #{num} dang {state or '?'}, khong merge")

    # Bản sửa sau review nằm ở commit local → phải lên PR trước khi chờ CI/merge.
    if _run(["git", "branch", "--show-current"], chi_stdout=True)[1] != head_ref:
        _must(["gh", "pr", "checkout", str(num)], "gh pr checkout", 120)
    _must(["git", "push", "-u", "origin", "HEAD"], "push", 180)
    print(f"- nhanh: {head_ref} (da push)")

    plan_path = tim_ke_hoach(num)
    if plan_path:
        _ghi_ke_hoach(plan_path, num, xong=True)
    else:
        print(f"- ke hoach: khong co file nao ghi 'PR: #{num}' (bo qua)")
    sha = _must(["git", "rev-parse", "HEAD"], "rev-parse", chi_stdout=True)

    # Ngay sau push, GitHub có thể vẫn coi HEAD cũ (CI đã xanh) là head của PR → chờ khớp sha
    # để `gh pr checks` báo đúng CI của bản vừa push.
    for _ in range(12):
        if _run(["gh", "pr", "view", str(num), "--json", "headRefOid", "--jq", ".headRefOid"], 30, True)[1] == sha:
            break
        time.sleep(5)
    else:
        raise Dung(f"- PR: GitHub chua nhan HEAD {sha[:7]} sau 1 phut — chay lai 'pr.py xong {num}'")

    # Commit HEAD có thể chưa có check nào → chờ tối đa ~2 phút.
    # gh pr checks: 0 = xanh, 8 = đang chạy, 1 = đỏ hoặc chưa có check.
    for _ in range(13):
        code, out = _run(["gh", "pr", "checks", str(num)], 60)
        if code == 1 and "no checks reported" in out:
            time.sleep(10)
            continue
        if code not in (0, 1, 8):
            raise Dung(f"- CI: gh pr checks LOI (ma {code})\n{_tail(out)}")
        break
    else:
        raise Dung(f"- CI: chua co check nao cho PR #{num} sau 2 phut")
    code, out = _run(["gh", "pr", "checks", str(num), "--watch", "--fail-fast"], 1500)
    if code == 124:
        raise Dung(f"- CI: chua xong sau 25 phut — chay lai 'pr.py xong {num}'")
    if code != 0:
        raise Dung(f"- CI: DO (ma {code})\n{_tail(out)}")
    print("- CI: xanh")

    _must(["gh", "pr", "merge", str(num), "--squash", "--delete-branch", "--match-head-commit", sha],
          "gh pr merge", 180)
    print(f"- merge: #{num} squash @ {sha[:7]}, da xoa nhanh")
    _must(["git", "switch", "main"], "switch main")
    _must(["git", "pull", "--ff-only"], "pull", 120)
    sha = _run(["git", "rev-parse", "--short", "HEAD"])[1]
    print(f"MERGED: #{num} · main @ {sha}")
    return 0


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(prog="pr.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_mo = sub.add_parser("mo")
    p_mo.add_argument("--title", required=True)
    p_mo.add_argument("--body-file", required=True)
    p_mo.add_argument("--ke-hoach")
    p_mo.add_argument("--van-lam", help="lý do vẫn mở PR feat khi còn quá nhiều mục chờ thử")
    p_xong = sub.add_parser("xong")
    p_xong.add_argument("so_pr", nargs="?", type=int)
    a = ap.parse_args(argv)
    try:
        return cmd_mo(a) if a.cmd == "mo" else cmd_xong(a)
    except Dung as e:
        print(str(e))
        print("PR: DUNG")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
