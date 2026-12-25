"""Test xuất MP4 (routes/motion_export.py + static/motion/mo_export.js): FFmpeg tự tạo hình mã hóa sẵn, 2 bản thu giả."""

from __future__ import annotations

import asyncio
import json
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from fastapi import HTTPException  # noqa: E402

import dsp  # noqa: E402
from routes import motion_export, motion_store  # noqa: E402
from test_studio_e2e import _find_js_runtime  # noqa: E402

FRAMES = 150  # 5 giây
T1, T2, T3 = "20260101-000000-aaaaaa.wav", "20260101-000001-bbbbbb.wav", "20260101-000002-cccccc.wav"


class _Req:
    def __init__(self, data: bytes) -> None:
        self.data = data

    async def stream(self) -> Any:
        yield self.data


def _loi(fn: Any, *args: Any) -> int:
    try:
        fn(*args)
    except HTTPException as exc:
        return exc.status_code
    return 200


def _khuc(pid: str, data: bytes, job: str, no: int, codec: str = "h264") -> Any:
    return asyncio.run(motion_export.export_chunk(pid, _Req(data), job, no, codec))  # type: ignore[arg-type]


def _ban_thu(path: Path, giay: float, bien_do: int) -> None:
    n = int(giay * 48000)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(48000)
        wf.writeframes(b"".join(struct.pack("<h", int(bien_do * math.sin(i * 0.05) * (0.6 + 0.4 * math.sin(i * 0.0007)))) for i in range(n)))


def _giong_lam_treo_aac(path: Path) -> None:
    """Tiếng giả làm bộ nén AAC của FFmpeg 9.1 quay vô tận ở 192k 1 kênh."""
    r = random.Random(5)
    f, out = r.uniform(90, 260), bytearray()
    for n in range(48000 * 6):
        t = n / 48000
        e = max(0.0, math.sin(t * 5 + 5)) ** 0.5
        out += struct.pack("<h", int(e * (5000 * sum(math.sin(2 * math.pi * f * h * t + 0.3 * math.sin(t * 30)) / h for h in range(1, 9)) + r.gauss(0, 300))))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(48000)
        wf.writeframes(bytes(out))


def _hinh(path: Path, *enc: str) -> bytes:
    dsp._run_subprocess(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30", "-frames:v", str(FRAMES), *enc, str(path)])
    return path.read_bytes()


def _soi(path: Path) -> dict[str, Any]:
    out = dsp._run_subprocess(["ffprobe", "-v", "error", "-show_streams", "-show_packets", "-select_streams", "v", "-of", "json", str(path)]).stdout
    data = json.loads(out)
    return {**data["streams"][0], "pts": [float(p["pts_time"]) for p in data["packets"]]}


def _im_lang(path: Path, tu: float, toi: float) -> bool:
    raw = subprocess.run([dsp.resolve_media_bin("ffmpeg") or "ffmpeg", "-v", "error", "-ss", str(tu), "-t", str(toi - tu), "-i", str(path),
                          "-ac", "1", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return max(abs(x[0]) for x in struct.iter_unpack("<h", raw)) < 60


def test_xuat() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_export_"))
    try:
        with patch.object(motion_store, "MOTION_DIR", tmp / "motion"):
            pid = motion_store.create_project(motion_store.ProjectIn())["id"]
            takes = tmp / "motion" / pid / "takes"
            takes.mkdir()
            _ban_thu(takes / T1, 3, 9000)
            _ban_thu(takes / T2, 2, 2500)
            (takes / T1).with_suffix(".goc.webm").write_bytes(b"x")   # lượt 1 nạp từ file, lượt 2 máy đọc
            (takes / T2).with_suffix(".may").touch()
            # Cảnh 1 (0–2 s, lượt 1) · im lặng (2–3 s) · cảnh 3 (3–5 s, lượt 2 nhỏ tiếng, bù to).
            parts = [{"take": T1, "in": 0.5, "out": 2.5, "gain": 1, "at": 0}, {"take": T2, "in": 0, "out": 2, "gain": 3.5, "at": 3}]
            exports = tmp / "motion" / pid / "exports"

            def finish(job: str, **them: Any) -> dict[str, Any]:
                body = {"job": job, "frames": FRAMES, "title": "3 mẹo Đọc/nhanh: thử!", "parts": parts, **them}
                return motion_export.export_finish(pid, motion_export.FinishRequest.model_validate(body))

            x264 = ("-c:v", "libx264", "-bf", "0", "-pix_fmt", "yuv420p", "-g", "60")
            for no, (codec, data) in enumerate((
                ("h264", _hinh(tmp / "a.h264", *x264)),
                ("h264", _hinh(tmp / "b.h264", "-vf", "scale=out_range=pc", *x264[:-3], "yuvj420p", "-color_range", "pc")),
                ("vp9", _hinh(tmp / "c.ivf", "-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "8", "-pix_fmt", "yuv420p")),
            )):
                job = f"{no:016x}"
                nua = len(data) // 2
                assert _khuc(pid, data[:nua], job, 0, codec)["next"] == 1 and _khuc(pid, data[nua:], job, 1, codec)["next"] == 2
                got = finish(job, script="# Bài", mark="m1", theme="kieu-moi", aspect="9:16")
                ra = Path(got["path"])
                v = _soi(ra)
                assert ra.parent == exports and got["name"].startswith("3-meo-doc-nhanh-thu-") and motion_export.NAME_RE.fullmatch(got["name"])
                assert v["codec_name"] == "h264" and v["r_frame_rate"] == "30/1" and v.get("color_range") in (None, "tv"), (no, v)
                assert len(v["pts"]) == FRAMES and all(abs(p - i / 30) < 0.002 for i, p in enumerate(sorted(v["pts"]))), f"ca {no}: gio khung hinh sai"
                assert abs(got["duration_sec"] - 5) < 0.1
                lufs = (dsp._measure_loudnorm_stats(ra) or {})["input_i"]
                assert abs(lufs + 14) < 1, f"am luong {lufs}"
                assert _im_lang(ra, 2.1, 2.9) and not _im_lang(ra, 0.2, 1.8) and not _im_lang(ra, 3.2, 4.8), "tieng dat sai cho"
                assert Path(motion_export.get_export(pid, got["name"]).path) == ra
                assert json.loads(ra.with_suffix(".goc.json").read_text(encoding="utf-8")) == {
                    "script": "# Bài", "mark": "m1", "theme": "kieu-moi", "aspect": "9:16", "giay": 5.0, "giong": {"may": 2.0, "mic": 0.0, "khong_ro": 2.0}}
                ra.with_suffix(".goc.json").unlink()
                ra.unlink()
            assert not list(exports.iterdir()), "khong duoc de lai file tam"

            # Đoạn tiếng từng làm FFmpeg treo; và nếu FFmpeg treo thật thì phải báo lỗi, mở khóa dự án.
            _giong_lam_treo_aac(takes / T3)
            goc_run = subprocess.run
            with patch.object(motion_export.subprocess, "run", lambda *a, **k: goc_run(*a, **{**k, "timeout": min(60, k.get("timeout") or 60)})):
                _khuc(pid, (tmp / "a.h264").read_bytes(), "f" * 16, 0)
                Path(finish("f" * 16, parts=[{"take": T3, "in": 0, "out": 5, "gain": 1, "at": 0}])["path"]).unlink()

            def treo(*a: Any, **k: Any) -> Any:
                if k.get("timeout"):
                    raise subprocess.TimeoutExpired("ffmpeg", k["timeout"])
                return goc_run(*a, **k)

            _khuc(pid, (tmp / "a.h264").read_bytes(), "f" * 16, 0)
            with patch.object(motion_export.subprocess, "run", treo):
                assert _loi(finish, "f" * 16) == 500
            assert not motion_export._JOINING and not list(exports.iterdir())

            # Phụ đề nằm cạnh video, cùng tên; không gửi thì không có file.
            _khuc(pid, (tmp / "a.h264").read_bytes(), "e" * 16, 0)
            srt = "1\n00:00:00,000 --> 00:00:02,000\nChào bạn, đây là phụ đề\n"
            co = finish("e" * 16, srt=srt)
            ten = co["name"].replace(".mp4", ".srt")
            assert co["srt_url"].endswith("/exports/" + ten) and (exports / ten).read_text(encoding="utf-8") == srt
            assert motion_export.get_export(pid, ten).media_type == "application/x-subrip"
            assert sorted(p.name for p in exports.iterdir()) == sorted([co["name"], ten])
            for p in list(exports.iterdir()):
                p.unlink()

            # Video chưa thu giọng: vẫn xuất được, có đường tiếng câm.
            data = (tmp / "a.h264").read_bytes()
            _khuc(pid, data, "c" * 16, 0)
            cam = finish("c" * 16, parts=[], title="")
            assert cam["srt_url"] is None and len(list(exports.iterdir())) == 1
            assert cam["name"].startswith("video-") and _im_lang(Path(cam["path"]), 0, 5)
            Path(cam["path"]).unlink()

            # Video đã xuất không bao giờ bị coi là file tạm, kể cả khi tên bắt đầu bằng "tmp"; đang ghép thì chưa cho xuất mới.
            _khuc(pid, data, "c" * 16, 0)
            giu = finish("c" * 16, parts=[], title="TMP bài 1")
            _khuc(pid, data, "c" * 16, 0)
            assert Path(giu["path"]).is_file(), "xuat lan sau xoa mat video cu"
            Path(giu["path"]).unlink()
            goc, dang = dsp._apply_two_pass_loudnorm, []

            def chen_ngang(*args: Any) -> str:
                dang.append(_loi(_khuc, pid, data, "d" * 16, 0))
                return goc(*args)

            with patch.object(dsp, "_apply_two_pass_loudnorm", chen_ngang):
                Path(finish("c" * 16)["path"]).unlink()
            assert dang == [409] and not motion_export._JOINING

            # Thứ tự khúc, mã lạ, lần dở, hủy.
            a, b = "a" * 16, "b" * 16
            assert _loi(_khuc, pid, data, a, 1) == 404 and _loi(_khuc, pid, data, "../x", 0) == 400 and _loi(_khuc, "khong-co", data, a, 0) == 404
            _khuc(pid, data, a, 0)
            assert _loi(_khuc, pid, data, a, 2) == 400 and _loi(_khuc, pid, data, a, 0) == 200, "mo lai lan xuat tu dau duoc"
            _khuc(pid, data, b, 0)
            assert _loi(_khuc, pid, data, a, 1) == 404 and len(list(exports.iterdir())) == 1, "lan moi phai bo lan do"
            assert _loi(finish, a) == 404
            motion_export.export_cancel(pid, b)
            assert _loi(finish, b) == 404 and not list(exports.iterdir())
            with patch.object(motion_export, "MAX_CHUNK", 10):
                assert _loi(_khuc, pid, data, a, 0) == 413
            for sai in ({"parts": [{**parts[0], "take": "../project.json"}]}, {"parts": [{**parts[0], "take": "20990101-000000-aaaaaa.wav"}]}):
                _khuc(pid, data, a, 0)
                try:
                    finish(a, **sai)
                except HTTPException as exc:
                    assert exc.status_code == 400
                else:
                    raise AssertionError(f"{sai} phai bi chan")
                assert not list(exports.iterdir()), "loi giua chung cung phai don"
            _khuc(pid, b"khong phai hinh" * 99, a, 0)
            assert _loi(finish, a) == 500 and not list(exports.iterdir())
            _khuc(pid, data[: len(data) // 3], a, 0)
            assert _loi(finish, a) == 500, "thieu hinh thi khong duoc bao xong"
            for name in ("../project.json", "project.json", "x.mp4\n", "..", "A.mp4"):
                assert _loi(motion_export.get_export, pid, name) == 404
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("[OK] xuat MP4: 3 kieu hinh, gio khung dung, -14 LUFS, chan khuc sai / file la")


KICH_BAN = r"""
const fs = require("fs"), vm = require("vm"), cfg = JSON.parse(process.env.AVS_CFG);
// VideoEncoder giả: mỗi khung ra 1 khúc; bo = số khung bị bỏ; hong = báo lỗi giữa chừng; h264 = máy có mã hóa H.264.
let bo = 0, hong = false, h264 = true, dung = [], gui = [], kf = [], ts = [];
class VideoEncoder {
  static async isConfigSupported(c) { return { supported: c.codec.startsWith("vp09") || h264 }; }
  constructor(o) { this.o = o; this.n = 0; this.encodeQueueSize = 0; this.state = "unconfigured"; }
  configure(c) { this.cfg = c; dung.push(c.codec.slice(0, 4) + c.latencyMode[0]); this.state = "configured"; }
  encode(f, o) {
    const c = { timestamp: f.timestamp, byteLength: 3, copyTo: (d) => d.set([1, 2, 3]) };
    this.encodeQueueSize++; kf.push(o.keyFrame); ts.push(f.timestamp);
    setTimeout(() => {
      this.encodeQueueSize--;
      if (hong) this.o.error(new Error("hết bộ nhớ")); else if (this.cfg.latencyMode === "quality" && bo < 99 || this.n++ >= bo) this.o.output(c);
      if (this.ondequeue) this.ondequeue();
    }, 0);
  }
  async flush() { while (this.encodeQueueSize) await new Promise((r) => setTimeout(r, 1)); }
  close() { this.state = "closed"; }
}
const window = {
  VideoEncoder, Uint8Array, MessageChannel, crypto: require("crypto").webcrypto,
  VideoFrame: class { constructor(c, o) { Object.assign(this, o); } close() {} },
  OffscreenCanvas: class { getContext() { return {}; } },
  Blob: class { constructor(p) { this.size = p.reduce((a, x) => a + x.length, 0); this.dau = p[0]; } },
  MotionScenes: { renderFrame(c, m, t) { m.ve.push(t); } },
  MotionApi: { call: async (m, p, b, raw) => { gui.push([m, p.replace(/[0-9a-f]{16}/, "JOB"), b, raw]); return { name: "x.mp4" }; } }
};
const ctx = { window, setTimeout };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(cfg.js, "utf8"), ctx);
const E = window.MotionExport, r = {};
const xuat = async (total, signal) => {
  gui = []; kf = []; ts = []; dung = [];
  const model = { frame: { W: 1920, H: 1080 }, timing: { total }, ve: [] };
  try { const got = await E.run({ id: "p", title: "t", model, parts: [], signal: signal || {}, onProgress() {} }); return [got.name, model.ve.length]; } catch (e) { return [e.message, model.ve.length]; }
};
(async () => {
  r.thuong = await xuat(2.5);
  r.goi = gui.map((g) => g.slice(0, 2).join(" "));
  r.gui_du = [gui[0][3].size, gui[1][2].frames, kf.map((k, i) => (k ? i : -1)).filter((i) => i >= 0), ts[30]];
  h264 = false;
  r.vp9 = [await xuat(1), gui[0][1].endsWith("codec=vp9"), gui[0][3].size, Buffer.from(gui[0][3].dau).toString("latin1", 0, 4)];
  h264 = true;
  bo = 2; r.mat_khung = [(await xuat(1))[0], dung]; bo = 1000; r.mat_khung_moi_cach = [(await xuat(1))[0].includes("bỏ mất khung"), dung]; bo = 0;
  r.qua_dai = [(await xuat(3601))[0].includes("1 giờ"), dung.length];
  let cuoi = { cancelled: false }; const goc = window.MotionApi.call;
  window.MotionApi.call = async (m, p, b, raw) => { cuoi.cancelled = true; return goc(m, p, b, raw); };
  r.huy_luc_gui_khuc_cuoi = [(await xuat(1, cuoi))[0], gui.map((g) => g[0])]; window.MotionApi.call = goc;
  hong = true; r.may_loi = (await xuat(1))[0].includes("hết bộ nhớ"); hong = false;
  const tin = { cancelled: false }; setTimeout(() => { tin.cancelled = true; }, 5);
  const h = await xuat(600, tin); r.huy = [h[0], h[1] < 18000];
  delete window.VideoEncoder; r.khong_ho_tro = (await xuat(1))[0].includes("Edge");
  const d = Buffer.from(E.ivfHeader(1080, 1920, 30, 7)), k = Buffer.from(E.ivfFrame(new Uint8Array([9, 8]), 5));
  r.ivf = [d.length, d.toString("latin1", 0, 4), d.readUInt16LE(6), d.toString("latin1", 8, 12), d.readUInt16LE(12), d.readUInt16LE(14), d.readUInt32LE(16), d.readUInt32LE(24), k.length, k.readUInt32LE(0), k.readUInt32LE(4), k[12]];
  fs.writeFileSync(cfg.out, JSON.stringify(r));
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
"""

MONG_DOI: dict[str, Any] = {
    "thuong": ["x.mp4", 75],
    "goi": ["POST /p/export/chunk?job=JOB&no=0&codec=h264", "POST /p/export/finish"],
    "gui_du": [225, 75, [0, 60], 1000000],
    "vp9": [["x.mp4", 30], True, 32 + 30 * 15, "DKIF"],
    "mat_khung": ["x.mp4", ["avc1r", "avc1q"]], "mat_khung_moi_cach": [True, ["avc1r", "avc1q", "avc1q", "vp09q"]],
    "qua_dai": [True, 0], "huy_luc_gui_khuc_cuoi": ["Đã hủy xuất video", ["POST", "DELETE"]], "may_loi": True, "khong_ho_tro": True,
    "huy": ["Đã hủy xuất video", True],
    "ivf": [32, "DKIF", 32, "VP90", 1080, 1920, 30, 7, 14, 2, 5, 9],
}


def test_trinh_duyet() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_exjs_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1",
               "AVS_CFG": json.dumps({"js": str(ROOT / "static" / "motion" / "mo_export.js"), "out": str(out)})}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=60, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay mo_export.js loi: {proc.stderr[-800:]}"
        got = json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [f"{k}: {got.get(k)} != {want}" for k, want in MONG_DOI.items() if got.get(k) != want]
    assert not bad, "mo_export.js sai:\n" + "\n".join(bad)
    print(f"[OK] {len(MONG_DOI)} ca mo_export.js")


if __name__ == "__main__":
    test_trinh_duyet()
    test_xuat()
    print("ALL TESTS PASSED")
