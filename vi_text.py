"""Vietnamese text normalization, inline breath-tag handling, and smart sentence chunking."""

from __future__ import annotations

import re
import unicodedata

# Official Gemini 3.8 recommended vocal tags + pause tags (shared by spaced-tag matching and tests).
GEMINI_VOCAL_TAGS: tuple[str, ...] = (
    "argh",
    "breath",
    "heavy breath",
    "exhale",
    "exhales",
    "cackle",
    "cheer",
    "chuckle",
    "chuckles",
    "cough",
    "cry",
    "gasp",
    "giggle",
    "groan",
    "growl",
    "grunt",
    "grr",
    "hiss",
    "laugh",
    "laughs",
    "laughter",
    "moan",
    "pant",
    "pff",
    "phew",
    "scream",
    "shout",
    "shriek",
    "sigh",
    "sighs",
    "sneeze",
    "snicker",
    "snort",
    "sob",
    "throat-clearing",
    "tsk",
    "whimper",
    "whispers",
    "whispering",
    "yawn",
    "pause",
    "short pause",
    "long pause",
)
_KNOWN_TAG_ALT = "|".join(
    r"[ \t]+".join(re.escape(part) for part in tag.split())
    for tag in sorted(GEMINI_VOCAL_TAGS, key=len, reverse=True)
)

# Gemini 3.8 TTS uses English inline tags in angle brackets (<laugh>, <throat-clearing>, <whispering>...).
# Tight tags match any ASCII tag-shaped token (without commas, keeping "a<b, c>d"); tags with spaces next to
# brackets (e.g. "< laugh >") match only GEMINI_VOCAL_TAGS so English comparisons like "giá < max and min > 0" stay intact.
INLINE_TAG_PATTERN = re.compile(
    r"</?[A-Za-z](?:[A-Za-z0-9 .'’\-]{0,78}[A-Za-z0-9.'’\-])?>"
    rf"|<[ \t]*/?(?:{_KNOWN_TAG_ALT})[ \t]*>",
    re.IGNORECASE | re.ASCII,
)

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?;…])\s+")


def _soft_split_long_sentence(sentence: str, max_chars: int) -> list[str]:
    """Split an oversized single sentence at commas or whitespace within max_chars."""
    text = re.sub(r"[ \t]+", " ", sentence).strip()
    if len(text) <= max_chars:
        return [text] if text else []

    parts: list[str] = []
    while len(text) > max_chars:
        window = text[: max_chars + 1]
        cut = window.rfind(", ")
        if cut >= int(max_chars * 0.35):
            cut += 1  # Keep comma attached to the left chunk
        else:
            cut = window.rfind(" ")
        if cut <= 0:
            cut = max_chars
        head = text[:cut].strip()
        if head:
            parts.append(head)
        text = text[cut:].strip()
    if text:
        parts.append(text)
    return parts


def split_vietnamese_chunks(text: str, max_chars: int = 240, pack_paragraphs: bool = False) -> list[str]:
    """Split Vietnamese text into natural speaking chunks <= max_chars without breaking sentences."""
    if not text or not text.strip():
        return []

    limit = max(60, int(max_chars))
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = [re.sub(r"[ \t]+", " ", p).strip() for p in re.split(r"\n+", normalized)]

    chunks: list[str] = []
    for para in paragraphs:
        if not para:
            continue
        if len(para) <= limit:
            chunks.append(para)
            continue

        sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(para) if s.strip()]
        buf = ""
        for sent in sentences:
            if len(sent) > limit:
                if buf:
                    chunks.append(buf)
                    buf = ""
                chunks.extend(_soft_split_long_sentence(sent, limit))
                continue

            candidate = f"{buf} {sent}".strip() if buf else sent
            if len(candidate) <= limit:
                buf = candidate
            else:
                if buf:
                    chunks.append(buf)
                buf = sent
        if buf:
            chunks.append(buf)

    cleaned = [c for c in chunks if c]
    if not pack_paragraphs or len(cleaned) <= 1:
        return cleaned

    packed: list[str] = []
    buf = ""
    for part in cleaned:
        if not buf:
            buf = part
        elif len(buf) + 2 + len(part) <= limit:
            buf = f"{buf}\n\n{part}"
        else:
            packed.append(buf)
            buf = part
    if buf:
        packed.append(buf)
    return packed


DEFAULT_VI_ABBREVIATIONS: dict[str, str] = {
    "TP.HCM": "Thành phố Hồ Chí Minh",
    "TPHCM": "Thành phố Hồ Chí Minh",
    "TP.": "thành phố",
    "VNĐ": "Việt Nam đồng",
    "VND": "Việt Nam đồng",
    "USD": "đô la Mỹ",
    "VN": "Việt Nam",
    "AI": "ây ai",
    "CEO": "xê i ô",
    "MXH": "mạng xã hội",
    "SĐT": "số điện thoại",
    "CCCD": "căn cước công dân",
    "BHXH": "bảo hiểm xã hội",
    "CLB": "câu lạc bộ",
    "BĐS": "bất động sản",
    "TNHH": "trách nhiệm hữu hạn",
    "UBND": "ủy ban nhân dân",
    "HĐND": "hội đồng nhân dân",
    "ĐH": "đại học",
    "THPT": "trung học phổ thông",
    "GDP": "gi đi pi",
    "KPI": "kây pi ai",
    "ChatGPT": "chát gi pi ti",
    "YouTube": "diu túp",
    "TikTok": "tích tóc",
    "Wi-Fi": "oai phai",
    "RAM": "ram",
    "CPU": "xê pê u",
    "PDF": "pê đê ép",
}

_TAG_PROTECT_RE = INLINE_TAG_PATTERN
_VI_DIGITS = ("không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín")
_VI_SCALES = ("", "nghìn", "triệu", "tỷ", "nghìn tỷ", "triệu tỷ")

_NUM_PAT = r"(?:\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)"
_UNIT_ALT = r"(?:triệu|vnđ|vnd|usd|km|kg|tr|tỷ|tỉ|k|đ|°c|%)"
_UNIT_WORDS: dict[str, str] = {
    "%": "phần trăm",
    "°c": "độ xê",
    "vnđ": "đồng",
    "vnd": "đồng",
    "đ": "đồng",
    "usd": "đô la Mỹ",
    "triệu": "triệu",
    "tr": "triệu",
    "tỷ": "tỷ",
    "tỉ": "tỷ",
    "k": "nghìn",
    "km": "ki lô mét",
    "kg": "ki lô gam",
}

_MONEY_UNITS = {"k", "đ", "tr"}  # sau số luôn là tiền: ghi "K = ca" để đọc «vitamin K» không được đổi «50K»

# Chỗ đã khóa giữ bằng 1 ký tự dùng riêng của Unicode (không phải chữ, không phải số nên luật khác không đụng tới):
# thẻ cảm xúc từ F0000, từ của từ điển riêng từ 100000.
_LOCK_TAG, _LOCK_WORD = 0xF0000, 0x100000
_LOCK_RE = re.compile(r"[\U000F0000-\U0010FFFF]")
_NUMBER_KEY_RE = re.compile(r"[\d.,]+\s*%?")
_NUMBER_GOES_ON_RE = re.compile(rf"\s*{_UNIT_ALT}(?!\w)|\s*[-–]\s*\d", re.IGNORECASE)

_DATE_DMY_RE = re.compile(r"(?:(?<!\w)ngày\s+)?(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?!\d)", re.IGNORECASE)
_DATE_NGAY_DM_RE = re.compile(r"(?<!\w)ngày\s+(\d{1,2})/(\d{1,2})(?!\d)", re.IGNORECASE)
_RATIO_24_7_RE = re.compile(r"(?<!\d)24/7(?!\d)")
_DATE_DM_RE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})(?!\d)")
_TIME_HM_H_RE = re.compile(r"(?<!\d)(\d{1,2})[hH](\d{2})(?!\d)")
_TIME_H_RE = re.compile(r"(?<!\d)(\d{1,2})[hH](?!\w)")
_TIME_COLON_RE = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")
_DOLLAR_RE = re.compile(rf"(?<!\w)\$({_NUM_PAT})(?:\s*USD)?(?!\w)", re.IGNORECASE)
# Đơn vị ghi ở cả 2 đầu khoảng (10%-20%, 500k-1tr) cũng là khoảng, không phải số âm.
_RANGE_UNIT_RE = re.compile(
    rf"(?<!\w)(-?{_NUM_PAT})(?:\s*({_UNIT_ALT}))?\s*[-–]\s*((?:(?<=\s)-)?{_NUM_PAT})\s*({_UNIT_ALT})(?!\w)", re.IGNORECASE
)
_TIEN = {"nghìn", "triệu", "tỷ", "đồng"}  # «500k-1tr» là khoảng, «5kg - 200k» là 2 món riêng

# «9/10», «16:10» mặc định là ngày, giờ («2/3» vốn giữ nguyên chữ). Chỉ đọc phân số, tỉ lệ khi chữ đứng trước hoặc danh từ đứng sau nói rõ.
_RATIO_BEFORE_RE = re.compile(
    r"(?<!\w)((?:đạt(?:\s+mức)?|(?:tỉ|tỷ)\s+(?:lệ|số)|khung(?:\s+hình)?)(?:\s+là)?:?\s+)"
    r"(\d{1,2})([/:])(\d{1,2})(?![\d/:]|\s*[-–]\s*\d)",
    re.IGNORECASE,
)
_ASPECTS = {"16:9", "9:16", "16:10", "4:3", "3:4", "21:9", "1:1", "3:2", "2:3", "4:5", "5:4"}  # «khung 19:30» vẫn là giờ
_PART_NOUNS = r"người\s+dân|dân\s+số|diện\s+tích|số\s+người|tổng\s+số|quãng\s+đường|thời\s+gian|thu\s+nhập|giá\s+trị"
_COUNT_NOUNS = (
    r"người(?!\s+(?:ta|người|lao\s+động))|điểm(?!\s+(?:bắn|bán|đến|hẹn|cầu|thi|vui|du|tiêm|chốt|nóng|danh))"
    r"|câu(?!\s+(?:chuyện|đối|lạc))|phiếu|trường\s+hợp"
)
_RATIO_NOUN_RE = re.compile(  # ngày viết «09/10» (có số 0) không bao giờ tính là phân số
    rf"(?<![\d/.,])([1-9]\d?)/([1-9]\d?)(?=\s+(?:(?P<part>{_PART_NOUNS})|{_COUNT_NOUNS})(?!\w))", re.IGNORECASE
)
_DATE_WORD_BEFORE_RE = re.compile(
    r"(?<!\w)(?:ngày|hôm|sáng|trưa|chiều|tối|đêm|mùng|mồng|dịp|lễ|tết|nay|qua|mai|vào|kỷ\s+niệm|kỉ\s+niệm|đầu|cuối"
    r"|hạn|trước|sau|từ|(?<!có )(?<!lên )(?:đến|tới)|thứ\s+\w+|chủ\s+nhật)\s*:?\s*$"
    r"|(?<!\w)(?:thứ\s+(?:hai|ba|tư|năm|sáu|bảy|[2-7])|chủ\s+nhật)\s*[,(]\s*$",
    re.IGNORECASE,
)
_RANGE_COUNT_RE = re.compile(
    rf"(?<!\w)({_NUM_PAT})\s*[-–]\s*({_NUM_PAT})\s+(giây|phút|giờ|ngày|tuần|tháng|năm|lần|người|tuổi|bước|điểm|sao)(?!\w)",
    re.IGNORECASE,
)
_SINGLE_UNIT_RE = re.compile(rf"(?<![\w\U00100000-\U0010FFFF])([+-]?{_NUM_PAT})\s*({_UNIT_ALT})(?!\w)", re.IGNORECASE)
_THOUSANDS_ONLY_RE = re.compile(r"(?<!\d)(\d{1,3}(?:\.\d{3})+)(?!\d|[,.]\d)")
_THOUSANDS_DEC_RE = re.compile(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+,\d+)(?!\w|[.,]\d)")
_STANDALONE_COMMA_DEC_RE = re.compile(r"(?<!\w)(\d+,\d+)(?!\w)")


def _read_three_digits(num: int, full_hundreds: bool) -> str:
    h = num // 100
    t = (num % 100) // 10
    u = num % 10
    parts: list[str] = []
    if h > 0 or full_hundreds:
        parts.append(f"{_VI_DIGITS[h]} trăm")
        if t == 0 and u > 0:
            parts.append("linh")
    if t == 1:
        parts.append("mười")
        if u == 5:
            parts.append("lăm")
        elif u > 0:
            parts.append(_VI_DIGITS[u])
    elif t >= 2:
        parts.append(f"{_VI_DIGITS[t]} mươi")
        if u == 1:
            parts.append("mốt")
        elif u == 5:
            parts.append("lăm")
        elif u > 0:
            parts.append(_VI_DIGITS[u])
    elif u > 0:
        parts.append(_VI_DIGITS[u])
    return " ".join(parts)


def _int_to_vi_words(n: int) -> str:
    """Convert an integer into standard Vietnamese spoken words."""
    if n == 0:
        return "không"
    if n < 0:
        return f"âm {_int_to_vi_words(-n)}"
    groups: list[int] = []
    val = n
    while val > 0:
        groups.append(val % 1000)
        val //= 1000
    parts: list[str] = []
    top_idx = len(groups) - 1
    for idx in range(top_idx, -1, -1):
        grp = groups[idx]
        if grp == 0:
            continue
        chunk = _read_three_digits(grp, full_hundreds=(idx < top_idx))
        scale = _VI_SCALES[idx] if idx < len(_VI_SCALES) else ""
        parts.append(f"{chunk} {scale}".strip())
    return " ".join(parts)


def _parse_vn_number_to_words(raw: str) -> str:
    """Convert Vietnamese formatted numbers (thousands dots or decimal commas/dots) to words."""
    s = raw.strip()
    prefix = ""
    if s.startswith("-"):
        prefix = "âm "
        s = s[1:]
    elif s.startswith("+"):
        prefix = "cộng "
        s = s[1:]

    def _dec_words(dec: str) -> str:
        if dec.startswith("0") or len(dec) > 3:
            return " ".join(_VI_DIGITS[int(ch)] for ch in dec)
        return _int_to_vi_words(int(dec))

    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):
        return prefix + _int_to_vi_words(int(s.replace(".", "")))
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+,\d+", s):
        int_part, dec_part = s.split(",", 1)
        return f"{prefix}{_int_to_vi_words(int(int_part.replace('.', '')))} phẩy {_dec_words(dec_part)}"
    m_dec = re.fullmatch(r"(\d+)[,.](\d+)", s)
    if m_dec:
        return f"{prefix}{_int_to_vi_words(int(m_dec.group(1)))} phẩy {_dec_words(m_dec.group(2))}"
    if re.fullmatch(r"\d+", s):
        return prefix + _int_to_vi_words(int(s))
    return raw


def _part_of_longer_number(key: str, text: str, start: int, end: int) -> bool:
    """Khóa có chữ số tìm thấy trong text có đang là một mẩu của số, ngày, khoảng dài hơn không (4K trong «2,4K»)."""
    before, after = text[:start][-4:], text[end:]
    if key[0].isdigit() and re.search(r"\d[.,/:\-–]$", before):
        return True
    if key[-1].isdigit() and re.match(r"[.,/:\-–]\d" if key[0].isdigit() else r"[.,]\d", after):
        return True
    if not _NUMBER_KEY_RE.fullmatch(key):
        return False
    # Khóa chỉ là con số: đi với đơn vị, khoảng, tiền hay dấu âm thì để bước đọc số lo.
    return bool(_NUMBER_GOES_ON_RE.match(after) or re.search(r"\d\s*[-–]\s*$|\$$|(?<!\w)[+-]$", before))


def normalize_vietnamese_for_tts(text: str, abbreviations: dict[str, str] | None = None) -> str:
    """Normalize Vietnamese scripts for TTS while preserving Gemini inline vocal tags.

    abbreviations = từ điển riêng của người dùng: khóa có chữ số (4K, 24/7) đổi trước bước đọc số (trừ khi chỉ là
    một mẩu của số dài hơn), khóa là đơn vị (kg) thay cách đọc đơn vị, khóa còn lại đổi ở cuối cùng viết tắt mặc định."""
    if not text:
        return ""

    user = {str(k): str(v) for k, v in (abbreviations or {}).items() if k and v is not None}

    def _unit(name: str) -> str:
        word = _UNIT_WORDS[name.lower()]
        return word if name.lower() in _MONEY_UNITS else user.get(name) or word

    out = text.lstrip("\ufeff")
    out = _LOCK_RE.sub("", unicodedata.normalize("NFC", out))
    out = out.replace("\r\n", "\n").replace("\r", "\n")
    out = re.sub(r"\*\*([^\n*]+)\*\*", r"\1", out)
    out = re.sub(r"__([^\n_]+)__", r"\1", out)
    out = re.sub(r"(?m)^[ \t]*#{1,6}[ \t]+", "", out)
    out = re.sub(r"(?m)^[ \t]*[-•*][ \t]+", "", out)

    locked_tags: list[str] = []

    def _lock_tag(match: re.Match[str]) -> str:
        locked_tags.append(match.group(0))
        return chr(_LOCK_TAG + len(locked_tags) - 1)

    out = _TAG_PROTECT_RE.sub(_lock_tag, out)

    def _repl_dmy(m: re.Match[str]) -> str:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= d <= 31 and 1 <= mo <= 12:
            return f"ngày {_int_to_vi_words(d)} tháng {_int_to_vi_words(mo)} năm {_int_to_vi_words(y)}"
        return m.group(0)

    def _repl_ngay_dm(m: re.Match[str]) -> str:
        d, mo = int(m.group(1)), int(m.group(2))
        if 1 <= d <= 31 and 1 <= mo <= 12:
            return f"ngày {_int_to_vi_words(d)} tháng {_int_to_vi_words(mo)}"
        return m.group(0)

    def _date_like(d_str: str, m_str: str) -> bool:
        """«d/m» đủ rõ để đọc thành ngày: 2/3 thì không (giữ nguyên chữ), 9/10, 02/09 thì có."""
        d, mo = int(d_str), int(m_str)
        return 1 <= d <= 31 and 1 <= mo <= 12 and (d >= 10 or mo >= 10 or len(d_str) == 2 or len(m_str) == 2)

    def _repl_dm(m: re.Match[str]) -> str:
        d_str, m_str = m.group(1), m.group(2)
        d, mo = int(d_str), int(m_str)
        if _date_like(d_str, m_str):
            return f"ngày {_int_to_vi_words(d)} tháng {_int_to_vi_words(mo)}"
        return m.group(0)

    def _repl_ratio_before(m: re.Match[str]) -> str:
        lead, a, sep, b = m.groups()
        if sep == "/" and not _date_like(a, b):
            return m.group(0)
        if sep == ":":  # chỉ đổi chỗ đằng nào cũng bị đọc thành giờ (phút đủ 2 số); «đạt 9:30», «khung 19:30» là giờ
            word = lead.lower()
            if len(b) != 2 or word.startswith("đạt") or (word.startswith("khung") and f"{a}:{b}" not in _ASPECTS):
                return m.group(0)
        return f"{lead}{_int_to_vi_words(int(a))} trên {_int_to_vi_words(int(b))}"

    def _repl_ratio_noun(m: re.Match[str]) -> str:
        a, b = int(m.group(1)), int(m.group(2))
        if a > b or not _date_like(m.group(1), m.group(2)) or _DATE_WORD_BEFORE_RE.search(m.string[max(0, m.start() - 20):m.start()]):
            return m.group(0)
        if m.group("part"):
            return f"{_int_to_vi_words(a)} phần {_int_to_vi_words(b)}"
        return f"{_int_to_vi_words(a)} trên {_int_to_vi_words(b)}"

    def _repl_range_unit(m: re.Match[str]) -> str:
        first = _parse_vn_number_to_words(m.group(1))
        if m.group(2) and _unit(m.group(2)) != _unit(m.group(4)):
            if not {_UNIT_WORDS[m.group(2).lower()], _UNIT_WORDS[m.group(4).lower()]} <= _TIEN:
                return m.group(0)
            first += f" {_unit(m.group(2))}"
        return f"{first} đến {_parse_vn_number_to_words(m.group(3))} {_unit(m.group(4))}"

    def _repl_time_hm(m: re.Match[str]) -> str:
        h, mi = int(m.group(1)), int(m.group(2))
        if 0 <= h <= 23 and 0 <= mi <= 59:
            return f"{_int_to_vi_words(h)} giờ" + (f" {_int_to_vi_words(mi)} phút" if mi > 0 else "")
        return m.group(0)

    def _repl_time_h(m: re.Match[str]) -> str:
        h = int(m.group(1))
        return f"{_int_to_vi_words(h)} giờ" if 0 <= h <= 23 else m.group(0)

    # Khóa lại như thẻ để bước đọc số không sửa đè cách đọc người dùng ghi.
    def _lock_word(m: re.Match[str]) -> str:
        key = m.group(0)
        if _part_of_longer_number(key, m.string, m.start(), m.end()):
            return key
        return chr(_LOCK_WORD + digit_keys.index(key))

    digit_keys = sorted((k for k in user if re.search(r"\d", k)), key=len, reverse=True)
    if digit_keys:
        out = re.sub(
            r"(?<!\w)(?:" + "|".join(re.escape(k) for k in digit_keys) + r")(?!\w)",
            _lock_word,
            out,
        )

    out = _DATE_DMY_RE.sub(_repl_dmy, out)
    out = _DATE_NGAY_DM_RE.sub(_repl_ngay_dm, out)
    out = _RATIO_24_7_RE.sub("hai mươi bốn trên bảy", out)
    out = _RATIO_BEFORE_RE.sub(_repl_ratio_before, out)
    out = _RATIO_NOUN_RE.sub(_repl_ratio_noun, out)
    out = _DATE_DM_RE.sub(_repl_dm, out)
    out = _TIME_HM_H_RE.sub(_repl_time_hm, out)
    out = _TIME_H_RE.sub(_repl_time_h, out)
    out = _TIME_COLON_RE.sub(_repl_time_hm, out)

    out = _DOLLAR_RE.sub(lambda m: f"{_parse_vn_number_to_words(m.group(1))} đô la Mỹ", out)
    out = _RANGE_UNIT_RE.sub(_repl_range_unit, out)
    out = _RANGE_COUNT_RE.sub(
        lambda m: f"{_parse_vn_number_to_words(m.group(1))} đến {_parse_vn_number_to_words(m.group(2))} {m.group(3)}",
        out,
    )
    out = _SINGLE_UNIT_RE.sub(
        lambda m: f"{_parse_vn_number_to_words(m.group(1))} {_unit(m.group(2))}",
        out,
    )
    out = _THOUSANDS_DEC_RE.sub(lambda m: _parse_vn_number_to_words(m.group(1)), out)
    out = _THOUSANDS_ONLY_RE.sub(lambda m: _parse_vn_number_to_words(m.group(1)), out)
    out = _STANDALONE_COMMA_DEC_RE.sub(lambda m: _parse_vn_number_to_words(m.group(1)), out)

    abbr_map = {**DEFAULT_VI_ABBREVIATIONS, **{k: v for k, v in user.items() if k not in digit_keys}}
    if abbr_map:
        abbr_keys = sorted(abbr_map.keys(), key=len, reverse=True)
        abbr_re = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(k) for k in abbr_keys) + r")(?!\w)")
        out = abbr_re.sub(lambda m: abbr_map[m.group(0)], out)

    out = re.sub(r"[ \t]+[—–][ \t]+", ", ", out)
    out = re.sub(r"(?<!\.)\.\.(?!\.)", "...", out)
    out = re.sub(r"[ \t]+([,.;!?…])", r"\1", out)
    out = re.sub(r"\.,", ".", out)
    out = re.sub(r",\s*\.", ".", out)
    out = re.sub(r"(?:,\s*){2,}", ", ", out)
    out = re.sub(r"(?:;\s*){2,}", "; ", out)
    out = re.sub(r"([,;!?])([^\s,.;!?…\)\"'\”])", r"\1 \2", out)

    def _unlock(m: re.Match[str]) -> str:
        code = ord(m.group(0))
        return user[digit_keys[code - _LOCK_WORD]] if code >= _LOCK_WORD else locked_tags[code - _LOCK_TAG]

    out = _LOCK_RE.sub(_unlock, out)
    if locked_tags:
        out = re.sub(r"(,\s*)(<[^>]+>)\s*,", r"\1\2 ", out)

    out = re.sub(r",\s*([.!?…])", r"\1", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"[ \t]+\n", "\n", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()
