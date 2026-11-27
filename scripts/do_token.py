"""Đo token các phiên Claude Code của repo này (chỉ đọc transcript, chỉ thư viện chuẩn).

    python scripts/do_token.py [N]   # bảng N phiên lớn nhất (mặc định 5)

Chi phí ≈ số lượt × độ dài ngữ cảnh: mỗi lượt gọi API đọc lại toàn bộ ngữ cảnh từ cache.
Một tin nhắn assistant có thể bị ghi thành nhiều dòng JSONL cùng `message.id` → khử trùng theo id.
`ngu_canh_hien_tai()` được `scripts/pr.py` dùng để báo ngữ cảnh ở mốc "đã mở PR".
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAIL_BYTES = 256 * 1024


def thu_muc_transcript() -> Path | None:
    """~/.claude/projects/<đường dẫn repo, ký tự không phải chữ/số → '-'>; so khớp không phân biệt hoa thường."""
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(ROOT)).lower()
    try:
        for d in base.iterdir():
            if d.is_dir() and d.name.lower() == slug:
                return d
    except OSError:
        pass
    return None


def _usage_ctx(u: dict) -> int:
    return sum(int(u.get(k) or 0) for k in
               ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def _assistant_usages(lines):
    """(message_id, usage) của từng dòng assistant hợp lệ; bỏ qua dòng hỏng."""
    for i, line in enumerate(lines):
        try:
            o = json.loads(line)
        except (ValueError, TypeError):
            continue
        if not isinstance(o, dict):
            continue
        m = o.get("message")
        if o.get("type") == "assistant" and isinstance(m, dict) and isinstance(m.get("usage"), dict):
            yield m.get("id") or f"#dong{i}", m["usage"]


def ngu_canh_hien_tai(thu_muc: Path | None = None) -> int | None:
    """Số token ngữ cảnh ở lượt assistant cuối của transcript mới nhất; không xác định được → None."""
    try:
        d = thu_muc or thu_muc_transcript()
        files = sorted(d.glob("*.jsonl"), key=lambda p: p.stat().st_mtime) if d else []
        if not files:
            return None
        with open(files[-1], "rb") as fh:
            fh.seek(0, os.SEEK_END)
            fh.seek(max(0, fh.tell() - TAIL_BYTES))
            text = fh.read().decode("utf-8", errors="replace")
        last = None
        for _mid, u in _assistant_usages(text.splitlines()):
            last = u
        return _usage_ctx(last) if last else None
    except Exception:
        return None


def thong_ke(path: Path) -> dict:
    seen: dict = {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for mid, u in _assistant_usages(fh):
            seen[mid] = u  # dòng sau cùng của cùng id mang usage đầy đủ nhất
    us = list(seen.values())
    return {
        "luot": len(us),
        "dinh": max((_usage_ctx(u) for u in us), default=0),
        "cache_read": sum(int(u.get("cache_read_input_tokens") or 0) for u in us),
        "output": sum(int(u.get("output_tokens") or 0) for u in us),
    }


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    n = int(argv[0]) if argv and argv[0].isdigit() else 5
    d = thu_muc_transcript()
    if not d:
        print("DO_TOKEN: khong tim thay thu muc transcript cua repo")
        return 1
    files = sorted(d.glob("*.jsonl"), key=lambda p: p.stat().st_size, reverse=True)[:n]
    print(f"{'phien':<10}{'luot':>6}{'dinh':>8}{'cache_read':>12}{'output':>9}")
    for f in files:
        s = thong_ke(f)
        print(f"{f.stem[:8]:<10}{s['luot']:>6}{s['dinh'] // 1000:>7}k"
              f"{s['cache_read'] / 1e6:>11.1f}M{s['output'] // 1000:>8}k")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
