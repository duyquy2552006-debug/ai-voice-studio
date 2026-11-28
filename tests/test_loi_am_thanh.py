"""Kiểm thử tự động lõi âm thanh (vi_text, dsp, tts_engine)."""

from __future__ import annotations

import base64
import math
import os
import shutil
import struct
import sys
import tempfile
import unicodedata
import wave
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import dsp
import tts_engine
import vi_text


def _drive_coro(coro: Any) -> Any:
    """Drive a coroutine without creating an asyncio event loop socketpair."""
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    finally:
        coro.close()
    raise RuntimeError("Coroutine suspended unexpectedly on I/O")


def _make_synthetic_voice_wav(path: Path, duration_sec: float = 2.4, f0_hz: float = 135.0, sample_rate: int = 24000) -> bytes:
    """Create a harmonic voice-like mono 16-bit WAV file for DSP and acoustic testing."""
    n_samples = int(duration_sec * sample_rate)
    frames = bytearray()
    for i in range(n_samples):
        t = i / float(sample_rate)
        env = 1.0
        if t < 0.05:
            env = t / 0.05
        elif t > duration_sec - 0.05:
            env = max(0.0, (duration_sec - t) / 0.05)
        sig = (
            0.55 * math.sin(2.0 * math.pi * f0_hz * t)
            + 0.25 * math.sin(2.0 * math.pi * (2.0 * f0_hz) * t)
            + 0.12 * math.sin(2.0 * math.pi * (3.0 * f0_hz) * t)
        )
        val = max(-32767, min(32767, int(sig * env * 12000)))
        frames.extend(struct.pack("<h", val))

    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))
    return path.read_bytes()


def test_vi_text() -> None:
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

    edge_clean = vi_text.prepare_text_for_edge_tts(
        "Xin chào <short pause> mọi người <breath> hôm nay rất vui <laugh> nhé <long pause> tạm biệt."
    )
    assert "<" not in edge_clean and ">" not in edge_clean
    assert "Xin chào, mọi người" in edge_clean

    # Official Gemini 3.8 "recommended vocal tags" (aistudio.google.com/docs/speech-generation, 2026-11)
    # plus unknown/future ones: none may reach edge-tts or F5 as spoken text.
    assert vi_text._TAG_PROTECT_RE is vi_text.INLINE_TAG_PATTERN
    gemini_tags = (*vi_text.GEMINI_VOCAL_TAGS, "excited tone", "Laughs")
    for tag in gemini_tags:
        edge_out = vi_text.prepare_text_for_edge_tts(f"Xin chào <{tag}> mọi người.")
        f5_out = " ".join(vi_text.prepare_chunks_for_f5_vivoice(f"Xin chào <{tag}> mọi người.", max_chars=200))
        for out in (edge_out, f5_out):
            assert "<" not in out and tag.split()[-1].lower() not in out.lower(), (tag, out)
            assert "mọi người" in out.lower(), (tag, out)
        chained_out = vi_text.prepare_text_for_edge_tts(
            vi_text.normalize_vietnamese_for_tts(f"Xin chào <{tag}> 50k mọi người.")
        )
        assert "<" not in chained_out and tag.split()[-1].lower() not in chained_out.lower(), (tag, chained_out)
        assert "năm mươi nghìn" in chained_out and "mọi người" in chained_out.lower(), (tag, chained_out)
    edge = vi_text.prepare_text_for_edge_tts
    assert edge("Anh ấy <heavy breath> chạy tới.") == "Anh ấy, chạy tới."
    # Long free-form / punctuated English tags are stripped too.
    assert edge("Tag <speaking very softly and slowly in a calm voice> xong <don't laugh> nhé.") == "Tag xong nhé."
    # Not tags: comparisons and Vietnamese words in brackets must be kept verbatim.
    for kept in ("x<5 và y>3", "a < b, c > d", "x < y và z > w", "x<y và z>w", "<rẻ nhất>"):
        assert kept in edge(f"Nếu {kept} thì sao."), (kept, edge(f"Nếu {kept} thì sao."))
    # A pause at line start / after punctuation must not leave a stray comma or "..".
    assert edge("<heavy breath> Xin chào") == "Xin chào"
    assert edge("Câu một. <exhales> Câu hai.") == "Câu một. Câu hai."
    assert vi_text.prepare_chunks_for_f5_vivoice("Câu một! <long pause> Câu hai.") == ["câu một! câu hai."]
    assert (
        edge(vi_text.normalize_vietnamese_for_tts("Hôm nay 05/09/2026 <heavy breath> tăng 15% <throat-clearing> nhé."))
        == "Hôm nay ngày năm tháng chín năm hai nghìn không trăm hai mươi sáu, tăng mười lăm phần trăm nhé."
    )
    assert edge(vi_text.normalize_vietnamese_for_tts("<heavy breath> Chốt 50k. <exhales> Xong!")) == "Chốt năm mươi nghìn. Xong!"
    for kept in ("x<5 và y>3", "<rẻ nhất>"):
        chained_kept = edge(vi_text.normalize_vietnamese_for_tts(f"Gói {kept} giá 50k."))
        assert kept in chained_kept and "năm mươi nghìn" in chained_kept, (kept, chained_kept)
    f5 = vi_text.prepare_chunks_for_f5_vivoice
    # 1. Tags with inner spaces must be stripped (invariant 3).
    assert edge("Xin chào < laugh > bạn") == "Xin chào bạn"
    # 2. <long pause> after comma must upgrade comma rather than vanish.
    assert edge("Xin chào, <long pause> bạn") == "Xin chào... bạn"
    assert f5("Xin chào, <long pause> bạn") == ["xin chào. bạn"]
    # 3. No stray comma when another tag sits before a pause tag.
    assert edge("<laugh> <breath> Xin chào") == "Xin chào"
    assert edge("Xin chào. <laugh> <breath> bạn") == "Xin chào. bạn"
    # 4. Pause tag immediately before punctuation.
    assert edge("Xin chào <breath>.") == "Xin chào."
    # Round 2 review cases: no glued words/sentences, English comparisons & comma-in-brackets kept, no ",.".
    assert edge("Câu một.<long pause>Câu hai.") == "Câu một. Câu hai."
    assert f5("Câu một.<long pause>Câu hai.") == ["câu một. câu hai."]
    assert edge("Xin chào,<breath>bạn") == "Xin chào, bạn"
    assert "giá < max and min > 0" in edge("nếu giá < max and min > 0 thì")
    assert edge("Xin chào < heavy breath > bạn") == "Xin chào, bạn"
    assert "a<b, c>d" in edge("Công thức a<b, c>d nhé")
    assert edge("Xin chào, <long pause>.") == "Xin chào."

    f5_chunks = vi_text.prepare_chunks_for_f5_vivoice("ĐÂY LÀ CÂU Tiếng Việt Có Dấu <short pause> Ngắt Nhịp!", max_chars=200)
    assert len(f5_chunks) == 1
    assert f5_chunks[0] == f5_chunks[0].lower()
    assert "đây là câu tiếng việt có dấu" in f5_chunks[0]
    assert "<" not in f5_chunks[0]


def test_dsp_pipeline() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="avs_test_dsp_"))
    try:
        sample_wav = tmp_dir / "voice_24s.wav"
        short_wav = tmp_dir / "voice_short.wav"
        _make_synthetic_voice_wav(sample_wav, duration_sec=2.4, f0_hz=135.0)
        _make_synthetic_voice_wav(short_wav, duration_sec=0.15, f0_hz=140.0)

        analysis = dsp.analyze_voice_sample(sample_wav)
        assert analysis["inferred_gender"] == "male"
        assert 60.0 <= analysis["estimated_f0_hz"] <= 340.0
        assert analysis["suggested_dsp"]["target_lufs"] == -16.0

        out_16 = tmp_dir / "out_16.wav"
        res_16 = dsp.apply_vocal_dsp(
            sample_wav,
            out_16,
            {"formant_semitones": -0.6, "pitch_semitones": -0.5, "bass_db": 2.0, "presence_db": 1.5, "speed": 1.0, "normalize_lufs": True, "target_lufs": -16.0},
        )
        assert res_16["loudnorm_mode"] == "two-pass"
        assert res_16["target_lufs"] == -16.0
        with wave.open(str(out_16), "rb") as wf:
            assert wf.getframerate() == 24000
            assert wf.getnchannels() == 1
            assert wf.getnframes() > 24000

        out_14 = tmp_dir / "out_14.wav"
        res_14 = dsp.apply_vocal_dsp(
            sample_wav,
            out_14,
            {"formant_semitones": 0.0, "pitch_semitones": 0.0, "normalize_lufs": True, "target_lufs": -14.0},
        )
        assert res_14["loudnorm_mode"] == "two-pass"
        assert res_14["target_lufs"] == -14.0

        out_short = tmp_dir / "out_short.wav"
        res_short = dsp.apply_vocal_dsp(short_wav, out_short, {"normalize_lufs": True, "target_lufs": -16.0})
        assert out_short.exists() and res_short["duration_sec"] > 0

        merged = tmp_dir / "merged.wav"
        concat_res = dsp.concat_wav_files([out_16, out_14], merged, gap_sec=0.2)
        assert concat_res["duration_sec"] > res_16["duration_sec"]
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def test_audio_core_normalizer_and_tts() -> None:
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

    # 6. tts_engine model resolution & style warning
    assert tts_engine._resolve_gemini_model(None) == "gemini-3.8-flash-tts"
    assert tts_engine._resolve_gemini_model("flash") == "gemini-3.8-flash-tts"
    assert tts_engine._resolve_gemini_model("lite") == "gemini-3.8-flash-lite-tts"
    assert tts_engine._resolve_gemini_model("gemini-3.8-flash-lite-tts") == "gemini-3.8-flash-lite-tts"
    try:
        tts_engine._resolve_gemini_model("unknown-model")
        raise AssertionError("Expected ValueError for unknown TTS model")
    except ValueError:
        pass

    short_style, short_warn = tts_engine._build_gemini_tts_style_with_warning("north", "warm and steady")
    assert short_warn is None and "warm and steady" in short_style
    long_style, long_warn = tts_engine._build_gemini_tts_style_with_warning("north", "x" * 400)
    assert len(long_style) == 380 and long_warn is not None and "380" in long_warn

    # 7. Mock Gemini TTS (Lite model, store=False, apply_dsp=False raw WAV, retry 429, bad WAV, 401 fail-fast)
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
            res = _drive_coro(
                tts_engine.synthesize_with_dsp(
                    text="Chào AI <short pause> giảm 20%.",
                    gender="male",
                    voice_id="Charon",
                    dsp_params=None,
                    outputs_dir=tmp_dir,
                    engine="gemini",
                    api_key="dummy-test-key",
                    tts_model="lite",
                    style_prompt="s" * 390,
                    region="north",
                    normalize_text=True,
                    apply_dsp=False,
                    output_filename="raw_out.wav",
                )
            )
        assert res["tts_model"] == "gemini-3.8-flash-lite-tts"
        assert res["dsp_mode"] == "raw" and res["loudnorm_mode"] == "off" and res["target_lufs"] is None
        assert res["elapsed_sec"] >= 0.0 and len(res["warnings"]) == 1
        assert "<short pause>" in res["normalized_text"] and "hai mươi phần trăm" in res["normalized_text"]
        assert seen_payloads[0]["store"] is False and seen_payloads[0]["model"] == "gemini-3.8-flash-lite-tts"
        out_wav = Path(res["output_path"])
        assert out_wav.name == "raw_out.wav" and out_wav.read_bytes()[:4] == b"RIFF"
        with wave.open(str(out_wav), "rb") as wf:
            assert (wf.getnchannels(), wf.getsampwidth(), wf.getframerate()) == (1, 2, 24000)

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

        # CLI --dry-run
        script_file = tmp_dir / "script.txt"
        script_file.write_text("\ufeffTin AI 50k <short pause> ngày 20/11.", encoding="utf-8")
        cli_out = tmp_dir / "cli_raw.wav"
        rc = tts_engine.main(["--input", str(script_file), "--out", str(cli_out), "--dry-run"])
        assert rc == 0
        norm_out_file = tmp_dir / "cli_raw_normalized.txt"
        assert norm_out_file.is_file()
        norm_txt = norm_out_file.read_text(encoding="utf-8")
        assert "ây ai" in norm_txt and "năm mươi nghìn" in norm_txt and "<short pause>" in norm_txt
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def test_audio_core_quality_upgrades() -> None:
    norm = vi_text.normalize_vietnamese_for_tts

    # 1. Paragraph packing for Gemini vs default per-paragraph chunking
    three_paras = "Đoạn mở đầu rất ngắn.\n\nĐoạn giữa nói về nhịp đọc.\n\nĐoạn kết thúc gọn gàng."
    assert len(vi_text.split_vietnamese_chunks(three_paras, max_chars=800)) == 3
    packed = vi_text.split_vietnamese_chunks(three_paras, max_chars=800, pack_paragraphs=True)
    assert len(packed) == 1 and "\n\n" in packed[0]

    # 2. Normalizer extensions (time/count ranges, comma decimals, version preservation, new abbreviations)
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

    # 3. DSP upgrades: capabilities, deess+denoise, alimiter when normalize_lufs=False, two-pass master, trim+Hann concat, QA
    caps = dsp.get_audio_capabilities()
    assert "deesser" in caps and "alimiter" in caps

    tmp_dir = Path(tempfile.mkdtemp(prefix="avs_test_upg_"))
    try:
        clean_wav = tmp_dir / "clean.wav"
        _make_synthetic_voice_wav(clean_wav, duration_sec=2.2, f0_hz=138.0)

        out_deess = tmp_dir / "out_deess.wav"
        res_deess = dsp.apply_vocal_dsp(
            clean_wav,
            out_deess,
            {"deess": True, "denoise": True, "normalize_lufs": True, "target_lufs": -16.0},
        )
        assert res_deess["loudnorm_mode"] == "two-pass" and res_deess["deess"] is True

        out_nolufs = tmp_dir / "out_nolufs.wav"
        res_nolufs = dsp.apply_vocal_dsp(
            clean_wav,
            out_nolufs,
            {"bass_db": 8.0, "normalize_lufs": False},
        )
        assert res_nolufs["loudnorm_mode"] == "off" and out_nolufs.is_file()

        master_out = tmp_dir / "master_two_pass.wav"
        master_res = dsp.master_multi_samples(
            [{"file_path": str(clean_wav), "start_sec": 0.0, "end_sec": 1.8}],
            master_out,
            trim_silence=True,
            denoise=True,
            normalize_lufs=True,
        )
        assert master_res["sample_rate"] == 24000 and master_out.is_file()

        qa_ok = dsp.inspect_audio_quality(out_deess, target_lufs=-16.0)
        assert qa_ok["ok"] is True, qa_ok
        assert qa_ok["clip_samples"] == 0
        assert qa_ok["leading_silence_sec"] <= 0.35
        assert qa_ok["long_pauses"] == []

        # Helper to build 24kHz mono 16-bit WAV from raw sample list
        def _write_pcm_wav(path: Path, pcm_vals: list[int], sr: int = 24000) -> None:
            raw = bytearray()
            for v in pcm_vals:
                raw.extend(struct.pack("<h", max(-32768, min(32767, int(v)))))
            with wave.open(str(path), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sr)
                wf.writeframes(bytes(raw))

        sr = 24000
        sil_06 = [0] * int(sr * 0.6)
        sil_11 = [0] * int(sr * 1.1)
        tone_04 = [int(12000 * math.sin(2.0 * math.pi * 150.0 * i / sr)) for i in range(int(sr * 0.4))]
        clipped_04 = [32767 if (i % 40) < 20 else -32768 for i in range(int(sr * 0.4))]

        padded_a = tmp_dir / "pad_a.wav"
        padded_b = tmp_dir / "pad_b.wav"
        _write_pcm_wav(padded_a, sil_06 + tone_04 + sil_06)
        _write_pcm_wav(padded_b, sil_06 + tone_04 + sil_06)
        merged_untrimmed = tmp_dir / "merged_untrimmed.wav"
        merged_trimmed = tmp_dir / "merged_trimmed.wav"
        r_untrim = dsp.concat_wav_files([padded_a, padded_b], merged_untrimmed, gap_sec=0.2, trim_edge_silence=False)
        r_trim = dsp.concat_wav_files([padded_a, padded_b], merged_trimmed, gap_sec=0.2, trim_edge_silence=True)
        assert r_trim["duration_sec"] < r_untrim["duration_sec"] - 1.5, (r_trim, r_untrim)

        bad_wav = tmp_dir / "bad_qa.wav"
        _write_pcm_wav(bad_wav, sil_06 + clipped_04 + sil_11 + tone_04)
        qa_bad = dsp.inspect_audio_quality(bad_wav, target_lufs=-16.0)
        assert qa_bad["ok"] is False
        assert qa_bad["leading_silence_sec"] >= 0.5
        assert len(qa_bad["long_pauses"]) >= 1
        assert qa_bad["clip_samples"] > 0
        assert len(qa_bad["issues"]) >= 3

        # 4. Gemini pack_paragraphs single request + CLI --qa
        wav_b64 = base64.b64encode(clean_wav.read_bytes()).decode("ascii")

        class _FakeResp:
            status_code = 200
            text = ""

            def json(self) -> dict[str, Any]:
                return {"steps": [{"type": "model_output", "content": [{"type": "audio", "data": wav_b64}]}]}

        class _FakeClient:
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                pass

            async def __aenter__(self) -> "_FakeClient":
                return self

            async def __aexit__(self, *args: Any) -> None:
                return None

            async def post(self, url: str, headers: dict[str, str], json: dict[str, Any]) -> _FakeResp:
                return _FakeResp()

        script_3paras = (
            "Đoạn một đủ dài để kiểm tra gom đoạn cho Gemini 3.8 Flash TTS.\n\n"
            "Đoạn hai nói tiếp câu chuyện thật tự nhiên với nhịp vừa phải.\n\n"
            "Đoạn ba kết lại trọn vẹn trong cùng một lượt gọi."
        )
        with patch("tts_engine.httpx.AsyncClient", _FakeClient):
            pack_res = _drive_coro(
                tts_engine.synthesize_with_dsp(
                    text=script_3paras,
                    gender="male",
                    voice_id="Charon",
                    dsp_params=None,
                    outputs_dir=tmp_dir,
                    engine="gemini",
                    api_key="dummy-test-key",
                    tts_model="flash",
                    apply_dsp=False,
                    output_filename="packed_raw.wav",
                )
            )
        assert pack_res["chunks_count"] == 1

        cli_script = tmp_dir / "qa_script.txt"
        cli_script.write_text("Mở đầu thật nhanh 3-5 giây rồi chốt.", encoding="utf-8")
        cli_out = tmp_dir / "qa_out.wav"
        with (
            patch("tts_engine.httpx.AsyncClient", _FakeClient),
            patch("tts_engine.asyncio.run", _drive_coro),
            patch.dict(os.environ, {"GEMINI_API_KEY": "dummy-test-key"}),
        ):
            rc = tts_engine.main(["--input", str(cli_script), "--out", str(cli_out), "--qa"])
        assert rc == 0 and cli_out.is_file()
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> None:
    test_vi_text()
    test_audio_core_normalizer_and_tts()
    test_audio_core_quality_upgrades()
    test_dsp_pipeline()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
