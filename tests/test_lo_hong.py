"""C15: 4 lỗ hổng soát 24/12 (cấu hình chat, dự án hỏng, máy chủ tắt, trần upload). Chỉ dùng thư mục tạm."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from routes import chat, common, motion, motion_store  # noqa: E402


@contextmanager
def _tam() -> Iterator[Path]:
    tmp = Path(tempfile.mkdtemp(prefix="avs_lo_hong_"))
    try:
        yield tmp
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_cau_hinh_hong_giu_ban_cu() -> None:
    for bad in (b'{"gemini_api_key": "khoa-gia", ', b'["khoa-gia"]', b'\xff\xfekhoa-gia'):
        with _tam() as tmp:
            cfg = tmp / "cau_hinh.json"
            cfg.write_bytes(bad)
            with patch.object(common, "CHAT_CONFIG_FILE", cfg):
                got = chat.set_chat_config(chat.ChatConfigRequest(model="m-moi"))
            backups = list(tmp.glob("cau_hinh.corrupt-*.json"))
            assert len(backups) == 1 and backups[0].read_bytes() == bad, backups
            assert got["has_api_key"] is False and got["model"] == "m-moi", got
            assert json.loads(cfg.read_text(encoding="utf-8"))["model"] == "m-moi"
            assert not list(tmp.glob("*.tmp"))
    print("[OK] cau hinh hong duoc giu lai nguyen tung byte")


def test_cau_hinh_ghi_dut_va_bi_khoa() -> None:
    with _tam() as tmp:
        cfg = tmp / "cau_hinh.json"
        with patch.object(common, "CHAT_CONFIG_FILE", cfg):
            chat.set_chat_config(chat.ChatConfigRequest(gemini_api_key="khoa-gia"))
            truoc = cfg.read_bytes()
            that = Path.write_text

            def dut(self: Path, data: str, *a: Any, **k: Any) -> int:
                that(self, data[: len(data) // 2], *a, **k)
                raise OSError("dia day")

            with patch.object(Path, "write_text", dut):
                _no_loi(OSError, lambda: common._save_chat_config({"gemini_api_key": ""}))
            assert cfg.read_bytes() == truoc and not list(tmp.glob("*.tmp"))

            def khoa(self: Path) -> bytes:
                raise PermissionError("dang bi khoa")

            with patch.object(Path, "read_bytes", khoa), patch.object(common.time, "sleep", lambda _s: None):
                _no_loi(PermissionError, common._load_chat_config)
                _no_loi(PermissionError, lambda: chat.set_chat_config(chat.ChatConfigRequest(model="m")))
            assert cfg.read_bytes() == truoc and not list(tmp.glob("*.corrupt-*"))
            assert common._load_chat_config()["gemini_api_key"] == "khoa-gia"
    print("[OK] ghi dut / dang bi khoa khong mat key")


def _no_loi(loai: type[BaseException], fn: Any) -> None:
    try:
        fn()
    except loai:
        return
    raise AssertionError(f"phai bao {loai.__name__}")


def test_du_an_hong_duoc_dem() -> None:
    with _tam() as tmp, patch.object(motion_store, "MOTION_DIR", tmp):
        pid = motion.create_motion_project(motion_store.ProjectIn())["project"]["id"]
        (tmp / "hong").mkdir()
        (tmp / "hong" / "project.json").write_text("{", encoding="utf-8")
        (tmp / "chua-co-gi").mkdir()  # không có project.json: không tính là dự án
        got = motion.list_motion_projects()
        assert [p["id"] for p in got["projects"]] == [pid] and got["broken"] == 1, got
        assert [p["id"] for p in motion_store.list_projects()] == [pid]
    print("[OK] du an hong duoc dem")


def main() -> None:
    test_cau_hinh_hong_giu_ban_cu()
    test_cau_hinh_ghi_dut_va_bi_khoa()
    test_du_an_hong_duoc_dem()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
