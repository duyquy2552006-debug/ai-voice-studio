"""Gọi `agy` (dòng lệnh của Antigravity, gói Google AI Pro, 0đ). Dùng chung cho scripts/hoi_gemini.py và routes/motion_review.py."""

from __future__ import annotations

import json
import shutil
from pathlib import Path


def find_agy() -> str | None:
    for c in (shutil.which("agy"), Path.home() / ".gemini/bin/agy.exe", Path.home() / ".gemini/bin/agy"):
        if c and Path(c).is_file():
            return str(c)
    return None


def build_agy_args(agy: str, prompt: str, model: str | None = None, add_dirs: list[str] | None = None) -> list[str]:
    """Dựng dòng lệnh agy (hàm thuần, test được, không gọi gì)."""
    args = [agy, "-p", prompt, "--output-format", "json", "--disable-slash-commands"]
    if model:
        args += ["--model", model]
    for d in add_dirs or []:
        args += ["--add-dir", d]
    return args


def parse_answer(out: str) -> tuple[str, bool]:
    """Đầu ra `--output-format json` của agy → (câu trả lời, thành công?). Không phải JSON → in nguyên, coi là lỗi."""
    lines = [ln for ln in out.splitlines() if ln.startswith("{")]
    try:
        d = json.loads(lines[-1] if lines else out)
        text = str(d.get("response") or "").strip()
        if d.get("status") == "SUCCESS" and text:
            return text, True
        return f"Gemini lỗi: {d.get('error') or d.get('status') or 'trả lời rỗng'}", False
    except (ValueError, AttributeError):
        return out.strip()[-2000:] or "(agy không trả gì)", False


def _leads_to(path: Path, folder: Path) -> bool:
    """Lối tắt trỏ ngược về đường đi tới `folder` («Documents and Settings» → C:/Users): cấm nó là cấm luôn `folder`."""
    try:
        real = path.resolve()
    except (OSError, RuntimeError):
        return False
    return real == folder or real in folder.parents


def fence(folder: Path) -> dict[str, object]:
    """Cài đặt cho `--settings`: agy chỉ đọc được trong `folder`, không ghi, không chạy lệnh, không ra mạng.

    Đo 25/12/2026 (agy 1.6.4): mặc định `-p` tự đọc file ngoài thư mục và tự chạy lệnh; `deny` luôn thắng `allow`,
    nên phải cấm từng thứ nằm cạnh đường đi tới `folder` thay vì cấm hết rồi mở lại 1 chỗ."""
    folder = folder.resolve()
    deny = ["write_file(*)", "command(*)", "read_url(*)", "mcp(*)"]
    keep = folder
    for parent in folder.parents:
        try:
            deny += [f"read_file({p.as_posix()})" for p in parent.iterdir() if p != keep and not _leads_to(p, folder)]
        except OSError:
            pass  # thư mục máy không cho liệt kê
        keep = parent
    drives = [Path(f"{c}:/") for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"] if folder.drive else []
    deny += [f"read_file({d.as_posix()})" for d in drives if d.drive != folder.drive.upper() and d.exists()]
    return {"allowNonWorkspaceAccess": False, "permissions": {"deny": deny}}
