"""Phim phác: xem trọn bài bằng tranh đứng yên trước khi đọc giọng (0đ, khoảng 1 phút). Có phụ đề đúng nhịp kể và vài tiếng động.

  phac.py <tên tập>            vẽ mọi ô → o/NN.jpg, ghép thành <tên tập>.mp4 (720x1280)
  phac.py <tên tập> 3 7        chỉ vẽ lại ô 3 và ô 7 (đếm từ 0) rồi ghép lại
  phac.py <tên tập> --ghep     không vẽ, chỉ ghép

Bảng tranh ở <tên tập>/phac.py, biến O, mỗi ô 1 dict (mẫu: trom-phong-bi-phac/phac.py):
  cau (phụ đề, "" = im) · nghi (giây nghỉ sau câu) · canh (cảnh như canh.json, không có mốc) · t (giây chụp trong cảnh)
  · tieng [[tên, giây tính từ đầu ô, to nhỏ]] · day (máy đẩy tới mấy lần). Ô không có «canh» thì tự đặt sẵn tranh o/NN.jpg.
KHO = "_kho_3d" nếu tập dùng kho khác. Ô nào vẽ lỗi thì không ghép: không bao giờ dùng lại tranh cũ của ô đó.
"""

from __future__ import annotations

import importlib.util
import json
import math
import random
import re
import subprocess
import sys
import wave
from array import array
from pathlib import Path
from typing import Any

import blender
import chung
import nhac
from chung import DAY, Loi, chay
from khung_dia import ghi_json

import dsp

RONG, CAO, FPS, HZ = 720, 1280, 30, 24000
TIENG = .27  # giây mỗi tiếng: nhịp kể bình thường
AM = {"guoc": ("guoc", None, .22), "giay": ("giay", None, .035), "bung": ("bung", 71, .2), "tach": ("tach", None, .24)}
O = dict[str, Any]


def doc_bang(noi: Path) -> tuple[str, list[O]]:
    """(tên kho, các ô) từ phac.py của tập."""
    f = noi / "phac.py"
    if not f.is_file():
        raise Loi(f"thiếu {f} (bảng tranh phác)")
    spec = importlib.util.spec_from_file_location("bang_phac", f)
    mod = importlib.util.module_from_spec(spec)
    cu, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(mod)
    except Exception as exc:
        raise Loi(f"{noi.name}/phac.py lỗi: {type(exc).__name__}: {exc}") from exc
    finally:
        sys.dont_write_bytecode = cu
    ds = getattr(mod, "O", None)
    if not isinstance(ds, list) or not ds or not all(isinstance(x, dict) and isinstance(x.get("cau"), str) for x in ds):
        raise Loi(f"{noi.name}/phac.py: O phải là danh sách ô, ô nào cũng có «cau»")
    ra = []
    for i, x in enumerate(ds):
        x = {"nghi": .5, "t": 1.0, "tieng": [], "day": 1.06, **x}
        if not chung._so(x["nghi"], 0, 30) or not chung._so(x["t"], 0, 60) or not chung._so(x["day"], 1, 3):
            raise Loi(f"phác ô {i}: «nghi» 0–30, «t» 0–60, «day» 1–3")
        for t in x["tieng"]:
            if len(t) != 3 or t[0] not in AM or not chung._so(t[1], 0, 60) or not chung._so(t[2], 0, 5):
                raise Loi(f"phác ô {i}: «tieng» phải là [tên, giây, to nhỏ], tên: {', '.join(AM)}; đang là {t}")
        ra.append(x)
    return getattr(mod, "KHO", "_kho_3d"), ra


# ---------- vẽ ----------
def _dau(ten_kho: str, x: O) -> str:
    """Dấu của hình 1 ô: chèn hay đổi chỗ ô thì tranh cũ mang số đó không còn khớp."""
    return chung.dau_file(json.dumps([ten_kho, x["t"], x["canh"]], sort_keys=True).encode())


def _doc_dau(o: Path) -> dict[str, str]:
    try:
        d = json.loads((o / "dau.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def ve(noi: Path, ten_kho: str, ds: list[O], chon: list[int]) -> None:
    kho = chung.TAP / ten_kho
    if not (kho / "quay_phim.py").is_file():
        raise Loi(f"thiếu kho «{ten_kho}»: không thấy {kho / 'quay_phim.py'}")
    o = noi / "o"
    o.mkdir(exist_ok=True)
    viec, dau = [], _doc_dau(o)
    for i, x in enumerate(ds):
        if "canh" not in x or chon and i not in chon:
            continue
        (o / f"{i:02}.jpg").unlink(missing_ok=True)  # vẽ lỗi thì thiếu hẳn, không lẫn tranh cũ
        dau[f"{i:02}"] = _dau(ten_kho, x)
        viec.append({"so": i, "anh": str((o / f"{i:02}.jpg").resolve()), "t": x["t"], "canh": {"hat": 7, "dai": 2.0, "ten": f"o{i}", **x["canh"]}})
    if not viec:
        return
    ghi_json(o / "dau.json", dau)  # ghi trước khi vẽ cũng đúng: tranh cũ đã xóa, có file là tranh mới
    ban = blender.ban_can(kho)
    lenh = blender.lenh_blender(ban)
    blender.kiem_ban(lenh, ban)
    f = noi / "phac_viec.json"
    co = lambda: sum(Path(v["anh"]).is_file() for v in viec)  # noqa: E731
    print(f"Vẽ {len(viec)} tranh ({RONG}x{CAO}).", flush=True)
    while True:
        da = co()
        f.write_text(json.dumps({"kho": str(kho.resolve()), "rong": RONG, "cao": CAO, "o": viec}, ensure_ascii=False), encoding="utf-8")
        try:
            blender.goi_blender(lenh, kho, DAY / "phac_ve.py", [str(f.resolve())], {"phac": (da, len(viec))})
            break
        except blender.Sap:  # trình điều khiển đồ họa sập: vẽ thêm được tranh nào thì mở lại, vẽ tiếp
            if co() == da:
                raise
    if thieu := [v["so"] for v in viec if not Path(v["anh"]).is_file()]:
        raise Loi(f"Blender chạy xong mà thiếu tranh ô {', '.join(map(str, thieu))}")


# ---------- ghép ----------
def cat_phu_de(cau: str) -> list[str]:
    """Tối đa khoảng 7 tiếng mỗi dòng, ngắt ở dấu câu; không để sót 1–2 tiếng đứng riêng."""
    ra: list[list[str]] = []
    d: list[str] = []
    tieng = cau.split()
    for i, w in enumerate(tieng):
        d.append(w)
        if not (re.search(r"[.?!…]»?$", w) or (len(d) >= 4 and w[-1] in ",:") or len(d) >= 7 or i == len(tieng) - 1):
            continue
        truoc = ra[-1] if ra else []
        lien = bool(truoc) and truoc[-1][-1] not in ".?!:…»"  # dòng trước chưa hết ý
        if lien and len(d) == 1 and len(truoc) < 8:
            truoc += d
        elif lien and len(d) == 2 and len(truoc) >= 6 and truoc[-1][-1] != ",":
            ra[-1:] = [truoc[:4], truoc[4:] + d]
        else:
            ra.append(d)
        d = []
    return [" ".join(x) for x in ra]


def xep(ds: list[O]) -> tuple[list[int], list[tuple[float, float, str]], list[tuple[float, str, float]]]:
    """(số khung từng ô, phụ đề, tiếng động) theo giờ của cả phim."""
    khung, phu, am, t = [], [], [], 0.0
    for x in ds:
        moc = t + .05
        for dong in cat_phu_de(x["cau"]):
            dai = len(dong.split()) * TIENG + (.18 if dong[-1] in ".?!…»" else .08)
            phu.append((moc, moc + dai, dong))
            moc += dai
        if x["cau"].strip():
            phu[-1] = (phu[-1][0], moc + min(.35, x["nghi"]), phu[-1][2])  # giữ câu cuối thêm một chút cho kịp đọc
        n = max(1, round(max(moc - t + x["nghi"], .8) * FPS))
        am += [(t + a, ten, to) for ten, a, to in x["tieng"]]
        khung.append(n)
        t += n / FPS
    return khung, phu, am


def lam_tieng(am: list[tuple[float, str, float]], dai: float, f: Path) -> None:
    r = random.Random(3)
    b = array("d", (r.uniform(-1, 1) * .0025 for _ in range(int(dai * HZ))))  # nền phòng rất nhỏ
    for i, (t, ten, to) in enumerate(am):
        kieu, phim, muc = AM[ten]
        if t < dai:
            nhac._them(b, HZ, t, nhac.mau(HZ, kieu, phim, None, 0 if phim else i % 4), muc * to)
    with wave.open(str(f), "wb") as w:
        w.setparams((1, 2, HZ, 0, "NONE", ""))
        w.writeframes(array("h", (round(max(-.99, min(.99, x)) * 32767) for x in b)).tobytes())


def _ass(phu: list[tuple[float, float, str]]) -> str:
    gio = lambda s: f"{int(s // 3600)}:{int(s % 3600 // 60):02}:{s % 60:05.2f}"  # noqa: E731
    sach = lambda s: s.replace("\\", "/").replace("{", "(").replace("}", ")")  # noqa: E731
    return ("[Script Info]\nPlayResX: 720\nPlayResY: 1280\nWrapStyle: 0\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
            "Style: a,Be Vietnam Pro SemiBold,46,&H00FFFFFF,&H00302018,0,1,5,1,2,60,60,190\n[Events]\nFormat: Start, End, Style, Text\n"
            + "".join(f"Dialogue: {gio(a)},{gio(b)},a,{sach(x)}\n" for a, b, x in phu))


def ghep(noi: Path, ten_kho: str, ds: list[O]) -> tuple[Path, float]:
    dau = _doc_dau(noi / "o")
    if thieu := [i for i, x in enumerate(ds) if not (noi / "o" / f"{i:02}.jpg").is_file() or "canh" in x and dau.get(f"{i:02}") != _dau(ten_kho, x)]:
        raise Loi(f"thiếu tranh ô {', '.join(map(str, thieu))}, vẽ trước: phac.py {noi.name} {' '.join(map(str, thieu))}")
    khung, phu, am = xep(ds)
    dai = sum(khung) / FPS
    lam_tieng(am, dai, noi / "phac_tieng.wav")
    (noi / "phac_phu.ass").write_text(_ass(phu), encoding="utf-8")
    fonts = (chung.ROOT / "static" / "fonts").as_posix().replace(":", r"\:")  # dấu hai chấm của «C:» phải thoát, không thì ffmpeg cắt đôi
    loc = [f"[{i}:v]scale=1440:2560,zoompan=z='1+{x['day'] - 1:.3f}*on/{n}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={n}:s={RONG}x{CAO}:fps={FPS}[v{i}]"
           for i, (x, n) in enumerate(zip(ds, khung))]
    loc.append("".join(f"[v{i}]" for i in range(len(ds))) + f"concat=n={len(ds)}:v=1[g]")
    loc.append(f"[g]ass=phac_phu.ass:fontsdir='{fonts}'[ra]")
    ra = noi / f"{noi.name}.mp4"
    tam = ra.with_suffix(".tam.mp4")
    p = subprocess.run([dsp._require_bin("ffmpeg"), "-v", "error", "-y", *[x for i in range(len(ds)) for x in ("-i", f"o/{i:02}.jpg")], "-i", "phac_tieng.wav",
                        "-filter_complex", ";".join(loc), "-map", "[ra]", "-map", f"{len(ds)}:a", "-t", f"{dai:.3f}",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", tam.name],
                       cwd=noi, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900, check=False)
    if p.returncode or not tam.is_file():
        raise Loi(f"ffmpeg không ghép được phim phác: {p.stderr[-300:]}")
    tam.replace(ra)
    return ra, dai


def lam(ds: list[str]) -> int:
    ten, *them = ds
    chi_ghep, chon = "--ghep" in them, []
    for x in them:
        if x != "--ghep":
            if not x.isdigit():
                raise Loi(f"không hiểu «{x}», chỉ nhận số ô và --ghep")
            chon.append(int(x))
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", ten) or not (noi := chung.TAP / ten).is_dir():
        raise Loi(f"không thấy tập «{ten}»")
    kho, bang = doc_bang(noi)
    if la := [i for i in chon if i >= len(bang)]:
        raise Loi(f"không có ô {', '.join(map(str, la))}, phim có {len(bang)} ô (đếm từ 0)")
    if not chi_ghep:
        ve(noi, kho, bang, chon)
    ra, dai = ghep(noi, kho, bang)
    print(f"DAT {ra} · {len(bang)} ô · {math.floor(dai)} giây")
    return 0


if __name__ == "__main__":
    sys.exit(chay(lam, __doc__ or ""))
