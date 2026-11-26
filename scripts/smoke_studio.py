"""/verify trong 1 lệnh: chạy server thật ở port 8799, gọi các luồng chính qua HTTP, dừng và dọn sạch.

Chỉ dùng thư viện chuẩn. KHÔNG BAO GIỜ dùng port 8765 (instance người dùng đang chạy).
  python scripts/smoke_studio.py          # health, UI, profiles, upload→polish→tải, 404
  python scripts/smoke_studio.py --tts    # thêm edge-tts (cần mạng) và Gemini (cần key) → thiếu thì BLOCKED
  python scripts/smoke_studio.py --keep   # chạy xong để server sống cho người dùng xem UI, in PID để dừng
Mã thoát: 0 = SMOKE_OK, 1 = SMOKE_FAIL.
"""

from __future__ import annotations

import argparse
import json
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PORT = 8799
BASE = f"http://127.0.0.1:{PORT}"
UPLOADS = ROOT / "workspace_data" / "uploads"
OUTPUTS = ROOT / "workspace_data" / "outputs"
LOG_TAIL = 30

sys.path.insert(0, str(ROOT / "tests"))


def _http(method: str, path: str, body: Any = None, headers: dict[str, str] | None = None,
          timeout: float = 120) -> tuple[int, bytes]:
    data = None
    hdrs = dict(headers or {})
    if isinstance(body, (bytes, bytearray)):
        data = bytes(body)
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def _port_busy() -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--tts", action="store_true", help="thử thêm edge-tts và Gemini TTS")
    ap.add_argument("--keep", action="store_true", help="giữ server chạy sau khi kiểm tra")
    args = ap.parse_args()

    if _port_busy():
        print(f"SMOKE_FAIL — port {PORT} đang bị chiếm (một lần chạy trước chưa dừng?).")
        return 1

    from test_studio_e2e import _make_synthetic_voice_wav  # tái dùng, không viết lại

    log_path = Path(tempfile.gettempdir()) / f"avs{PORT}.log"
    log_fh = open(log_path, "w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", str(PORT)],
        cwd=ROOT, stdout=log_fh, stderr=subprocess.STDOUT,
    )
    results: list[tuple[str, str, str]] = []  # (luồng, PASS|FAIL|BLOCKED, chi tiết)
    uploads: list[str] = []
    outputs: list[str] = []

    def record(name: str, ok: bool, detail: str = "", blocked: bool = False) -> None:
        results.append((name, "BLOCKED" if blocked else ("PASS" if ok else "FAIL"), detail))

    try:
        health: dict[str, Any] = {}
        for _ in range(30):
            if proc.poll() is not None:
                break
            try:
                code, raw = _http("GET", "/api/health", timeout=2)
                if code == 200:
                    health = json.loads(raw)
                    break
            except (urllib.error.URLError, OSError):
                pass
            time.sleep(0.5)
        record("health", bool(health.get("ok")),
               f"ffmpeg={health.get('ffmpeg')} rubberband={health.get('rubberband')} "
               f"dsp_mode={health.get('dsp_mode')}" if health else "server không lên trong 15s")

        if health:
            code, raw = _http("GET", "/")
            record("ui", code == 200 and b"<html" in raw.lower(), f"GET / → {code}")

            code, raw = _http("GET", "/api/profiles")
            n = len(json.loads(raw).get("profiles", [])) if code == 200 else 0
            record("profiles", code == 200 and n >= 1, f"{n} hồ sơ")

            with tempfile.TemporaryDirectory() as td:
                wav = _make_synthetic_voice_wav(Path(td) / "probe.wav", duration_sec=2.0)
            code, raw = _http("POST", "/api/upload", wav,
                              {"Content-Type": "audio/wav", "x-filename": "smoke_probe.wav"})
            if code == 200:
                fid = json.loads(raw)["file_id"]
                uploads.append(fid)
                code, raw = _http("POST", "/api/polish", {
                    "file_id": fid, "dsp": {"normalize_lufs": True, "target_lufs": -16.0}})
                if code == 200:
                    pol = json.loads(raw)
                    outputs.append(pol["filename"])
                    dcode, _ = _http("GET", pol["audio_url"])
                    ok = (pol.get("dsp_mode") == "rubberband"
                          and pol.get("loudnorm_mode") == "two-pass" and dcode == 200)
                    record("polish", ok, f"dsp_mode={pol.get('dsp_mode')} "
                           f"loudnorm={pol.get('loudnorm_mode')} tải={dcode}")
                else:
                    record("polish", False, f"/api/polish → {code} {raw[:200]!r}")
            else:
                record("polish", False, f"/api/upload → {code} {raw[:200]!r}")

            code, raw = _http("POST", "/api/polish", {"file_id": "khong_ton_tai_smoke.wav", "dsp": {}})
            record("loi-404", code == 404, f"→ {code}")

            if args.tts:
                for engine in ("edge", "gemini"):
                    if engine == "gemini" and not health.get("gemini_api_configured"):
                        record("tts-gemini", False, "chưa có key trong ⚙️", blocked=True)
                        continue
                    code, raw = _http("POST", "/api/synthesize",
                                      {"text": "Xin chào, đây là bài kiểm tra.", "engine": engine})
                    if code == 200:
                        outputs.append(json.loads(raw)["filename"])
                        record(f"tts-{engine}", True, "200")
                    else:
                        detail = raw.decode("utf-8", "replace")[:160]
                        record(f"tts-{engine}", False, f"{code} {detail}", blocked=code == 503)
    finally:
        for fid in uploads:
            (UPLOADS / Path(fid).name).unlink(missing_ok=True)
        for name in outputs:
            (OUTPUTS / Path(name).name).unlink(missing_ok=True)
        if not args.keep:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        log_fh.close()

    failed = any(status == "FAIL" for _, status, _ in results)
    for name, status, detail in results:
        print(f"{status:7} {name:11} {detail}")
    print("SMOKE_FAIL" if failed else "SMOKE_OK")
    if args.keep and proc.poll() is None:
        print(f"Server vẫn chạy: {BASE}  (dừng: Stop-Process -Id {proc.pid})")
    if failed:
        lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-LOG_TAIL:]
        print("=== log server ===\n" + "\n".join(lines))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
