"""Máy soát 1 tập trước khi xuất: bắt lỗi đo được, khỏi phải xuất xong mới thấy. xuat.py tự gọi, còn lỗi thì không xuất.

  soat.py <tên tập>               hình + tiếng (khoảng 10 giây; lần đầu của mỗi bản tiếng nhờ Gemini nghe thêm khoảng 1 phút, 0đ)
  soat.py <tên tập> --chi-tieng   chỉ tiếng, làm trước khi vẽ cảnh

Lỗi cố ý thì ghi vào bo_qua.json của tập: {"mã lỗi": "lý do"} (thiếu lý do thì không nhận).
Thêm luật: viết 1 hàm trả [{"ma", "giay", "gi"}], gọi trong soat(), thêm test cài lỗi cố ý, ghi 1 dòng vào sổ lỗi ở
docs/specs/kenh_cam_xuc.md. Máy không biết video có nhạt hay buồn cười không: chỗ đó vẫn cần người xem.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from array import array
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import tieng
from chung import DAY, Loi, chay, dau_file, doc_cau, doc_phim, doc_tap, doc_tap_tai, js, mo_trang, nhac_dau_giong, nhan_vat, so_tieng, toc_do

import agy_cli
from routes import motion_review, review_text
from routes.abbr_store import _load_abbreviations

RONG, CAO, BUOC = 1080, 1920, .1
# Ngưỡng là của mình (không thấy nguồn chính thức nào), chỉnh theo số người xem thật. Hiện chỉ có video ngắn dọc.
CO_CHU = 44  # px nhỏ nhất đọc được trên điện thoại
NOI = 2.0  # độ tương phản chữ / nền tối thiểu (1 = chìm hẳn, 21 = đen trên trắng)
DOI_HINH, HINH_DUNG = .25, 5.0  # hình «đã khác» khi > 25% số điểm đổi; không được đứng lâu hơn 5 giây
DAI = (61, 180)  # giây; TikTok chỉ trả tiền cho video trên 1 phút, Shorts tối đa 3 phút
DAI_VIDEO_DAI = (61, 3600)  # tap.json ghi "video_dai": true; 1 giờ là mức app xuất được
KHUC = 600  # khung mỗi lần hỏi trang vẽ (1 phút video, vài giây máy chạy)
KHUC_PHIM = 100  # tập 3D mỗi khung soát phải nạp 1 ảnh, khúc ngắn để không quá giờ chờ
LAN_NGHE = 2  # chỉ báo lỗi đọc có ở cả 2 lượt: 1 lượt hay báo nhầm
VOI = 4.2  # tiếng/giây: câu người kể nhanh hơn mức này nghe vội (bản được khen không có câu nào quá)
TIENG_MIEN = {"tui": "tôi"}  # giọng miền Nam: AI nghe đúng tiếng nhưng tự viết thành chữ phổ thông, không phải lỗi giọng
TU_DEM = {"ờ", "ờm", "à", "ừm"}  # tiếng ậm ừ AI hay tự thêm quanh tiếng miền
VOI_TU = 8  # tiếng: câu ngắn hơn thì đọc nhanh vẫn kịp nghe, số đo cũng dao động mạnh
GOI_Y_TOI_DA = 3.6  # «toi_da» khuyên ghi vào tap.json: chừa khoảng cách an toàn dưới VOI

LoiSoat = dict[str, Any]  # {"ma": mã để ghi bo_qua.json, "giay": lúc nào, "gi": lỗi gì}


def _so_chu(s: str) -> int:
    return sum(c.isalnum() for c in s)


# ---------- luật (hàm thuần, chạy được trên GitHub) ----------
def cac_dot(khung: list[dict[str, Any]], ro: float = .5) -> list[dict[str, Any]]:
    """Gom từng khung thành từng đợt chữ hiện: {"s", "tu", "o": [(giây, cỡ, ô chữ, tương phản)]}. Mất quá 0,25 giây rồi hiện lại là đợt mới.
    Cùng 1 chữ hiện 2 chỗ là 2 đợt: mỗi khung nối vào đợt gần chỗ và gần cỡ nhất. Bỏ phụ đề và chữ mờ hơn `ro`."""
    mo: dict[str, list[dict[str, Any]]] = {}
    ra = []
    for k in khung:
        for c in k["chu"]:
            if c["pd"] or c["ro"] < ro or c["co"] < 8:
                continue

            def xa(d: dict[str, Any], c: dict[str, Any] = c) -> float:
                _, co, o, _ = d["o"][-1]
                return abs(co - c["co"]) + sum(abs(o[i] + o[i + 2] - c["o"][i] - c["o"][i + 2]) for i in (0, 1))

            cho = [d for d in mo.get(c["s"], []) if 0 < k["t"] - d["o"][-1][0] <= .25]
            if cho:
                d = min(cho, key=xa)
            else:
                d = {"s": c["s"], "tu": k["t"], "o": []}
                ra.append(d)
                mo.setdefault(c["s"], []).append(d)
            d["o"].append((k["t"], c["co"], c["o"], c["noi"]))
    return ra


def _gio_doc(s: str) -> float:
    return .3 + _so_chu(s) / 15


def _dang_dem(d: dict[str, Any], cac: list[dict[str, Any]]) -> bool:
    """Số đang nhảy (1, 2, 3…): ngay sau đó 1 số khác hiện đúng chỗ này. Chỉ số cuối cùng mới cần đủ giờ đọc."""
    def la_so(s: str) -> bool:
        return any(c.isdigit() for c in s) and not any(c.isalpha() for c in s)

    t, _, o, _ = d["o"][-1]
    return la_so(d["s"]) and any(la_so(x["s"]) and x["s"] != d["s"] and 0 < x["tu"] - t < .25 and all(abs((x["o"][0][2][i] + x["o"][0][2][i + 2]) - (o[i] + o[i + 2])) < 80 for i in (0, 1)) for x in cac)


def _dang_go(d: dict[str, Any], cac: list[dict[str, Any]]) -> bool:
    """Chữ đang được gõ hoặc xóa từng chữ cái (cùng chỗ, chữ này là phần đầu của chữ kia). Còn gõ tiếp hay là phần còn lại lúc xóa thì khỏi
    đòi đủ giờ đọc; câu đủ chữ (kể cả sắp bị xóa) thì tính giờ đọc từ chữ cái đầu tiên, vì người xem đọc theo lúc gõ."""
    def ke(a: dict[str, Any], b: dict[str, Any]) -> bool:  # b hiện ngay sau a, cùng chỗ
        p, q = a["o"][-1][2], b["o"][0][2]
        return 0 < b["tu"] - a["o"][-1][0] < .25 and abs(p[0] - q[0]) < 12 and abs(p[1] - q[1]) < 12 and a["s"] != b["s"]

    if any(ke(d, x) and x["s"].startswith(d["s"]) for x in cac) or any(ke(x, d) and x["s"].startswith(d["s"]) for x in cac):
        return True

    def tu_luc_go(x: dict[str, Any]) -> tuple[bool, bool]:  # (có được gõ dần?, tính từ chữ cái đầu thì đủ giờ đọc?)
        dau = x
        while truoc := next((y for y in cac if ke(y, dau) and dau["s"].startswith(y["s"])), None):
            dau = truoc
        return dau is not x, x["o"][-1][0] - dau["tu"] + BUOC >= _gio_doc(x["s"]) - BUOC / 2 - .001

    if all(tu_luc_go(d)):
        return True
    # hiện lại chỉ để xóa: thôi nếu câu đó trước đấy đã hiện đủ lâu
    return any(ke(d, x) and d["s"].startswith(x["s"]) for x in cac) and any(x["s"] == d["s"] and x["o"][-1][0] < d["tu"] and tu_luc_go(x)[1] for x in cac)


def luat_chu(khung: list[dict[str, Any]]) -> list[LoiSoat]:
    """Chữ quá nhỏ; không đủ giờ để đọc (chỉ tính lúc chữ đã gần đủ to và nằm trọn trong khung)."""
    ra, cac = [], cac_dot(khung)
    for d in cac:
        s, to = d["s"], max(co for _, co, *_ in d["o"])
        if round(to) < CO_CHU and _so_chu(s) >= 2:
            ra.append({"ma": f"nho:{s}", "giay": d["tu"], "gi": f"chữ «{s}» nhỏ {to:.0f}px, cần {CO_CHU}"})
        ro = [(t, o, .08 * (o[2] - o[0])) for t, co, o, _ in d["o"] if co >= .6 * to]
        trong = [t for t, o, le in ro if o[0] >= -le and o[2] <= RONG + le and o[1] >= 0 and o[3] <= CAO]
        thay, can = len(set(trong)) * BUOC, _gio_doc(s)
        if thay < can - BUOC / 2 - .001 and not _dang_dem(d, cac) and not _dang_go(d, cac):  # sai số nửa bước lấy mẫu
            ngoai = len(trong) < len(ro)
            ra.append({"ma": f"{'ngoai' if ngoai else 'ngan'}:{s}", "giay": d["tu"],
                       "gi": f"chữ «{s}» đọc được {thay:.1f} giây, cần {can:.1f}" + (" (bị ra ngoài khung)" if ngoai else "")})
    return ra


def luat_chim(khung: list[dict[str, Any]]) -> list[LoiSoat]:
    """Màu chữ gần giống nền dưới nó: chìm liền 1 giây, hoặc liền 0,5 giây mà lúc rõ cũng không đủ giờ đọc (hiện dần thì không tính)."""
    ra = []
    for d in cac_dot(khung, .02):
        lien = dai = ro = 0
        for *_, noi in d["o"]:
            lien, ro = (lien + 1, ro) if noi < NOI else (0, ro + 1)
            dai = max(dai, lien)
        if dai * BUOC > .95 or dai * BUOC > .45 and ro * BUOC < _gio_doc(d["s"]):
            ra.append({"ma": f"chim:{d['s']}", "giay": d["tu"], "gi": f"chữ «{d['s']}» chìm vào nền {dai * BUOC:.1f} giây"})
    return ra


def dot_lau(t: list[float]) -> list[tuple[float, int]]:
    """(giờ bắt đầu, số lần lấy mẫu) của mọi đợt liền nhau từ 0,3 giây; chạm nhau vài lần rời rạc thì không cộng dồn."""
    dot = [[t[0]]]
    for a, b in zip(t, t[1:]):
        if b - a < 1.5 * BUOC:
            dot[-1].append(b)
        else:
            dot.append([b])
    return [(d[0], len(d)) for d in dot if len(d) >= 3]


def cau_luc(du: dict[str, Any], t: float) -> str:
    """Khóa câu đang đọc (hoặc vừa đọc xong) ở giây t: gắn vào mã lỗi để mã không lệch khi giờ xê dịch."""
    return ([c["k"] for c in du["cau"] if c["tu"] <= t + .1] or [du["cau"][0]["k"]])[-1]


def luat_de(khung: list[dict[str, Any]]) -> list[LoiSoat]:
    """Hai chữ (kể cả phụ đề) đè lên nhau từ 0,3 giây trở lên."""
    lau: dict[tuple[str, str], list[float]] = {}
    for k in khung:
        chu, thay = [c for c in k["chu"] if c["ro"] >= .5 and c["co"] >= 8], set()
        for i, a in enumerate(chu):
            for b in chu[i + 1:]:
                if a["s"] == b["s"] or (a["pd"] and b["pd"]):
                    continue
                p, q = a["o"], b["o"]
                chung = max(0, min(p[2], q[2]) - max(p[0], q[0])) * max(0, min(p[3], q[3]) - max(p[1], q[1]))
                nho = min((o[2] - o[0]) * (o[3] - o[1]) for o in (p, q))
                if nho > 0 and chung > .15 * nho:
                    thay.add((a["s"], "phụ đề" if b["pd"] else b["s"]))
        for cap in thay:
            lau.setdefault(cap, []).append(k["t"])
    return [{"ma": f"de:{a}|{b}", "giay": tu, "gi": f"chữ «{a}» và «{b}» đè nhau {n * BUOC:.1f} giây"} for (a, b), t in lau.items() for tu, n in dot_lau(t)]


def luat_de_mat(khung: list[dict[str, Any]], du: dict[str, Any]) -> list[LoiSoat]:
    """Chữ (kể cả phụ đề) có từ 15% diện tích nằm trên mặt nhân vật 3D, từ 0,3 giây trở lên. Mỗi chỗ 1 lỗi."""
    lau: dict[str, list[float]] = {}
    for k in khung:
        thay = set()
        for c in k["chu"]:
            if c["ro"] < .5 or c["co"] < 8:
                continue
            p = c["o"]
            rong = (p[2] - p[0]) * (p[3] - p[1])
            if rong > 0 and any(max(0, min(p[2], q[2]) - max(p[0], q[0])) * max(0, min(p[3], q[3]) - max(p[1], q[1])) >= .15 * rong for q in k.get("mat", [])):
                thay.add("phụ đề" if c["pd"] else c["s"])
        for s in thay:
            lau.setdefault(s, []).append(k["t"])
    return [{"ma": f"mat:{s}:{cau_luc(du, tu)}", "k": cau_luc(du, tu), "giay": tu, "gi": f"chữ «{s}» đè lên mặt {n * BUOC:.1f} giây"} for s, t in lau.items() for tu, n in dot_lau(t)]


def luat_dung_hinh(doi: list[float], du: dict[str, Any]) -> list[LoiSoat]:
    """Hình gần như không khác quá 5 giây. Mã lỗi theo câu đang đọc để không lệch khi giờ xê dịch."""
    ra = []
    for a, b in zip(doi, [*doi[1:], du["dai"]]):
        if b - a > HINH_DUNG + BUOC / 2:
            ra.append({"ma": f"dung:{cau_luc(du, a)}", "k": cau_luc(du, a), "giay": a, "gi": f"hình ít đổi {b - a:.1f} giây ({a:.1f}–{b:.1f}), tối đa {HINH_DUNG:g}"})
    return ra


def luat_do_dai(du: dict[str, Any], video_dai: bool = False) -> list[LoiSoat]:
    a, b = DAI_VIDEO_DAI if video_dai else DAI
    return [] if a <= du["dai"] <= b else [{"ma": "dai", "giay": du["dai"], "gi": f"video dài {du['dai']:.1f} giây, cần {a}–{b}" + ("" if video_dai else " (bản dài thì ghi \"video_dai\": true trong tap.json)")}]


def luat_voi(du: dict[str, Any], vai: dict[str, Any]) -> list[LoiSoat]:
    """Câu người kể đủ dài mà đọc vội. Câu của nhân vật được miễn."""
    mien, ra = nhan_vat(vai), []
    for c in du["cau"]:
        if c["k"] in mien or so_tieng(c["loi"]) < VOI_TU:
            continue
        v = toc_do(c["loi"], c["den"] - c["tu"])
        if v > VOI + 1e-6:  # đúng ngưỡng thì thôi, không để sai số số lẻ quyết định
            ra.append({"ma": f"voi:{c['k']}", "k": c["k"], "giay": c["tu"],
                       "gi": f"câu {c['k']} đọc vội {v:.2f} tiếng/giây, tối đa {VOI:g} (ghi \"toi_da\": {GOI_Y_TOI_DA:g} trong tap.json rồi chạy lại tieng.py; đã ghi mà vẫn vội thì đọc lại câu)"})
    return ra


def nhip_doc(du: dict[str, Any], vai: dict[str, Any]) -> str:
    """1 dòng chỉ để xem: giọng kể nhanh cỡ nào, nghỉ giữa các câu nhiều hay ít."""
    mien = nhan_vat(vai)
    ke = [c for c in du["cau"] if c["k"] not in mien]
    v = toc_do(" ".join(c["loi"] for c in ke), sum(c["den"] - c["tu"] for c in ke)) if ke else 0
    nghi = sum(max(0, b["tu"] - a["den"]) for a, b in zip(du["cau"], du["cau"][1:]))
    return f"nhịp đọc: trung bình {v:.2f} tiếng/giây (không tính nhân vật) · nghỉ giữa câu {100 * nghi / du['dai']:.0f}% thời lượng"


def luat_tieng_dong(giong: array[int], tron: array[int], hz: int, du: dict[str, Any]) -> list[LoiSoat]:
    """Tiếng động to hơn nửa giọng đọc suốt ≥ 0,12 giây trong lúc đang đọc chữ → chữ đó khó nghe."""
    b, ra = int(hz * .04), []
    for c in du["cau"]:
        for (chu, tu), den in zip(c["chu"], [*(t for _, t in c["chu"][1:]), c["den"]]):
            lien = nhieu = 0
            for i in range(int(tu * hz), min(int(den * hz), len(giong)), b):
                g = giong[i:i + b:4]
                gg, dd = sum(x * x for x in g), sum((y - x) ** 2 for x, y in zip(g, tron[i:i + b:4]))
                lien = lien + 1 if gg > len(g) * 400 ** 2 and dd > .25 * gg else 0
                nhieu = max(nhieu, lien)
            if nhieu >= 3:
                ra.append({"ma": f"dong:{c['k']}:{chu}", "k": c["k"], "giay": tu, "gi": f"tiếng động át chữ «{chu}» trong câu {c['k']} ({nhieu * .04:.2f} giây)"})
    return ra


def luat_nghe(luot: list[list[dict[str, Any]]]) -> list[LoiSoat]:
    """Chỗ nghe khác lời ở MỌI lượt: có chung chữ phải đọc (hoặc cùng 1 tiếng thừa) và gần nhau. Không đòi giống hệt:
    1 lượt nghe sai thêm chữ kế bên thì 2 chỗ sai bị gộp làm 1."""
    def cung_cho(x: dict[str, Any], y: dict[str, Any]) -> bool:
        if not x["want"] or not y["want"]:
            return x["want"] == y["want"] and x["got"] == y["got"] and abs(y["sec"] - x["sec"]) < 1
        return bool(set(x["want"].split()) & set(y["want"].split())) and abs(y["sec"] - x["sec"]) < 1.5

    def tieng_mien(ds: list[dict[str, Any]]) -> bool:
        """AI nghe đúng, chỉ viết «tui» thành «tôi»: lượt nào cũng nghe ra «tôi» và ít nhất 1 lượt khớp cả cụm (có thể thêm tiếng ậm ừ).
        Lượt nào cũng thừa hoặc thiếu chữ khác thì vẫn là lỗi."""
        khop = False
        for x in ds:
            want, got = x["want"].split(), x["got"].split()
            dung = [TIENG_MIEN.get(w, w) for w in want]
            if dung == want or not {TIENG_MIEN[w] for w in want if w in TIENG_MIEN} <= set(got):
                return False
            khop = khop or dung in (got, [w for w in got if w not in TU_DEM])
        return khop

    dau, *con = luot
    ra = []
    for x in dau:
        trung = [next((y for y in kia if cung_cho(x, y)), None) for kia in con]
        if all(trung) and not tieng_mien([x, *trung]):
            got = ", ".join(dict.fromkeys(f"«{y['got']}»" for y in (x, *trung)))
            ra.append({"ma": f"nghe:{x['want']}" if x["want"] else f"nghe:+{x['got']}", "giay": x["sec"],
                       "gi": f"phải là «{x['want']}», AI nghe thành {got}" if x["want"] else f"AI nghe thừa tiếng {got}"})
    return ra


def luat_nhac(noi: Path, du: dict[str, Any], d: dict[str, Any]) -> list[LoiSoat]:
    """Tập có nhạc mà bản tiếng đang dùng không có. Tập cũ trộn nhạc bằng nhap/tieng_nen.py: ghép lại tiếng là mất nhạc."""
    cu = (noi / "nhap" / "tieng_nen.py").is_file() and not d["nhac"] and dau_file((noi / "tron.wav").read_bytes()) == du.get("tron")
    if not cu and len(d["nhac"]) == du.get("nhac", 0):
        return []
    return [{"ma": "thieu-nhac", "giay": 0, "gi": "bản tiếng này chưa có nhạc, " + ("chép nhạc ở nhap/tieng_nen.py thành mục «nhac» của tap.json rồi " if cu else "") + f"chạy lại: tieng.py {noi.name}"}]


def gan_dau(loi: list[LoiSoat], du: dict[str, Any]) -> list[LoiSoat]:
    """Mã lỗi gắn với 1 câu thì kèm dấu của lời câu đó («voi:K1@3f2a»): đổi lời mà giữ mã câu thì dòng bỏ qua cũ hết tác dụng."""
    cau = {c["k"]: c["loi"] for c in du["cau"]}

    def dau(x: LoiSoat) -> str:
        k = x.get("k") or (cau_luc(du, x["giay"]) if x["ma"].startswith("nghe:") else "")
        return f"@{dau_file(cau[k].encode())[:4]}" if k else ""

    return [{**x, "ma": x["ma"] + dau(x)} for x in loi]


def danh_so(loi: list[LoiSoat]) -> list[LoiSoat]:
    """Xếp theo giờ; lỗi trùng mã thì thêm #2, #3… để bỏ qua 1 chỗ cố ý không che mất chỗ sai thật."""
    dem: Counter[str] = Counter()
    ra = []
    for x in sorted(loi, key=lambda x: x["giay"]):
        dem[x["ma"]] += 1
        ra.append({**x, "ma": x["ma"] + (f"#{dem[x['ma']]}" if dem[x["ma"]] > 1 else "")})
    return ra


def bo_qua(loi: list[LoiSoat], bang: Any) -> tuple[list[LoiSoat], list[str]]:
    """Trừ các lỗi cố ý → (lỗi còn lại, ghi chú để in)."""
    if not isinstance(bang, dict) or not all(isinstance(v, str) and len(v.split()) >= 3 for v in bang.values()):
        raise Loi('bo_qua.json phải là {"mã lỗi": "lý do"}, lý do ít nhất 3 chữ')
    if any(k.startswith("chua-nghe") for k in bang):
        raise Loi("bo_qua.json: không được bỏ qua «chua-nghe», phải có AI nghe bản tiếng này rồi mới xuất")
    co = {x["ma"] for x in loi}
    ghi = [f"bỏ qua {k}: {v}" for k, v in bang.items() if k in co] + [f"bo_qua.json thừa: {k}" for k in bang if k not in co]
    return [x for x in loi if x["ma"] not in bang], ghi


# ---------- đo ----------
def do_hinh(noi: Path, du: dict[str, Any]) -> dict[str, Any]:
    with mo_trang(noi, du) as e:
        js(e, (DAY / "soat.js").read_text(encoding="utf-8") + "\n;0")
        khuc_khung = min(KHUC, KHUC_PHIM) if (noi / "canh.json").is_file() else KHUC
        js(e, f"window.SOAT = soatTap({BUOC}, {DOI_HINH}, {khuc_khung}); 0")
        ra: dict[str, Any] = {"khung": [], "doi": []}
        while khuc := js(e, "SOAT.next().then((r) => r.value)"):
            for k, v in json.loads(khuc).items():
                ra[k] += v
        return ra


def nghe(noi: Path, du: dict[str, Any]) -> list[LoiSoat]:
    """Gemini nghe cả bài 2 lượt (0đ). Chỉ nhớ lời đã nghe, còn so với lời phải đọc thì làm lại mỗi lần: thêm từ viết tắt vào
    từ điển hoặc đổi luật là có tác dụng ngay. Chưa nghe được thì là 1 lỗi, không cho qua im lặng."""
    def so(ds: list[str]) -> list[LoiSoat]:
        tu_dien = _load_abbreviations(for_tts=True)
        return luat_nghe([review_text.compare(cues, x, tu_dien, None) for x in ds])

    cues = [(c["tu"], c["den"], c["loi"]) for c in du["cau"]]
    dau = hashlib.sha256((noi / "tron.wav").read_bytes() + json.dumps(cues).encode()).hexdigest()[:16]
    nho = noi / "nghe.json"
    try:
        cu = json.loads(nho.read_text(encoding="utf-8"))
        if cu["dau"] == dau:
            return so(cu["nghe"])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    ket: list[str] = []
    hong: list[str] = []
    if agy := agy_cli.find_agy():
        root = Path(tempfile.mkdtemp(prefix="avs_nghetap_"))
        try:
            cho = [root / str(i) for i in range(LAN_NGHE)]
            for d in cho:  # tạo đủ trước: rào của lượt này phải thấy thư mục của lượt kia
                d.mkdir()
            with ThreadPoolExecutor(LAN_NGHE) as pool:
                for v in [pool.submit(motion_review.hear_audio, agy, noi / "tron.wav", cues, d, du["dai"]) for d in cho]:
                    try:
                        ket.append(v.result()["heard"])
                    except (RuntimeError, OSError, ValueError) as exc:
                        hong.append(str(exc)[:200])
        finally:
            shutil.rmtree(root, ignore_errors=True)
    else:
        hong.append("không thấy Antigravity trên máy")
    if len(ket) < LAN_NGHE:
        return [{"ma": "chua-nghe", "giay": 0, "gi": "AI chưa nghe được bản tiếng này: " + "; ".join(dict.fromkeys(hong))}]
    nho.write_text(json.dumps({"dau": dau, "nghe": ket}, ensure_ascii=False, indent=1), encoding="utf-8")
    return so(ket)


def soat(noi: Path, du: dict[str, Any], chi_tieng: bool = False) -> list[LoiSoat]:
    """Chạy mọi luật, in kết quả → các lỗi còn lại (rỗng = sạch)."""
    d = doc_tap_tai(noi)
    vai = d["vai"]
    with ThreadPoolExecutor(1) as pool:
        tai = pool.submit(nghe, noi, du)
        loi = luat_do_dai(du, d["video_dai"]) + luat_voi(du, vai) + luat_nhac(noi, du, d) + luat_tieng_dong(tieng.doc_wav(noi / "giong.wav"), tieng.doc_wav(noi / "tron.wav"), tieng.HZ, du)
        if not chi_tieng:
            h = do_hinh(noi, du)
            loi += luat_chu(h["khung"]) + luat_chim(h["khung"]) + luat_de(h["khung"]) + luat_de_mat(h["khung"], du) + luat_dung_hinh(h["doi"], du)
        loi += tai.result()
    f = noi / "bo_qua.json"
    try:
        bang = json.loads(f.read_text(encoding="utf-8-sig")) if f.is_file() else {}
    except ValueError as exc:
        raise Loi(f"bo_qua.json hỏng: {exc}") from exc
    con, ghi = bo_qua(danh_so(gan_dau(loi, du)), bang)
    print(f"  · {nhip_doc(du, vai)}")
    if nhac_cu := nhac_dau_giong(noi, du):
        print(f"  · {nhac_cu}")
    if not chi_tieng and (p := doc_phim(noi)) and p["nhap"]:
        print(f"  · đang soát trên khung nháp; muốn xuất thì chạy lại blender.py {noi.name} không có --nhap")
    for x in con:
        print(f"  - giây {x['giay']:.1f}: {x['gi']}   [{x['ma']}]")
    for g in ghi:
        if not (chi_tieng and "thừa" in g):
            print(f"  · {g}")
    print(f"SOAT {noi.name}: " + (f"CÒN {len(con)} LỖI" if con else "SẠCH") + (" (chỉ soát tiếng)" if chi_tieng else ""), flush=True)
    return con


def lam(ds: list[str]) -> int:
    noi, _ = doc_tap(ds[0])
    return 1 if soat(noi, doc_cau(noi), "--chi-tieng" in ds) else 0


if __name__ == "__main__":
    sys.exit(chay(lam, __doc__ or ""))
