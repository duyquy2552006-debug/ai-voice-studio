"""Khóa 1 dự án giữa nhiều chương trình (app đang mở và scripts/tap/doc.py): không mua trùng tiếng của Google.

Khóa của hệ điều hành trên file doc.khoa: chương trình tắt hay bị tắt ngang là tự nhả, file còn lại không sao.
"""

from __future__ import annotations

import contextlib
import os
from pathlib import Path
from typing import Iterator

from fastapi import HTTPException

if os.name == "nt":
    import msvcrt
else:
    import fcntl


@contextlib.contextmanager
def khoa_du_an(folder: Path) -> Iterator[None]:
    """409 nếu dự án đang bị giữ. Không chờ: bên kia đang đọc thì người dùng đợi rồi bấm lại."""
    folder.mkdir(parents=True, exist_ok=True)
    fd = os.open(folder / "doc.khoa", os.O_RDWR | os.O_CREAT, 0o666)
    try:
        try:
            if os.name == "nt":
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise HTTPException(status_code=409, detail="Dự án này đang được một chương trình khác đọc giọng "
                                "(vd. lệnh làm tập). Đợi nó xong rồi bấm lại.") from None
        try:
            yield
        finally:
            if os.name == "nt":
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    finally:
        os.close(fd)  # Linux/macOS: đóng là nhả
