"""Quét API key / secret trong các file Git sẽ theo dõi (tracked + untracked chưa bị .gitignore).

Chỉ dùng thư viện chuẩn. In vị trí và giá trị đã che (4 ký tự đầu + ****), không bao giờ in nguyên key.
Thoát mã 1 nếu phát hiện, 0 nếu sạch.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PATTERNS: dict[str, re.Pattern[str]] = {
    "Google API key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "Anthropic key": re.compile(r"sk-ant-[0-9A-Za-z_\-]{20,}"),
    "OpenAI key": re.compile(r"sk-(?:proj-)?[0-9A-Za-z]{32,}"),
    "GitHub token": re.compile(r"gh[pousr]_[0-9A-Za-z]{36}"),
    "Private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}


def _candidate_files() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT, capture_output=True, check=True,
    ).stdout.decode("utf-8", errors="replace")
    return [ROOT / p for p in out.split("\0") if p]


def _mask(value: str) -> str:
    return value[:4] + "****"


def main() -> int:
    hits: list[str] = []
    for path in _candidate_files():
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:4096]:
            continue  # bỏ qua file nhị phân
        text = data.decode("utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), start=1):
            for label, pat in PATTERNS.items():
                for m in pat.finditer(line):
                    rel = path.relative_to(ROOT).as_posix()
                    hits.append(f"  {rel}:{lineno}  {label}  {_mask(m.group(0))}")

    if hits:
        print("SECRET_SCAN_FAIL — phát hiện chuỗi giống API key/secret:")
        print("\n".join(hits))
        print("→ Xóa khỏi file (key thật thì thu hồi và tạo key mới), rồi chạy lại.")
        return 1
    print("SECRET_SCAN_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
