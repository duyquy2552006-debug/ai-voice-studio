"""Gọi `agy` (dòng lệnh của Antigravity, gói Google AI Pro, 0đ). Dùng chung cho scripts/hoi_gemini.py và routes/motion_review.py."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Iterable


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


def fence(folder: Path, *extra: Path, hide: Iterable[Path] = ()) -> dict[str, object]:
    """Cài đặt cho `--settings`: agy chỉ đọc được trong `folder` (và `extra`), không ghi, không chạy lệnh, không ra mạng.
    hide: thứ nằm bên trong mà vẫn cấm đọc.

    Đo 25/12/2026 (agy 1.6.4): mặc định `-p` tự đọc file ngoài thư mục và tự chạy lệnh; `deny` luôn thắng `allow`,
    nên phải cấm từng thứ nằm cạnh đường đi tới chỗ được đọc thay vì cấm hết rồi mở lại."""
    keeps = [k.resolve() for k in (folder, *extra)]
    keeps = [k for k in keeps if not any(o in k.parents for o in keeps)]  # nằm sẵn trong chỗ được đọc
    blocked: dict[str, None] = {}
    for parent in dict.fromkeys(p for k in keeps for p in k.parents):
        # Không liệt kê được thì để lỗi văng ra: thà không chạy còn hơn chạy với rào hở.
        for path in parent.iterdir():
            if not any(path == k or path in k.parents or _leads_to(path, k) for k in keeps):
                blocked[path.as_posix()] = None
    if keeps[0].drive:
        mine = {k.drive.upper() for k in keeps}
        blocked.update({f"{c}:/": None for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if f"{c}:" not in mine and Path(f"{c}:/").exists()})
    blocked.update({p.resolve().as_posix(): None for p in hide})
    deny = ["write_file(*)", "command(*)", "read_url(*)", "mcp(*)", *(f"read_file({p})" for p in blocked)]
    return {"allowNonWorkspaceAccess": False, "permissions": {"deny": deny}}
