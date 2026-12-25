"""End-to-end automated verification for AI Voice Studio v3.0."""

from __future__ import annotations

import builtins
import contextlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import symtable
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
from routes import common, guard, motion, motion_export, motion_luat, motion_read, motion_store, motion_voice, polish, system, video_input


def _drive_coro(coro: Any) -> Any:
    """Drive a coroutine without creating an asyncio event loop socketpair."""
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    finally:
        coro.close()
    raise RuntimeError("Coroutine suspended unexpectedly on I/O")


@contextlib.contextmanager
def _inline_threadpool() -> Any:
    """Run `await run_in_threadpool(fn, ...)` inline so `_drive_coro` never sees the coroutine suspend."""

    async def _inline(fn: Any, *args: Any, **kwargs: Any) -> Any:
        return fn(*args, **kwargs)

    with patch.object(polish, "run_in_threadpool", _inline), \
            patch.object(video_input, "run_in_threadpool", _inline):
        yield


class _MockRequest:
    def __init__(self, body_bytes: bytes, headers: dict[str, str] | None = None) -> None:
        self._body = body_bytes
        self.headers = headers or {}

    async def body(self) -> bytes:
        return self._body

    async def stream(self) -> Any:
        yield await self.body()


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


@_inline_threadpool()
def test_server_routes_e2e() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="avs_test_api_"))
    created_uploads: list[str] = []
    created_outputs: list[str] = []

    try:
        wav1 = _make_synthetic_voice_wav(tmp_dir / "s1.wav", duration_sec=2.0, f0_hz=132.0)
        wav2 = _make_synthetic_voice_wav(tmp_dir / "s2.wav", duration_sec=2.0, f0_hz=138.0)

        h = system.health()
        assert h["ok"] is True
        assert h["ffmpeg"] is True
        assert h["rubberband"] is True

        up1 = _drive_coro(polish.upload_audio(_MockRequest(wav1, {"x-filename": "sample_one.wav"})))
        up2 = _drive_coro(polish.upload_audio(_MockRequest(wav2, {"x-filename": "sample_two.wav"})))
        fid1 = up1["file_id"]
        fid2 = up2["file_id"]
        created_uploads.extend([fid1, fid2])

        pol = polish.polish_audio(
            polish.PolishRequest(
                file_id=fid1,
                dsp={"formant_semitones": -0.5, "normalize_lufs": True, "target_lufs": -16.0},
            )
        )
        assert pol["loudnorm_mode"] == "two-pass"
        assert pol["target_lufs"] == -16.0
        created_outputs.append(pol["filename"])

        batch = polish.polish_batch(
            polish.PolishBatchRequest(
                file_ids=[fid1, fid2],
                dsp={"formant_semitones": -0.3, "normalize_lufs": True, "target_lufs": -14.0},
            )
        )
        assert batch["count"] == 2
        zip_fname = Path(batch["zip_url"]).name
        created_outputs.append(zip_fname)
        for item in batch["items"]:
            created_outputs.append(Path(item["audio_url"]).name)
        zip_path = common.OUTPUTS_DIR / zip_fname
        assert zip_path.exists()
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
            assert len(names) == 2
            assert all(n.endswith(".wav") for n in names)

    finally:
        for fid in created_uploads:
            (common.UPLOADS_DIR / fid).unlink(missing_ok=True)
        for fname in created_outputs:
            (common.OUTPUTS_DIR / fname).unlink(missing_ok=True)
        shutil.rmtree(tmp_dir, ignore_errors=True)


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
    for name, want in (("static/video.html", short_version), ("AGENTS.md", f"({short_version})"), ("server.py", f'version="{src_version}"')):
        assert want in (ROOT_DIR / name).read_text(encoding="utf-8"), f"{name} chua doi sang {want}"
    for name in ("chay_voice_studio.bat", "chay_voice_studio.sh"):
        assert "8765/video.html" in (ROOT_DIR / name).read_text(encoding="utf-8"), f"{name} phai mo phong video"

    # Nút ở thanh bên VS Code gọi lệnh nào thì lệnh đó phải có trong extension.js.
    pkg_text = (ROOT_DIR / "vscode-voice-studio" / "package.json").read_text(encoding="utf-8")
    ext_js = (ROOT_DIR / "vscode-voice-studio" / "extension.js").read_text(encoding="utf-8")
    lenh = set(re.findall(r"(?:command:|\"command\": \")(aiVoiceStudio\.\w+)", pkg_text))
    assert len(lenh) >= 3 and all(f'registerCommand("{c}"' in ext_js for c in lenh), lenh
    for view in re.findall(r'"id": "(aiVoiceStudio\.\w+)"', pkg_text):
        assert f'registerTreeDataProvider("{view}"' in ext_js, view

    vsix_path = ROOT_DIR / "ai-voice-studio-vscode.vsix"
    assert vsix_path.exists()
    with zipfile.ZipFile(vsix_path, "r") as zf:
        names = set(zf.namelist())
        assert "extension.vsixmanifest" in names
        assert "extension/package.json" in names
        assert "extension/extension.js" in names
        pkg = json.loads(zf.read("extension/package.json").decode("utf-8"))
        assert pkg["version"] == "3.0.0"

    js_runtime = _find_js_runtime()
    if js_runtime:
        tmp_dir = Path(tempfile.mkdtemp(prefix="avs_v8_"))
        try:
            out_file = tmp_dir / "v8_result.txt"
            js_files = [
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


EXPECTED_ROUTES = {
    ("GET", "/api/health"), ("POST", "/api/cleanup"), ("POST", "/api/open-pro-window"),
    ("GET", "/api/abbreviations"), ("PUT", "/api/abbreviations"),
    ("POST", "/api/upload"), ("POST", "/api/polish"), ("POST", "/api/polish-batch"),
    ("GET", "/api/motion/voice-config"), ("POST", "/api/motion/voice-config"),
    ("POST", "/api/motion/projects/{project_id}/read"),
    ("GET", "/api/motion/projects"), ("POST", "/api/motion/projects"),
    ("GET", "/api/motion/projects/{project_id}"), ("PUT", "/api/motion/projects/{project_id}"),
    ("POST", "/api/motion/projects/{project_id}/take"), ("GET", "/api/motion/projects/{project_id}/takes/{name}"),
    ("POST", "/api/motion/projects/{project_id}/asset"), ("GET", "/api/motion/projects/{project_id}/assets/{name}"),
    ("POST", "/api/motion/projects/{project_id}/export/chunk"), ("POST", "/api/motion/projects/{project_id}/export/finish"),
    ("DELETE", "/api/motion/projects/{project_id}/export/{job}"), ("GET", "/api/motion/projects/{project_id}/exports/{name}"),
    ("GET", "/api/motion/projects/{project_id}/review"), ("POST", "/api/motion/projects/{project_id}/review"),
    ("GET", "/api/motion/projects/{project_id}/luat"),
}


def test_server_structure() -> None:
    """server.py + routes/*: no endpoint lost, static "/" mounted last, no unresolved global names."""
    from starlette.routing import Mount

    # From OpenAPI, not app.routes: newer FastAPI wraps included routers lazily (_IncludedRouter).
    got = {(m.upper(), p) for p, ops in server.app.openapi()["paths"].items() for m in ops}
    assert got == EXPECTED_ROUTES, f"thiếu {EXPECTED_ROUTES - got} · thừa {got - EXPECTED_ROUTES}"
    last = server.app.routes[-1]
    assert isinstance(last, Mount) and last.name == "static", "StaticFiles '/' phải mount sau mọi router"

    # No pyflakes in this repo: symtable catches a name used in any function but never defined/imported
    # (e.g. an import dropped while moving code), even for endpoints the e2e/smoke flows never call.
    def scopes(t: symtable.SymbolTable):
        yield t
        for c in t.get_children():
            yield from scopes(c)

    for mod in (server, common, guard, motion, motion_export, motion_luat, motion_read, motion_store, motion_voice, polish, system, video_input):
        table = symtable.symtable(Path(mod.__file__).read_text(encoding="utf-8"), mod.__file__, "exec")
        missing = sorted({
            s.get_name() for t in scopes(table) for s in t.get_symbols()
            if s.is_global() and s.is_referenced() and not s.get_name().startswith("__")
            and not hasattr(mod, s.get_name()) and not hasattr(builtins, s.get_name())
        })
        assert not missing, f"{mod.__name__}: tên chưa định nghĩa {missing}"


def test_mot_nguon_doc() -> None:
    """Chỉ còn 1 nguồn đọc: không file nào được gọi lại edge-tts, và app mở được khi máy không có gói đó."""
    con = [p.relative_to(ROOT_DIR).as_posix() for mau in ("*.py", "routes/*.py", "scripts/*.py", "static/*.js", "static/*.html", "static/motion/*.js",
                                                          "vscode-voice-studio/*.js*", "requirements.txt", "chay_*")
           for p in ROOT_DIR.glob(mau) if p.name != "dsp.py" and re.search(r"edge[-_]tts", p.read_text(encoding="utf-8", errors="replace"), re.I)]
    assert not con, f"con nhac edge-tts: {con}"
    code = "import sys; sys.modules['edge_tts'] = None; import server"
    proc = subprocess.run([sys.executable, "-c", code], cwd=ROOT_DIR, capture_output=True, text=True, timeout=60, check=False)
    assert proc.returncode == 0, proc.stderr[-400:]
    print("[OK] mot nguon doc, khong can edge-tts")


def main() -> None:
    test_mot_nguon_doc()
    test_server_structure()
    test_server_routes_e2e()
    test_frontend_and_vsix_integrity()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
