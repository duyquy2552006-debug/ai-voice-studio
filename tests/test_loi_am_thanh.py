"""Kiểm thử chữ gửi cho máy đọc (vi_text) và lượt gọi Google (tts_engine, Google giả). Lõi dsp: test_dsp.py."""

from __future__ import annotations

import base64
import shutil
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "tests"))

import tts_engine  # noqa: E402
import vi_text  # noqa: E402
from test_studio_e2e import _drive_coro, _make_synthetic_voice_wav  # noqa: E402


def test_chia_doan() -> None:
    long_script = (
        "Chào bạn, <short pause> đây là một bài kiểm tra kịch bản tiếng Việt rất dài với đầy đủ sáu thanh điệu. "
        "Giữa nhịp sống hối hả ngoài kia, <breath> đôi khi ta quên mất rằng sự bình yên thật sự lại nằm ở những điều giản dị nhất: "
        "một tách trà ấm, cơn gió mát đầu mùa, và ánh đèn vàng dịu nhẹ. "
        "Bạn có bao giờ tự hỏi, điều gì khiến một giọng nói trở nên đáng nhớ không? "
        "Không phải vì nó quá hoàn hảo, mà bởi từng quãng nghỉ đúng lúc, độ trầm ấm tự nhiên và cảm xúc chân thành gửi gắm trong mỗi câu chữ. "
    ) * 3
    assert len(long_script) > 800

    chunks = vi_text.split_vietnamese_chunks(long_script, max_chars=240)
    assert len(chunks) >= 4
    assert all(0 < len(c) <= 240 for c in chunks)

    # Paragraph packing for Gemini vs default per-paragraph chunking
    three_paras = "Đoạn mở đầu rất ngắn.\n\nĐoạn giữa nói về nhịp đọc.\n\nĐoạn kết thúc gọn gàng."
    assert len(vi_text.split_vietnamese_chunks(three_paras, max_chars=800)) == 3
    packed = vi_text.split_vietnamese_chunks(three_paras, max_chars=800, pack_paragraphs=True)
    assert len(packed) == 1 and "\n\n" in packed[0]


def test_giu_the_cam_xuc() -> None:
    norm = vi_text.normalize_vietnamese_for_tts
    # Official Gemini 3.8 "recommended vocal tags" (aistudio.google.com/docs/speech-generation, 2026-11)
    # plus unknown/future ones: gửi nguyên cho Google, số đứng cạnh vẫn đọc đúng.
    assert vi_text._TAG_PROTECT_RE is vi_text.INLINE_TAG_PATTERN
    for tag in (*vi_text.GEMINI_VOCAL_TAGS, "excited tone", "Laughs", "speaking very softly and slowly in a calm voice", "don't laugh"):
        assert norm(f"Xin chào <{tag}> 50k mọi người.") == f"Xin chào <{tag}> năm mươi nghìn mọi người.", tag
    assert "< heavy breath >" in norm("Xin chào < heavy breath > bạn")
    # Not tags: comparisons and Vietnamese words in brackets must be kept verbatim.
    for kept in ("x<5 và y>3", "a < b, c > d", "x < y và z > w", "x<y và z>w", "<rẻ nhất>", "a<b, c>d", "giá < max and min > 0"):
        out = norm(f"Nếu {kept} thì giá 50k.")
        assert kept in out and "năm mươi nghìn" in out, (kept, out)


def test_chuan_hoa_chu() -> None:
    norm = vi_text.normalize_vietnamese_for_tts

    # 1. Tags preserved; comparisons & Vietnamese angle-bracketed phrases preserved
    tag_text = "Xin chào <short pause> mọi người <heavy breath> đừng đọc <throat-clearing> hay <whispering> nhé."
    tag_out = norm(tag_text)
    for tag in ("<short pause>", "<heavy breath>", "<throat-clearing>", "<whispering>"):
        assert tag in tag_out, (tag, tag_out)
    assert "x<5 và y>3" in norm("Nếu x<5 và y>3 thì giữ nguyên.")
    assert "<rẻ nhất>" in norm("Đây là gói <rẻ nhất> thị trường.")

    # 2. Dates & times (prevent double 'ngày', avoid confusing ratios like 2/3)
    assert norm("Hôm nay 05/09/2026 khai giảng.") == "Hôm nay ngày năm tháng chín năm hai nghìn không trăm hai mươi sáu khai giảng."
    assert norm("Kỷ niệm ngày 20/11/2026.") == "Kỷ niệm ngày hai mươi tháng mười một năm hai nghìn không trăm hai mươi sáu."
    assert norm("Lễ ngày 2/9 rất vui.") == "Lễ ngày hai tháng chín rất vui."
    assert norm("Quà 20/11 và 02/09.") == "Quà ngày hai mươi tháng mười một và ngày hai tháng chín."
    assert norm("Phục vụ 24/7 nhé.") == "Phục vụ hai mươi bốn trên bảy nhé."
    assert norm("Tỷ lệ 2/3 người đồng ý.") == "Tỷ lệ 2/3 người đồng ý."
    assert norm("Hẹn 8h30, họp lúc 14:00 và 9h.") == "Hẹn tám giờ ba mươi phút, họp lúc mười bốn giờ và chín giờ."

    # 3. Numbers, currency, units attached to numbers, and trap words unchanged
    assert norm("Giá chỉ 50k thôi.") == "Giá chỉ năm mươi nghìn thôi."
    assert norm("Doanh thu 1,5tr và vốn 2,5 tỷ.") == "Doanh thu một phẩy năm triệu và vốn hai phẩy năm tỷ."
    assert norm("Tổng hóa đơn 1.500.000đ.") == "Tổng hóa đơn một triệu năm trăm nghìn đồng."
    assert norm("Lãi suất tăng 3,5% hoặc 0,05%.") == "Lãi suất tăng ba phẩy năm phần trăm hoặc không phẩy không năm phần trăm."
    assert norm("Khoảng 50-100k một phần.") == "Khoảng năm mươi đến một trăm nghìn một phần."
    assert norm("Gói $100 hoặc 100 USD.") == "Gói một trăm đô la Mỹ hoặc một trăm đô la Mỹ."
    assert norm("Nhiệt độ -5°C, chạy 10km vác 2kg.") == "Nhiệt độ âm năm độ xê, chạy mười ki lô mét vác hai ki lô gam."
    assert norm("Số 2026 và 1.500.000 người.") == "Số 2026 và một triệu năm trăm nghìn người."
    assert norm("Không trình bày kênh trời đây với 21 và 105.") == "Không trình bày kênh trời đây với 21 và 105."

    # 4. Case-sensitive abbreviations & custom map
    assert norm("ai cũng biết AI ở TP.HCM và VN") == "ai cũng biết ây ai ở Thành phố Hồ Chí Minh và Việt Nam"
    assert norm("Học GPU nhanh.", abbreviations={"GPU": "gi pi iu"}) == "Học gi pi iu nhanh."

    # 5. BOM, NFD -> NFC, markdown & punctuation cleanup
    nfd_input = "\ufeff# Tiêu đề\n- **Chú ý** : hôm nay ,, <short pause>, tăng 15% ., chốt 25k !"
    cleaned = norm(unicodedata.normalize("NFD", nfd_input))
    assert unicodedata.is_normalized("NFC", cleaned)
    assert "\ufeff" not in cleaned and "**" not in cleaned
    assert "<short pause>" in cleaned and ",," not in cleaned and ".," not in cleaned
    assert "mười lăm phần trăm" in cleaned and "hai mươi lăm nghìn" in cleaned

    # 6. Normalizer extensions (time/count ranges, comma decimals, version preservation, new abbreviations)
    assert norm("Chỉ mất 3-5 giây, tối đa 10-15 phút hoặc 2-3 lần.") == (
        "Chỉ mất ba đến năm giây, tối đa mười đến mười lăm phút hoặc hai đến ba lần."
    )
    assert "COVID-19" in norm("Sau dịch COVID-19 mọi thứ đổi khác.")
    assert norm("Đạt 4,5 sao và 9,8 điểm.") == "Đạt bốn phẩy năm sao và chín phẩy tám điểm."
    assert "Gemini 3.8" in norm("Dùng Gemini 3.8 và v2.1 ngay.")
    assert "v2.1" in norm("Dùng Gemini 3.8 và v2.1 ngay.")
    abbr_out = norm("Mở ChatGPT, YouTube, TikTok qua Wi-Fi kiểm tra RAM, CPU và PDF.")
    for expected in ("chát gi pi ti", "diu túp", "tích tóc", "oai phai", "ram", "xê pê u", "pê đê ép"):
        assert expected in abbr_out, (expected, abbr_out)


def test_goi_google() -> None:
    assert tts_engine._resolve_gemini_model(None) == "gemini-3.8-flash-tts"
    assert tts_engine._resolve_gemini_model("flash") == "gemini-3.8-flash-tts"
    assert tts_engine._resolve_gemini_model("lite") == "gemini-3.8-flash-lite-tts"
    assert tts_engine._resolve_gemini_model("gemini-3.8-flash-lite-tts") == "gemini-3.8-flash-lite-tts"
    try:
        tts_engine._resolve_gemini_model("unknown-model")
        raise AssertionError("Expected ValueError for unknown TTS model")
    except ValueError:
        pass

    # Mock Gemini TTS (Lite model, store=False, retry 429, bad WAV, 401 fail-fast)
    tmp_dir = Path(tempfile.mkdtemp(prefix="avs_test_core_"))
    try:
        wav_bytes = _make_synthetic_voice_wav(tmp_dir / "mock_src.wav", duration_sec=0.6)
        wav_b64 = base64.b64encode(wav_bytes).decode("ascii")

        class _FakeResp:
            def __init__(self, status_code: int, payload: dict[str, Any] | None = None, text: str = "") -> None:
                self.status_code = status_code
                self._payload = payload or {}
                self.text = text

            def json(self) -> dict[str, Any]:
                return self._payload

        seen_payloads: list[dict[str, Any]] = []

        class _FakeClientOk:
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                pass

            async def __aenter__(self) -> "_FakeClientOk":
                return self

            async def __aexit__(self, *args: Any) -> None:
                return None

            async def post(self, url: str, headers: dict[str, str], json: dict[str, Any]) -> _FakeResp:
                seen_payloads.append(json)
                return _FakeResp(
                    200,
                    {"steps": [{"type": "model_output", "content": [{"type": "audio", "data": wav_b64}]}]},
                )

        with patch("tts_engine.httpx.AsyncClient", _FakeClientOk):
            paths = _drive_coro(
                tts_engine._synthesize_gemini_chunks(
                    chunks=["một <short pause>", "hai"],
                    chosen_voice="voice_thu",
                    api_key="dummy-test-key",
                    tts_model="lite",
                    effective_style="steady",
                    tmp_dir=tmp_dir,
                )
            )
        assert [p.read_bytes() for p in paths] == [wav_bytes] * 2
        assert [p["input"][0]["content"][0]["text"] for p in seen_payloads] == ["một <short pause>", "hai"]
        assert all(p["store"] is False and p["model"] == "gemini-3.8-flash-lite-tts" for p in seen_payloads)
        assert seen_payloads[0]["generation_config"]["speech_config"] == [{"voice": "voice_thu"}]

        # Retry 429 -> 200
        calls_retry = 0

        class _FakeClientRetry(_FakeClientOk):
            async def post(self, url: str, headers: dict[str, str], json: dict[str, Any]) -> _FakeResp:
                nonlocal calls_retry
                calls_retry += 1
                if calls_retry == 1:
                    return _FakeResp(429, text="rate limit")
                return await super().post(url, headers, json)

        with patch("tts_engine.httpx.AsyncClient", _FakeClientRetry):
            paths = _drive_coro(
                tts_engine._synthesize_gemini_chunks(
                    chunks=["xin chào"],
                    chosen_voice="Charon",
                    api_key="dummy-test-key",
                    tts_model="gemini-3.8-flash-tts",
                    effective_style="steady",
                    tmp_dir=tmp_dir,
                    retry_delays=(0.0, 0.0),
                )
            )
        assert calls_retry == 2 and len(paths) == 1

        # 401 fail-fast (no retry)
        calls_401 = 0

        class _FakeClient401(_FakeClientOk):
            async def post(self, url: str, headers: dict[str, str], json: dict[str, Any]) -> _FakeResp:
                nonlocal calls_401
                calls_401 += 1
                return _FakeResp(401, text="unauthorized")

        with patch("tts_engine.httpx.AsyncClient", _FakeClient401):
            try:
                _drive_coro(
                    tts_engine._synthesize_gemini_chunks(
                        chunks=["xin chào"],
                        chosen_voice="Charon",
                        api_key="dummy-test-key",
                        tts_model="gemini-3.8-flash-tts",
                        effective_style="steady",
                        tmp_dir=tmp_dir,
                        retry_delays=(0.0, 0.0),
                    )
                )
                raise AssertionError("Expected RuntimeError on HTTP 401")
            except RuntimeError:
                assert calls_401 == 1

        # Invalid WAV bytes -> RuntimeError
        bad_b64 = base64.b64encode(b"NOT_A_WAV_FILE").decode("ascii")

        class _FakeClientBadWav(_FakeClientOk):
            async def post(self, url: str, headers: dict[str, str], json: dict[str, Any]) -> _FakeResp:
                return _FakeResp(
                    200,
                    {"steps": [{"type": "model_output", "content": [{"type": "audio", "data": bad_b64}]}]},
                )

        with patch("tts_engine.httpx.AsyncClient", _FakeClientBadWav):
            try:
                _drive_coro(
                    tts_engine._synthesize_gemini_chunks(
                        chunks=["xin chào"],
                        chosen_voice="Charon",
                        api_key="dummy-test-key",
                        tts_model="gemini-3.8-flash-tts",
                        effective_style="steady",
                        tmp_dir=tmp_dir,
                        retry_delays=(0.0, 0.0),
                    )
                )
                raise AssertionError("Expected RuntimeError for invalid WAV header")
            except RuntimeError:
                pass
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> None:
    test_chia_doan()
    test_giu_the_cam_xuc()
    test_chuan_hoa_chu()
    test_goi_google()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
