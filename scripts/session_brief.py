"""Tóm tắt đầu phiên cho Claude (SessionStart hook): nhánh, trạng thái cây, kế hoạch đang làm.

Chỉ dùng thư viện chuẩn, in tối đa ~6 dòng, không bao giờ lỗi (hook không được chặn phiên).
"""

from __future__ import annotations

import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLANS = ROOT / "docs" / "plans"
HAN_LUAT = 30  # ngày: luật kiếm tiền hay đổi, quá hạn thì tra lại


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


def luat_qua_han(text: str, today: dt.date) -> str:
    """Câu báo khi luật ở docs/KIEM_TIEN.md quá cũ; "" = còn hạn. Không đọc được ngày cũng báo, không im lặng."""
    m = re.search(r"Tra ngày (\d{1,2})/(\d{1,2})/(\d{4})", text)
    try:
        ngay = dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None
    except ValueError:
        ngay = None
    if ngay is None or ngay > today + dt.timedelta(days=1):
        return "[LUẬT KIẾM TIỀN] không rõ ngày tra ở docs/KIEM_TIEN.md → làm /cap-nhat-luat rồi ghi «Tra ngày dd/mm/yyyy»"
    tuoi = (today - ngay).days
    return f"[LUẬT KIẾM TIỀN QUÁ HẠN] tra lần cuối {tuoi} ngày trước → làm /cap-nhat-luat trước khi nhận việc mới" if tuoi > HAN_LUAT else ""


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

    try:
        goal = re.search(r"^## Mục tiêu\s*\n\**(.+?)\**(?: \(|$)", (ROOT / "docs" / "PRODUCT.md").read_text(encoding="utf-8"), re.M)
    except OSError:
        goal = None
    if goal:
        out.append(f"[mục tiêu app] {goal.group(1)} Luật: docs/KIEM_TIEN.md")
    try:
        cu = luat_qua_han((ROOT / "docs" / "KIEM_TIEN.md").read_text(encoding="utf-8"), dt.date.today())
    except (OSError, ValueError):
        cu = luat_qua_han("", dt.date.today())
    if cu:
        out.append(cu)
    active = []
    for f in sorted(PLANS.glob("20*.md")) if PLANS.is_dir() else []:
        try:
            text = f.read_text(encoding="utf-8")
        except OSError:
            continue
        if re.search(r"^Trạng thái:\s*Đang làm", text, re.M):
            # Ignore the unfilled template value "Claude | Gemini".
            m_owner = re.search(r"Người làm:\s*(Claude|Gemini)\b(?!\s*\|)", text)
            active.append((f.name, m_owner.group(1) if m_owner else "", _last_log(text)))
    if active:
        for name, owner, log in active[:2]:
            out.append(f"[kế hoạch đang làm] docs/plans/{name}" + (f" · {owner}" if owner else ""))
            if log:
                out.append(f"  nhật ký mới nhất: {log}")
    else:
        out.append("[kế hoạch đang làm] không có")
    out.extend(_open_prs())
    print("\n".join(out))
    return 0


def _open_prs() -> list[str]:
    """Open PRs show what the other agent (Gemini/Claude) is doing; silent on no gh/network."""
    try:
        proc = subprocess.run(
            ["gh", "pr", "list", "--state", "open", "--limit", "3",
             "--json", "number,title,headRefName",
             "--template", "{{range .}}#{{.number}} {{.headRefName}} — {{.title}}\n{{end}}"],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5,
        )
    except Exception:
        return []
    if proc.returncode != 0:
        return []
    rows = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    if not rows:
        return ["[PR đang mở] không có"]
    return ["[PR đang mở] " + rows[0]] + [f"  {r}" for r in rows[1:]]


if __name__ == "__main__":
    sys.exit(main())
