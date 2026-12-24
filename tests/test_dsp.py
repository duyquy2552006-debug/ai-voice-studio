"""Kiểm thử lõi âm thanh (dsp.py): làm đẹp giọng, chuẩn độ to, ghép đoạn, soi lỗi. Chỉ Gemini sửa file này."""

from __future__ import annotations

import math
import shutil
import struct
import sys
import tempfile
import wave
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import dsp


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


def test_dsp_quality_upgrades() -> None:
    # DSP upgrades: capabilities, deess+denoise, alimiter when normalize_lufs=False, two-pass master, trim+Hann concat, QA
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
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> None:
    test_dsp_quality_upgrades()
    test_dsp_pipeline()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
