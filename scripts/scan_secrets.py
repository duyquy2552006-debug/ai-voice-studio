"""Quét API key / secret.

  python scripts/scan_secrets.py            # mọi file Git sẽ theo dõi (tracked + untracked chưa bị .gitignore)
  python scripts/scan_secrets.py --staged   # đúng nội dung đã stage (dùng trong git pre-commit hook)

Chỉ dùng thư viện chuẩn. In vị trí và giá trị đã che (4 ký tự đầu + ****), không bao giờ in nguyên key.
Mã thoát: 0 = sạch, 1 = phát hiện key, 2 = không quét được (lỗi git).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Iterator

ROOT = Path(__file__).resolve().parent.parent

PATTERNS: dict[str, re.Pattern[str]] = {
    "Google API key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "Anthropic key": re.compile(r"sk-ant-[0-9A-Za-z_\-]{20,}"),
    "OpenAI key": re.compile(r"sk-(?:proj-)?[0-9A-Za-z]{32,}"),
    "GitHub token": re.compile(r"gh[pousr]_[0-9A-Za-z]{36}"),
    "Private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    # Mã giọng nhân bản: ≥ 11 ký tự có chữ số (mã thật rất ngắn); không tính tên biến kiểu ai_voice_..._v2.
    "Mã giọng": re.compile(r"(?<![0-9A-Za-z_\-])voice(?:key)?_(?=[A-Za-z_\-]*[0-9])[0-9A-Za-z_\-]{11,}"),
}


def _git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


def _worktree_files() -> Iterator[tuple[str, bytes]]:
    out = _git("ls-files", "--cached", "--others", "--exclude-standard", "-z").decode("utf-8", "replace")
    for rel in filter(None, out.split("\0")):
        try:
            yield rel, (ROOT / rel).read_bytes()
        except OSError:
            continue


def _staged_files() -> Iterator[tuple[str, bytes]]:
    # Đọc blob trong index (thứ sẽ thực sự được commit), không đọc bản trên đĩa.
    out = _git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").decode("utf-8", "replace")
    for rel in filter(None, out.split("\0")):
        try:
            yield rel, _git("show", f":{rel}")
        except subprocess.CalledProcessError:
            continue


def _mask(value: str) -> str:
    return value[:4] + "****"


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    staged = "--staged" in sys.argv[1:]
    hits: list[str] = []
    try:
        for rel, data in (_staged_files() if staged else _worktree_files()):
            if b"\0" in data[:4096]:
                continue  # bỏ qua file nhị phân
            text = data.decode("utf-8", errors="replace")
            for lineno, line in enumerate(text.splitlines(), start=1):
                for label, pat in PATTERNS.items():
                    for m in pat.finditer(line):
                        hits.append(f"  {rel}:{lineno}  {label}  {_mask(m.group(0))}")
    except (subprocess.CalledProcessError, OSError) as exc:
        print(f"SECRET_SCAN_ERROR — không quét được (git lỗi?): {exc}")
        return 2

    if hits:
        print("SECRET_SCAN_FAIL — phát hiện chuỗi giống API key/secret"
              + (" trong nội dung đã stage:" if staged else ":"))
        print("\n".join(hits))
        print("→ Xóa khỏi file (key thật thì thu hồi và tạo key mới), rồi chạy lại.")
        return 1
    print("SECRET_SCAN_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
