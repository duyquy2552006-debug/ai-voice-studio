"""Test các script quy trình (scripts/pr.py, scripts/do_token.py). Chỉ thư viện chuẩn, chạy được trên Ubuntu CI."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import do_token  # noqa: E402
import pr  # noqa: E402

PLAN = """# Kế hoạch thử
Trạng thái: Đang làm · Người làm: Claude
Nhánh: chore/thu · PR: <#> · Tạo: 2026-11-28 · Cập nhật: 2026-11-28

## Nhật ký
- 2026-11-28: Trạng thái: không đụng dòng này · PR: #5 · Cập nhật: 2026-01-01 · Bước tiếp: x
"""

README = """| Kế hoạch | Người làm | Trạng thái | Nhánh / PR |
|---|---|---|---|
| [2026-11-27-khac](2026-11-27-khac.md) | Gemini | Đang làm | feat/khac |
| [2026-11-28-chore-thu](2026-11-28-chore-thu.md) (C9) | Claude | Đang làm | chore/thu |
"""


LOG = "- 2026-11-28: Trạng thái: không đụng dòng này · PR: #5 · Cập nhật: 2026-01-01 · Bước tiếp: x"


def test_ghi_pr_ke_hoach() -> None:
    ten = "2026-11-28-chore-thu.md"
    # mo: chỉ ghi số PR, trạng thái giữ nguyên
    plan, readme = pr.ghi_pr_ke_hoach(PLAN, README, ten, 12, xong=False, ngay="2026-11-29")
    assert "Trạng thái: Đang làm · Người làm: Claude" in plan, plan
    assert "Nhánh: chore/thu · PR: #12 · Tạo: 2026-11-28 · Cập nhật: 2026-11-29" in plan, plan
    assert LOG in plan, "chỉ sửa dòng header, không đụng Nhật ký"
    assert "(C9) | Claude | Đang làm | PR #12 |" in readme, readme
    # xong: thêm Xong #N
    plan, readme = pr.ghi_pr_ke_hoach(plan, readme, ten, 12, xong=True, ngay="2026-11-29")
    assert "Trạng thái: Xong #12 · Người làm: Claude" in plan, plan
    assert LOG in plan
    assert "| [2026-11-28-chore-thu](2026-11-28-chore-thu.md) (C9) | Claude | Xong | PR #12 |" in readme, readme
    assert "| Gemini | Đang làm | feat/khac |" in readme, "không đụng dòng khác"
    # Idempotent
    assert pr.ghi_pr_ke_hoach(plan, readme, ten, 12, xong=True, ngay="2026-11-29") == (plan, readme)
    # Header thiếu "· PR:" → không sửa nhầm "PR: #5" trong Nhật ký
    no_pr = PLAN.replace(" · PR: <#>", "")
    assert LOG in pr.ghi_pr_ke_hoach(no_pr, README, ten, 12, xong=True)[0]
    # Giữ CRLF
    _, readme_crlf = pr.ghi_pr_ke_hoach(PLAN, README.replace("\n", "\r\n"), ten, 3, xong=True)
    assert "| Xong | PR #3 |\r\n" in readme_crlf
    for bad_plan, bad_readme, name in ((PLAN, README, "2026-01-01-khong-co.md"),
                                       ("# Không có trạng thái\n", README, ten)):
        try:
            pr.ghi_pr_ke_hoach(bad_plan, bad_readme, name, 1, xong=True)
        except ValueError:
            pass
        else:
            raise AssertionError(f"phải báo lỗi: {name}")
    print("[OK] pr.ghi_pr_ke_hoach")


def test_tim_ke_hoach() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "README.md").write_text("Nhánh: x · PR: #12\n", encoding="utf-8")
        (d / "a.md").write_text(PLAN.replace("PR: <#>", "PR: #120"), encoding="utf-8")
        (d / "b.md").write_text(PLAN + "\n" + LOG.replace("#5", "#12") + "\n", encoding="utf-8")
        assert pr.tim_ke_hoach(12, d) is None, "không khớp #120, README, hay Nhật ký"
        (d / "c.md").write_text(PLAN.replace("PR: <#>", "PR: #12"), encoding="utf-8")
        assert pr.tim_ke_hoach(12, d) == d / "c.md"
    print("[OK] pr.tim_ke_hoach")


def _line(mid: str, inp: int, read: int, write: int) -> str:
    return json.dumps({"type": "assistant", "message": {"id": mid, "usage": {
        "input_tokens": inp, "cache_read_input_tokens": read,
        "cache_creation_input_tokens": write, "output_tokens": 5}}})


def test_do_token() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        assert do_token.ngu_canh_hien_tai(d) is None, "thư mục rỗng → None"
        old = d / "cu.jsonl"
        old.write_text(_line("a", 1, 999_000, 0) + "\n", encoding="utf-8")
        past = time.time() - 100
        os.utime(old, (past, past))
        new = d / "moi.jsonl"
        new.write_text("\n".join([
            _line("m1", 10, 1000, 0),
            _line("m1", 10, 1000, 0),          # cùng id → chỉ tính 1 lượt
            "{dong hong",
            "null", "123", "[1, 2]",           # JSON hợp lệ nhưng không phải object → bỏ qua
            json.dumps({"type": "user", "message": {"content": "x"}}),
            _line("", 1, 100, 0),              # không có id → mỗi dòng 1 lượt riêng
            _line("", 1, 100, 0),
            _line("m2", 3, 50_000, 7_000),
        ]) + "\n", encoding="utf-8")
        assert do_token.ngu_canh_hien_tai(d) == 57_003, "lấy lượt cuối của file mới nhất"
        s = do_token.thong_ke(new)
        assert s == {"luot": 4, "dinh": 57_003, "cache_read": 51_200, "output": 20}, s
        new.write_text("{hong\n" + json.dumps({"type": "user"}) + "\n", encoding="utf-8")
        assert do_token.ngu_canh_hien_tai(d) is None, "không có usage → None"
    assert do_token.ngu_canh_hien_tai(Path(tmp) / "khong-ton-tai") is None
    print("[OK] do_token")


def main() -> None:
    test_ghi_pr_ke_hoach()
    test_tim_ke_hoach()
    test_do_token()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
