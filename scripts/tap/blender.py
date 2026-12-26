"""Vẽ khung 3D của 1 tập bằng Blender theo canh.json, để trang vẽ lót dưới phụ đề. Tập không có canh.json là tập 2D, khỏi chạy.

  blender.py <tên tập> [--nhap] [--canh tên …]   → khung/<cảnh>-<dấu>/0000.jpg… + khung/khung.json
  --nhap: 540x960 để xem thử (không xuất được) · --canh: chỉ vẽ các cảnh này

canh.json: {"kho": "_kho_3d", "hinh": 15, "canh": [{"ten": "go-1", "tu": mốc, …, "dien": {ai: [{"tai": mốc, "den": mốc, …}]}}]}
hinh = số hình vẽ mỗi giây (30, 15 hoặc 10; bỏ trống là 30), mỗi cảnh ghi riêng được. Vẽ thưa thì video giữ mỗi hình 2–3 khung.
mốc = [khóa câu, "cụm từ" | "" đầu câu | "$" cuối câu, giây cộng thêm]; 2 phần sau bỏ được.

Cảnh nào không đổi thì không vẽ lại; tắt giữa chừng, chạy lại thì vẽ tiếp. Mô hình và cách dựng nằm ở kho riêng
(<kho>/quay_phim.py), ở đây chỉ đổi mốc ra giây, đo độ to của giọng cho miệng và gọi Blender.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from array import array
from collections import deque
from pathlib import Path
from typing import Any

import chung
import dong
import tieng
from chung import Loi, chay, doc_cau, doc_tap

FPS = 30
CO, NHAP = (1080, 1920), (540, 960)
TREO = 180  # giây Blender không in dòng nào thì coi là treo
CUA_SO = .06  # giây tiếng quanh mỗi khung để đo độ to
LECH_MIENG = .15  # miệng lệch hơn mức này so với lúc vẽ thì vẽ lại cảnh
BO_QUA = {"thu", "_ra", "__pycache__", "kiem_kho.py"}  # thứ trong kho mà đổi thì khung không đổi
HINH = (30, 15, 10)

Canh = dict[str, Any]  # {"ten", "tu": giây bắt đầu, "bat": khung bắt đầu, "n": số khung, "buoc": vẽ 1 khung mỗi mấy khung, "viec": mục gửi cho kho}


# ---------- canh.json → giây ----------
def moc(m: Any, cau: dict[str, Any], cho: str) -> float:
    if not (isinstance(m, list) and 1 <= len(m) <= 3 and all(isinstance(s, str) for s in m[:2]) and (len(m) < 3 or chung._so(m[2], -3600, 3600))):
        raise Loi(f'canh.json, {cho}: mốc phải là [khóa câu, "cụm từ", giây cộng thêm], đang là {m}')
    if m[0] not in cau:
        raise Loi(f"canh.json, {cho}: không có câu «{m[0]}»")
    c, tai = cau[m[0]], m[1].strip() if len(m) > 1 else ""
    if not tai:
        t = c["tu"]
    elif tai == "$":
        t = c["den"]
    else:
        try:
            t = dong.tim_chu(c, tai)
        except Loi:
            raise Loi(f"canh.json, {cho}: không thấy «{tai}» trong câu {c['k']}: {c['loi']}") from None
    return t + (m[2] if len(m) > 2 else 0)


def doi_dien(dien: Any, cau: dict[str, Any], tu: float, ten: str) -> dict[str, list[dict[str, Any]]]:
    """Mốc «tai», «den» của từng mục → «t», «den» là số giây tính từ lúc cảnh bắt đầu."""
    if not isinstance(dien, dict) or not all(isinstance(ds, list) and all(isinstance(x, dict) for x in ds) for ds in dien.values()):
        raise Loi(f"canh.json, cảnh {ten}: «dien» phải là {{ai: [{{tai: mốc, …}}]}}")
    ra: dict[str, list[dict[str, Any]]] = {}
    for ai, ds in dien.items():
        ra[ai] = []
        for i, x in enumerate(ds, 1):
            cho = f"cảnh {ten}, {ai} mục {i}"
            if "tai" not in x:
                raise Loi(f"canh.json, {cho}: thiếu «tai»")
            moi = {k: v for k, v in x.items() if k != "tai"}
            moi["t"] = round(moc(x["tai"], cau, cho) - tu, 3) + 0.0
            if "den" in x:
                moi["den"] = round(moc(x["den"], cau, cho) - tu, 3) + 0.0
            ra[ai].append(moi)
    return ra


def doi_canh(d: Any, du: dict[str, Any]) -> tuple[str, list[Canh]]:
    """Kiểm canh.json rồi xếp các cảnh lên giờ của video → (tên kho, cảnh)."""
    if not isinstance(d, dict) or set(d) - {"hinh"} != {"kho", "canh"}:
        raise Loi('canh.json phải là {"kho": tên kho, "hinh": số hình mỗi giây (bỏ được), "canh": [cảnh, …]}')
    if not isinstance(d["kho"], str) or not re.fullmatch(r"[a-z0-9_]+", d["kho"]):
        raise Loi("canh.json: «kho» chỉ gồm chữ thường không dấu, số, gạch dưới")
    if not isinstance(d["canh"], list) or not d["canh"] or not all(isinstance(x, dict) for x in d["canh"]):
        raise Loi("canh.json: «canh» phải là danh sách ít nhất 1 cảnh")
    cau = {c["k"]: c for c in du["cau"]}
    tong = max(1, math.ceil(du["dai"] * FPS - 1e-6))
    ra: list[Canh] = []
    for i, x in enumerate(d["canh"]):
        ten = x.get("ten")
        if not isinstance(ten, str) or not re.fullmatch(r"[a-z0-9-]+", ten):
            raise Loi(f"canh.json, cảnh thứ {i + 1}: «ten» chỉ gồm chữ thường không dấu, số, gạch ngang")
        if any(c["ten"] == ten for c in ra):
            raise Loi(f"canh.json: có 2 cảnh cùng tên {ten}")
        if "tu" not in x:
            raise Loi(f"canh.json, cảnh {ten}: thiếu «tu» (lúc cảnh bắt đầu)")
        t = moc(x["tu"], cau, f"cảnh {ten}, mục tu")
        t = t if i else 0.0
        bat = math.floor(t * FPS + .5)
        if ra and bat <= ra[-1]["bat"]:
            raise Loi(f"canh.json, cảnh {ten}: «tu» (giây {t:.2f}) phải sau cảnh {ra[-1]['ten']} (giây {ra[-1]['tu']:.2f})")
        if bat >= tong:
            raise Loi(f"canh.json, cảnh {ten}: bắt đầu ở giây {t:.2f}, lúc đó video đã hết")
        hinh = x.get("hinh", d.get("hinh", FPS))
        if isinstance(hinh, bool) or hinh not in HINH:
            raise Loi(f"canh.json, cảnh {ten}: «hinh» (số hình mỗi giây) chỉ nhận {', '.join(map(str, HINH))}")
        viec = {k: v for k, v in x.items() if k not in ("tu", "khung", "thu_muc", "mieng", "hinh", "buoc")}
        if "dien" in x:
            viec["dien"] = doi_dien(x["dien"], cau, t, ten)
        ra.append({"ten": ten, "tu": t, "bat": bat, "buoc": FPS // hinh, "viec": viec})
    for c, sau in zip(ra, [*(x["bat"] for x in ra[1:]), tong]):
        c["n"] = sau - c["bat"]
    return d["kho"], ra


# ---------- miệng ----------
def muc_to(pcm: array[int], t: float) -> float:
    giua, nua = round(t * tieng.HZ), int(CUA_SO * tieng.HZ / 2)
    x = pcm[max(0, giua - nua):max(0, giua + nua)]
    return math.sqrt(sum(v * v for v in x) / len(x)) if x else 0.0


def do_mieng(du: dict[str, Any], pcm: array[int], canh: list[Canh]) -> None:
    """Ghi c["mieng"] = {vai: độ to 0–1 từng khung}. Đo theo giờ tính từ đầu cảnh và đầu câu (không theo số khung cả video),
    nên câu trước xê giờ thì số đo của cảnh sau không đổi."""
    theo: dict[str, list[dict[str, Any]]] = {}
    for q in du["cau"]:
        theo.setdefault(q.get("vai", "ke"), []).append(q)
    chuan = {}
    for vai, ds in theo.items():
        muc = sorted(muc_to(pcm, q["tu"] + k / FPS) for q in ds for k in range(max(1, math.ceil((q["den"] - q["tu"]) * FPS))))
        chuan[vai] = muc[int(.9 * (len(muc) - 1))]  # mức to của chính vai đó
    for c in canh:
        c["mieng"] = {}
        for vai, ds in theo.items():
            ra, co = [], False
            for j in range(c["n"]):
                t = c["tu"] + j / FPS
                doc = any(q["tu"] - 1e-6 <= t < q["den"] - 1e-6 for q in ds)
                co = co or doc
                ra.append(round(min(1.0, muc_to(pcm, t) / chuan[vai]), 2) if doc and chuan[vai] else 0)
            if co:
                c["mieng"][vai] = ra


def giu_mieng(thu: Path, moi: dict[str, list[float]], n: int) -> tuple[bool, dict[str, list[float]]]:
    """So miệng mới với miệng đã dùng để vẽ các khung đang có → (phải vẽ lại cả cảnh?, miệng dùng tiếp)."""
    try:
        cu = json.loads((thu / "mieng.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False, moi

    def lay(m: dict[str, list[float]], vai: str, j: int) -> float:
        v = m.get(vai, [])
        return v[j] if j < len(v) else 0

    dai = max([n, *map(len, cu.values())])
    co = [(thu / f"{j:04}.jpg").is_file() for j in range(dai)]
    vai_ca = sorted({*cu, *moi})
    if any(abs(lay(cu, v, j) - lay(moi, v, j)) > LECH_MIENG for v in vai_ca for j in range(n) if co[j]):
        return True, moi
    # Khung đã vẽ giữ số cũ (không cộng dồn lệch nhỏ qua nhiều lần), khung chưa vẽ lấy số mới.
    return False, {v: [lay(cu, v, j) if co[j] or j >= n else lay(moi, v, j) for j in range(dai)] for v in vai_ca}


# ---------- khung trên đĩa ----------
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


def ten_thu_muc(c: Canh, co: tuple[int, int], file: dict[str, bytes]) -> str:
    goc = json.dumps([c["viec"], co, FPS, c["buoc"], dau_kho(file, c["viec"])], ensure_ascii=False, sort_keys=True)
    return f"{c['ten']}-{hashlib.sha256(goc.encode()).hexdigest()[:12]}"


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


# ---------- Blender ----------
def ban_can(kho: Path) -> str:
    f = kho / "chung.py"
    m = re.search(r"^BLENDER\s*=\s*\((\d+),\s*(\d+),\s*(\d+)\)", f.read_text(encoding="utf-8-sig") if f.is_file() else "", re.M)
    if not m:
        raise Loi(f"kho «{kho.name}» thiếu dòng BLENDER = (x, y, z) trong chung.py nên không biết cần Blender bản nào")
    return ".".join(m.groups())


def lenh_blender(ban: str) -> list[str]:
    exe = os.environ.get("BLENDER_EXE") or str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / f"Blender-{ban}" / "blender.exe")
    if not Path(exe).is_file():
        raise Loi(f"không thấy Blender {ban} ở {exe} (giải nén đúng bản đó vào đấy, hoặc đặt biến BLENDER_EXE)")
    return [exe]


def kiem_ban(lenh: list[str], ban: str) -> None:
    ra = subprocess.run([*lenh, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TREO, check=False).stdout
    m = re.search(r"^Blender (\d+\.\d+\.\d+)", ra, re.M)
    if not m or m[1] != ban:
        raise Loi(f"sai bản Blender: cần {ban}, đang là {m[1] if m else 'không đọc được'} ({lenh[0]})")


def _doc_dong(f: Any, q: queue.Queue[str | None]) -> None:
    for dong_ in f:
        q.put(dong_.rstrip())
    q.put(None)


class Sap(Loi):
    """Blender tắt ngang (trình điều khiển đồ họa sập), không phải lỗi của kho hay canh.json."""


def goi_blender(lenh: list[str], kho: Path, viec: Path, can: dict[str, tuple[int, int]]) -> None:
    """Chạy quay_phim.py. can = {tên cảnh: (khung đã có, tổng khung)}, để báo tiến độ thưa kèm thời gian còn lại."""
    p = subprocess.Popen([*lenh, "-b", "--factory-startup", "--gpu-backend", "vulkan", "--python-exit-code", "1", "-P", str(kho / "quay_phim.py"), "--", str(viec)],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                         env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    q: queue.Queue[str | None] = queue.Queue()
    cuoi: deque[str] = deque(maxlen=6)
    loi, t0 = "", time.monotonic()
    xong, muc = {k: co for k, (co, _) in can.items()}, {}
    thieu = sum(n - co for co, n in can.values())
    doc = threading.Thread(target=_doc_dong, args=(p.stdout, q), daemon=True)
    try:
        doc.start()
        while True:
            try:
                d = q.get(timeout=TREO)
            except queue.Empty:
                raise Loi(f"Blender im hơn {TREO} giây, coi như treo nên đã tắt. Chạy lại thì vẽ tiếp.") from None
            if d is None:
                break
            if d.strip():
                cuoi.append(d.strip())
            if d.startswith("LOI:"):
                loi = d[4:].strip()
            elif (m := re.match(r"KHUNG (\S+) (\d+)/(\d+)", d)) and m[1] in can:
                ten, so, tong = m[1], int(m[2]), max(1, int(m[3]))
                xong[ten] = max(xong[ten], so)
                if muc.get(ten) != so * 10 // tong:
                    muc[ten] = so * 10 // tong
                    ve = sum(max(0, xong[k] - co) for k, (co, _) in can.items())
                    con = f" · còn khoảng {(time.monotonic() - t0) / ve * max(0, thieu - ve) / 60:.1f} phút" if ve else ""
                    print(f"  {ten}: {so}/{tong}{con}", flush=True)
        ma = p.wait(timeout=TREO)
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
        doc.join(5)
        if not doc.is_alive():  # đóng ống lúc còn đang đọc thì có thể treo luôn
            p.stdout.close()
    if loi:
        raise Loi(loi)
    if ma:  # mã 1 là lỗi Python trong kho, chạy lại cũng thế
        raise (Loi if ma == 1 else Sap)(f"Blender thoát với mã {ma}: " + " | ".join(cuoi))


def lam(ds: list[str]) -> int:
    ten, *them = ds
    nhap, chon, dang_chon = False, [], False
    for x in them:
        if x == "--nhap":
            nhap, dang_chon = True, False
        elif x == "--canh":
            dang_chon = True
        elif dang_chon and not x.startswith("-"):
            chon.append(x)
        else:
            raise Loi(f"không hiểu «{x}», chỉ nhận --nhap và --canh tên …")
    noi, _ = doc_tap(ten)
    du = doc_cau(noi)
    if not (noi / "canh.json").is_file():
        raise Loi(f"tập «{ten}» không có canh.json (tập 2D thì không cần blender.py)")
    goc = chung.dau_phim(noi)  # lấy trước khi vẽ: sửa file giữa chừng thì lần soát sau vẫn biết
    ten_kho, canh = doi_canh(chung._doc_json(noi / "canh.json"), du)
    if la := [x for x in chon if x not in {c["ten"] for c in canh}]:
        raise Loi(f"canh.json không có cảnh: {', '.join(la)}")
    kho = chung.TAP / ten_kho
    if not (kho / "quay_phim.py").is_file():
        raise Loi(f"thiếu kho «{ten_kho}»: không thấy {kho / 'quay_phim.py'}")
    do_mieng(du, tieng.doc_wav(noi / "giong.wav"), canh)
    file = doc_kho(kho)

    khung, co = noi / "khung", NHAP if nhap else CO
    ve: list[dict[str, Any]] = []
    can: dict[str, tuple[int, int]] = {}
    thieu: list[str] = []
    for c in canh:
        c["thu"] = khung / ten_thu_muc(c, co, file)
        lech, mieng = giu_mieng(c["thu"], c["mieng"], c["n"])
        if not lech and du_khung(c["thu"], c["n"], c["buoc"]):
            continue
        if chon and c["ten"] not in chon:
            thieu.append(c["ten"])
            continue
        c["thu"].mkdir(parents=True, exist_ok=True)
        if lech:
            for f in [*c["thu"].glob("*.jpg"), c["thu"] / "mat.json"]:
                f.unlink(missing_ok=True)
        ghi_json(c["thu"] / "mieng.json", mieng)
        ds = range(0, c["n"], c["buoc"])
        can[c["ten"]] = (sum((c["thu"] / f"{j:04}.jpg").is_file() for j in ds), len(ds))
        ve.append({**c["viec"], "thu_muc": str(c["thu"].resolve()), "khung": c["n"], "buoc": c["buoc"], "mieng": {v: x[:c["n"]] for v, x in mieng.items()}})

    def kho_con_nguyen() -> None:
        nay = doc_kho(kho)
        if lech := [c["ten"] for c in canh if ten_thu_muc(c, co, nay) != c["thu"].name]:
            raise Loi(f"kho đổi trong lúc đang vẽ, chạy lại để vẽ theo bản mới các cảnh: {', '.join(lech)} (khung cũ còn giữ, chưa dọn)")

    khung.mkdir(exist_ok=True)
    if ve or thieu:
        (khung / "khung.json").unlink(missing_ok=True)  # còn thiếu khung thì không ai được dùng bảng cũ
    if ve:
        ban = ban_can(kho)
        lenh = lenh_blender(ban)
        kiem_ban(lenh, ban)
        ghi_json(khung / "viec.json", {"rong": co[0], "cao": co[1], "fps": FPS, "canh": ve})
        print(f"Vẽ {sum(n - da for da, n in can.values())} khung của {len(ve)} cảnh ({co[0]}x{co[1]}).", flush=True)
        while True:
            try:
                goi_blender(lenh, kho, (khung / "viec.json").resolve(), can)
                break
            except Sap:  # chip Intel hay sập sau vài trăm khung: vẽ thêm được khung nào thì mở lại, vẽ tiếp
                moi = {c["ten"]: (sum((c["thu"] / f"{j:04}.jpg").is_file() for j in range(0, c["n"], c["buoc"])), can[c["ten"]][1]) for c in canh if c["ten"] in can}
                if moi == can:
                    raise
                kho_con_nguyen()  # vẽ tiếp bằng kho khác thì 1 cảnh lẫn hình cũ với hình mới
                can = moi
                print(f"  Blender tắt ngang, tự vẽ tiếp {sum(n - da for da, n in can.values())} khung.", flush=True)
        if hut := [c["ten"] for c in canh if c["ten"] in can and not du_khung(c["thu"], c["n"], c["buoc"])]:
            raise Loi(f"Blender chạy xong mà cảnh {', '.join(hut)} còn thiếu khung hoặc mat.json")
        kho_con_nguyen()
    if thieu:
        print(f"Chưa đủ để ghép, còn thiếu cảnh: {', '.join(thieu)}")
        return 0
    ghi_json(khung / "khung.json", {"goc": goc, "nhap": nhap, "fps": FPS, "kho": {f"{ten_kho}/{r}": chung.dau_file(file[r]) for r in sorted({r for c in canh for r in file_can(file, c["viec"])})},
                                    "canh": [{"ten": c["ten"], "bat": c["bat"], "khung": c["n"], "buoc": c["buoc"], "thu_muc": c["thu"].name} for c in canh]})
    don(khung, {ten_thu_muc(c, cc, file) for c in canh for cc in (CO, NHAP)})  # giữ cả khung nháp lẫn khung thật
    print(f"DAT {khung / 'khung.json'} · {len(canh)} cảnh · vẽ {len(ve)} cảnh" + (" · bản NHÁP" if nhap else ""))
    return 0


if __name__ == "__main__":
    sys.exit(chay(lam, __doc__ or ""))
