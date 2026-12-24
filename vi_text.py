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

# Tags that mark a breathing pause become punctuation so edge-tts/F5 still pause naturally.
_PAUSE_SHORT_RE = re.compile(r"<\s*(?:short pause|pause|heavy breath|breath|exhales?)\s*>", re.IGNORECASE)
_PAUSE_LONG_RE = re.compile(r"<\s*long pause\s*>", re.IGNORECASE)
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


def _strip_tags_with_pauses(text: str, long_pause: str) -> str:
    """Replace inline tags with pauses and drop redundant pauses around line starts or punctuation."""
    out = _PAUSE_LONG_RE.sub("\x00LP\x00", text)
    out = _PAUSE_SHORT_RE.sub("\x00SP\x00", out)
    out = INLINE_TAG_PATTERN.sub(" ", out)
    out = re.sub(r"(?:\x00(?:SP|LP)\x00[ \t]*)*\x00LP\x00(?:[ \t]*\x00(?:SP|LP)\x00)*", "\x00LP\x00", out)
    out = re.sub(r"\x00SP\x00(?:[ \t]*\x00SP\x00)+", "\x00SP\x00", out)
    out = re.sub(r"(?m)^[ \t]*\x00SP\x00[ \t]*", "", out)
    out = re.sub(r"([.!?…,;:])[ \t]*\x00SP\x00", r"\1 ", out)
    out = re.sub(r"\x00SP\x00(?=[ \t]*[.!?…,;:])", "", out)
    out = re.sub(r"(?m)^[ \t]*\x00LP\x00[ \t]*", "", out)
    out = re.sub(r"([.!?…;:])[ \t]*\x00LP\x00", r"\1 ", out)
    out = re.sub(r",[ \t]*\x00LP\x00", "\x00LP\x00", out)
    out = re.sub(r"\x00LP\x00[ \t]*,", "\x00LP\x00", out)
    out = re.sub(r"\x00LP\x00(?=[ \t]*[.!?…;:])", "", out)
    out = out.replace("\x00LP\x00", long_pause).replace("\x00SP\x00", ", ")
    out = re.sub(r"[ \t]+([,.;!?…])", r"\1", out)
    out = re.sub(r"(?:,\s*){2,}", ", ", out)
    return out


def prepare_text_for_edge_tts(text: str) -> str:
    """Convert Gemini 3.8 inline tags into natural Vietnamese punctuation pauses for edge-tts."""
    if not text:
        return ""
    out = _strip_tags_with_pauses(text, long_pause="... ")
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"[ \t]+\n", "\n", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def prepare_chunks_for_f5_vivoice(text: str, max_chars: int = 200) -> list[str]:
    """Normalize text to lowercase with punctuation preserved and split for F5-TTS ViVoice."""
    if not text:
        return []
    out = _strip_tags_with_pauses(text, long_pause=". ").lower()
    return split_vietnamese_chunks(out, max_chars=max_chars)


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

_DATE_DMY_RE = re.compile(r"(?:(?<!\w)ngày\s+)?(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?!\d)", re.IGNORECASE)
_DATE_NGAY_DM_RE = re.compile(r"(?<!\w)ngày\s+(\d{1,2})/(\d{1,2})(?!\d)", re.IGNORECASE)
_RATIO_24_7_RE = re.compile(r"(?<!\d)24/7(?!\d)")
_DATE_DM_RE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})(?!\d)")
_TIME_HM_H_RE = re.compile(r"(?<!\d)(\d{1,2})[hH](\d{2})(?!\d)")
_TIME_H_RE = re.compile(r"(?<!\d)(\d{1,2})[hH](?!\w)")
_TIME_COLON_RE = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")
_DOLLAR_RE = re.compile(rf"(?<!\w)\$({_NUM_PAT})(?:\s*USD)?(?!\w)", re.IGNORECASE)
_RANGE_UNIT_RE = re.compile(rf"(?<!\w)({_NUM_PAT})\s*[-–]\s*({_NUM_PAT})\s*({_UNIT_ALT})(?!\w)", re.IGNORECASE)
_RANGE_COUNT_RE = re.compile(
    rf"(?<!\w)({_NUM_PAT})\s*[-–]\s*({_NUM_PAT})\s+(giây|phút|giờ|ngày|tuần|tháng|năm|lần|người|tuổi|bước|điểm|sao)(?!\w)",
    re.IGNORECASE,
)
_SINGLE_UNIT_RE = re.compile(rf"(?<![\w\d])([+-]?{_NUM_PAT})\s*({_UNIT_ALT})(?!\w)", re.IGNORECASE)
_THOUSANDS_ONLY_RE = re.compile(r"(?<!\d)(\d{1,3}(?:\.\d{3})+)(?!\d|[,.]\d)")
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


def normalize_vietnamese_for_tts(text: str, abbreviations: dict[str, str] | None = None) -> str:
    """Normalize Vietnamese scripts for TTS while preserving Gemini inline vocal tags.

    abbreviations = từ điển riêng của người dùng, luôn thắng: khóa có chữ số (4K, 24/7) đổi trước bước đọc số,
    khóa là đơn vị (kg) thay cách đọc đơn vị, khóa còn lại đổi ở cuối cùng với viết tắt mặc định."""
    if not text:
        return ""

    user = {str(k): str(v) for k, v in (abbreviations or {}).items() if k and v is not None}

    def _unit(name: str) -> str:
        return user.get(name) or _UNIT_WORDS[name.lower()]

    out = text.lstrip("\ufeff")
    out = unicodedata.normalize("NFC", out)
    out = out.replace("\r\n", "\n").replace("\r", "\n")
    out = re.sub(r"\*\*([^\n*]+)\*\*", r"\1", out)
    out = re.sub(r"__([^\n_]+)__", r"\1", out)
    out = re.sub(r"(?m)^[ \t]*#{1,6}[ \t]+", "", out)
    out = re.sub(r"(?m)^[ \t]*[-•*][ \t]+", "", out)

    locked_tags: list[str] = []

    def _lock_text(value: str) -> str:
        locked_tags.append(value)
        return f"\x00TAG{len(locked_tags) - 1}\x00"

    def _lock_tag(match: re.Match[str]) -> str:
        return _lock_text(match.group(0))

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

    def _repl_dm(m: re.Match[str]) -> str:
        d_str, m_str = m.group(1), m.group(2)
        d, mo = int(d_str), int(m_str)
        if 1 <= d <= 31 and 1 <= mo <= 12 and (d >= 10 or mo >= 10 or len(d_str) == 2 or len(m_str) == 2):
            return f"ngày {_int_to_vi_words(d)} tháng {_int_to_vi_words(mo)}"
        return m.group(0)

    def _repl_time_hm(m: re.Match[str]) -> str:
        h, mi = int(m.group(1)), int(m.group(2))
        if 0 <= h <= 23 and 0 <= mi <= 59:
            return f"{_int_to_vi_words(h)} giờ" + (f" {_int_to_vi_words(mi)} phút" if mi > 0 else "")
        return m.group(0)

    def _repl_time_h(m: re.Match[str]) -> str:
        h = int(m.group(1))
        return f"{_int_to_vi_words(h)} giờ" if 0 <= h <= 23 else m.group(0)

    # Khóa lại như thẻ để bước đọc số không sửa đè cách đọc người dùng ghi.
    digit_keys = sorted((k for k in user if re.search(r"\d", k)), key=len, reverse=True)
    if digit_keys:
        out = re.sub(
            r"(?<![\w\x00])(?:" + "|".join(re.escape(k) for k in digit_keys) + r")(?![\w\x00])",
            lambda m: _lock_text(user[m.group(0)]),
            out,
        )

    out = _DATE_DMY_RE.sub(_repl_dmy, out)
    out = _DATE_NGAY_DM_RE.sub(_repl_ngay_dm, out)
    out = _RATIO_24_7_RE.sub("hai mươi bốn trên bảy", out)
    out = _DATE_DM_RE.sub(_repl_dm, out)
    out = _TIME_HM_H_RE.sub(_repl_time_hm, out)
    out = _TIME_H_RE.sub(_repl_time_h, out)
    out = _TIME_COLON_RE.sub(_repl_time_hm, out)

    out = _DOLLAR_RE.sub(lambda m: f"{_parse_vn_number_to_words(m.group(1))} đô la Mỹ", out)
    out = _RANGE_UNIT_RE.sub(
        lambda m: (
            f"{_parse_vn_number_to_words(m.group(1))} đến "
            f"{_parse_vn_number_to_words(m.group(2))} {_unit(m.group(3))}"
        ),
        out,
    )
    out = _RANGE_COUNT_RE.sub(
        lambda m: f"{_parse_vn_number_to_words(m.group(1))} đến {_parse_vn_number_to_words(m.group(2))} {m.group(3)}",
        out,
    )
    out = _SINGLE_UNIT_RE.sub(
        lambda m: f"{_parse_vn_number_to_words(m.group(1))} {_unit(m.group(2))}",
        out,
    )
    out = _THOUSANDS_ONLY_RE.sub(lambda m: _parse_vn_number_to_words(m.group(1)), out)
    out = _STANDALONE_COMMA_DEC_RE.sub(lambda m: _parse_vn_number_to_words(m.group(1)), out)

    abbr_map = {**DEFAULT_VI_ABBREVIATIONS, **user}
    if abbr_map:
        abbr_keys = sorted(abbr_map.keys(), key=len, reverse=True)
        abbr_re = re.compile(r"(?<![\w\x00])(?:" + "|".join(re.escape(k) for k in abbr_keys) + r")(?![\w\x00])")
        out = abbr_re.sub(lambda m: abbr_map[m.group(0)], out)

    out = re.sub(r"[ \t]+[—–][ \t]+", ", ", out)
    out = re.sub(r"(?<!\.)\.\.(?!\.)", "...", out)
    out = re.sub(r"[ \t]+([,.;!?…])", r"\1", out)
    out = re.sub(r"\.,", ".", out)
    out = re.sub(r",\s*\.", ".", out)
    out = re.sub(r"(?:,\s*){2,}", ", ", out)
    out = re.sub(r"(?:;\s*){2,}", "; ", out)
    out = re.sub(r"([,;!?])([^\s,.;!?…\)\"'\”])", r"\1 \2", out)

    if locked_tags:
        out = re.sub(r"\x00TAG(\d+)\x00", lambda m: locked_tags[int(m.group(1))], out)
        out = re.sub(r"(,\s*)(<[^>]+>)\s*,", r"\1\2 ", out)

    out = re.sub(r",\s*([.!?…])", r"\1", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"[ \t]+\n", "\n", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()
