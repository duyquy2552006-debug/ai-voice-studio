"""Tiếng động tự tạo (0đ, không dùng file của ai) và cách trộn dưới giọng đọc."""

from __future__ import annotations

import math
import random
from array import array
from typing import Any

from chung import Loi, _so

Su_kien = tuple[float, str, float]  # (giây, tên tiếng động, to nhỏ)


def tao(hz: int) -> dict[str, list[float]]:
    r = random.Random(5); n = lambda s: int(s * hz); sin = math.sin; P2 = 2 * math.pi
    def quet(f0, f1, s, tat=5, hai=0):  # sin trượt tần số
        out, ph = [], 0
        for i in range(n(s)):
            p = i / n(s); ph += P2 * (f0 * (f1 / f0) ** p) / hz; out.append((sin(ph) + hai * sin(2 * ph)) * math.exp(-tat * p) * min(1, i / (hz * .003)))
        return out
    def on(s, thap, bao):  # tiếng ồn lọc thấp
        out, y = [], 0
        for i in range(n(s)):
            p = i / n(s); a = thap(p); y += a * (r.uniform(-1, 1) - y); out.append(y * bao(p))
        return out
    def cong(*x):
        out = [0.0] * max(int(t * hz) + len(c) for t, c in x)
        for t, c in x:
            for i, v in enumerate(c): out[int(t * hz) + i] += v
        return out
    def cap():
        out, ph, y = [], 0, 0
        for i in range(n(.26)):
            p = i / n(.26); f = 330 - 110 * p + 18 * sin(P2 * 38 * i / hz); ph += f / hz; x = (ph % 1) * 2 - 1; y += .42 * (x - y); out.append(y * sin(math.pi * min(1, p * 1.05)) ** .5 * (1 - .35 * p))
        return out
    chuong = lambda f, s=.9: [a + .4 * b for a, b in zip(quet(f, f, s, 6), quet(f * 2.76, f * 2.76, s, 9))]
    return {
        "bop": quet(420, 900, .11, 3), "vut": on(.38, lambda p: .04 + .3 * sin(math.pi * p), lambda p: 2.2 * sin(math.pi * p) ** 2),
        "uych": cong((0, [1.5 * v for v in quet(150, 42, .34, 5, .3)]), (0, on(.12, lambda p: .25, lambda p: 1.6 * (1 - p) ** 2))),
        "cap": cong((0, cap()), (.3, cap())), "ting": chuong(1250), "den": cong((0, on(.03, lambda p: .5, lambda p: 1.5 * (1 - p))), (.01, quet(70, 60, .3, 5))),
        "tich": [.7 * v for v in quet(1900, 1500, .035, 5)], "sai": cong((0, quet(196, 190, .22, 1.5, .5)), (.24, quet(147, 138, .42, 2.5, .5))),
        "de": cong(*[(k * .42 + j * .045, [.35 * v for v in quet(4300, 4300, .03, 1.5)]) for k in range(6) for j in range(4)]),
        "dau": on(.05, lambda p: .6, lambda p: 1.4 * (1 - p) ** 2) + quet(110, 60, .12, 4), "vui": cong((0, chuong(784, .5)), (.1, chuong(988, .5)), (.2, chuong(1318, .9))),
        "phanh": quet(900, 520, .5, 1.6, .3), "meo": quet(620, 380, .34, 1.8, .6),
    }


def _sach(chu: str) -> str:
    return "".join(c for c in chu.lower() if c.isalnum())


def tim_chu(cau: dict[str, Any], cum: str) -> float:
    """Giây lúc đọc tới cụm từ trong 1 câu."""
    can, chu = [_sach(x) for x in cum.split()], [_sach(x[0]) for x in cau["chu"]]
    for i in range(len(chu)):
        if chu[i:i + len(can)] == can:
            return cau["chu"][i][1]
    raise Loi(f"tiếng động: không thấy «{cum}» trong câu {cau['k']}: {cau['loi']}")


def moc(m: Any, cau: dict[str, Any], cho: str) -> float:
    """[khóa câu, "cụm từ" | "" đầu câu | "$" cuối câu, giây cộng thêm] → giây của video. `cho`: chỗ nói tới trong câu báo lỗi."""
    if not (isinstance(m, list) and 1 <= len(m) <= 3 and all(isinstance(s, str) for s in m[:2]) and (len(m) < 3 or _so(m[2], -3600, 3600))):
        raise Loi(f'{cho}: mốc phải là [khóa câu, "cụm từ", giây cộng thêm], đang là {m}')
    if m[0] not in cau:
        raise Loi(f"{cho}: không có câu «{m[0]}»")
    c, tai = cau[m[0]], m[1].strip() if len(m) > 1 else ""
    if not tai:
        t = c["tu"]
    elif tai == "$":
        t = c["den"]
    else:
        try:
            t = tim_chu(c, tai)
        except Loi:
            raise Loi(f"{cho}: không thấy «{tai}» trong câu {c['k']}: {c['loi']}") from None
    return t + (m[2] if len(m) > 2 else 0)


def su_kien(ds: list[dict[str, Any]], du: dict[str, Any]) -> list[Su_kien]:
    """Bảng «tieng_dong» của tap.json → giây thật theo giọng đã đọc. Tiếng nào rơi ra ngoài video thì bỏ."""
    cau, out = {c["k"]: c for c in du["cau"]}, []
    for x in ds:
        if "giay" in x:
            t = x["giay"]
        elif x.get("cau") not in cau:
            raise Loi(f"tiếng động nhắc câu không có: {x}")
        else:
            c, tai = cau[x["cau"]], x.get("tai", "")
            t = c["tu"] if not tai else c["den"] if tai == "$" else tim_chu(c, tai)
        out += [(t + x.get("them", 0) + i * x.get("cach", 0), x["am"], x["to"]) for i in range(x.get("lap", 1))]
    return [x for x in out if x[0] < du["dai"] - .1]


def tron(giong: array[int], hz: int, ds: list[Su_kien]) -> array[int]:
    """Giọng + tiếng động; to nhỏ của tiếng động tính theo đỉnh của giọng."""
    kho, dinh = tao(hz), sorted(abs(x) for x in giong[::50])[-len(giong) // 5000 - 1]
    m = [float(x) for x in giong]
    for t, ten, to in ds:
        if ten not in kho:
            raise Loi(f"không có tiếng động «{ten}». Đang có: {', '.join(kho)}")
        i0 = max(0, int(t * hz))
        for i, x in enumerate(kho[ten]):
            if i0 + i < len(m):
                m[i0 + i] += x * to * dinh * .55
    return array("h", [max(-32767, min(32767, round(x))) for x in m])
