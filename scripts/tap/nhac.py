"""Nhạc và tiếng nền tự tạo (0đ, không dùng file của ai). Tập chỉ khai mốc ở mục «nhac» của tap.json, tieng.py tự trộn mỗi lần ghép.

  {"kieu": "dan", "tu": mốc, "not": [43, 55, 59], "cach": .05}             chùm đàn: các nốt nối nhau, cách .05 giây
  {"kieu": "tram", "tu": mốc, "den": mốc, "not": [40, null, 43], "cach": .4, "cach_cuoi": .2, "to": .05, "to_cuoi": .08}
                                                                            lặp bộ nốt tới mốc «den», dồn dần, to dần; null = lặng 1 nhịp
  {"kieu": "guoc", "tu": mốc, "lap": 5, "cach": .44, "to": .05, "to_cuoi": .16}   5 tiếng guốc, gần dần
  {"kieu": "on_xa", "tu": mốc, "den": mốc}                                  tiếng cười nói xa · {"kieu": "im", …} nhạc nín trong khoảng đó

mốc = như canh.json: [khóa câu, "cụm từ" | "" đầu câu | "$" cuối câu, giây cộng thêm]. Nốt = số phím (60 là đô giữa).
Có nốt: dan (đàn mềm, vang), bung (gảy vui), tram (gảy trầm, lén lút) · không nốt: tim, guoc, giay (sột soạt), vai (kéo rèm), tach (công tắc)
· kéo dài: on_xa, on_gan. «to» bỏ trống thì lấy mức sẵn ở bảng MUC. Nhạc tự nhỏ lại khi có giọng và nhỏ theo giọng.
"""

from __future__ import annotations

import math
import random
from array import array
from functools import lru_cache
from typing import Any

import dong
from chung import Loi, _so

CO_NOT = {"dan": 3.6, "bung": .35, "tram": .5}  # nốt ngân mấy giây
MAU = (*CO_NOT, "tim", "guoc", "giay", "vai", "tach")
KEO = ("on_xa", "on_gan", "im")
MUC = {"dan": .045, "bung": .04, "tram": .05, "tim": .13, "guoc": .15, "giay": .03, "vai": .05, "tach": .2, "on_xa": .007, "on_gan": .014, "im": 1}
MUC_KHAI = {"kieu", "tu", "den", "not", "cach", "cach_cuoi", "to", "to_cuoi", "dai", "lap"}
GIONG = 3440  # độ to giọng (tieng.do_to) của các tập đã nghe ưng: các mức ở MUC tính theo nó
NHUONG = .45  # có giọng thì nhạc bớt đi ngần này
Muc = dict[str, Any]


# ---------- khai báo → giây ----------
def kiem(ds: Any) -> None:
    """Mục «nhac» của tap.json đúng mẫu (chưa xét mốc, vì lúc này có thể chưa có giọng)."""
    if not isinstance(ds, list) or not all(isinstance(x, dict) for x in ds):
        raise Loi("tap.json: «nhac» phải là danh sách [{kieu, tu, …}], mẫu ở đầu nhac.py")
    for i, x in enumerate(ds, 1):
        cho = f"tap.json, nhac mục {i}"
        k = x.get("kieu")
        if k not in MUC:
            raise Loi(f"{cho}: không có kiểu «{k}», đang có: {', '.join(MUC)}")
        if la := set(x) - MUC_KHAI:
            raise Loi(f"{cho}: có mục lạ {sorted(la)}")
        if "tu" not in x or k in KEO and "den" not in x:
            raise Loi(f"{cho}: «{k}» cần mốc «tu»" + (" và «den»" if k in KEO else ""))
        n = x.get("not")
        if k in CO_NOT and not (isinstance(n, list) and any(v is not None for v in n) and all(v is None or _so(v, 12, 120) for v in n)):
            raise Loi(f"{cho}: «not» phải là danh sách số phím 12–120 (null = lặng)")
        if k not in KEO and "den" in x and "cach" not in x:
            raise Loi(f"{cho}: có «den» thì cần «cach» (giây giữa 2 tiếng)")
        for ten, a, b in (("cach", .02, 60), ("cach_cuoi", .02, 60), ("to", 0, 1), ("to_cuoi", 0, 1), ("dai", .05, 20)):
            if ten in x and not _so(x[ten], a, b):
                raise Loi(f"{cho}: «{ten}» là số từ {a} đến {b}")
        if "lap" in x and not (isinstance(x["lap"], int) and _so(x["lap"], 1, 1000)):
            raise Loi(f"{cho}: «lap» là số lần, từ 1 đến 1000")


def doi_moc(ds: list[Muc], du: dict[str, Any]) -> list[Muc]:
    """Mốc «tu», «den» → giây của video."""
    cau, ra = {c["k"]: c for c in du["cau"]}, []
    for i, x in enumerate(ds, 1):
        cho = f"tap.json, nhac mục {i} ({x['kieu']})"
        a = max(0.0, dong.moc(x["tu"], cau, cho))
        b = min(du["dai"], dong.moc(x["den"], cau, cho)) if "den" in x else None
        if a >= du["dai"]:
            raise Loi(f"{cho}: bắt đầu ở giây {a:.1f}, ngoài video ({du['dai']:.1f} giây)")
        if b is not None and b <= a:
            raise Loi(f"{cho}: «den» (giây {b:.1f}) phải sau «tu» (giây {a:.1f})")
        ra.append({**x, "tu": a, "den": b})
    return ra


def cac_tieng(x: Muc) -> list[tuple[float, float | None, float]]:
    """1 mục nốt hoặc tiếng → [(giây, nốt, to nhỏ)]."""
    a, b, cac = x["tu"], x["den"], x.get("not") or [None]
    cach, to = x.get("cach", .05), x.get("to", MUC[x["kieu"]])
    n = x.get("lap") or len(cac)
    ra, t, i = [], a, 0
    while (t < b) if b is not None else i < n:
        p = (t - a) / (b - a) if b is not None else i / max(1, n - 1)
        if x["kieu"] not in CO_NOT or cac[i % len(cac)] is not None:
            ra.append((t, cac[i % len(cac)], to + (x.get("to_cuoi", to) - to) * p))
        t += cach + (x.get("cach_cuoi", cach) - cach) * p
        i += 1
    return ra


# ---------- tiếng ----------
def loc(x: list[float], hz: int, thap: float, cao: float) -> list[float]:
    """Giữ tần số trong khoảng thap–cao, đưa về độ to 1."""
    a, b = 1 - math.exp(-2 * math.pi * cao / hz), 1 - math.exp(-2 * math.pi * thap / hz)
    ra, y, z = [], 0.0, 0.0
    for v in x:
        y += a * (v - y)
        z += b * (y - z)
        ra.append(y - z)
    k = 1 / (math.sqrt(sum(v * v for v in ra) / max(1, len(ra))) or 1)
    return [v * k for v in ra]


def _on(hz: int, giay: float, hat: int) -> list[float]:
    r = random.Random(hat)
    return [r.uniform(-1, 1) for _ in range(int(giay * hz))]


@lru_cache(maxsize=512)
def mau(hz: int, kieu: str, phim: float | None, dai: float | None, hat: int = 0) -> array[float]:
    """Một tiếng đơn, đỉnh khoảng 1. `hat` đổi thì tiếng ồn khác đi, để tiếng lặp không y hệt nhau."""
    dai = dai or CO_NOT.get(kieu) or {"tim": .22, "guoc": .09, "giay": .28, "vai": .5, "tach": .05}[kieu]
    n, p2 = int(dai * hz), 2 * math.pi
    sin, exp = math.sin, math.exp
    if kieu in CO_NOT:
        f = p2 * 440 * 2 ** ((phim - 69) / 12)
        hai, tat, vao = {"dan": (((1, 1), (2, .42), (3, .16), (4, .07)), 0, .006), "bung": (((1, 1), (2, .5)), 14, .003), "tram": (((1, 1), (2, .6), (3, .3)), 8, .004)}[kieu]
        ra = array("d", bytes(8 * n))
        for k, a in hai:
            fk, t = f * k * (1 + .0004 * k * k if kieu == "dan" else 1) / hz, (tat or 1.3 + .9 * k) / hz
            for i in range(n):
                ra[i] += a * sin(fk * i) * exp(-t * i)
        for i in range(min(n, int(vao * hz))):
            ra[i] *= i / (vao * hz)
        duoi = min(n, int(.03 * hz))  # nốt bị cắt ngắn thì tắt êm, không «tạch»
        for i in range(duoi):
            ra[n - 1 - i] *= i / duoi
        return ra
    giay = [i / hz for i in range(n)]
    if kieu == "tim":
        return array("d", [sin(p2 * (72 - 90 * t) * t) * exp(-16 * t) * min(1, t / .004) for t in giay])
    on = _on(hz, dai, 100 + hat)
    if kieu == "guoc":
        return array("d", [(sin(p2 * 820 * t) * .5 + .8 * x) * exp(-75 * t) + .8 * sin(p2 * 190 * t) * exp(-45 * t) for t, x in zip(giay, on)])
    if kieu == "tach":
        return array("d", [1.7 * x * exp(-160 * t) for t, x in zip(giay, on)])
    thap, cao, rung = (1200, 6500, 50) if kieu == "giay" else (500, 3500, 0)
    return array("d", [x * sin(math.pi * i / n) ** 2 * (1 + (.6 * sin(rung * i / n) if rung else 0)) for i, x in enumerate(loc(on, hz, thap, cao))])


def _them(b: array[float], hz: int, t: float, x: array[float], to: float) -> None:
    i0 = int(t * hz)
    for i in range(min(len(x), len(b) - i0)):
        b[i0 + i] += x[i] * to


def _bao(t: float, a: float, b: float, vao: float, ra: float) -> float:
    return max(0.0, min(1.0, (t - a) / vao)) * max(0.0, min(1.0, (b - t) / ra))


def _dam_dong(b: array[float], hz: int, x: Muc, hat: int) -> None:
    """Tiếng nhiều người cười nói, lúc to lúc nhỏ."""
    thap, cao = (120, 480) if x["kieu"] == "on_xa" else (300, 1800)
    a, z, to = x["tu"], x["den"], x.get("to", MUC[x["kieu"]])
    r = random.Random(hat)
    nhip = [r.uniform(.4, 1.6) for _ in range(int((z - a) * 4) + 3)]
    i0 = int(a * hz)
    for i, v in enumerate(loc(_on(hz, z - a, hat), hz, thap, cao)):
        if i0 + i >= len(b):
            break
        q = i / hz * 4
        j = int(q)
        b[i0 + i] += v * to * (nhip[j] + (nhip[j + 1] - nhip[j]) * (q - j)) * _bao(i / hz, 0, z - a, .4, .4)


def _vang(x: array[float], hz: int) -> None:
    """Vang nhẹ như trong phòng: 4 đường dội tắt dần, cộng vào chính nó."""
    them = array("d", bytes(8 * len(x)))
    for giay in (.0297, .0371, .0411, .0437):
        d, g, em = int(giay * hz), 10 ** (-3 * giay / 1.4), 0.0
        vong = [0.0] * d
        for i, v in enumerate(x):
            j = i % d
            y = vong[j]
            em += .6 * (y - em)  # mỗi lần dội bớt tiếng chói
            vong[j] = v + g * em
            them[i] += y
    for i, v in enumerate(them):
        x[i] += .09 * v


# ---------- trộn ----------
def _giong_noi(giong: array[int], hz: int, muc: float) -> list[float]:
    """Mỗi 0,02 giây: 0 = không ai nói … 1 = đang nói; lên xuống êm."""
    b = int(.02 * hz)
    co = [min(1.0, math.sqrt(sum(v * v for v in k) / len(k)) / (655 * muc)) for k in (giong[i:i + b:4] for i in range(0, len(giong), b)) if len(k)]
    ra = []
    for i in range(len(co)):
        k = co[max(0, i - 8):i + 9]
        ra.append(sum(k) / len(k))
    return ra + [0.0, 0.0]


def tron(tieng: array[int], giong: array[int], hz: int, ds: list[Muc], du: dict[str, Any]) -> array[int]:
    """Tiếng (giọng + tiếng động) + nhạc của tập. Khai có nhạc mà không ra tiếng nào thì báo lỗi, không im lặng cho qua."""
    if not ds:
        return array("h", tieng)
    n, dai = len(tieng), len(tieng) / hz
    nhac, nen, im = array("d", bytes(8 * n)), array("d", bytes(8 * n)), []
    for i, x in enumerate(doi_moc(ds, du)):
        k = x["kieu"]
        if k == "im":
            im.append((x["tu"], x["den"]))
        elif k in KEO:
            _dam_dong(nen, hz, x, 40 + i)
        else:
            for j, (t, phim, to) in enumerate(cac_tieng(x)):
                if t < dai:
                    _them(nhac if k in CO_NOT else nen, hz, t, mau(hz, k, phim, x.get("dai"), 0 if k in CO_NOT else j % 4), to)
    if not any(nhac) and not any(nen):
        raise Loi("tap.json khai «nhac» mà không ra tiếng nào")
    _vang(nhac, hz)
    v = [x * x for x in giong[::7] if abs(x) > 400]
    muc = math.sqrt(sum(v) / len(v)) / GIONG if v else 1.0
    noi, b = _giong_noi(giong, hz, muc), int(.02 * hz)
    ra, tong = array("h", tieng), 0.0
    for i0 in range(0, n, b):
        t, k = i0 / hz, i0 // b
        cuoi = max(0.0, min(1.0, (dai - t) / 1.2))
        nin = min([1.0, *(1 - .95 * _bao(t, x - .2, y + .15, .2, .15) for x, y in im)])
        p, q = noi[k], noi[k + 1]
        for i in range(i0, min(n, i0 + b)):
            ep = 1 - NHUONG * (p + (q - p) * (i - i0) / b)
            x = (nhac[i] * nin + nen[i]) * ep * cuoi * muc * 32767
            tong += x * x
            ra[i] = max(-32767, min(32767, round(tieng[i] + x)))
    db = lambda e: 20 * math.log10(max(1.0, e) / 32767)  # noqa: E731
    print(f"NHẠC {len(ds)} mục: giọng {db(muc * GIONG):.0f} dB, nhạc và nền {db(math.sqrt(tong / n)):.0f} dB")
    return ra
