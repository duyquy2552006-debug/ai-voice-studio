"""Tờ ảnh soi nhanh diễn xuất của tập 3D: mỗi cảnh vài khung, khỏi vẽ cả phim.

  soi_phim.py <tên tập> [số ảnh mỗi cảnh, mặc định 6] [tên cảnh …]   → soi_phim.jpg, mỗi hàng 1 cảnh
  soi_phim.py <tên tập> --tep pho …                                  đọc canh_pho.json → soi_phim_pho.jpg

--tep: nhiều người dựng cùng lúc, mỗi người 1 phần, không đè nhau. File phần đó như canh.json, thêm được «ket»: mốc hết phần.
Muốn xem chuyển động có tiếng thì dùng blender.py --nhap rồi xuat.py --nhap.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from typing import Any

import blender
import chung
import dong
import tieng
from chung import Loi, chay, doc_cau, doc_tap
from khung_dia import FPS, ghi_json

import dsp

RONG, CAO = 540, 960


def doc_canh(d: Any, du: dict[str, Any], tep: str) -> tuple[str, list[dict[str, Any]]]:
    if not tep:
        return blender.doi_canh(d, du)
    ket = d.pop("ket", None) if isinstance(d, dict) else None
    if ket is not None:
        du = {**du, "dai": dong.moc(ket, {c["k"]: c for c in du["cau"]}, f"canh_{tep}.json, ket")}
    return blender.doi_canh(d, du, tu_dau=False)


def xep_anh(noi: Path, anh: list[str], cot: int, co: tuple[int, int], dich: Path) -> None:
    """Xếp ảnh (đường dẫn tính từ noi) thành cot cột."""
    w, h = co
    loc = "".join(f"[{i}]scale={w}:{h}[a{i}];" for i in range(len(anh))) + "".join(f"[a{i}]" for i in range(len(anh)))
    vi_tri = "|".join(f"{i % cot * w}_{i // cot * h}" for i in range(len(anh)))
    loc += f"xstack=inputs={len(anh)}:fill=black:layout={vi_tri}" if len(anh) > 1 else "null"
    p = subprocess.run([dsp._require_bin("ffmpeg"), "-v", "error", "-y", *[x for f in anh for x in ("-i", f)], "-filter_complex", loc, "-frames:v", "1", "-update", "1", str(dich.resolve())],
                       cwd=noi, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, check=False)
    if p.returncode or not dich.is_file():
        raise Loi(f"ffmpeg không ghép được tờ ảnh: {p.stderr[-300:]}")


def lam(ds: list[str]) -> int:
    ten, *them = ds
    tep, so, chon = "", 6, []
    while them:
        x = them.pop(0)
        if x == "--tep" and them:
            tep = them.pop(0)
        elif x.isdigit() and 1 <= int(x) <= 30:
            so = int(x)
        elif not x.startswith("-"):
            chon.append(x)
        else:
            raise Loi(f"không hiểu «{x}», chỉ nhận số ảnh (1–30), tên cảnh và --tep tên")
    if tep and not re.fullmatch(r"[a-z0-9]+", tep):
        raise Loi("--tep chỉ gồm chữ thường không dấu, số")
    noi, _ = doc_tap(ten)
    du, duoi = doc_cau(noi), f"_{tep}" if tep else ""
    ten_kho, canh = doc_canh(chung._doc_json(noi / f"canh{duoi}.json"), du, tep)
    if la := [x for x in chon if x not in {c["ten"] for c in canh}]:
        raise Loi(f"canh{duoi}.json không có cảnh: {', '.join(la)}")
    kho = chung.TAP / ten_kho
    if not (kho / "quay_phim.py").is_file():
        raise Loi(f"thiếu kho «{ten_kho}»: không thấy {kho / 'quay_phim.py'}")
    blender.do_mieng(du, tieng.doc_wav(noi / "giong.wav"), canh)
    ban = blender.ban_can(kho)
    lenh = blender.lenh_blender(ban)
    blender.kiem_ban(lenh, ban)

    ra, dich = noi / f"_soi_phim{duoi}", noi / f"soi_phim{duoi}.jpg"
    shutil.rmtree(ra, ignore_errors=True)
    dich.unlink(missing_ok=True)  # lỗi giữa chừng thì không còn tờ cũ mà xem nhầm
    hang = []
    for c in canh:
        if chon and c["ten"] not in chon:
            continue
        thu = ra / c["ten"]
        thu.mkdir(parents=True)
        viec = {**c["viec"], "thu_muc": str(thu.resolve()), "khung": c["n"], "buoc": 1, "mieng": c["mieng"]}
        ghi_json(ra / f"{c['ten']}.json", {"rong": RONG, "cao": CAO, "fps": FPS, "canh": [viec]})
        chup = [min(c["n"] - 1, round((j + .5) * c["n"] / so)) for j in range(so)]  # cảnh ngắn thì lặp khung, giữ đủ hàng
        can = sorted(set(chup))
        blender.goi_blender(lenh, kho, kho / "quay_phim.py", [str((ra / f"{c['ten']}.json").resolve()), *map(str, can)], {c["ten"]: (0, len(can))})
        if thieu := [j for j in can if not (thu / f"{j:04}.jpg").is_file()]:
            raise Loi(f"cảnh {c['ten']}: Blender chạy xong mà thiếu khung {thieu}")
        hang.append([f"{c['ten']}/{j:04}.jpg" for j in chup])
    w = 216 if len(hang) * so > 12 else 330
    h = w * CAO // RONG
    for i, x in enumerate(hang):  # từng hàng 1 lệnh: dồn cả phim vào 1 lệnh thì quá giới hạn 32.767 ký tự của Windows
        xep_anh(ra, x, so, (w, h), ra / f"hang_{i}.png")
    xep_anh(ra, [f"hang_{i}.png" for i in range(len(hang))], 1, (w * so, h), dich)
    print(f"DAT {dich} · {len(hang)} cảnh x {so} ảnh: " + json.dumps([c["ten"] for c in canh if not chon or c["ten"] in chon], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(chay(lam, __doc__ or ""))
