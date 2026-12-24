"""Thêm hình nét vào kho đồ họa: tải SVG của Lucide (giấy phép ISC) → đổi thành nét gấp khúc trong static/motion/mo_icons.js.

Dùng: .venv\\Scripts\\python.exe scripts\\them_hinh.py brain heart …   (tên ở https://lucide.dev/icons)
Sau đó thêm 1 dòng tên tiếng Việt vào PICS của static/motion/mo_lib.js.
"""

from __future__ import annotations

import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "static" / "motion" / "mo_icons.js"
VERSION = "1.96.0"
URL = "https://unpkg.com/lucide-static@" + VERSION + "/icons/{}.svg"
HEAD = """/* MotionIcons — nét vẽ của kho hình (khung 24×24). File do scripts/them_hinh.py sinh ra, không sửa tay.
   Mỗi hình = các nét cách nhau bằng "|"; nét = "x y x y …", thêm "z" ở cuối nếu khép kín.
   Hình gốc: Lucide """ + VERSION + """ (https://lucide.dev), giấy phép ISC, Copyright (c) 2026 Lucide Icons and Contributors;
   một phần từ Feather, giấy phép MIT, Copyright (c) 2013-present Cole Bemis. Toàn văn: static/motion/LICENSE-lucide.txt */
(function (global) {
  "use strict";
  global.MotionIcons = {
"""
TAIL = "\n  };\n})(window);\n"
TOLERANCE = 0.02   # lệch tối đa khi bỏ bớt điểm (khung 24): hình to 600 px thì lệch nửa điểm ảnh
TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
COUNTS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}

Point = tuple[float, float]


def _arc(p: Point, rx: float, ry: float, tilt: float, large: bool, sweep: bool, q: Point) -> list[Point]:
    """Cung elip của SVG → các điểm sau p (đổi từ 2 đầu mút sang tâm, theo phụ lục B.2.4 của chuẩn SVG)."""
    rx, ry = abs(rx), abs(ry)
    if p == q or not rx or not ry:
        return [q]
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    dx, dy = (p[0] - q[0]) / 2, (p[1] - q[1]) / 2
    x, y = c * dx + s * dy, -s * dx + c * dy
    big = math.sqrt((x / rx) ** 2 + (y / ry) ** 2)
    if big > 1:
        rx, ry = rx * big, ry * big
    low = (rx * y) ** 2 + (ry * x) ** 2
    k = math.sqrt(max(0.0, ((rx * ry) ** 2 - low) / low)) * (-1 if large == sweep else 1)
    cx, cy = k * rx * y / ry, -k * ry * x / rx
    a0 = math.atan2((y - cy) / ry, (x - cx) / rx)
    turn = math.atan2((-y - cy) / ry, (-x - cx) / rx) - a0
    if sweep and turn < 0:
        turn += 2 * math.pi
    elif not sweep and turn > 0:
        turn -= 2 * math.pi
    mx, my = c * cx - s * cy + (p[0] + q[0]) / 2, s * cx + c * cy + (p[1] + q[1]) / 2
    n = max(2, math.ceil(abs(turn) / 0.12))
    out = []
    for i in range(1, n + 1):
        a = a0 + turn * i / n
        u, v = rx * math.cos(a), ry * math.sin(a)
        out.append((c * u - s * v + mx, s * u + c * v + my))
    out[-1] = q
    return out


def _bezier(pts: list[Point]) -> list[Point]:
    out, n = [], 24
    for i in range(1, n + 1):
        t, row = i / n, pts
        while len(row) > 1:
            row = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(row, row[1:])]
        out.append(row[0])
    return out


def path_lines(d: str) -> list[tuple[list[Point], bool]]:
    """Thuộc tính d của <path> → [(các điểm, khép kín)]."""
    toks, i, cmd = TOKEN.findall(d), 0, ""
    out: list[tuple[list[Point], bool]] = []
    pts: list[Point] = []
    at: Point = (0.0, 0.0)
    start, ctrl, last = at, at, ""

    def flush(closed: bool) -> None:
        nonlocal pts
        if len(pts) > 1:
            out.append((pts, closed))
        pts = []

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
        elif cmd in "Mm":   # số tiếp theo sau M là L
            cmd = "L" if cmd == "M" else "l"
        up, rel = cmd.upper(), cmd.islower()
        if up == "A":   # cờ của cung có thể viết dính: "0 01-3" = cờ 0, cờ 1, x = -3
            for k in (i + 3, i + 4):
                if len(toks[k]) > 1:
                    toks[k:k + 1] = [toks[k][0], toks[k][1:]]
        raw = [float(v) for v in toks[i:i + COUNTS[up]]]
        i += COUNTS[up]
        ox, oy = at if rel else (0.0, 0.0)
        if up == "Z":
            flush(True)
            at = start
        elif up == "M":
            flush(False)
            at = start = (raw[0] + ox, raw[1] + oy)
            pts = [at]
        else:
            if not pts:
                pts = [at]
            if up in "HV":
                at = (raw[0] + ox, at[1]) if up == "H" else (at[0], raw[0] + oy)
                pts.append(at)
            elif up == "A":
                end = (raw[5] + ox, raw[6] + oy)
                pts += _arc(at, raw[0], raw[1], raw[2], bool(raw[3]), bool(raw[4]), end)
                at = end
            else:
                p = [(raw[k] + ox, raw[k + 1] + oy) for k in range(0, len(raw), 2)]
                if up in "ST":   # điểm lái đối xứng với điểm lái của nét trước
                    same = last in ("CS" if up == "S" else "QT")
                    p.insert(0, (2 * at[0] - ctrl[0], 2 * at[1] - ctrl[1]) if same else at)
                if up == "L":
                    pts.append(p[0])
                else:
                    pts += _bezier([at, *p])
                    ctrl = p[-2]
                at = p[-1]
        last = up
    flush(False)
    return out


def _simplify(pts: list[Point]) -> list[Point]:
    """Bỏ điểm thừa (Douglas–Peucker)."""
    if len(pts) < 3:
        return pts
    (ax, ay), (bx, by) = pts[0], pts[-1]
    size = math.hypot(bx - ax, by - ay)

    def off(p: Point) -> float:
        if size < 1e-9:
            return math.hypot(p[0] - ax, p[1] - ay)
        return abs((bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)) / size

    k = max(range(1, len(pts) - 1), key=lambda j: off(pts[j]))
    if off(pts[k]) <= TOLERANCE:
        return [pts[0], pts[-1]]
    return _simplify(pts[:k + 1])[:-1] + _simplify(pts[k:])


def _shape(el: ET.Element) -> list[tuple[list[Point], bool]]:
    tag = el.tag.split("}")[-1]

    def num(name: str, default: float = 0.0) -> float:
        return float(el.get(name, default))

    if tag == "path":
        return path_lines(el.get("d", ""))
    if tag in ("circle", "ellipse"):
        rx, ry = (num("r"), num("r")) if tag == "circle" else (num("rx"), num("ry"))
        x, y = num("cx"), num("cy")
        return path_lines(f"M{x} {y - ry}A{rx} {ry} 0 0 1 {x} {y + ry}A{rx} {ry} 0 0 1 {x} {y - ry}Z")
    if tag == "rect":
        x, y, w, h = num("x"), num("y"), num("width"), num("height")
        r = min(float(el.get("rx", el.get("ry", 0))), w / 2, h / 2)
        a = f"a{r} {r} 0 0 1 "
        return path_lines(f"M{x + r} {y}h{w - 2 * r}{a}{r} {r}v{h - 2 * r}{a}{-r} {r}h{2 * r - w}{a}{-r} {-r}v{2 * r - h}{a}{r} {-r}Z")
    if tag == "line":
        return [([(num("x1"), num("y1")), (num("x2"), num("y2"))], False)]
    if tag in ("polyline", "polygon"):
        v = [float(s) for s in re.findall(r"-?[\d.]+", el.get("points", ""))]
        return [(list(zip(v[::2], v[1::2])), tag == "polygon")]
    raise ValueError(f"chưa đọc được thẻ <{tag}>")


def convert(svg: str) -> str:
    """Nội dung SVG → chuỗi nét của mo_icons.js."""
    lines = []
    for el in ET.fromstring(svg):
        for pts, closed in _shape(el):
            closed = closed or (len(pts) > 3 and math.dist(pts[0], pts[-1]) < 0.02)   # vẽ về đúng chỗ cũ mà không ghi Z
            if closed and math.dist(pts[0], pts[-1]) > 1e-6:
                pts = [*pts, pts[0]]
            half = len(pts) // 2   # nét khép kín có 2 đầu trùng nhau: tách đôi mới bỏ điểm đúng
            thin = _simplify(pts[:half + 1])[:-1] + _simplify(pts[half:]) if closed else _simplify(pts)
            text = " ".join(f"{round(v, 2) + 0:g}" for p in thin for v in p)
            lines.append(text + (" z" if closed else ""))
    return "|".join(lines)


def read_all() -> dict[str, str]:
    text = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    return dict(re.findall(r'^    "([a-z0-9-]+)": "([^"]+)"', text, re.M))


def main(names: list[str]) -> int:
    import httpx

    icons, bad = read_all(), []
    with httpx.Client(timeout=30, follow_redirects=True) as web:
        for name in names:
            if not re.fullmatch(r"[a-z0-9-]+", name):
                bad.append(name)
                continue
            res = web.get(URL.format(name))
            if res.status_code != 200 or "<!DOCTYPE" in res.text or "<!ENTITY" in res.text:
                bad.append(name)
                continue
            icons[name] = convert(res.text)
    body = ",\n".join(f'    "{k}": "{icons[k]}"' for k in sorted(icons))
    OUT.write_text(HEAD + body + TAIL, encoding="utf-8", newline="\n")
    print(f"KHO_HINH: {len(icons)} hinh, {OUT.stat().st_size // 1024} KB" + (f" | khong co: {' '.join(bad)}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1:]))
