"""Kiểm thử lõi âm thanh (dsp.py): làm đẹp giọng, chuẩn độ to, ghép đoạn, soi lỗi. Chỉ Gemini sửa file này."""

from __future__ import annotations

import json
import math
import os
import shutil
import struct
import subprocess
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


def _write_wav_with_ansi_title(src_wav: Path, dst_wav: Path, raw_title: bytes) -> None:
    """Append a RIFF LIST/INFO/INAM chunk carrying raw non-UTF-8 ANSI title bytes."""
    raw = bytearray(src_wav.read_bytes())
    val = raw_title + b"\x00"
    pad = b"\x00" if len(val) % 2 else b""
    inam = b"INAM" + struct.pack("<I", len(val)) + val + pad
    lst = b"LIST" + struct.pack("<I", 4 + len(inam)) + b"INFO" + inam
    raw.extend(lst)
    raw[4:8] = struct.pack("<I", len(raw) - 8)
    dst_wav.write_bytes(bytes(raw))


def test_dsp_vietnamese_metadata_encoding() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="avs_test_enc_"))
    try:
        base_wav = tmp_dir / "base_5s.wav"
        _make_synthetic_voice_wav(base_wav, duration_sec=5.0, f0_hz=135.0)

        mp3_utf8 = tmp_dir / "utf8_title.mp3"
        subprocess.run(
            [
                dsp._require_bin("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(base_wav),
                "-metadata", "title=Đĩa nhạc của Ngơ",
                "-c:a", "libmp3lame", "-b:a", "64k",
                str(mp3_utf8),
            ],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        ansi_wav = tmp_dir / "ansi_title.wav"
        _write_wav_with_ansi_title(base_wav, ansi_wav, b"Ti\xeang n\xf3")

        bad_file = tmp_dir / "khong_phai_am_thanh_Đĩa_Ngơ.mp3"
        bad_file.write_bytes(b"not-audio")

        # Cases 1 & 2 (forced cp1258 default so Linux CI reproduces Windows behavior)
        real_run = subprocess.run
        seen_calls: list[dict[str, object]] = []

        def _cp1258_default_run(*args, **kwargs):
            if kwargs.get("text"):
                seen_calls.append({"encoding": kwargs.get("encoding"), "errors": kwargs.get("errors")})
                if not kwargs.get("encoding"):
                    kwargs["encoding"] = "cp1258"
                    kwargs.setdefault("errors", "strict")
            return real_run(*args, **kwargs)

        dsp.subprocess.run = _cp1258_default_run
        try:
            info_mp3 = dsp.probe_audio_info(mp3_utf8)
            assert abs(info_mp3["duration_sec"] - 5.0) <= 0.1, info_mp3

            mode_mp3 = dsp._apply_two_pass_loudnorm(mp3_utf8, tmp_dir / "out_mp3.wav", target_lufs=-16.0)
            assert mode_mp3 == "two-pass", mode_mp3

            caps = dsp.get_audio_capabilities(force_refresh=True)
            assert caps["ffmpeg"] is True, caps

            raised_runtime = False
            try:
                dsp.probe_audio_info(bad_file)
            except RuntimeError:
                raised_runtime = True
            assert raised_runtime, "Expected RuntimeError for invalid Vietnamese-named file"

            assert seen_calls, "Expected subprocess.run text=True calls"
            for call in seen_calls:
                assert call["encoding"] == "utf-8" and call["errors"] == "replace", call
        finally:
            dsp.subprocess.run = real_run

        child_code = (
            "import json, sys\n"
            "from pathlib import Path\n"
            "sys.path.insert(0, str(Path.cwd()))\n"
            "import dsp\n"
            "p, out = Path(sys.argv[1]), Path(sys.argv[2])\n"
            "info = dsp.probe_audio_info(p)\n"
            "mode = dsp._apply_two_pass_loudnorm(p, out, target_lufs=-16.0)\n"
            "print(json.dumps({'duration_sec': info['duration_sec'], 'mode': mode}))\n"
        )

        # Cases 1 & 2 in a real Windows cp1258 subprocess (PYTHONUTF8=0)
        if sys.platform == "win32":
            proc_win = subprocess.run(
                [sys.executable, "-c", child_code, str(mp3_utf8), str(tmp_dir / "out_win.wav")],
                env={**os.environ, "PYTHONUTF8": "0"},
                cwd=str(ROOT_DIR),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            assert proc_win.returncode == 0, proc_win.stderr
            res_win = json.loads(proc_win.stdout.strip())
            assert abs(res_win["duration_sec"] - 5.0) <= 0.1, res_win
            assert res_win["mode"] == "two-pass", res_win
            assert "UnicodeDecodeError" not in proc_win.stderr, proc_win.stderr
            assert "Exception in thread" not in proc_win.stderr, proc_win.stderr

        # Case 3 in a real UTF-8 subprocess (PYTHONUTF8=1) with raw ANSI title bytes
        proc_ansi = subprocess.run(
            [sys.executable, "-c", child_code, str(ansi_wav), str(tmp_dir / "out_ansi.wav")],
            env={**os.environ, "PYTHONUTF8": "1"},
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert proc_ansi.returncode == 0, proc_ansi.stderr
        res_ansi = json.loads(proc_ansi.stdout.strip())
        assert abs(res_ansi["duration_sec"] - 5.0) <= 0.1, res_ansi
        assert res_ansi["mode"] == "two-pass", res_ansi
        assert "UnicodeDecodeError" not in proc_ansi.stderr, proc_ansi.stderr
        assert "Exception in thread" not in proc_ansi.stderr, proc_ansi.stderr

        # Case 4: plain file without metadata title
        info_plain = dsp.probe_audio_info(base_wav)
        assert abs(info_plain["duration_sec"] - 5.0) <= 0.1, info_plain
        mode_plain = dsp._apply_two_pass_loudnorm(base_wav, tmp_dir / "out_plain.wav", target_lufs=-16.0)
        assert mode_plain == "two-pass", mode_plain
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> None:
    test_dsp_quality_upgrades()
    test_dsp_pipeline()
    test_dsp_vietnamese_metadata_encoding()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
