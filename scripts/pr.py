"""Gộp đoạn cuối mỗi task thành 2 lệnh (chỉ thư viện chuẩn + git/gh). Mỗi bước in 1 dòng.

    python scripts/pr.py mo --title "type(scope): ..." --body-file <file> [--ke-hoach docs/plans/<file>.md]
    python scripts/pr.py xong [SO_PR]

mo   : cây sạch, không ở main → merge origin/main → kiem_tra.py phải DAT → push → mở PR (hoặc lấy PR sẵn có)
       → (--ke-hoach) ghi "Xong #N" vào file kế hoạch + dòng docs/plans/README.md, commit, push
       → in số PR và ngữ cảnh phiên hiện tại (≥ NGUONG_CLEAR → nên /clear trước khi review/merge).
xong : chờ CI của commit HEAD → xanh mới merge squash + xóa nhánh → về main, pull --ff-only.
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
CORE_FILES = {"dsp.py", "tts_engine.py", "vi_text.py", "tests/test_loi_am_thanh.py"}
NGUONG_CLEAR = 100_000
TAIL = 30


def _run(args: list[str], timeout: int | None = None) -> tuple[int, str]:
    try:
        p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, f"timeout sau {timeout}s: {' '.join(args)}"
    return p.returncode, ((p.stdout or "") + (p.stderr or "")).strip()


def _tail(text: str) -> str:
    return "\n".join(text.splitlines()[-TAIL:])


class Dung(Exception):
    """Dừng có kiểm soát: in thông báo, mã thoát 1."""


def _must(args: list[str], buoc: str, timeout: int | None = None) -> str:
    code, out = _run(args, timeout)
    if code != 0:
        raise Dung(f"- {buoc}: LOI (ma {code})\n{_tail(out)}")
    return out


# ---------- hàm thuần (có test trong tests/test_scripts.py) ----------

def _thay_o(line: str, idx: int, value: str) -> str:
    cells = line.split("|")
    cells[idx] = f" {value} "
    return "|".join(cells)


def danh_dau_xong(text_ke_hoach: str, text_readme: str, ten: str, so_pr: int,
                  ngay: str | None = None) -> tuple[str, str]:
    """Ghi `Xong #N` + `PR: #N` vào file kế hoạch và cột Trạng thái/PR của dòng README tương ứng.

    Idempotent. Không có dòng trạng thái hoặc không có dòng README → ValueError.
    """
    ngay = ngay or _dt.date.today().isoformat()
    plan, n = re.subn(r"^(Trạng thái:[ \t]*)[^·\n]*?([ \t]*·|[ \t]*$)",
                      rf"\g<1>Xong #{so_pr}\g<2>", text_ke_hoach, count=1, flags=re.M)
    if not n:
        raise ValueError("file ke hoach khong co dong 'Trạng thái:'")
    plan = re.sub(r"(·[ \t]*PR:[ \t]*)[^·\n]*?([ \t]*·|[ \t]*$)", rf"\g<1>#{so_pr}\g<2>",
                  plan, count=1, flags=re.M)
    plan = re.sub(r"(Cập nhật:[ \t]*)\d{4}-\d{2}-\d{2}|(Cập nhật:[ \t]*)<YYYY-MM-DD>",
                  lambda m: (m.group(1) or m.group(2)) + ngay, plan, count=1)

    stem = Path(ten).stem
    lines = text_readme.splitlines(keepends=True)
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith(f"| [{stem}]") and ln.count("|") >= 5:
            body = ln.rstrip("\r\n")
            body = _thay_o(_thay_o(body, 3, "Xong"), 4, f"PR #{so_pr}")
            lines[i] = body + ln[len(ln.rstrip("\r\n")):]
            return plan, "".join(lines)
    raise ValueError(f"docs/plans/README.md khong co dong cho {stem}")


# ---------- lệnh ----------

def _branch_sach() -> str:
    branch = _must(["git", "branch", "--show-current"], "nhanh")
    if branch in ("", "main"):
        raise Dung(f"- nhanh: dang o '{branch or 'detached'}' — tao nhanh rieng truoc")
    dirty = _must(["git", "status", "--porcelain"], "trang thai cay")
    if dirty:
        raise Dung(f"- cay: BAN ({len(dirty.splitlines())} file) — commit truoc\n{_tail(dirty)}")
    return branch


def _so_pr_hien_tai() -> int | None:
    code, out = _run(["gh", "pr", "view", "--json", "number", "--jq", ".number"], 30)
    return int(out) if code == 0 and out.isdigit() else None


def _ngu_canh() -> int | None:
    try:
        sys.path.insert(0, str(ROOT / "scripts"))
        import do_token
        return do_token.ngu_canh_hien_tai()
    except Exception:
        return None


def cmd_mo(a: argparse.Namespace) -> int:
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

    code, out = _run([PY, "scripts/kiem_tra.py"])
    first = out.splitlines()[0] if out else ""
    if code != 0 or first.strip() != "KIEM_TRA: DAT":
        raise Dung(f"- kiem_tra: {first or 'LOI'}\n{_tail(out)}")
    print("- kiem_tra: KIEM_TRA: DAT")

    _must(["git", "push", "-u", "origin", "HEAD"], "push", 180)
    num = _so_pr_hien_tai()
    if num:
        print(f"- PR: #{num} da co, da push them")
    else:
        out = _must(["gh", "pr", "create", "--base", "main", "--title", a.title,
                     "--body-file", a.body_file], "gh pr create", 120)
        m = re.search(r"/pull/(\d+)", out)
        if not m:
            raise Dung(f"- gh pr create: khong doc duoc so PR\n{_tail(out)}")
        num = int(m.group(1))
        print(f"- PR: #{num} da mo")

    if a.ke_hoach:
        plan_path = (ROOT / a.ke_hoach).resolve()
        try:
            plan, readme = danh_dau_xong(plan_path.read_text(encoding="utf-8"),
                                         README.read_text(encoding="utf-8"), plan_path.name, num)
        except (OSError, ValueError) as e:
            raise Dung(f"- ke hoach: LOI {e}")
        plan_path.write_text(plan, encoding="utf-8", newline="")
        README.write_text(readme, encoding="utf-8", newline="")
        _must(["git", "add", str(plan_path), str(README)], "git add ke hoach")
        if _run(["git", "diff", "--cached", "--quiet"])[0] != 0:
            _must(["git", "commit", "-m", f"docs(plans): đánh dấu Xong #{num}"], "commit ke hoach")
            _must(["git", "push"], "push ke hoach", 180)
        print(f"- ke hoach: Xong #{num}")

    ctx = _ngu_canh()
    note = ""
    if ctx is not None and ctx >= NGUONG_CLEAR:
        note = f" → nen /clear roi noi 'review va merge PR #{num}'"
    print(f"PR_MO: #{num} · ngu canh ~{ctx // 1000 if ctx else '?'}k{note}")
    return 0


def cmd_xong(a: argparse.Namespace) -> int:
    num = a.so_pr or _so_pr_hien_tai()
    if not num:
        raise Dung("- PR: khong tim thay PR cua nhanh hien tai — truyen SO_PR")
    if _run(["git", "status", "--porcelain"])[1]:
        raise Dung("- cay: BAN — commit/push truoc khi merge")

    # Ngay sau push, commit HEAD có thể chưa có check nào → chờ tối đa ~2 phút.
    for _ in range(13):
        code, out = _run(["gh", "pr", "checks", str(num)], 60)
        if "no checks reported" not in out:
            break
        time.sleep(10)
    else:
        raise Dung(f"- CI: chua co check nao cho PR #{num} sau 2 phut")
    code, out = _run(["gh", "pr", "checks", str(num), "--watch", "--fail-fast"], 1500)
    if code != 0:
        raise Dung(f"- CI: DO (ma {code})\n{_tail(out)}")
    print("- CI: xanh")

    _must(["gh", "pr", "merge", str(num), "--squash", "--delete-branch"], "gh pr merge", 180)
    print(f"- merge: #{num} squash, da xoa nhanh")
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
