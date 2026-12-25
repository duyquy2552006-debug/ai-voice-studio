"""Nhờ Gemini (gói Google AI Pro, `agy -p`) đọc repo rồi phản biện — chỉ ĐỌC, 0đ, đỡ token Claude.

Chế độ:
  --review-plan <file>        phản biện kế hoạch / spec (phải có dòng «Tra ngoài:» và «Kiếm tiền:», không thì dừng)
  --review-diff [base]        soát diff `base...HEAD` (mặc định base = main); CHỈ khi người dùng yêu cầu, /code-review đã soát mọi PR
  --ideas <file đề bài>       nghĩ 2–3 hướng độc lập

Mỗi lượt ghi 1 dòng (chế độ, model, token, giây) vào workspace_data/.hoi_gemini/luot.jsonl.

agy chạy với cwd = gốc repo này, sau rào `agy_cli.fence`: không ghi, không chạy lệnh, không đọc workspace_data (key, giọng) hay file ngoài repo.
Phòng khi rào hở, script vẫn so NỘI DUNG các file khác HEAD
trước/sau (bắt được cả file đang sửa dở bị ghi đè; không thấy file bị .gitignore bỏ qua): có file đổi → in cảnh báo rõ + thoát mã 2 (người dùng tự xem `git status`, KHÔNG reset --hard / clean).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agy_cli import build_agy_args, fence, find_agy, parse_answer  # noqa: E402

PROMPTS = ROOT / "scripts" / "prompts"
WORK = ROOT / "workspace_data" / ".hoi_gemini"  # trong .gitignore
LOG = WORK / "luot.jsonl"
MODEL = "gemini-4-neon-high"  # app ghép video đo 11/12: ý ngang xhigh mà ít hơn ~30% token
MAX_DIFF = 400_000  # byte; diff to hơn thì cắt, có ghi chú
REVIEW_FORMAT = (
    "Không khen, không tóm tắt lại. Tối đa 5 vấn đề, xếp Cao → Vừa → Thấp; mỗi vấn đề 1–3 dòng: "
    "[mức] file:dòng – lỗi gì, vì sao quan trọng, sửa thế nào. Không thấy vấn đề thật thì ghi «Không thấy lỗi đáng kể». "
    "Trả lời tiếng Việt, ngắn. Không đọc, in hay nhắc workspace_data/chat_config.json hay khóa API."
)
MODES = {"plan": "plan.txt", "diff": "diff.txt", "ideas": "ideas.txt"}


def build_prompt(mode: str, **fields: str) -> str:
    """Lấy chữ lệnh trong scripts/prompts/ và điền chỗ trống (hàm thuần)."""
    text = (PROMPTS / MODES[mode]).read_text(encoding="utf-8")
    return text.format(review_format=REVIEW_FORMAT, **fields).strip()


def count_tokens(out: str) -> int:
    """Số token agy báo trong `usage` (hàm thuần); không đọc được → 0."""
    lines = [ln for ln in out.splitlines() if ln.startswith("{")]
    try:
        return int(json.loads(lines[-1])["usage"]["total_tokens"])
    except (ValueError, KeyError, IndexError, TypeError):
        return 0


def log_run(mode: str, model: str, tokens: int, secs: float, ok: bool, path: Path | None = None) -> None:
    """Ghi thêm 1 dòng nhật ký; không ghi được thì chỉ báo, không làm mất câu trả lời."""
    path = path or LOG
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "mode": mode, "model": model, "tokens": tokens, "secs": round(secs), "ok": ok}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError as e:
        print(f"(không ghi được nhật ký lượt: {e})", file=sys.stderr)


def changed_between(before: dict[str, str], after: dict[str, str]) -> list[str]:
    """File có dấu vân tay khác nhau giữa 2 lần chụp (hàm thuần). Gồm cả file đang sửa dở bị trả về như cũ."""
    return sorted(f for f in before.keys() | after.keys() if before.get(f) != after.get(f))


def snapshot(root: Path = ROOT) -> dict[str, str]:
    """{file khác HEAD hoặc chưa track: hash nội dung}, kèm mã HEAD và vùng chờ commit (index)."""
    names = git("diff", "--name-only", "-z", "HEAD", root=root) + git("ls-files", "-o", "--exclude-standard", "-z", root=root)
    out = {"(HEAD)": git("rev-parse", "HEAD", root=root).strip()}
    staged = git("diff", "--cached", "--raw", "--no-abbrev", "-z", "HEAD", root=root)
    out["(index)"] = hashlib.sha256(staged.encode("utf-8")).hexdigest()
    for name in filter(None, names.split("\0")):
        p = root / name
        out[name] = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "(không có)"
    return out


def plan_target(path: Path, work: Path = WORK) -> str:
    """File trong repo → tên tương đối; ngoài repo (vd ~/.claude/plans) → chép 1 bản vào `work`, không mở cả thư mục chứa nó cho Gemini."""
    p = path.resolve()
    if not p.is_relative_to(ROOT):
        work.mkdir(parents=True, exist_ok=True)
        p = Path(shutil.copyfile(p, work / f"ngoai-repo{p.suffix or '.md'}")).resolve()
    return p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else str(p)


def thieu_kiem_tien(text: str) -> str:
    """Kế hoạch đã trả lời đủ 5 câu hỏi ở docs/KIEM_TIEN.md chưa («1) … 5) …»); "" = đạt. «không liên quan» phải kèm lý do."""
    m = re.search(r"^[-*\s]*Kiếm tiền:[ \t]*(.*)$", text, flags=re.M)
    y = m.group(1).strip("* \t\r") if m else ""
    if not y or y.startswith("<"):
        return "thiếu dòng «Kiếm tiền:»"
    if re.fullmatch(r"không liên quan\W*", y, flags=re.I):
        return "dòng «Kiếm tiền:» chưa ghi lý do"
    if re.match(r"không liên quan\b", y, flags=re.I):
        return ""
    manh = re.split(r"(?:^|(?<=\s))([1-5])\)", y)
    dap: dict[str, str] = {}
    for so, chu in zip(manh[1::2], manh[2::2]):
        dap.setdefault(so, chu)  # «(xem câu 1)» ở sau không được xóa câu trả lời thật
    trong = [k for k in "12345" if not re.search(r"\w", dap.get(k, "")) or dap[k].strip().startswith("<")]
    return f"dòng «Kiếm tiền:» chưa trả lời câu {', '.join(trong)}" if trong else ""


def thieu_tra_ngoai(text: str) -> str:
    """Vì sao kế hoạch chưa đạt dòng «Tra ngoài» (hàm thuần); "" = đạt. Đạt = có link, hoặc «không cần – <lý do cho phép>»."""
    m = re.search(r"^[-*\s]*Tra ngoài:[ \t]*(.*)$", text, flags=re.M)
    if not m:
        return "thiếu dòng «Tra ngoài:»"
    value = m.group(1).strip()
    if re.search(r"https?://\w", value) or re.match(r"không cần\s*[–-]\s*(sửa lỗi|dọn code|tài liệu)", value, flags=re.I):
        return ""
    return "dòng «Tra ngoài:» chưa có link"


def git(*args: str, root: Path = ROOT) -> str:
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"git {' '.join(args)} lỗi: {r.stderr.strip()[-300:]}")
    return r.stdout


def private_paths(root: Path = ROOT) -> list[Path]:
    """Dữ liệu riêng trong repo (key, giọng, video): Gemini chỉ cần đọc code và tài liệu. Chừa chỗ cất diff.patch.
    Bản sao repo của agent phụ (.claude/worktrees) cũng có workspace_data riêng nên cấm cả."""
    data, copies = root / "workspace_data", root / ".claude" / "worktrees"
    return [*(p for p in (data.iterdir() if data.is_dir() else ()) if p.name != WORK.name), *([copies] if copies.is_dir() else [])]


def run_agy(mode: str, prompt: str, model: str, timeout: int) -> int:
    """Chạy 1 lượt agy, in câu trả lời; trả 2 nếu Gemini lỡ đổi file, 1 nếu agy lỗi, 0 nếu ổn."""
    agy = find_agy() or sys.exit("Không thấy agy: mở Antigravity và đăng nhập gói Google AI Pro.")
    before = snapshot()
    with tempfile.NamedTemporaryFile("w", suffix=".json", prefix="avs_rao_", encoding="utf-8", delete=False) as f:
        json.dump(fence(ROOT, hide=private_paths()), f, ensure_ascii=False)
    args = [*build_agy_args(agy, prompt, model), "--settings", f.name]
    tokens, t0 = 0, time.time()
    try:
        r = subprocess.run(args, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        out, ok = parse_answer(r.stdout or r.stderr)
        code = r.returncode or (0 if ok else 1)
        tokens = count_tokens(r.stdout)
    except subprocess.TimeoutExpired:
        out, code = f"Quá {timeout}s, agy bị dừng.", 1
    finally:
        Path(f.name).unlink(missing_ok=True)
    print(out)
    secs = time.time() - t0
    log_run(mode, model, tokens, secs, code == 0)
    print(f"[gemini {model}: {tokens} token, {secs:.0f}s]", file=sys.stderr)
    changed = changed_between(before, snapshot())
    if changed:
        print("\n!!! CẢNH BÁO: Gemini đã đổi file trong repo (việc này chỉ được ĐỌC):", file=sys.stderr)
        for ln in changed:
            print("   " + ln, file=sys.stderr)
        print("Xem `git status` / `git diff`, khôi phục tay phần lỡ sửa. KHÔNG dùng reset --hard hay clean.", file=sys.stderr)
        return 2
    return code


def main() -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows qua ống: cp1258 không in được mọi chữ Việt
        stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--review-plan", metavar="FILE")
    g.add_argument("--review-diff", nargs="?", const="main", metavar="BASE")
    g.add_argument("--ideas", metavar="FILE")
    ap.add_argument("--about", default="", help="--review-diff: mục tiêu của thay đổi (1 câu)")
    ap.add_argument("--model", default=MODEL, help=f"tên model agy (mặc định {MODEL})")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args()

    if a.review_diff is not None:
        mode = "diff"
        diff = git("diff", f"{a.review_diff}...HEAD")
        if not diff.strip():
            sys.exit(f"Không có thay đổi so với {a.review_diff}.")
        if len(diff) > MAX_DIFF:
            diff = diff[:MAX_DIFF] + "\n[... diff bị cắt vì quá dài ...]\n"
        WORK.mkdir(parents=True, exist_ok=True)
        patch = WORK / "diff.patch"
        patch.write_text(diff, encoding="utf-8")
        prompt = build_prompt("diff", diff=patch.relative_to(ROOT).as_posix(), about=a.about or "(không ghi)")
    else:
        mode, f = ("plan", a.review_plan) if a.review_plan else ("ideas", a.ideas)
        path = Path(f)
        if not path.is_file():
            sys.exit(f"Không thấy file: {f}")
        if mode == "plan" and (thieu := thieu_kiem_tien(path.read_text(encoding="utf-8-sig"))):
            sys.exit(f"Chưa gọi Gemini: {thieu}. Đọc docs/KIEM_TIEN.md rồi ghi «Kiếm tiền: 1) … 2) … 3) … 4) … 5) …», "
                     "hoặc «Kiếm tiền: không liên quan – <lý do>».")
        if mode == "plan" and (thieu := thieu_tra_ngoai(path.read_text(encoding="utf-8-sig"))):
            sys.exit(f"Chưa gọi Gemini: {thieu}. Tra mạng trước rồi ghi «Tra ngoài: <thấy gì – link>», "
                     "hoặc «Tra ngoài: không cần – sửa lỗi | dọn code | tài liệu».")
        name = plan_target(path)
        prompt = build_prompt(mode, **({"target": name} if mode == "plan" else {"brief": name}))
    return run_agy(mode, prompt, a.model, a.timeout)


if __name__ == "__main__":
    sys.exit(main())
