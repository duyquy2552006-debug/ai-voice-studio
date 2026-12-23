"""/verify trong 1 lệnh: chạy server thật ở port 8799, gọi các luồng chính qua HTTP, dừng và dọn sạch.

Chỉ dùng thư viện chuẩn. KHÔNG BAO GIỜ dùng port 8765 (instance người dùng đang chạy).
  python scripts/smoke_studio.py          # health, UI, profiles, upload→polish→tải, video→wav, 404
  python scripts/smoke_studio.py --tts    # thêm edge-tts (cần mạng) và Gemini (cần key) → thiếu thì BLOCKED
  python scripts/smoke_studio.py --edge   # thêm mở video.html bằng Edge chạy ẩn, chụp khung xem trước (thiếu Edge → BLOCKED)
  python scripts/smoke_studio.py --keep   # chạy xong để server sống cho người dùng xem UI, in PID để dừng
Mã thoát: 0 = SMOKE_OK, 1 = SMOKE_FAIL. Luôn in bảng kết quả, kể cả khi một luồng ném exception.
"""

from __future__ import annotations

import argparse
import http.client
import json
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
PORT = 8799
BASE = f"http://127.0.0.1:{PORT}"
UPLOADS = ROOT / "workspace_data" / "uploads"
OUTPUTS = ROOT / "workspace_data" / "outputs"
MOTION = ROOT / "workspace_data" / "motion"
LOG_TAIL = 30
EDGE_HOST = ("speech.platform.bing.com", 443)  # máy chủ edge-tts
EDGE_PATHS = [Path(d) / "Microsoft/Edge/Application/msedge.exe" for d in ("C:/Program Files (x86)", "C:/Program Files")]
BOARD = {"nen": (0x18, 0x40, 0x35), "chu": (0xF6, 0xF2, 0xE3), "nhan": (0xFF, 0xD3, 0x4E)}  # chủ đề "bang" trong mo_draw.js
ABBR_KEY, ABBR_READ = "KOLSMOKE", "cây ô eo xờ mốc"  # khóa riêng của smoke, không đè từ điển người dùng

sys.path.insert(0, str(ROOT / "tests"))


class Blocked(Exception):
    """Thiếu điều kiện bên ngoài (mạng/key) — không phải lỗi của thay đổi."""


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


def _reachable(host: tuple[str, int], timeout: float = 3) -> bool:
    try:
        with socket.create_connection(host, timeout=timeout):
            return True
    except OSError:
        return False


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
    ap.add_argument("--edge", action="store_true", help="mở trang video bằng Edge chạy ẩn")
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
    motions: list[str] = []
    health: dict[str, Any] = {}
    abbr_orig: list[dict[str, str]] = []  # từ điển thật của người dùng, khôi phục ở finally

    def run(name: str, flow: Callable[[], tuple[bool, str]]) -> None:
        try:
            ok, detail = flow()
            results.append((name, "PASS" if ok else "FAIL", detail))
        except Blocked as exc:
            results.append((name, "BLOCKED", str(exc)))
        except Exception as exc:  # một luồng hỏng không được làm mất bảng kết quả
            results.append((name, "FAIL", f"{type(exc).__name__}: {exc}"[:200]))

    def f_health() -> tuple[bool, str]:
        for _ in range(30):
            if proc.poll() is not None:
                return False, f"server thoát sớm (mã {proc.returncode})"
            try:
                code, raw = _http("GET", "/api/health", timeout=2)
                if code == 200:
                    health.update(json.loads(raw))
                    return bool(health.get("ok")), (
                        f"ffmpeg={health.get('ffmpeg')} rubberband={health.get('rubberband')} "
                        f"dsp_mode={health.get('dsp_mode')}")
            except OSError:  # URLError, timeout, connection refused
                pass
            time.sleep(0.5)
        return False, "server không lên trong 15s"

    def f_ui() -> tuple[bool, str]:
        code, raw = _http("GET", "/")
        return code == 200 and b"<html" in raw.lower(), f"GET / → {code}"

    def f_profiles() -> tuple[bool, str]:
        code, raw = _http("GET", "/api/profiles")
        n = len(json.loads(raw).get("profiles", [])) if code == 200 else 0
        return code == 200 and n >= 1, f"{n} hồ sơ"

    def f_polish() -> tuple[bool, str]:
        with tempfile.TemporaryDirectory() as td:
            wav = _make_synthetic_voice_wav(Path(td) / "probe.wav", duration_sec=2.0)
        code, raw = _http("POST", "/api/upload", wav,
                          {"Content-Type": "audio/wav", "x-filename": "smoke_probe.wav"})
        if code != 200:
            return False, f"/api/upload → {code} {raw[:200]!r}"
        fid = json.loads(raw)["file_id"]
        uploads.append(fid)
        code, raw = _http("POST", "/api/polish", {
            "file_id": fid, "dsp": {"normalize_lufs": True, "target_lufs": -16.0}})
        if code != 200:
            return False, f"/api/polish → {code} {raw[:200]!r}"
        pol = json.loads(raw)
        outputs.append(pol["filename"])
        dcode, _ = _http("GET", pol["audio_url"])
        gcode, _ = _http("GET", pol["original_url"])
        ok = pol.get("dsp_mode") == "rubberband" and pol.get("loudnorm_mode") == "two-pass" and dcode == gcode == 200
        return ok, f"dsp_mode={pol.get('dsp_mode')} loudnorm={pol.get('loudnorm_mode')} tải={dcode} gốc={gcode}"

    def f_video() -> tuple[bool, str]:
        from test_routes_logic import _make_test_video  # tái dùng video tổng hợp của test

        with tempfile.TemporaryDirectory() as td:
            mp4 = Path(td) / "probe.mp4"
            if not _make_test_video(mp4, with_audio=True):
                raise Blocked("máy chưa có ffmpeg để tạo video thử")
            body = mp4.read_bytes()
        code, raw = _http("POST", "/api/upload", body,
                          {"Content-Type": "application/octet-stream", "x-filename": "smoke_probe.mp4"})
        if code != 200:
            return False, f"/api/upload mp4 → {code} {raw[:200]!r}"
        up = json.loads(raw)
        uploads.append(up["file_id"])
        ok = up.get("from_video") is True and up["file_id"].endswith(".wav") and 2.5 <= up.get("duration_sec", 0) <= 3.5
        return ok, f"from_video={up.get('from_video')} → {up['file_id'][-20:]} {up.get('duration_sec')}s"

    def f_motion() -> tuple[bool, str]:
        for path in ("/video.html", "/motion/mo_core.js", "/motion/mo_page.js", "/fonts/BeVietnamPro-ExtraBold.ttf"):
            code, _ = _http("GET", path)
            if code != 200:
                return False, f"GET {path} → {code}"
        code, raw = _http("POST", "/api/motion/projects", {"title": "smoke"})
        if code != 200:
            return False, f"POST /api/motion/projects → {code} {raw[:200]!r}"
        pid = json.loads(raw)["project"]["id"]
        motions.append(pid)
        url = f"/api/motion/projects/{pid}"
        body = {"title": "smoke", "script": "- ý một", "scenes": [
            {"type": "bullets", "beats": [{"kind": "bullet", "text": "ý một", "line": 1}]}]}
        code, raw = _http("PUT", url, body)
        if code != 200:
            return False, f"PUT {url} → {code} {raw[:200]!r}"
        code, raw = _http("GET", url)
        got = json.loads(raw)["project"] if code == 200 else {}
        beat = (got.get("scenes") or [{"beats": [{}]}])[0]["beats"][0]
        bad, _ = _http("GET", "/api/motion/projects/..%5Cx")
        return got.get("script") == body["script"] and beat.get("line") == 1 and bad == 400, (
            f"lưu/đọc {code} id lạ={bad}")

    def f_edge() -> tuple[bool, str]:
        """Trang thật trong trình duyệt thật: font đã nạp, khung xem trước có nền bảng + chữ phấn + màu nhấn."""
        edge = next((e for e in EDGE_PATHS if e.exists()), None)
        if not edge:
            raise Blocked("máy không có Edge")
        import dsp

        core = (ROOT / "static" / "motion" / "mo_core.js").read_text(encoding="utf-8")
        sample = re.search(r"SAMPLE_SCRIPT = (\[.*?\])\.join", core, re.S)
        if not sample:
            return False, "không đọc được SAMPLE_SCRIPT trong mo_core.js"
        for old in motions:  # trang tự mở dự án sửa gần nhất; giờ lưu chỉ tới giây nên phải bỏ dự án của luồng motion
            shutil.rmtree(MOTION / Path(old).name, ignore_errors=True)
        code, raw = _http("POST", "/api/motion/projects",
                          {"title": "smoke edge", "script": "\n".join(json.loads(sample.group(1)))})
        if code != 200:
            return False, f"POST /api/motion/projects → {code}"
        motions.append(json.loads(raw)["project"]["id"])
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            shot = Path(td) / "trang.png"
            base = [str(edge), "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={td}/ho_so",
                    "--virtual-time-budget=5000", "--window-size=1400,1000"]
            dom = subprocess.run([*base, "--dump-dom", f"{BASE}/video.html"], capture_output=True, timeout=60,
                                 check=False).stdout.decode("utf-8", "replace")
            subprocess.run([*base, f"--screenshot={shot}", f"{BASE}/video.html"], capture_output=True, timeout=60, check=False)
            if not shot.exists():
                return False, "Edge không chụp được trang"
            rgb = subprocess.run([dsp.resolve_media_bin("ffmpeg") or "ffmpeg", "-v", "error", "-i", str(shot), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                 capture_output=True, timeout=60, check=True).stdout
        px = [rgb[i:i + 3] for i in range(0, len(rgb) - 2, 3)]
        near = {name: sum(all(abs(a - b) < 26 for a, b in zip(p, want)) for p in px) for name, want in BOARD.items()}
        font = 'data-font="ok"' in dom
        scenes = dom.count('class="mo-scene"')
        return font and scenes >= 6 and near["nen"] > 50_000 and near["chu"] > 1_000 and near["nhan"] > 200, (
            f"font={'ok' if font else 'LỖI'} {scenes} cảnh, điểm ảnh {near}")

    def f_chan_la() -> tuple[bool, str]:
        """Trang web lạ không vào được; gửi thô qua http.client để giữ nguyên Host và %2e%2e."""
        me = f"127.0.0.1:{PORT}"
        cases = [
            ("GET", "/api/health", {"Host": me, "Origin": BASE}, 200),
            ("GET", "/api/health", {"Host": me, "Origin": "https://trang-la.example"}, 403),
            ("POST", "/api/profiles/import", {"Host": me, "Origin": "https://trang-la.example"}, 403),
            ("GET", "/api/health", {"Host": f"trang-la.example:{PORT}"}, 403),
            ("GET", "/media/profiles.json", {"Host": me}, 404),
            ("GET", "/media/outputs/..%2Fprofiles.json", {"Host": me}, 404),
            ("GET", "/media/uploads/%2e%2e/profiles.json", {"Host": me}, 404),
            ("GET", "/media/outputs/..%5Cprofiles.json", {"Host": me}, 404),
        ]
        bad = []
        for method, path, headers, want in cases:
            conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=10)
            try:
                conn.request(method, path, headers=headers)
                resp = conn.getresponse()
                if resp.status != want or resp.getheader("access-control-allow-origin"):
                    bad.append(f"{method} {path} {headers} → {resp.status}")
            finally:
                conn.close()
        return not bad, "; ".join(bad)[:300] or f"{len(cases)} ca đúng"

    def f_404() -> tuple[bool, str]:
        code, _ = _http("POST", "/api/polish", {"file_id": "khong_ton_tai_smoke.wav", "dsp": {}})
        return code == 404, f"→ {code}"

    def f_abbr() -> tuple[bool, str]:
        code, raw = _http("GET", "/api/abbreviations")
        if code != 200:
            return False, f"GET → {code}"
        orig = json.loads(raw)["abbreviations"]
        if len(orig) >= 300:
            raise Blocked("từ điển của người dùng đã đủ 300 mục, không thêm được khóa thử")
        abbr_orig.append(orig)
        code, raw = _http("PUT", "/api/abbreviations", {"abbreviations": {**abbr_orig[0], ABBR_KEY: ABBR_READ}})
        ok = code == 200 and json.loads(raw)["abbreviations"].get(ABBR_KEY) == ABBR_READ
        return ok, f"PUT → {code}, {len(abbr_orig[0])} mục của người dùng giữ nguyên"

    def f_tts(engine: str) -> Callable[[], tuple[bool, str]]:
        def flow() -> tuple[bool, str]:
            # BLOCKED chỉ khi thiếu điều kiện bên ngoài, xác định TRƯỚC khi gọi API.
            # Mọi lỗi sau đó (kể cả 503 do DSP/ffmpeg/Gemini) là FAIL thật.
            if engine == "edge" and not _reachable(EDGE_HOST):
                raise Blocked(f"không kết nối được {EDGE_HOST[0]} (mất mạng?)")
            if engine == "gemini" and not health.get("gemini_api_configured"):
                raise Blocked("chưa có key trong ⚙️")
            code, raw = _http("POST", "/api/synthesize",
                              {"text": f"Xin chào {ABBR_KEY}, đây là bài kiểm tra.", "engine": engine})
            if code != 200:
                return False, f"{code} {raw.decode('utf-8', 'replace')[:160]}"
            body = json.loads(raw)
            outputs.append(body["filename"])
            # _synth_payload luôn có đủ khóa (giá trị mặc định) → kiểm giá trị thật từ engine.
            bad = [k for k, ok in (
                ("elapsed_sec", isinstance(body.get("elapsed_sec"), (int, float))),
                ("normalized_text", bool(body.get("normalized_text"))),
                ("warnings", isinstance(body.get("warnings"), list)),
                ("abbreviations", not abbr_orig or ABBR_READ in body.get("normalized_text", "")),
            ) if not ok]
            if bad:
                return False, f"200 nhưng sai/thiếu giá trị {bad}"
            return True, f"200 xử lý {body['elapsed_sec']}s"
        return flow

    try:
        run("health", f_health)
        if health:
            run("ui", f_ui)
            run("profiles", f_profiles)
            run("polish", f_polish)
            run("video", f_video)
            run("loi-404", f_404)
            run("abbr", f_abbr)
            run("motion", f_motion)
            run("chan-la", f_chan_la)
            if args.edge:
                run("edge", f_edge)
            if args.tts:
                run("tts-edge", f_tts("edge"))
                run("tts-gemini", f_tts("gemini"))
    finally:
        if abbr_orig:  # khôi phục từ điển thật; hỏng thì báo FAIL, không được làm mất bước dọn dẹp
            try:
                rcode, _ = _http("PUT", "/api/abbreviations", {"abbreviations": abbr_orig[0]})
            except OSError as exc:
                rcode = f"{type(exc).__name__}"
            if rcode != 200:
                results.append(("abbr-khoi-phuc", "FAIL", f"PUT → {rcode}: còn khóa {ABBR_KEY} trong từ điển"))
        for fid in uploads:
            (UPLOADS / Path(fid).name).unlink(missing_ok=True)
        for name in outputs:
            (OUTPUTS / Path(name).name).unlink(missing_ok=True)
        for pid in motions:
            shutil.rmtree(MOTION / Path(pid).name, ignore_errors=True)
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
