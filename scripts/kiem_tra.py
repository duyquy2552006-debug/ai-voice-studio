"""/kiem-tra trong 1 lệnh: build lại VSIX + mọi tests/test_*.py + quét key.

Chỉ dùng thư viện chuẩn. Đạt → in ~4 dòng. Lỗi → in thêm 40 dòng cuối của bước hỏng.
Mã thoát: 0 = ĐẠT / ĐẠT MỘT PHẦN, 1 = KHÔNG ĐẠT.
Trên CI (CI=true, GitHub Actions tự đặt): thiếu kiểm tra V8 = KHÔNG ĐẠT.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
ON_CI = os.environ.get("CI", "").strip().lower() in {"1", "true", "yes"}
TAIL = 40
# Bộ test lâu nhất (đo 27/12/2026) chạy trước, khỏi nằm chờ một mình ở cuối.
CHAM = ("test_tap_doc.py", "test_tap_phim.py", "test_motion_review.py", "test_motion_timeline.py", "test_soat_tap.py", "test_tap.py")
SHARED = re.compile(r"UPLOADS_DIR|OUTPUTS_DIR|DATA_DIR|workspace_data")


def _run(args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def _tail(text: str, n: int = TAIL) -> str:
    return "\n".join(text.rstrip().splitlines()[-n:])


def main() -> int:
    lines: list[str] = []
    failures: list[str] = []
    partial = False

    # Luôn build lại VSIX trước test (rẻ, chỉ thư viện chuẩn): test kiểm nội dung .vsix nên phải là bản
    # khớp code hiện tại — kể cả clone mới/CI chưa có file hay vừa `git pull` đổi extension.
    code, out = _run([PY, "scripts/build_vsix.py"])
    if code == 0:
        lines.append("- vsix: da build lai")
    else:
        lines.append(f"- vsix: LOI (ma {code})")
        failures.append("=== build VSIX ===\n" + _tail(out))

    # Mọi tests/test_*.py, mỗi file tự chạy được và phải in ALL TESTS PASSED (C10 tách test lõi ra file riêng).
    test_files = sorted((ROOT / "tests").glob("test_*.py"))
    all_out = ""
    bad: list[str] = []
    # File chỉ dùng thư mục tạm riêng → chạy cùng lúc; file đụng workspace_data chung → nối đuôi nhau trong 1 làn.
    shared = [tf for tf in test_files if SHARED.search(tf.read_text(encoding="utf-8"))]
    lanes = [shared] + [[tf] for tf in test_files if tf not in shared]
    lanes.sort(key=lambda lane: min((CHAM.index(tf.name) if tf.name in CHAM else len(CHAM) for tf in lane), default=len(CHAM)))
    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        ran = pool.map(lambda lane: [(tf, _run([PY, "-u", f"tests/{tf.name}"])) for tf in lane], lanes)
        results = dict(pair for lane in ran for pair in lane)
    for tf, (code, out) in sorted(results.items()):
        all_out += out
        if code != 0 or "ALL TESTS PASSED" not in out:
            bad.append(tf.name)
            failures.append(f"=== test {tf.name} (ma {code}) ===\n" + _tail(out))
    has_v8 = "V8_SYNTAX_OK" in all_out
    if not test_files:
        lines.append("- test: LOI (khong co tests/test_*.py)")
        failures.append("=== test ===\nkhong tim thay tests/test_*.py")
    elif bad:
        lines.append(f"- test: LOI ({', '.join(bad)})")
    elif not has_v8 and ON_CI:
        lines.append(f"- test: {len(test_files)} file ALL TESTS PASSED nhung THIEU V8 (CI phai co node)")
        failures.append("=== test E2E: thieu V8_SYNTAX_OK tren CI ===\n" + _tail(all_out))
    else:
        partial = not has_v8
        lines.append(f"- test: {len(test_files)} file " + ("V8_SYNTAX_OK + " if has_v8 else "(bo qua V8) ")
                     + "ALL TESTS PASSED")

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
    sys.stdout.reconfigure(errors="replace")  # test đỏ in chữ lạ: cp1258 không được làm văng script, che mất tên test hỏng
    sys.exit(main())
