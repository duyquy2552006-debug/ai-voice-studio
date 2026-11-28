"""End-to-end automated verification for AI Voice Studio v2.1."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
import zipfile
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import server


def _drive_coro(coro: Any) -> Any:
    """Drive a coroutine without creating an asyncio event loop socketpair."""
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    finally:
        coro.close()
    raise RuntimeError("Coroutine suspended unexpectedly on I/O")


class _MockRequest:
    def __init__(self, body_bytes: bytes, headers: dict[str, str] | None = None) -> None:
        self._body = body_bytes
        self.headers = headers or {}

    async def body(self) -> bytes:
        return self._body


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


def test_server_routes_e2e() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="avs_test_api_"))
    created_uploads: list[str] = []
    created_outputs: list[str] = []
    chat_cfg_existed = server.CHAT_CONFIG_FILE.exists()

    try:
        wav1 = _make_synthetic_voice_wav(tmp_dir / "s1.wav", duration_sec=2.0, f0_hz=132.0)
        wav2 = _make_synthetic_voice_wav(tmp_dir / "s2.wav", duration_sec=2.0, f0_hz=138.0)

        h = server.health()
        assert h["ok"] is True
        assert h["ffmpeg"] is True
        assert h["rubberband"] is True

        profs = server.list_profiles()
        assert len(profs["profiles"]) >= 3

        cfg = server.get_chat_config()
        assert cfg["model"] == "gemini-4-hydrogen"
        assert cfg["tts_model"] == "gemini-3.8-flash-tts"

        up1 = _drive_coro(server.upload_audio(_MockRequest(wav1, {"x-filename": "sample_one.wav"})))
        up2 = _drive_coro(server.upload_audio(_MockRequest(wav2, {"x-filename": "sample_two.wav"})))
        fid1 = up1["file_id"]
        fid2 = up2["file_id"]
        created_uploads.extend([fid1, fid2])

        ana = server.analyze_sample(server.AnalyzeSampleRequest(file_id=fid1))
        assert ana["inferred_gender"] == "male"

        pol = server.polish_audio(
            server.PolishRequest(
                file_id=fid1,
                dsp={"formant_semitones": -0.5, "normalize_lufs": True, "target_lufs": -16.0},
            )
        )
        assert pol["loudnorm_mode"] == "two-pass"
        assert pol["target_lufs"] == -16.0
        created_outputs.append(pol["filename"])

        batch = server.polish_batch(
            server.PolishBatchRequest(
                file_ids=[fid1, fid2],
                dsp={"formant_semitones": -0.3, "normalize_lufs": True, "target_lufs": -14.0},
            )
        )
        assert batch["count"] == 2
        zip_fname = Path(batch["zip_url"]).name
        created_outputs.append(zip_fname)
        for item in batch["items"]:
            created_outputs.append(Path(item["audio_url"]).name)
        zip_path = server.OUTPUTS_DIR / zip_fname
        assert zip_path.exists()
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
            assert len(names) == 2
            assert all(n.endswith(".wav") for n in names)

        master = server.master_samples(
            server.MasterSamplesRequest(
                items=[server.MasterItem(file_id=fid1, start_sec=0.0, end_sec=1.6)],
                voice_name="Test_Voice",
                script="Xin chào <short pause> Đây Là Kịch Bản Thử Nghiệm Tiếng Việt.",
                ref_text="Xin chào các bạn.",
            )
        )
        master_wav_name = Path(master["master_wav_url"]).name
        colab_name = Path(master["colab_url"]).name
        created_outputs.extend([master_wav_name, colab_name])
        assert (server.OUTPUTS_DIR / master_wav_name).exists()
        nb_json = json.loads((server.OUTPUTS_DIR / colab_name).read_text(encoding="utf-8"))
        assert nb_json["nbformat"] == 4
        cell3_src = "".join(nb_json["cells"][3]["source"])
        assert "split_vi_vivoice" in cell3_src
        assert ".lower()" in cell3_src

        dna_msg = '```json\n{"voiceName": "Giọng Test", "gender": "male", "age": 34, "ref_text": "Alo 1 2 3", "dsp": {"formant_semitones": -0.8, "target_lufs": -14}}\n```'
        dna_res = _drive_coro(server.chat_message(server.ChatMessageRequest(message=dna_msg, state={})))
        assert dna_res["action"]["type"] == "apply_dna"
        assert dna_res["action"]["data"]["dsp"]["target_lufs"] == -14.0

        tune_res = _drive_coro(
            server.chat_message(
                server.ChatMessageRequest(
                    message="trầm hơn, chuẩn youtube",
                    state={"dsp": {"formant_semitones": 0.0, "pitch_semitones": 0.0, "bass_db": 1.0, "presence_db": 1.0, "speed": 1.0}},
                )
            )
        )
        assert tune_res["action"]["type"] == "update_state"
        assert tune_res["action"]["data"]["dsp"]["target_lufs"] == -14.0
        assert tune_res["action"]["data"]["dsp"]["formant_semitones"] < 0.0
    finally:
        for fid in created_uploads:
            (server.UPLOADS_DIR / fid).unlink(missing_ok=True)
        for fname in created_outputs:
            (server.OUTPUTS_DIR / fname).unlink(missing_ok=True)
        if not chat_cfg_existed and server.CHAT_CONFIG_FILE.exists():
            server.CHAT_CONFIG_FILE.unlink(missing_ok=True)
        shutil.rmtree(tmp_dir, ignore_errors=True)


def test_server_synthesize_payload() -> None:
    fake_res = {
        "filename": "voice_fake.wav",
        "output_path": "unused",
        "duration_sec": 1.5,
        "elapsed_sec": 0.42,
        "base_voice": "Kore",
        "tts_model": "gemini-3.8-flash-tts",
        "dsp_mode": "rubberband",
        "loudnorm_mode": "two-pass",
        "target_lufs": -16.0,
        "chunks_count": 1,
        "engine": "gemini",
        "normalized_text": "Giảm hai mươi phần trăm <short pause> nhé.",
        "warnings": ["Style prompt quá dài, đã cắt."],
    }

    async def fake_synth(**kwargs: Any) -> dict[str, Any]:
        return dict(fake_res)

    with patch.object(server.tts_engine, "synthesize_with_dsp", fake_synth):
        out = _drive_coro(server.synthesize(server.SynthesizeRequest(text="Giảm 20% nhé.", engine="gemini")))
    assert out["audio_url"] == "/media/outputs/voice_fake.wav"
    for key in ("elapsed_sec", "tts_model", "normalized_text", "warnings", "engine", "chunks_count"):
        assert out[key] == fake_res[key], key

    # Missing optional keys from an older engine must not break the response.
    minimal = {"filename": "v.wav", "duration_sec": 1.0, "base_voice": "vi-VN-NamMinhNeural"}
    payload = server._synth_payload(minimal, "edge")
    assert payload["warnings"] == [] and payload["normalized_text"] == "" and payload["engine"] == "edge"

    assert server._normalize_voice_dna({"dsp": {"deess": True}})["dsp"]["deess"] is True
    defaults = server._normalize_voice_dna({})["dsp"]
    assert defaults["deess"] is False and defaults["low_cut"] is True and defaults["normalize_lufs"] is True


def _find_js_runtime() -> str | None:
    """JS engine for the V8 syntax check: VS Code's Electron (Windows laptops), else `node` (CI, Linux/macOS)."""
    code_exe = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Microsoft VS Code" / "Code.exe"
    if code_exe.is_file():
        return str(code_exe)
    return shutil.which("node")


def test_frontend_and_vsix_integrity() -> None:
    html_text = (ROOT_DIR / "static" / "index.html").read_text(encoding="utf-8")
    app_js = (ROOT_DIR / "static" / "app.js").read_text(encoding="utf-8")

    html_ids = set(re.findall(r'id="([^"]+)"', html_text))
    app_dom_refs = set(re.findall(r'\$\("([^"]+)"\)', app_js))
    missing_ids = sorted(app_dom_refs - html_ids)
    assert not missing_ids, f"Missing DOM IDs in index.html: {missing_ids}"

    # The app title must follow the extension version (bump both together).
    src_version = json.loads((ROOT_DIR / "vscode-voice-studio" / "package.json").read_text(encoding="utf-8"))["version"]
    short_version = "v" + ".".join(src_version.split(".")[:2])
    title = re.search(r"<title>(.*?)</title>", html_text).group(1)
    assert short_version in title, f"{short_version} missing from <title>: {title}"

    vsix_path = ROOT_DIR / "ai-voice-studio-vscode.vsix"
    assert vsix_path.exists()
    with zipfile.ZipFile(vsix_path, "r") as zf:
        names = set(zf.namelist())
        assert "extension.vsixmanifest" in names
        assert "extension/package.json" in names
        assert "extension/extension.js" in names
        pkg = json.loads(zf.read("extension/package.json").decode("utf-8"))
        assert pkg["version"] == "2.1.0"

    js_runtime = _find_js_runtime()
    if js_runtime:
        tmp_dir = Path(tempfile.mkdtemp(prefix="avs_v8_"))
        try:
            out_file = tmp_dir / "v8_result.txt"
            js_files = [
                str(ROOT_DIR / "static" / "presets.js"),
                str(ROOT_DIR / "static" / "app.js"),
                str(ROOT_DIR / "vscode-voice-studio" / "extension.js"),
            ]
            checker = (
                "const fs=require('fs'),vm=require('vm');"
                f"const files={json.dumps(js_files)};"
                "for(const f of files){new vm.Script(fs.readFileSync(f,'utf8'),{filename:f});}"
                f"fs.writeFileSync({json.dumps(str(out_file))},'V8_SYNTAX_OK');"
            )
            env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1"}
            proc = subprocess.run([js_runtime, "-e", checker], env=env, capture_output=True, text=True, check=False, timeout=15)
            assert proc.returncode == 0, f"V8 syntax check failed: {proc.stderr}"
            assert out_file.exists() and out_file.read_text(encoding="utf-8") == "V8_SYNTAX_OK"
            print("V8_SYNTAX_OK")
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> None:
    test_server_routes_e2e()
    test_server_synthesize_payload()
    test_frontend_and_vsix_integrity()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
