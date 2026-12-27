"""Khung 3D của 1 tập trên đĩa: cảnh nào ở thư mục nào, thư mục nào còn dùng được. blender.py gọi."""

from __future__ import annotations

import contextlib
import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

import chung

FPS = 30
LECH_GIO = .002  # giây: giờ trong cau.json làm tròn 3 số lẻ nên câu trước đổi dài là mốc của cảnh sau xê 1–2 phần nghìn, không phải cảnh đổi
BO_QUA = {"thu", "_ra", "__pycache__", "kiem_kho.py"}  # thứ trong kho mà đổi thì khung không đổi

Canh = dict[str, Any]  # {"ten", "tu": giây bắt đầu, "bat": khung bắt đầu, "n": số khung, "buoc": vẽ 1 khung mỗi mấy khung, "viec": mục gửi cho kho}


def doc_kho(kho: Path) -> dict[str, bytes]:
    """Nội dung mọi file .py của kho lúc này. Đọc 1 lần trước khi vẽ, để sửa kho giữa chừng không làm lệch tên thư mục."""
    ds = {f.relative_to(kho): f for f in kho.rglob("*.py")}
    return {r.as_posix(): f.read_bytes() for r, f in ds.items() if not BO_QUA & set(r.parts)}


def file_can(file: dict[str, bytes], viec: Canh) -> list[str]:
    """Các file kho mà cảnh này cần. Món (mon/<tên>.py) chỉ tính khi cảnh, phần lõi hoặc món đang dùng gọi tên:
    thêm món mới cho cảnh sau thì cảnh đã vẽ xong không phải vẽ lại."""
    mon = {r: m[1] for r in file if (m := re.fullmatch(r"mon/(\w+)\.py", r)) and m[1] != "__init__"}
    can = {r for r in file if r not in mon}
    moi = json.dumps(viec, ensure_ascii=False).encode() + b"".join(file[r] for r in can if not r.startswith("mon/"))
    while moi:
        them = [r for r, ten in mon.items() if r not in can and re.search(rb"\b" + ten.encode() + rb"\b", moi)]
        can.update(them)
        moi = b"\n".join(file[r] for r in them)
    return sorted(can)


def dau_kho(file: dict[str, bytes], viec: Canh) -> str:
    return hashlib.sha256(b"".join(r.encode() + b"\0" + file[r] + b"\0" for r in file_can(file, viec))).hexdigest()


def goc_canh(c: Canh, co: tuple[int, int], file: dict[str, bytes]) -> list[Any]:
    """Mọi thứ quyết định hình của cảnh."""
    return [c["viec"], list(co), FPS, c["buoc"], dau_kho(file, c["viec"])]


def ten_thu_muc(c: Canh, co: tuple[int, int], file: dict[str, bytes]) -> str:
    goc = json.dumps(goc_canh(c, co, file), ensure_ascii=False, sort_keys=True)
    return f"{c['ten']}-{hashlib.sha256(goc.encode()).hexdigest()[:12]}"


def gan_giong(a: Any, b: Any, gio: bool = False) -> bool:
    """Hai cảnh như nhau, chỉ mốc giờ («t», «den» của từng mục diễn) được lệch tới LECH_GIO."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(gan_giong(a[k], b[k], k in ("t", "den")) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(map(gan_giong, a, b))
    return abs(a - b) <= LECH_GIO + 1e-6 if gio and chung._so(a, -1e9, 1e9) and chung._so(b, -1e9, 1e9) else a == b


def nhan_canh(khung: Path, c: Canh, co: tuple[int, int], file: dict[str, bytes]) -> Canh:
    """Cảnh kèm c["thu"]. Đã có thư mục của đúng cảnh này, chỉ lệch giờ lẻ, thì dùng tiếp nó và giờ của nó."""
    ten = ten_thu_muc(c, co, file)
    if not (khung / ten).is_dir():
        goc = json.loads(json.dumps(goc_canh(c, co, file)))
        for f in sorted(khung.glob(f"{c['ten']}-*/canh.json")):
            with contextlib.suppress(OSError, ValueError):
                cu = json.loads(f.read_text(encoding="utf-8"))
                if gan_giong(cu, goc) and ten_thu_muc({**c, "viec": cu[0]}, co, file) == f.parent.name:
                    return {**c, "viec": cu[0], "thu": f.parent}
    return {**c, "thu": khung / ten}


def ghi_viec(c: Canh, co: tuple[int, int], file: dict[str, bytes]) -> None:
    """Ghi cảnh vào thư mục của nó, để lần sau nhan_canh so được."""
    c["thu"].mkdir(parents=True, exist_ok=True)
    if not (c["thu"] / "canh.json").is_file():
        ghi_json(c["thu"] / "canh.json", goc_canh(c, co, file))


def du_khung(thu: Path, n: int, buoc: int) -> bool:
    return len(chung.doc_mat(thu)) >= n and all((thu / f"{j:04}.jpg").is_file() for j in range(0, n, buoc))


def don(khung: Path, dang_dung: set[str]) -> None:
    for d in khung.iterdir():
        if d.is_dir() and d.name not in dang_dung and re.fullmatch(r"[a-z0-9-]+-[0-9a-f]{12}", d.name):
            shutil.rmtree(d, ignore_errors=True)


def ghi_json(f: Path, x: Any) -> None:
    tam = f.with_suffix(".tam")
    tam.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")
    tam.replace(f)
