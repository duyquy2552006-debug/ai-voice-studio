"""Phần tính của «AI chấm» (hàm thuần): đọc .srt, so lời nghe được với lời phải đọc, kiểm JSON của AI.

Máy so chữ chứ không hỏi AI «có đọc sai không»: AI chép lời rất đúng, nhưng tự đánh giá giọng thì không tin được (đo 25/12/2026).
"""

from __future__ import annotations

import difflib
import json
import re
import unicodedata
from typing import Any

import vi_text


MAX_DIFFS, MAX_ISSUES, MAX_TEXT = 30, 5, 400
STILL_MIN = 5  # giây: ngắn hơn thì không tính là đứng hình (khớp câu dặn trong motion_review.py)
SCORES = ("minh_hoa", "bo_cuc", "de_doc", "nhip", "khop_tieng")
# Cùng một tiếng, hai cách nói/viết đều đúng.
# Không gộp «lăm» với «năm»: «hai mươi năm» (20 năm) khác «hai mươi lăm» (25).
_SAME = {"ngàn": "nghìn", "nhăm": "lăm", "tư": "bốn", "mốt": "một", "linh": "lẻ"}
_DIGITS = set(vi_text._VI_DIGITS[1:])
_ONES = (_DIGITS - {"năm"}) | {"lăm"}  # chữ số hàng đơn vị sau «mươi»; «năm» ở đó là năm tháng
_TONES = "\u0300\u0301\u0303\u0309\u0323"
_PHONE_RE = re.compile(r"(?<![\d.,-])(?!\d\d[ .-]\d{1,2}[ .-]\d{4}(?!\d))0\d(?:[ .-]?\d){8,9}(?![\d.,-]*\d)")
# Chữ nối giữa hai số mà vi_text để nguyên dấu («5-10», «5 - 3 = 2», «24/7»): đọc thêm ra là đúng.
_LINKS = {"đến", "tới", "trừ", "bằng", "phần", "trên"}
_NUMBER_WORDS = {_v for _v in vi_text._VI_DIGITS} | {"mười", "mươi", "mốt", "lăm", "tư", "trăm", "nghìn", "triệu", "tỷ"}
_CUE_RE = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d{3})\s*-->\s*(\d+):(\d\d):(\d\d)[,.](\d{3})")


def parse_srt(text: str) -> list[tuple[float, float, str]]:
    """[(giây đầu, giây cuối, lời)]"""
    cues = []
    for block in re.split(r"\n\s*\n", text.lstrip("\ufeff").replace("\r\n", "\n")):
        m = _CUE_RE.search(block)
        said = " ".join(block[m.end():].split()) if m else ""
        if m and said:
            v = [int(x) for x in m.groups()]
            cues.append((v[0] * 3600 + v[1] * 60 + v[2] + v[3] / 1000, v[4] * 3600 + v[5] * 60 + v[6] + v[7] / 1000, said))
    return cues


def words(text: str, abbreviations: dict[str, str] | None = None, gaps: bool = False) -> list[str]:
    """Lời → từng tiếng như lúc đọc lên. vi_text để nguyên vài số («50/30/20», «1 năm»): ở đây đổi nốt ra chữ.
    gaps: chèn «|» vào dấu nối giữa hai số («20-30»), để không dính thành «hai (mươi) ba»."""
    text = _PHONE_RE.sub(lambda m: " ".join(re.sub(r"\D", "", m.group())), text)  # số điện thoại đọc từng số
    plain = vi_text.normalize_vietnamese_for_tts(vi_text.INLINE_TAG_PATTERN.sub(" ", text), abbreviations=abbreviations)
    if gaps:
        plain = re.sub(r"(?<=\d)\s*[-–/]\s*(?=\d)", " | ", plain)
    out: list[str] = []
    for w in re.findall(r"\||\d+|[^\W\d_]+", vi_text.INLINE_TAG_PATTERN.sub(" ", plain).lower()):
        if not w.isdecimal():
            out.append(w)
        elif len(w) > 12 or (len(w) > 1 and w[0] == "0"):
            out += [vi_text._VI_DIGITS[int(c)] for c in w]
        else:
            out += vi_text._int_to_vi_words(int(w)).split()
    return out


def _key(word: str) -> str:
    """Khóa so sánh: hòa = hoà, kỹ = kĩ, ngàn = nghìn."""
    parts = unicodedata.normalize("NFD", _SAME.get(word, word))
    tone = "".join(c for c in parts if c in _TONES)
    base = unicodedata.normalize("NFC", "".join(c for c in parts if c not in _TONES))
    return re.sub(r"^([^aeiouyăâêôơư]+)y$", r"\1i", base) + tone


def _fold(items: list[tuple[str, float]]) -> list[tuple[str, float, str]]:
    """→ [(tiếng để so, giây, chữ để hiện)]. «hai mươi bảy» và «hai bảy» là một: chữ «mươi» đứng giữa hai chữ số chỉ còn để hiện."""
    out: list[tuple[str, float, str]] = []
    for i, (word, sec) in enumerate(items):
        if word == "|":
            continue
        after = items[i + 1][0] if i + 1 < len(items) else ""
        if word == "mươi" and i and items[i - 1][0] in _DIGITS and _SAME.get(after, after) in _ONES:
            out[-1] = (*out[-1][:2], out[-1][2] + " mươi")
        else:
            out.append((_key(word), sec, word))
    return out


Cue = tuple[float, float, str]


def _sentences(cues: list[Cue]) -> list[list[Cue]]:
    """Gộp các câu phụ đề tới hết câu nói: «đúng 5» + «kg, giá 30» phải đổi số cùng nhau như lúc máy đọc."""
    groups: list[list[Cue]] = []
    for cue in cues:
        if groups and not re.search(r"[.!?…:;][\"'»”)]*$", groups[-1][-1][2]):
            groups[-1].append(cue)
        else:
            groups.append([cue])
    return groups


def _timed(group: list[Cue], abbreviations: dict[str, str] | None, gaps: bool) -> list[tuple[str, float]]:
    """Từng tiếng của 1 câu nói kèm giây ước tính, chia theo số tiếng của mỗi câu phụ đề."""
    whole = words(" ".join(c[2] for c in group), abbreviations, gaps)
    sizes = [max(1, len(words(c[2], abbreviations))) for c in group]
    out = []
    for i, w in enumerate(whole):
        at, k = i * sum(sizes) / len(whole), 0
        while k < len(group) - 1 and at >= sizes[k]:
            at -= sizes[k]
            k += 1
        out.append((w, group[k][0] + (group[k][1] - group[k][0]) * at / sizes[k]))
    return out


def compare(cues: list[tuple[float, float, str]], heard: str, abbreviations: dict[str, str] | None = None, limit: int | None = MAX_DIFFS) -> list[dict[str, Any]]:
    """Chỗ nghe được khác lời phải đọc: [{sec, want, got, before}], want/got rỗng = thừa chữ/mất chữ.
    limit = số chỗ nhiều nhất để hiện cho người xem; None = lấy hết, khi máy còn đối chiếu nhiều lượt nghe."""
    # Chỗ ngắt giữa 2 câu phụ đề có thể nằm giữa 1 số («đúng 5» + «kg») hoặc giữa 2 ý («nhóm 2» + «K và D»), .srt không ghi rõ.
    # «20-30» cũng có 2 cách đọc đúng: có và không có chữ «đến». Thử mọi cách, lấy cách khớp với lời nghe được nhất.
    ways = [_diff(groups, heard, abbreviations, gaps) for groups in (_sentences(cues), [[c] for c in cues]) for gaps in (False, True)]
    return min(ways, key=len)[:limit]


def _diff(groups: list[list[Cue]], heard: str, abbreviations: dict[str, str] | None, gaps: bool) -> list[dict[str, Any]]:
    timed = [item for group in groups for item in _timed(group, abbreviations, gaps)]
    want, got = _fold(timed), _fold([(w, 0.0) for w in words(heard, abbreviations)])
    ops: list[list[int]] = []
    for op, i, j, k, m in difflib.SequenceMatcher(None, [w[0] for w in want], [w[0] for w in got], autojunk=False).get_opcodes():
        if op == "equal" or (op == "insert" and 0 < i < len(want) and {w[2] for w in got[k:m]} <= _LINKS
                             and want[i - 1][2].split()[-1] in _NUMBER_WORDS and want[i][2].split()[0] in _NUMBER_WORDS):
            continue
        if ops and i - ops[-1][1] <= 1:   # cách nhau 1 tiếng: cùng một chỗ sai
            ops[-1][1], ops[-1][3] = j, m
        else:
            ops.append([i, j, k, m])
    show = lambda part: _cut(" ".join(w[2] for w in part))  # noqa: E731
    return [{"sec": round(want[min(i, len(want) - 1)][1], 1) if want else 0.0, "want": show(want[i:j]), "got": show(got[k:m]),
             "before": show(want[max(0, i - 3):i])} for i, j, k, m in ops]


def _cut(value: Any) -> str:
    text = " ".join(str(value).split()) if isinstance(value, (str, int, float)) else ""
    return text if len(text) <= MAX_TEXT else text[:MAX_TEXT] + "…"


def read_json(answer: str) -> dict[str, Any]:
    """JSON trong câu trả lời (có thể bọc ``` hoặc kèm lời chào). Hỏng → ValueError."""
    start, end = answer.find("{"), answer.rfind("}")
    data = json.loads(answer[start:end + 1]) if 0 <= start < end else None
    if not isinstance(data, dict):
        raise ValueError("không có JSON")
    return data


def heard_text(data: dict[str, Any]) -> str:
    lines = data.get("cau")
    said = [_line(x) for x in lines] if isinstance(lines, list) else []
    return "\n".join(s for s in said if s)


def _line(item: Any) -> str:
    chu = item.get("chu") if isinstance(item, dict) else item
    return chu.strip() if isinstance(chu, str) else ""


def clean_view(data: dict[str, Any], seconds: float) -> dict[str, Any]:
    """Phần chấm hình: chỉ giữ điểm 1–5 và nhiều nhất 5 lỗi có chữ. Không còn gì dùng được → ValueError."""
    raw = data.get("hinh") if isinstance(data.get("hinh"), dict) else {}
    scores = {k: raw[k] for k in SCORES if type(raw.get(k)) is int and 1 <= raw[k] <= 5}
    issues = []
    for item in data.get("loi") if isinstance(data.get("loi"), list) else []:
        if not isinstance(item, dict) or not _cut(item.get("gi")):
            continue
        sec = item.get("giay")
        ok = type(sec) in (int, float) and 0 <= sec <= seconds
        issues.append({"sec": sec if ok else None, "heavy": item.get("muc") == "nặng", "what": _cut(item.get("gi")), "fix": _cut(item.get("sua"))})
    if not scores and not issues:
        raise ValueError("không có điểm hay lỗi nào")
    luat = _clean_luat(data.get("luat"), seconds)
    return {"scores": scores, "issues": issues[:MAX_ISSUES], **({"luat": luat} if luat else {})}


def _clean_luat(raw: Any, seconds: float) -> dict[str, Any]:
    """2 câu về luật kiếm tiền: {advice: [{sec, what}], still: [{from, to}]}. Danh sách rỗng = AI không thấy.
    Câu nào AI không trả lời hoặc trả lời hỏng hết thì không có khóa đó, để trang không báo nhầm là «không thấy»."""
    raw = raw if isinstance(raw, dict) else {}
    in_video = lambda v: type(v) in (int, float) and 0 <= v <= seconds + 1  # noqa: E731  AI hay làm tròn giây cuối lên
    out: dict[str, Any] = {}
    if isinstance(khuyen := raw.get("khuyen"), list):
        good = [{"sec": x["giay"] if in_video(x.get("giay")) else None, "what": _cut(x.get("cau"))} for x in khuyen if isinstance(x, dict) and _cut(x.get("cau"))]
        if good or not khuyen:
            out["advice"] = good[:MAX_ISSUES]
    if isinstance(dung := raw.get("dung_hinh"), list):
        ro = [{"from": x["tu"], "to": x["den"]} for x in dung
              if isinstance(x, dict) and in_video(x.get("tu")) and in_video(x.get("den")) and x["tu"] < x["den"]]
        lau = [x for x in ro if x["to"] - x["from"] >= STILL_MIN]  # AI hay kể cả đoạn ngắn: lọc trước rồi mới cắt bớt
        if lau or len(ro) == len(dung):  # còn mục đọc không ra thì không được nói «không thấy»
            out["still"] = lau[:MAX_ISSUES]
    return out
