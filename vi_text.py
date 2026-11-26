"""Vietnamese text normalization, inline breath-tag handling, and smart sentence chunking."""

from __future__ import annotations

import re

# Gemini 3.8 TTS uses English inline tags in angle brackets (<laugh>, <throat-clearing>, <whispering>...).
# Its official list is long and non-exhaustive, so edge-tts/F5 strip ANY tag-shaped token instead of a whitelist.
# A tag is ASCII only (Gemini tags are always English) and has no space right after "<" or before ">", so
# Vietnamese text like "<rẻ nhất>" and comparisons like "x<5 và y>3", "x < y và z > w" stay untouched.
INLINE_TAG_PATTERN = re.compile(r"</?[A-Za-z](?:[A-Za-z0-9 ,.'’\-]{0,78}[A-Za-z0-9.'’\-])?>")

# Tags that mark a breathing pause become punctuation so edge-tts/F5 still pause naturally.
_PAUSE_TAGS = r"<\s*(?:long pause|short pause|pause|heavy breath|breath|exhales?)\s*>"
# A pause at line start or right after punctuation is already a pause: drop it to avoid ", Xin chào" / "một.,".
_PAUSE_REDUNDANT_RE = re.compile(r"(^|[.!?…,;:])([ \t]*)" + _PAUSE_TAGS, re.IGNORECASE | re.MULTILINE)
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


def split_vietnamese_chunks(text: str, max_chars: int = 240) -> list[str]:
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

    return [c for c in chunks if c]


def prepare_text_for_edge_tts(text: str) -> str:
    """Convert Gemini 3.8 inline tags into natural Vietnamese punctuation pauses for edge-tts."""
    if not text:
        return ""
    out = _PAUSE_REDUNDANT_RE.sub(r"\1\2", text)
    out = _PAUSE_LONG_RE.sub("... ", out)
    out = _PAUSE_SHORT_RE.sub(", ", out)
    out = INLINE_TAG_PATTERN.sub(" ", out)
    out = re.sub(r"[ \t]+([,.;!?…])", r"\1", out)
    out = re.sub(r"(?:,\s*){2,}", ", ", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def prepare_chunks_for_f5_vivoice(text: str, max_chars: int = 200) -> list[str]:
    """Normalize text to lowercase with punctuation preserved and split for F5-TTS ViVoice."""
    if not text:
        return []
    out = _PAUSE_REDUNDANT_RE.sub(r"\1\2", text)
    out = _PAUSE_LONG_RE.sub(". ", out)
    out = _PAUSE_SHORT_RE.sub(", ", out)
    out = INLINE_TAG_PATTERN.sub(" ", out)
    out = re.sub(r"[ \t]+([,.;!?…])", r"\1", out)
    out = re.sub(r"(?:,\s*){2,}", ", ", out)
    out = out.lower()
    return split_vietnamese_chunks(out, max_chars=max_chars)
