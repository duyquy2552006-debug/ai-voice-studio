"""Mã lỗi của máy soát và bo_qua.json: gắn câu, gắn dấu lời, đánh số lỗi trùng, trừ lỗi cố ý. soat.py gọi."""

from __future__ import annotations

from collections import Counter
from typing import Any

from chung import Loi, dau_file

LoiSoat = dict[str, Any]  # {"ma": mã để ghi bo_qua.json, "giay": lúc nào, "gi": lỗi gì, "k": khóa câu nếu lỗi gắn với 1 câu}


def cau_luc(du: dict[str, Any], t: float) -> str:
    """Khóa câu đang đọc (hoặc vừa đọc xong) ở giây t: gắn vào mã lỗi để mã không lệch khi giờ xê dịch."""
    return ([c["k"] for c in du["cau"] if c["tu"] <= t + .1] or [du["cau"][0]["k"]])[-1]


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
