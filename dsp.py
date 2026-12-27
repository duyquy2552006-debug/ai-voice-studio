"""Studio Vocal Tract DSP & Multi-Sample Mastering powered by FFmpeg + librubberband (with universal fallback)."""

from __future__ import annotations

import array
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
TARGET_SAMPLE_RATE = 24000
_CAPABILITIES_CACHE: dict[str, Any] | None = None


def resolve_media_bin(name: str) -> str | None:
    """Resolve ffmpeg/ffprobe across ./bin (portable USB), PATH, and Windows WinGet folders."""
    ext = ".exe" if os.name == "nt" else ""
    candidates: list[Path] = [
        BASE_DIR / "bin" / f"{name}{ext}",
        BASE_DIR / "bin" / name,
    ]
    for cand in candidates:
        if cand.is_file():
            return str(cand)

    found = shutil.which(name)
    if found:
        return found

    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA", "")
        if local_app:
            winget_link = Path(local_app) / "Microsoft" / "WinGet" / "Links" / f"{name}.exe"
            if winget_link.is_file():
                return str(winget_link)
            pkg_root = Path(local_app) / "Microsoft" / "WinGet" / "Packages"
            if pkg_root.is_dir():
                for match in pkg_root.glob(f"*FFmpeg*/**/bin/{name}.exe"):
                    if match.is_file():
                        return str(match)
    return None


def get_audio_capabilities(force_refresh: bool = False) -> dict[str, Any]:
    """Detect real FFmpeg, FFprobe, and librubberband availability on the current machine."""
    global _CAPABILITIES_CACHE
    if _CAPABILITIES_CACHE is not None and not force_refresh:
        return dict(_CAPABILITIES_CACHE)

    ffmpeg_path = resolve_media_bin("ffmpeg")
    ffprobe_path = resolve_media_bin("ffprobe")
    has_ffmpeg = bool(ffmpeg_path)
    has_ffprobe = bool(ffprobe_path)
    has_rubberband = False
    has_deesser = False
    has_alimiter = False

    if ffmpeg_path:
        try:
            proc = subprocess.run(
                [ffmpeg_path, "-hide_banner", "-filters"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
                timeout=8,
            )
            if proc.returncode == 0:
                filt_out = proc.stdout or ""
                has_rubberband = "rubberband" in filt_out
                has_deesser = "deesser" in filt_out
                has_alimiter = "alimiter" in filt_out
        except Exception:
            has_rubberband = False

    if has_ffmpeg and has_rubberband:
        dsp_mode = "rubberband"
    elif has_ffmpeg:
        dsp_mode = "fallback"
    else:
        dsp_mode = "none"

    _CAPABILITIES_CACHE = {
        "ffmpeg": has_ffmpeg,
        "ffprobe": has_ffprobe,
        "rubberband": has_rubberband,
        "deesser": has_deesser,
        "alimiter": has_alimiter,
        "dsp_mode": dsp_mode,
        "ffmpeg_path": ffmpeg_path,
        "ffprobe_path": ffprobe_path,
    }
    return dict(_CAPABILITIES_CACHE)


def compute_auto_dsp_from_form(form_dict: dict[str, Any]) -> dict[str, Any]:
    """Map Voice Design Form attributes to realistic default vocal-tract DSP parameters."""
    age = int(form_dict.get("age", 30) or 30)
    resonance = str(form_dict.get("resonance", "balanced_baritone"))
    texture = str(form_dict.get("texture", "clean_smooth"))
    pacing = str(form_dict.get("pacing", "medium_steady"))

    formant_st = 0.0
    pitch_st = 0.0
    bass_db = 0.0
    presence_db = 0.0
    speed = 1.0

    if age >= 42:
        formant_st -= 0.7
        pitch_st -= 0.8
    elif age >= 33:
        formant_st -= 0.3
        pitch_st -= 0.3
    elif age <= 24:
        formant_st += 0.4
        pitch_st += 0.4

    if resonance == "deep_chest":
        formant_st -= 0.8
        pitch_st -= 0.7
        bass_db += 3.0
    elif resonance == "balanced_baritone":
        formant_st -= 0.3
        bass_db += 1.5
    elif resonance == "warm_mid":
        bass_db += 1.0
    elif resonance == "bright_clear":
        formant_st += 0.5
        presence_db += 2.5

    if texture == "slightly_raspy":
        bass_db += 1.0
        presence_db += 1.5
    elif texture == "crisp_articulate":
        presence_db += 2.5
    elif texture == "velvet_authoritative":
        bass_db += 2.5
        presence_db += 1.0
    elif texture == "soft_breathy":
        presence_db -= 0.5

    if pacing == "slow_reflective":
        speed = 0.93
    elif pacing == "slow_measured":
        speed = 0.96
    elif pacing == "medium_steady":
        speed = 1.0
    elif pacing == "medium_dynamic":
        speed = 1.04
    elif pacing == "fast_punchy":
        speed = 1.10

    return {
        "formant_semitones": round(max(-3.5, min(3.5, formant_st)), 2),
        "pitch_semitones": round(max(-4.0, min(4.0, pitch_st)), 2),
        "bass_db": round(max(-6.0, min(9.0, bass_db)), 1),
        "presence_db": round(max(-6.0, min(8.0, presence_db)), 1),
        "speed": round(max(0.80, min(1.25, speed)), 2),
        "low_cut": True,
        "denoise": False,
        "normalize_lufs": True,
        "target_lufs": -16.0,
    }


def _require_bin(name: str) -> str:
    caps = get_audio_capabilities()
    key = f"{name}_path"
    resolved = caps.get(key) or resolve_media_bin(name)
    if not resolved:
        raise RuntimeError(
            f"Máy hiện chưa có {name}. Cài bằng `winget install Gyan.FFmpeg` "
            f"hoặc chép {name}.exe vào thư mục `bin/` cạnh ứng dụng."
        )
    return str(resolved)


def _run_subprocess(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    resolved_cmd = list(cmd)
    if resolved_cmd and resolved_cmd[0] in ("ffmpeg", "ffprobe"):
        resolved_cmd[0] = _require_bin(resolved_cmd[0])
    proc = subprocess.run(
        resolved_cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg/FFprobe failed ({proc.returncode}): {(proc.stderr or '').strip()}")
    return proc


def probe_audio_info(file_path: str | Path) -> dict[str, Any]:
    """Probe duration, sample rate, and channel count with ffprobe."""
    path_str = str(file_path)
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        path_str,
    ]
    proc = _run_subprocess(cmd)
    data = json.loads(proc.stdout or "{}")
    fmt = data.get("format") or {}
    streams = data.get("streams") or []
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})
    duration_raw = fmt.get("duration") or audio_stream.get("duration") or 0
    return {
        "duration_sec": round(float(duration_raw), 2),
        "sample_rate": int(audio_stream.get("sample_rate") or 24000),
        "channels": int(audio_stream.get("channels") or 1),
    }


def _wav_duration(wav_path: str | Path) -> float:
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate() or 1
        return round(frames / float(rate), 2)


def _append_atempo_chain(filters: list[str], tempo: float) -> None:
    """Decompose tempo outside [0.5, 2.0] into safe atempo stages."""
    remaining = max(0.5, min(2.0, tempo))
    if abs(remaining - 1.0) >= 0.01:
        filters.append(f"atempo={remaining:.4f}")


def _extract_loudnorm_stats(stderr_text: str) -> dict[str, float] | None:
    """Parse EBU R128 loudnorm Pass 1 JSON stats from FFmpeg stderr."""
    matches = list(re.finditer(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr_text or "", re.DOTALL))
    if not matches:
        return None
    try:
        data = json.loads(matches[-1].group(0))
        keys = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
        parsed: dict[str, float] = {}
        for k in keys:
            val = float(data[k])
            if not math.isfinite(val):
                return None
            parsed[k] = val
        return parsed
    except Exception:
        return None


def _measure_loudnorm_stats(input_path: Path, target_lufs: float = -16.0) -> dict[str, float] | None:
    """Run EBU R128 loudnorm Pass 1 (-loglevel info) and parse JSON stats from stderr."""
    ffmpeg_bin = _require_bin("ffmpeg")
    pass1_cmd = [
        ffmpeg_bin,
        "-hide_banner",
        "-loglevel",
        "info",
        "-nostats",
        "-i",
        str(input_path),
        "-af",
        f"loudnorm=I={target_lufs:.1f}:TP=-1.5:LRA=11:print_format=json",
        "-f",
        "null",
        "-",
    ]
    pass1_proc = subprocess.run(
        pass1_cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if pass1_proc.returncode != 0:
        return None
    return _extract_loudnorm_stats(pass1_proc.stderr)


def _apply_two_pass_loudnorm(
    input_wav: Path,
    output_wav: Path,
    target_lufs: float,
    sample_rate: int = TARGET_SAMPLE_RATE,
) -> str:
    """Apply Two-Pass linear EBU R128 loudnorm with single-pass fallback for very short clips."""
    stats = _measure_loudnorm_stats(input_wav, target_lufs=target_lufs)
    if stats is not None:
        pass2_filter = (
            f"loudnorm=I={target_lufs:.1f}:TP=-1.5:LRA=11:"
            f"measured_I={stats['input_i']:.4f}:"
            f"measured_TP={stats['input_tp']:.4f}:"
            f"measured_LRA={stats['input_lra']:.4f}:"
            f"measured_thresh={stats['input_thresh']:.4f}:"
            f"offset={stats['target_offset']:.4f}:"
            "linear=true"
        )
        loudnorm_mode = "two-pass"
    else:
        pass2_filter = f"loudnorm=I={target_lufs:.1f}:TP=-1.5:LRA=11"
        loudnorm_mode = "single-pass-fallback"

    cmd_pass2 = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(input_wav),
        "-af",
        pass2_filter,
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-c:a",
        "pcm_s16le",
        str(output_wav),
    ]
    _run_subprocess(cmd_pass2)
    return loudnorm_mode


def apply_vocal_dsp(
    input_path: str | Path,
    output_path: str | Path,
    params: dict[str, Any] | None = None,
    sample_rate: int = TARGET_SAMPLE_RATE,
) -> dict[str, Any]:
    """Apply Formant Shift, Pitch, Tempo, Studio EQ, De-esser, Dynamics, and Two-Pass LUFS normalization."""
    p = params or {}
    pitch_st = max(-4.0, min(4.0, float(p.get("pitch_semitones", 0.0))))
    formant_st = max(-3.5, min(3.5, float(p.get("formant_semitones", 0.0))))
    bass_db = max(-6.0, min(9.0, float(p.get("bass_db", 0.0))))
    presence_db = max(-6.0, min(8.0, float(p.get("presence_db", 0.0))))
    speed = max(0.80, min(1.25, float(p.get("speed", 1.0))))
    low_cut = bool(p.get("low_cut", True))
    denoise = bool(p.get("denoise", False))
    deess = bool(p.get("deess", False))
    normalize_lufs = bool(p.get("normalize_lufs", True))
    try:
        target_lufs = max(-23.0, min(-12.0, float(p.get("target_lufs", -16.0))))
    except (TypeError, ValueError):
        target_lufs = -16.0

    caps = get_audio_capabilities()
    use_rubberband = bool(caps.get("rubberband"))
    dsp_mode = "rubberband" if use_rubberband else "fallback"

    filters: list[str] = []

    if low_cut:
        filters.append("highpass=f=80")
    if denoise:
        filters.append("afftdn=nr=10:nf=-38")

    pitch_ratio = math.pow(2.0, pitch_st / 12.0)
    formant_ratio = math.pow(2.0, formant_st / 12.0)

    if use_rubberband:
        if abs(formant_st) >= 0.05:
            # Stage 1 shifts both formants & pitch; Stage 2 restores target pitch & tempo while preserving shifted formants.
            stage2_pitch = pitch_ratio / formant_ratio
            filters.append(
                f"rubberband=pitch={formant_ratio:.6f}:formant=shifted:pitchq=quality:smoothing=on:transients=crisp"
            )
            filters.append(
                f"rubberband=pitch={stage2_pitch:.6f}:tempo={speed:.4f}:formant=preserved:pitchq=quality:smoothing=on:transients=crisp"
            )
        elif abs(pitch_st) >= 0.05 or abs(speed - 1.0) >= 0.01:
            filters.append(
                f"rubberband=pitch={pitch_ratio:.6f}:tempo={speed:.4f}:formant=preserved:pitchq=quality:smoothing=on:transients=crisp"
            )
    else:
        # Universal FFmpeg fallback when librubberband is not compiled into FFmpeg.
        in_sr = 24000
        try:
            if caps.get("ffprobe"):
                in_sr = int(probe_audio_info(input_path).get("sample_rate") or 24000)
        except Exception:
            in_sr = 24000

        if abs(pitch_st) >= 0.05:
            shifted_sr = max(8000, int(round(in_sr * pitch_ratio)))
            filters.append(f"asetrate={shifted_sr}")
            filters.append(f"aresample={sample_rate}")
            target_tempo = speed / pitch_ratio
            _append_atempo_chain(filters, target_tempo)
        elif abs(speed - 1.0) >= 0.01:
            _append_atempo_chain(filters, speed)

        if abs(formant_st) >= 0.05:
            low_mid_gain = max(-6.0, min(6.0, -formant_st * 1.3))
            upper_mid_gain = max(-6.0, min(6.0, formant_st * 1.5))
            filters.append(f"equalizer=f=900:t=q:w=1.1:g={low_mid_gain:.2f}")
            filters.append(f"equalizer=f=2700:t=q:w=1.2:g={upper_mid_gain:.2f}")

    if abs(bass_db) >= 0.1:
        filters.append(f"equalizer=f=135:t=q:w=0.9:g={bass_db:.2f}")
    if abs(presence_db) >= 0.1:
        filters.append(f"equalizer=f=3400:t=q:w=1.0:g={presence_db:.2f}")

    if deess:
        if caps.get("deesser"):
            filters.append("deesser=i=0.35:m=0.45:f=0.5:s=o")
        else:
            filters.append("equalizer=f=6800:t=q:w=1.8:g=-2.5")

    filters.append("acompressor=threshold=-18dB:ratio=2.2:attack=5:release=120")
    if not normalize_lufs and caps.get("alimiter"):
        filters.append("alimiter=limit=0.95:attack=5:release=50")

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="voice_dsp_"))

    try:
        stage1_wav = tmp_dir / "stage1.wav"
        stage1_af = ",".join(filters) if filters else "anull"
        cmd_stage1 = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(input_path),
            "-af",
            stage1_af,
            "-ac",
            "1",
            "-ar",
            str(sample_rate),
            "-c:a",
            "pcm_s16le",
            str(stage1_wav),
        ]
        _run_subprocess(cmd_stage1)

        if not normalize_lufs:
            shutil.move(str(stage1_wav), str(out_path))
            return {
                "output_path": str(out_path),
                "duration_sec": _wav_duration(out_path),
                "dsp_mode": dsp_mode,
                "loudnorm_mode": "off",
                "target_lufs": None,
                "deess": deess,
            }

        loudnorm_mode = _apply_two_pass_loudnorm(stage1_wav, out_path, target_lufs, sample_rate)

        return {
            "output_path": str(out_path),
            "duration_sec": _wav_duration(out_path),
            "dsp_mode": dsp_mode,
            "loudnorm_mode": loudnorm_mode,
            "target_lufs": target_lufs,
            "deess": deess,
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def concat_wav_files(
    wav_paths: list[Path],
    output_wav_path: str | Path,
    gap_sec: float = 0.24,
    sample_rate: int = TARGET_SAMPLE_RATE,
    trim_edge_silence: bool = False,
) -> dict[str, Any]:
    """Normalize format of multiple audio files and concatenate smoothly with Hann fades."""
    if not wav_paths:
        raise ValueError("Danh sách file để ghép đang trống.")

    out_path = Path(output_wav_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="voice_concat_"))
    pcm_chunks: list[bytes] = []

    try:
        for idx, src in enumerate(wav_paths):
            src_path = Path(src)
            if not src_path.exists():
                continue

            norm_wav = src_path
            needs_convert = src_path.suffix.lower() != ".wav"
            if not needs_convert:
                try:
                    with wave.open(str(src_path), "rb") as wf:
                        if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or wf.getframerate() != sample_rate:
                            needs_convert = True
                except Exception:
                    needs_convert = True

            if needs_convert:
                norm_wav = tmp_dir / f"norm_{idx}.wav"
                _run_subprocess(
                    [
                        "ffmpeg",
                        "-y",
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-i",
                        str(src_path),
                        "-ac",
                        "1",
                        "-ar",
                        str(sample_rate),
                        "-c:a",
                        "pcm_s16le",
                        str(norm_wav),
                    ]
                )

            with wave.open(str(norm_wav), "rb") as wf:
                frames = wf.readframes(wf.getnframes())
            if frames:
                if trim_edge_silence:
                    frames = _trim_pcm16_edge_silence(frames, sample_rate)
                pcm_chunks.append(_apply_linear_fade_pcm16(frames, sample_rate, fade_ms=12))

        if not pcm_chunks:
            raise ValueError("Không có dữ liệu âm thanh hợp lệ để ghép.")

        silence_bytes = b"\x00\x00" * int(sample_rate * max(0.0, gap_sec))
        with wave.open(str(out_path), "wb") as out_wf:
            out_wf.setnchannels(1)
            out_wf.setsampwidth(2)
            out_wf.setframerate(sample_rate)
            for idx, chunk in enumerate(pcm_chunks):
                out_wf.writeframes(chunk)
                if silence_bytes and idx < len(pcm_chunks) - 1:
                    out_wf.writeframes(silence_bytes)

        return {
            "output_path": str(out_path),
            "duration_sec": _wav_duration(out_path),
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _trim_pcm16_edge_silence(
    raw_bytes: bytes,
    sample_rate: int,
    threshold_dbfs: float = -42.0,
    frame_ms: int = 10,
    pad_ms: int = 40,
) -> bytes:
    """Trim leading/trailing silence by 10ms RMS while preserving a 40ms safety pad."""
    samples = array.array("h")
    samples.frombytes(raw_bytes)
    n = len(samples)
    frame_len = max(1, int(sample_rate * frame_ms / 1000.0))
    if n <= frame_len:
        return raw_bytes

    thresh_amp = 32768.0 * (10.0 ** (threshold_dbfs / 20.0))
    first_voiced: int | None = None
    last_voiced: int | None = None
    for start in range(0, n, frame_len):
        end = min(n, start + frame_len)
        cnt = end - start
        energy = sum(samples[i] * samples[i] for i in range(start, end))
        rms = math.sqrt(energy / float(cnt))
        if rms >= thresh_amp:
            if first_voiced is None:
                first_voiced = start
            last_voiced = end

    if first_voiced is None or last_voiced is None:
        return raw_bytes

    pad_samples = int(sample_rate * pad_ms / 1000.0)
    lo = max(0, first_voiced - pad_samples)
    hi = min(n, last_voiced + pad_samples)
    return samples[lo:hi].tobytes()


def _apply_linear_fade_pcm16(raw_bytes: bytes, sample_rate: int, fade_ms: int = 12) -> bytes:
    """Apply short Hann (raised-cosine) fade-in/fade-out to 16-bit mono PCM bytes to avoid splice clicks."""
    samples = array.array("h")
    samples.frombytes(raw_bytes)
    n = len(samples)
    fade_len = min(int(sample_rate * fade_ms / 1000.0), n // 4)
    if fade_len <= 0:
        return raw_bytes
    for i in range(fade_len):
        factor = 0.5 * (1.0 - math.cos(math.pi * i / float(fade_len)))
        samples[i] = int(samples[i] * factor)
        samples[n - 1 - i] = int(samples[n - 1 - i] * factor)
    return samples.tobytes()


def master_multi_samples(
    items: list[dict[str, Any]],
    output_wav_path: str | Path,
    trim_silence: bool = True,
    denoise: bool = True,
    normalize_lufs: bool = True,
    gap_sec: float = 0.30,
) -> dict[str, Any]:
    """Trim accurately, denoise, strip silences, Two-Pass normalize each sample, and concatenate into one 24kHz WAV."""
    if not items:
        raise ValueError("Cần ít nhất 1 file âm thanh mẫu.")

    Path(output_wav_path).parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="voice_master_"))
    segment_pcm_chunks: list[bytes] = []

    try:
        for idx, item in enumerate(items):
            src_path = Path(item["file_path"])
            if not src_path.exists():
                raise FileNotFoundError(f"Không tìm thấy file: {src_path}")

            seg_wav = tmp_dir / f"seg_{idx}.wav"
            stage1_target = tmp_dir / f"seg_raw_{idx}.wav" if normalize_lufs else seg_wav
            cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src_path)]

            start_sec = item.get("start_sec")
            end_sec = item.get("end_sec")
            start_val = max(0.0, float(start_sec)) if start_sec is not None else 0.0

            if end_sec is not None and float(end_sec) > 0:
                duration_val = float(end_sec) - start_val
                if duration_val <= 0.05:
                    raise ValueError(f"Khoảng thời gian cắt của mẫu #{idx + 1} không hợp lệ (Đến giây phải lớn hơn Từ giây).")
                cmd.extend(["-ss", f"{start_val:.3f}", "-t", f"{duration_val:.3f}"])
            elif start_val > 0:
                cmd.extend(["-ss", f"{start_val:.3f}"])

            filters = ["highpass=f=75"]
            if denoise:
                filters.append("afftdn=nr=10:nf=-38")
            if trim_silence:
                filters.append(
                    "silenceremove=start_periods=1:start_duration=0.08:start_threshold=-42dB:"
                    "stop_periods=-1:stop_duration=0.35:stop_threshold=-42dB"
                )

            cmd.extend(
                [
                    "-af",
                    ",".join(filters),
                    "-ac",
                    "1",
                    "-ar",
                    str(TARGET_SAMPLE_RATE),
                    "-c:a",
                    "pcm_s16le",
                    str(stage1_target),
                ]
            )
            _run_subprocess(cmd)

            if normalize_lufs:
                _apply_two_pass_loudnorm(stage1_target, seg_wav, target_lufs=-16.0, sample_rate=TARGET_SAMPLE_RATE)

            with wave.open(str(seg_wav), "rb") as wf:
                frames = wf.readframes(wf.getnframes())
            if frames:
                segment_pcm_chunks.append(_apply_linear_fade_pcm16(frames, TARGET_SAMPLE_RATE, fade_ms=12))

        if not segment_pcm_chunks:
            raise ValueError("Các đoạn sau khi cắt đều trống, hãy mở rộng khoảng thời gian hoặc tắt cắt khoảng lặng.")

        silence_bytes = b"\x00\x00" * int(TARGET_SAMPLE_RATE * gap_sec)
        with wave.open(str(output_wav_path), "wb") as out_wf:
            out_wf.setnchannels(1)
            out_wf.setsampwidth(2)
            out_wf.setframerate(TARGET_SAMPLE_RATE)
            for idx, chunk in enumerate(segment_pcm_chunks):
                out_wf.writeframes(chunk)
                if idx < len(segment_pcm_chunks) - 1:
                    out_wf.writeframes(silence_bytes)

        return {
            "output_path": str(output_wav_path),
            "duration_sec": _wav_duration(output_wav_path),
            "segment_count": len(segment_pcm_chunks),
            "sample_rate": TARGET_SAMPLE_RATE,
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def analyze_voice_sample(file_path: str | Path) -> dict[str, Any]:
    """Estimate acoustic voice characteristics (F0 Hz, RMS dBFS, brightness, suggested DSP) offline."""
    src_path = Path(file_path)
    if not src_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {src_path}")

    info = probe_audio_info(src_path)
    tmp_dir = Path(tempfile.mkdtemp(prefix="voice_analyze_"))
    sr = 16000
    pcm_wav = tmp_dir / "analyze_16k.wav"

    try:
        cmd = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(src_path),
            "-t",
            "25",
            "-af",
            "highpass=f=60",
            "-ac",
            "1",
            "-ar",
            str(sr),
            "-c:a",
            "pcm_s16le",
            str(pcm_wav),
        ]
        _run_subprocess(cmd)

        with wave.open(str(pcm_wav), "rb") as wf:
            raw = wf.readframes(wf.getnframes())
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    samples = array.array("h")
    samples.frombytes(raw)
    n = len(samples)
    if n < sr // 4:
        return {
            **info,
            "estimated_f0_hz": 140.0,
            "rms_dbfs": -24.0,
            "brightness_ratio": 0.35,
            "inferred_gender": "male",
            "inferred_age": 32,
            "inferred_resonance": "balanced_baritone",
            "suggested_dsp": compute_auto_dsp_from_form(
                {"age": 32, "resonance": "balanced_baritone", "texture": "clean_smooth", "pacing": "medium_steady"}
            ),
            "summary_vi": "Mẫu quá ngắn để đo âm học sâu; dùng thông số cân bằng mặc định.",
        }

    floats = [s / 32768.0 for s in samples]
    frame_len = int(sr * 0.030)  # 30 ms
    hop_len = int(sr * 0.030)    # 30 ms
    min_lag = int(sr / 340.0)
    max_lag = int(sr / 65.0)

    f0_candidates: list[float] = []
    voiced_rms_list: list[float] = []
    brightness_list: list[float] = []

    for start in range(0, n - frame_len - 1, hop_len):
        frame = floats[start : start + frame_len]
        mean_val = sum(frame) / frame_len
        centered = [x - mean_val for x in frame]
        energy = sum(x * x for x in centered)
        rms = math.sqrt(energy / frame_len)
        if rms < 0.018:
            continue

        voiced_rms_list.append(rms)
        diff_energy = sum((centered[i] - centered[i - 1]) ** 2 for i in range(1, frame_len))
        brightness_list.append(math.sqrt(diff_energy / max(energy, 1e-9)))

        best_corr = 0.0
        best_lag = 0
        for lag in range(min_lag, min(max_lag, frame_len - 1)):
            limit = frame_len - lag
            num = 0.0
            den1 = 0.0
            den2 = 0.0
            for i in range(0, limit, 2):
                a = centered[i]
                b = centered[i + lag]
                num += a * b
                den1 += a * a
                den2 += b * b
            denom = math.sqrt(den1 * den2)
            if denom > 1e-8:
                corr = num / denom
                if corr > best_corr:
                    best_corr = corr
                    best_lag = lag

        if best_corr >= 0.42 and best_lag > 0:
            f0_candidates.append(sr / float(best_lag))
            if len(f0_candidates) >= 45:
                break

    f0_hz = round(statistics.median(f0_candidates), 1) if f0_candidates else 142.0
    avg_rms = statistics.mean(voiced_rms_list) if voiced_rms_list else 0.05
    rms_dbfs = round(20.0 * math.log10(max(avg_rms, 1e-5)), 1)
    brightness = round(statistics.median(brightness_list), 3) if brightness_list else 0.38

    inferred_gender = "male" if f0_hz < 172.0 else "female"
    base_f0 = 132.0 if inferred_gender == "male" else 215.0

    # Relative semitone delta compared to Edge-TTS base speaker pitch
    pitch_delta = 12.0 * math.log2(max(55.0, f0_hz) / base_f0)
    pitch_st = round(max(-2.5, min(2.5, pitch_delta)), 2)

    if inferred_gender == "male":
        if f0_hz < 118.0:
            resonance = "deep_chest"
            inferred_age = 38
            formant_st = -0.9
        elif f0_hz < 142.0:
            resonance = "balanced_baritone"
            inferred_age = 32
            formant_st = -0.3
        else:
            resonance = "bright_clear" if brightness >= 0.42 else "warm_mid"
            inferred_age = 26
            formant_st = 0.2
    else:
        if f0_hz < 195.0:
            resonance = "warm_mid"
            inferred_age = 34
            formant_st = -0.4
        else:
            resonance = "bright_clear"
            inferred_age = 27
            formant_st = 0.3

    bass_db = 3.0 if brightness < 0.34 else (1.5 if brightness < 0.44 else 0.0)
    presence_db = 2.0 if brightness >= 0.44 else 1.0

    suggested_dsp = {
        "formant_semitones": round(max(-1.8, min(1.8, formant_st)), 2),
        "pitch_semitones": pitch_st,
        "bass_db": round(bass_db, 1),
        "presence_db": round(presence_db, 1),
        "speed": 1.0,
        "low_cut": True,
        "denoise": rms_dbfs < -30.0,
        "normalize_lufs": True,
        "target_lufs": -16.0,
    }

    gender_vi = "Nam" if inferred_gender == "male" else "Nữ"
    res_vi = {
        "deep_chest": "trầm dày giọng ngực",
        "balanced_baritone": "trung trầm cân bằng",
        "warm_mid": "trung ấm dịu",
        "bright_clear": "thanh sáng rõ nét",
    }.get(resonance, resonance)

    summary_vi = f"{gender_vi} {res_vi} (~{f0_hz} Hz, mức âm {rms_dbfs} dBFS)"

    return {
        **info,
        "estimated_f0_hz": f0_hz,
        "rms_dbfs": rms_dbfs,
        "brightness_ratio": brightness,
        "inferred_gender": inferred_gender,
        "inferred_age": inferred_age,
        "inferred_resonance": resonance,
        "suggested_dsp": suggested_dsp,
        "summary_vi": summary_vi,
    }


def inspect_audio_quality(
    file_path: str | Path,
    target_lufs: float | None = None,
    long_pause_sec: float = 0.9,
    hook_delay_sec: float = 0.35,
) -> dict[str, Any]:
    """Inspect audio for clipping, DC offset, loudness, delayed opening hook, and abnormal long pauses."""
    src_path = Path(file_path)
    if not src_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {src_path}")

    ref_lufs = target_lufs if target_lufs is not None else -16.0
    stats = _measure_loudnorm_stats(src_path, target_lufs=ref_lufs)
    integrated_lufs = round(stats["input_i"], 2) if stats is not None else None
    true_peak_dbtp = round(stats["input_tp"], 2) if stats is not None else None
    lra = round(stats["input_lra"], 2) if stats is not None else None

    raw_pcm = b""
    sr = TARGET_SAMPLE_RATE
    loaded_direct = False
    if src_path.suffix.lower() == ".wav":
        try:
            with wave.open(str(src_path), "rb") as wf:
                if wf.getnchannels() == 1 and wf.getsampwidth() == 2:
                    sr = wf.getframerate() or TARGET_SAMPLE_RATE
                    raw_pcm = wf.readframes(wf.getnframes())
                    loaded_direct = True
        except Exception:
            loaded_direct = False

    if not loaded_direct:
        tmp_dir = Path(tempfile.mkdtemp(prefix="voice_qa_"))
        try:
            mono_wav = tmp_dir / "inspect_mono.wav"
            _run_subprocess(
                [
                    "ffmpeg",
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(src_path),
                    "-ac",
                    "1",
                    "-ar",
                    str(TARGET_SAMPLE_RATE),
                    "-c:a",
                    "pcm_s16le",
                    str(mono_wav),
                ]
            )
            with wave.open(str(mono_wav), "rb") as wf:
                sr = wf.getframerate() or TARGET_SAMPLE_RATE
                raw_pcm = wf.readframes(wf.getnframes())
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    samples = array.array("h")
    samples.frombytes(raw_pcm)
    n = len(samples)
    duration_sec = round(n / float(sr), 2) if n > 0 else 0.0
    max_abs = max((abs(s) for s in samples), default=0)
    peak_dbfs = round(20.0 * math.log10(max(max_abs, 1) / 32768.0), 2) if n > 0 else -96.0
    clip_samples = sum(1 for s in samples if abs(s) >= 32760)
    dc_offset = round(abs(sum(samples) / float(n)) / 32768.0, 5) if n > 0 else 0.0

    frame_len = max(1, int(sr * 0.020))
    sil_thresh = 32768.0 * (10.0 ** (-45.0 / 20.0))
    voiced_flags: list[bool] = []
    for start in range(0, n, frame_len):
        end = min(n, start + frame_len)
        energy = sum(samples[i] * samples[i] for i in range(start, end))
        rms = math.sqrt(energy / float(end - start))
        voiced_flags.append(rms >= sil_thresh)

    first_v = next((idx for idx, v in enumerate(voiced_flags) if v), None)
    last_v = next((idx for idx in range(len(voiced_flags) - 1, -1, -1) if voiced_flags[idx]), None)

    long_pauses: list[dict[str, float]] = []
    if first_v is None or last_v is None:
        leading_silence_sec = duration_sec
        trailing_silence_sec = 0.0
    else:
        leading_silence_sec = round(first_v * frame_len / float(sr), 2)
        trailing_silence_sec = round(max(0, n - (last_v + 1) * frame_len) / float(sr), 2)
        idx = first_v + 1
        while idx < last_v:
            if not voiced_flags[idx]:
                run_start = idx
                while idx < last_v and not voiced_flags[idx]:
                    idx += 1
                pause_dur = (idx - run_start) * frame_len / float(sr)
                if pause_dur >= long_pause_sec:
                    long_pauses.append(
                        {
                            "start_sec": round(run_start * frame_len / float(sr), 2),
                            "duration_sec": round(pause_dur, 2),
                        }
                    )
            else:
                idx += 1

    issues: list[str] = []
    if clip_samples > 0 or (true_peak_dbtp is not None and true_peak_dbtp > -0.5):
        issues.append(f"Bị vỡ đỉnh/clipping ({clip_samples} mẫu chạm ngưỡng, True Peak {true_peak_dbtp} dBTP).")
    if target_lufs is not None and integrated_lufs is not None and abs(integrated_lufs - target_lufs) > 2.0:
        issues.append(f"Âm lượng {integrated_lufs} LUFS lệch hơn ±2.0 LU so với đích {target_lufs:.1f} LUFS.")
    if leading_silence_sec > hook_delay_sec:
        issues.append(f"Câu Hook vào chậm ({leading_silence_sec}s im lặng đầu file > {hook_delay_sec}s).")
    if dc_offset > 0.02:
        issues.append(f"Lệch DC offset cao ({dc_offset}).")
    if long_pauses:
        stamps = ", ".join(f"{p['start_sec']}s ({p['duration_sec']}s)" for p in long_pauses[:5])
        issues.append(f"Có {len(long_pauses)} khoảng nghỉ dài >= {long_pause_sec}s tại: {stamps}.")

    return {
        "ok": len(issues) == 0,
        "duration_sec": duration_sec,
        "sample_rate": sr,
        "integrated_lufs": integrated_lufs,
        "true_peak_dbtp": true_peak_dbtp,
        "lra": lra,
        "peak_dbfs": peak_dbfs,
        "clip_samples": clip_samples,
        "dc_offset": dc_offset,
        "leading_silence_sec": leading_silence_sec,
        "trailing_silence_sec": trailing_silence_sec,
        "long_pauses": long_pauses,
        "issues": issues,
    }
