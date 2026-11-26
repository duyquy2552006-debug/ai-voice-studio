"""/kiem-tra trong 1 lệnh: test E2E + quét key + build VSIX khi extension đổi.

Chỉ dùng thư viện chuẩn. Đạt → in ~4 dòng. Lỗi → in thêm 40 dòng cuối của bước hỏng.
Mã thoát: 0 = ĐẠT / ĐẠT MỘT PHẦN, 1 = KHÔNG ĐẠT.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
TAIL = 40


def _run(args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def _tail(text: str, n: int = TAIL) -> str:
    return "\n".join(text.rstrip().splitlines()[-n:])


def _extension_changed() -> bool:
    paths: set[str] = set()
    _, status = _run(["git", "status", "--porcelain"])
    paths.update(line[3:].strip().strip('"') for line in status.splitlines() if len(line) > 3)
    _, diff = _run(["git", "diff", "--name-only", "main...HEAD"])
    paths.update(line.strip() for line in diff.splitlines())
    return any(
        p.startswith("vscode-voice-studio/") and not p.endswith("studio_root.json") for p in paths
    )


def main() -> int:
    lines: list[str] = []
    failures: list[str] = []
    partial = False

    code, out = _run([PY, "-u", "tests/test_studio_e2e.py"])
    has_v8 = "V8_SYNTAX_OK" in out
    passed = code == 0 and "ALL TESTS PASSED" in out
    if passed:
        partial = not has_v8
        lines.append("- test: " + ("V8_SYNTAX_OK + " if has_v8 else "(bo qua V8) ") + "ALL TESTS PASSED")
    else:
        lines.append(f"- test: LOI (ma {code})")
        failures.append("=== test E2E ===\n" + _tail(out))

    code, out = _run([PY, "scripts/scan_secrets.py"])
    if code == 0 and "SECRET_SCAN_OK" in out:
        lines.append("- key: SECRET_SCAN_OK")
    else:
        lines.append("- key: SECRET_SCAN_FAIL")
        failures.append("=== quet key ===\n" + _tail(out))

    if _extension_changed():
        code, out = _run([PY, "scripts/build_vsix.py"])
        if code == 0:
            lines.append("- vsix: da build lai")
        else:
            lines.append(f"- vsix: LOI (ma {code})")
            failures.append("=== build VSIX ===\n" + _tail(out))
    else:
        lines.append("- vsix: khong can")

    verdict = "KHONG_DAT" if failures else ("DAT_MOT_PHAN (thieu V8)" if partial else "DAT")
    print(f"KIEM_TRA: {verdict}")
    print("\n".join(lines))
    for block in failures:
        print(block)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
