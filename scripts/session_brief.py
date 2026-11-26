"""Tóm tắt đầu phiên cho Claude (SessionStart hook): nhánh, trạng thái cây, kế hoạch đang làm.

Chỉ dùng thư viện chuẩn, in tối đa ~6 dòng, không bao giờ lỗi (hook không được chặn phiên).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLANS = ROOT / "docs" / "plans"


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=10,
        ).stdout.strip()
    except Exception:
        return ""


def _last_log(text: str) -> str:
    m = re.search(r"^## Nhật ký\s*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not m:
        return ""
    # Mỗi mục bắt đầu bằng "- " ở đầu dòng; dòng thụt lề/dòng tiếp theo gộp vào mục đó.
    entries: list[str] = []
    for ln in m.group(1).splitlines():
        if ln.startswith("- "):
            entries.append(ln[2:].strip())
        elif ln.strip() and entries:
            entries[-1] += " " + ln.strip()
    if not entries:
        return ""
    last = entries[-1]
    # Ưu tiên phần "Bước tiếp" — đó là thứ cần biết để làm tiếp.
    m_next = re.search(r"\**Bước tiếp:?\**:?\s*(.*)", last)
    if m_next:
        date = last.split(":", 1)[0]
        last = f"{date}: … Bước tiếp: {m_next.group(1)}"
    return last if len(last) <= 240 else last[:237] + "..."


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    branch = _git("branch", "--show-current") or "?"
    ahead = _git("rev-list", "--count", "main..HEAD") or "?"
    dirty = _git("status", "--porcelain")
    tree = f"bẩn ({len(dirty.splitlines())} file)" if dirty else "sạch"
    out = [f"[session] nhánh {branch} · +{ahead} commit so với main · cây {tree}"]

    active = []
    for f in sorted(PLANS.glob("20*.md")) if PLANS.is_dir() else []:
        try:
            text = f.read_text(encoding="utf-8")
        except OSError:
            continue
        if re.search(r"^Trạng thái:\s*Đang làm", text, re.M):
            active.append((f.name, _last_log(text)))
    if active:
        for name, log in active[:2]:
            out.append(f"[kế hoạch đang làm] docs/plans/{name}")
            if log:
                out.append(f"  nhật ký mới nhất: {log}")
    else:
        out.append("[kế hoạch đang làm] không có")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
