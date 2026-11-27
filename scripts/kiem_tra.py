"""/kiem-tra trong 1 lệnh: build VSIX (khi extension đổi hoặc chưa có) + test E2E + quét key.

Chỉ dùng thư viện chuẩn. Đạt → in ~4 dòng. Lỗi → in thêm 40 dòng cuối của bước hỏng.
Mã thoát: 0 = ĐẠT / ĐẠT MỘT PHẦN, 1 = KHÔNG ĐẠT.
Trên CI (biến môi trường CI có giá trị, GitHub Actions tự đặt): thiếu kiểm tra V8 = KHÔNG ĐẠT.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
VSIX = ROOT / "ai-voice-studio-vscode.vsix"
ON_CI = bool(os.environ.get("CI"))
TAIL = 40


def _run(args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def _tail(text: str, n: int = TAIL) -> str:
    return "\n".join(text.rstrip().splitlines()[-n:])


def _extension_changed() -> tuple[bool, str]:
    """(có đổi trong vscode-voice-studio/ không, ghi chú). Tính cả staged/unstaged, untracked và so với main."""
    paths: set[str] = set()
    for args in (["git", "diff", "--name-only", "HEAD"],                       # staged + unstaged
                 ["git", "ls-files", "--others", "--exclude-standard"]):       # untracked
        _, out = _run(args)
        paths.update(line.strip() for line in out.splitlines())
    note = ""
    for base in ("main", "origin/main"):  # CI/clone có thể không có nhánh main cục bộ
        code, out = _run(["git", "diff", "--name-only", f"{base}...HEAD"])
        if code == 0:
            paths.update(line.strip() for line in out.splitlines())
            break
    else:
        note = " (không tìm thấy main/origin/main — chỉ xét thay đổi chưa commit)"
    changed = any(
        p.startswith("vscode-voice-studio/") and not p.endswith("studio_root.json") for p in paths
    )
    return changed, note


def main() -> int:
    lines: list[str] = []
    failures: list[str] = []
    partial = False

    # VSIX trước test: test kiểm nội dung file .vsix, phải là bản vừa build (clone mới/CI chưa có file).
    ext_changed, note = _extension_changed()
    if ext_changed or not VSIX.is_file():
        code, out = _run([PY, "scripts/build_vsix.py"])
        if code == 0:
            lines.append("- vsix: da build lai" + ("" if ext_changed else " (chua co file)"))
        else:
            lines.append(f"- vsix: LOI (ma {code})")
            failures.append("=== build VSIX ===\n" + _tail(out))
    else:
        lines.append("- vsix: khong can" + note)

    code, out = _run([PY, "-u", "tests/test_studio_e2e.py"])
    has_v8 = "V8_SYNTAX_OK" in out
    passed = code == 0 and "ALL TESTS PASSED" in out
    if passed and not has_v8 and ON_CI:
        lines.append("- test: ALL TESTS PASSED nhung THIEU V8 (CI phai co node)")
        failures.append("=== test E2E: thieu V8_SYNTAX_OK tren CI ===\n" + _tail(out))
    elif passed:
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

    verdict = "KHONG_DAT" if failures else ("DAT_MOT_PHAN (thieu V8)" if partial else "DAT")
    print(f"KIEM_TRA: {verdict}")
    print("\n".join(lines))
    for block in failures:
        print(block)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
