"""Lỗi người dùng thật gặp ở phòng video và làm đẹp giọng: xuất sau khi sửa lời, Ctrl+S lúc bận, xóa danh sách khi đang nạp,
micro rớt lúc đếm 3-2-1, gõ khựng khi nhiều đoạn thu cũ. Chạy V8 với DOM và máy chủ giả."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

import test_motion_page as trang  # noqa: E402  (dùng lại DOM và máy chủ giả)
from test_studio_e2e import _find_js_runtime  # noqa: E402

STATIC = ROOT / "static"

# ---------- trang video: G2, G3 ----------
KICH_BAN_TRANG = trang.KICH_BAN.split("(async () => {")[0] + r"""
(async () => {
  const mk = (id, script) => ({ id, title: id, aspect: "16:9", theme: "sang", script, scenes: [], segments: [], rev: 1 });
  db.p1 = mk("p1", "- a"); db.p2 = mk("p2", "- b");
  const r = {};
  let giong = null, phim = null, phim_dau = null;
  const ghi = { load: async () => ({ sampleRate: 48000, getChannelData: () => giong }), setParts: async () => {}, start: () => null, stop() {}, info: () => null, reset() {} };
  cfg.files.forEach((f) => {
    if (f.endsWith("mo_page.js")) {
      ctx.window.MotionVoice.create = () => ghi;
      ctx.window.MotionRecord.create = () => ({ capture: async () => ({ wav: "WAV" }) });
    }
    vm.runInContext(fs.readFileSync(f, "utf8"), ctx);
  });
  let phimXuat = 0, hoi = "";
  ctx.window.MotionExport.run = async () => { phimXuat++; return { url: "", name: "", path: "", duration_sec: 5, warning: "tiếng −17,0 LUFS, đích là −14 LUFS" }; };
  const phimCu = ctx.document.addEventListener;
  await wait();
  const cho = () => new Promise((f) => setTimeout(f, 260));
  const doc = (giay) => { const a = []; [-0.5, ...giay.flatMap((g) => [g, -0.5])].forEach((s) => { for (let i = 0; i < Math.abs(s) * 48000; i++) a.push(s > 0 ? 0.3 * Math.sin(i * 0.02) : 0); }); return Float32Array.from(a); };

  // G2: thu xong, sửa 1 chữ rồi xuất → phải hỏi, bấm Hủy thì không xuất.
  type("moScript", "- mèo con ngủ trưa rất ngon"); await cho();
  giong = doc([1]); $("moRecord").fire("click"); await wait();
  ctx.window.confirm = (s) => { hoi = s; return false; };
  await $("moExport").fire("click"); await wait();
  r.thu_xong_khong_hoi = [hoi, phimXuat];
  r.bao_do_to = [status().includes("Đã xuất video"), status().includes("⚠ tiếng −17,0 LUFS")];
  phimXuat = 0; hoi = "";
  type("moScript", "- mèo con ngủ trưa rất say"); await cho();
  await $("moExport").fire("click"); await wait();
  r.sua_loi_phai_hoi = [hoi.includes("1 cảnh đã sửa lời sau khi thu"), hoi.endsWith("Vẫn xuất?"), phimXuat];
  ctx.window.confirm = () => true;

  // G3: Ctrl+S lúc bận → xong việc lưu đúng 1 lần.
  const phimLuu = () => keys({ ctrlKey: true, key: "s", preventDefault() {} });
  const moChan = () => { let mo; hold = new Promise((f) => { mo = f; }); return () => { hold = null; mo(); }; };
  await $("moSave").fire("click"); await wait();
  const chanGui = () => { const that = ctx.fetch; let mo; const doi = new Promise((f) => { mo = f; }); ctx.fetch = async (u, o) => { if (/\/asset\?/.test(u)) await doi; return that(u, o); }; return () => { ctx.fetch = that; mo(); }; };
  let mo = chanGui(); const rev = db[$("moProject").value].rev, id = $("moProject").value;
  $("moPic").files = [{ name: "a.png" }]; $("moPic").fire("change"); await wait();
  phimLuu(); phimLuu(); await wait();
  r.g3_dang_ban = db[id].rev - rev;
  mo(); await wait(); await wait();
  r.g3_tai_anh = [db[id].rev - rev, status(), db[id].script === $("moScript").value];

  // Đang lưu mà gõ thêm rồi Ctrl+S: lưu thêm đúng 1 lần, có chữ mới.
  const that = ctx.fetch; let nha; const doi = new Promise((f) => { nha = f; });
  ctx.fetch = async (u, o) => { if (o.method === "PUT") await doi; return that(u, o); };
  const rev2 = db[id].rev; type("moScript", "- lần một"); $("moSave").fire("click"); await wait();
  type("moScript", "- lần hai"); phimLuu(); phimLuu(); ctx.fetch = that; nha(); await wait(); await wait();
  r.g3_dang_luu = [db[id].rev - rev2, db[id].script, status()];

  // Đổi dự án giữa chừng: lần Ctrl+S đó thuộc dự án cũ, không được lưu nhầm vào dự án mới.
  mo = moChan(); const khac = id === "p1" ? "p2" : "p1", revKhac = db[khac].rev;
  $("moProject").value = khac; $("moProject").fire("change"); await wait();
  phimLuu(); await wait(); mo(); await wait(); await wait();
  r.g3_doi_du_an = [$("moProject").value === khac, db[khac].rev - revKhac];
  const revSau = db[khac].rev; type("moScript", "- gõ sau"); await cho();
  await $("moSave").fire("click"); await wait();
  r.g3_luu_sau = db[khac].rev - revSau;

  // Bản này vừa được lưu ở cửa sổ khác: từ chối ghi đè 1 lần là thôi, dù bấm Ctrl+S liền 2 lần hay giữ phím.
  let soHoi = 0; ctx.window.confirm = () => { soHoi++; return false; };
  type("moScript", "- bản của tôi"); await cho();
  db[khac].rev += 5; const revLa = db[khac].rev;
  phimLuu(); phimLuu(); await wait(); await wait(); await wait();
  const luotDau = soHoi;
  keys({ ctrlKey: true, key: "s", repeat: true, preventDefault() {} }); await wait(); await wait();
  r.g3_tu_choi_de = [luotDau, soHoi, db[khac].rev - revLa];
  ctx.window.confirm = () => true; await $("moSave").fire("click"); await wait();

  // Lỗi vẽ không chặn Lưu, và khung xem trước nói rõ.
  const S = ctx.window.MotionScenes, ve = S.renderFrame;
  ctx.console = console;
  S.renderFrame = () => { throw new Error("vỡ hình thử"); };
  const n = pen.texts.length;
  type("moScript", "- vẫn lưu được"); await cho();
  const bao = status().includes("Lỗi vẽ hình");
  await $("moSave").fire("click"); await wait();
  r.loi_ve_van_luu = [bao, db[$("moProject").value].script, status(), pen.texts.slice(n).some((x) => x.s.includes("Lỗi vẽ hình"))];
  S.renderFrame = ve;
  fs.writeFileSync(out, JSON.stringify(r));
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
"""
# Giữ lại hàm nghe phím mà trang đăng ký vào document.
KICH_BAN_TRANG = KICH_BAN_TRANG.replace("addEventListener() {}, fonts:", "addEventListener(t, f) { if (t === 'keydown') keys = f; }, fonts:") \
    .replace("let frames = [];", "let keys = null;\nlet frames = [];") \
    .replace("const ctx = { window,", "const ctx = { window, console: { error() {} },")

MONG_TRANG = {
    "thu_xong_khong_hoi": ["", 1],
    "bao_do_to": [True, True],
    "sua_loi_phai_hoi": [True, True, 0],
    "g3_dang_ban": 0,
    "g3_tai_anh": [1, "Đã lưu", True],
    "g3_dang_luu": [2, "- lần hai", "Đã lưu"],
    "g3_doi_du_an": [True, 0],
    "g3_luu_sau": 1,
    "g3_tu_choi_de": [1, 1, 0],
    "loi_ve_van_luu": [True, "- vẫn lưu được", "Đã lưu", True],
}

# ---------- làm đẹp giọng: G5 · thu giọng: G6 ----------
KICH_BAN_LE = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG);
const wait = () => new Promise((r) => setTimeout(r, 5));
(async () => {
  const r = {};
  // G5: trang làm đẹp giọng, xóa danh sách khi còn file đang gửi.
  const els = {}, node = () => { const h = {}; return { value: "", textContent: "", innerHTML: "", style: {}, files: [], disabled: false,
    classList: { add() {}, remove() {}, toggle() {} }, appendChild() {}, removeAttribute() {}, load() {}, querySelector: () => node(), getAttribute: () => "#",
    addEventListener(t, f) { h[t] = f; }, fire(t, e) { return h[t] && h[t].call(this, e || { preventDefault() {}, stopPropagation() {} }); } }; };
  const $ = (id) => (els[id] = els[id] || node());
  let san, cho, gui = [], choDon = null;
  const doi = () => { cho = new Promise((f) => { san = f; }); };
  const window = { location: { search: "" }, addEventListener() {} }; window.parent = window;
  const app = { window, URLSearchParams, setTimeout, clearTimeout, console,
    document: { getElementById: $, createElement: node, body: node(), addEventListener(t, f) { if (t === "DOMContentLoaded") app.mo = f; } },
    fetch: async (url, o) => {
      if (url === "/api/cleanup") await choDon;
      if (url !== "/api/upload") return { ok: true, json: async () => ({ ffmpeg: true, rubberband: true, deleted_files: 0, freed_mb: 0 }) };
      const ten = decodeURIComponent(o.headers["X-Filename"]); gui.push(ten); await cho;
      return { ok: true, json: async () => ({ file_id: ten, filename: ten, duration_sec: 1, audio_url: "/" + ten }) };
    } };
  vm.createContext(app);
  vm.runInContext(fs.readFileSync(cfg.app, "utf8"), app);
  app.mo(); await wait();
  const nap = (ten) => { $("polishFileInput").files = ten.map((name) => ({ name })); $("polishFileInput").fire("change"); };
  for (const [khoa, nut] of [["xoa", "clearPolishBatchBtn"], ["don", "cleanupTempBtn"]]) {
    doi(); gui = []; nap(["a.wav", "b.wav", "c.wav"]); await wait();
    await $(nut).fire("click"); await wait();
    san(); await wait(); await wait();
    r["g5_" + khoa] = [$("polishBatchTitle").textContent.includes("file") && $("polishBatchBox").style.display === "block", $("polishPlayersBox").style.display, gui.length];
  }
  cho = Promise.resolve(); nap(["d.wav", "e.wav"]); await wait(); await wait();
  r.g5_nap_lai = [$("polishBatchTitle").textContent, $("polishBatchBox").style.display];
  // Thả file trong lúc máy chủ đang dọn: chờ dọn xong rồi nạp đủ, không mất file nào.
  let donXong; choDon = new Promise((f) => { donXong = f; }); gui = [];
  $("cleanupTempBtn").fire("click"); nap(["f.wav", "g.wav", "h.wav"]); await wait();
  const guiSom = gui.length; donXong(); await wait(); await wait(); await wait();
  r.g5_tha_luc_don = [guiSom, gui.length, $("polishBatchTitle").textContent];

  // G6: micro rớt lúc đang đếm 3-2-1 phải nói lý do.
  const track = { onended: null, stop() {} };
  const w = { requestAnimationFrame() {}, navigator: { mediaDevices: { getUserMedia: async () => ({ getTracks: () => [track] }) } },
    AudioContext: class { constructor() { this.sampleRate = 48000; this.audioWorklet = { addModule: async () => {} }; } async resume() {} close() {} createMediaStreamSource() { return { connect() {} }; } },
    AudioWorkletNode: class { constructor() { this.port = { postMessage() {} }; } } };
  const thu = { window: w, setTimeout, clearTimeout };
  vm.createContext(thu);
  cfg.thu.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), thu));
  const dom = {}; ["box", "count", "prev", "now", "next", "level", "note", "stop", "cancel"].forEach((k) => { dom[k] = node(); });
  const rec = w.MotionRecord.create(dom, { pause() {}, play() {}, time: () => 0, isPlaying: () => false });
  const thuThu = async (lam) => { const p = rec.capture([{ t: 0, text: "a" }]).then((x) => (x === null ? "bỏ" : "có bản thu"), (e) => e.message); await wait(); lam(); return p; };
  r.g6_rot = await thuThu(() => track.onended());
  r.g6_bo = await thuThu(() => dom.cancel.onclick());
  fs.writeFileSync(cfg.out, JSON.stringify(r));
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
"""

# ---------- G4: đếm số lần tách từ ----------
KICH_BAN_TACH = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG);
const ctx = { window: {} };
vm.createContext(ctx);
vm.runInContext("var dem = 0; const goc = String.prototype.split; String.prototype.split = function (a, b) { if (String(a) === '/[ |]+/') dem++; return goc.call(this, a, b); };", ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const { MotionCore: M, MotionAlign: A } = ctx.window;
const canh = (ds) => M.parseScript(ds.map((s) => "- " + s).join("\n## x\n")).scenes.filter((s) => s.beats.some((b) => b.kind === "bullet"));
const N = 40, cu = [];
for (let i = 0; i < 120; i++) cu.push({ take: "t" + i, key: "chữ cũ số " + i + " hoàn toàn khác hẳn", beats: [0] });
const moi = canh(Array.from({ length: N }, (_, i) => "bài viết mới toanh thứ " + i));
ctx.dem = 0;
A.matchSegments(moi, cu);
const r = { it: ctx.dem <= N + cu.length, dem: ctx.dem };
ctx.dem = 0;   // 1 lượt vẽ hỏi 2 lần (giờ video, giá máy đọc): lần sau dùng lại
A.matchSegments(moi, cu);
r.lan_2 = ctx.dem;
// Lời đổi thì kết quả nhớ phải bỏ: cùng danh sách đoạn thu, hỏi lại bằng lời khác.
const doan = [{ take: "a", key: "mèo con ngủ trưa rất ngon", beats: [0] }, { take: "b", key: "chó con chạy ra sân chơi", beats: [0] }];
const ai = (ds) => A.matchSegments(canh(ds), doan).map((m) => m && [m.seg.take, m.stale]);
r.doi = [ai(["mèo con ngủ trưa rất ngon"]), ai(["mèo con ngủ trưa rất say"]), ai(["chó con chạy ra vườn chơi"]), ai(["không liên quan gì"])];
const d = [{ take: "a", key: "mèo mèo mèo kêu", beats: [0] }];
r.lap = [A.matchSegments(canh(["mèo mèo mèo kêu to"]), d).map((m) => !!m), A.matchSegments(canh(["mèo kêu to lắm nhé"]), d).map((m) => !!m)];
d[0].key = "mèo kêu to lắm";
r.lap.push(A.matchSegments(canh(["mèo kêu to lắm nhé"]), d).map((m) => !!m));
fs.writeFileSync(cfg.out, JSON.stringify(r));
"""


def _chay(kich_ban: str, cfg: dict[str, Any]) -> dict[str, Any] | None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return None
    tmp = Path(tempfile.mkdtemp(prefix="avs_dung_that_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(kich_ban, encoding="utf-8")
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps({**cfg, "out": str(out)})}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay loi: {proc.stderr[-800:]}"
        return json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _so(got: dict[str, Any], mong: dict[str, Any]) -> None:
    bad = [f"{k}: {got.get(k)} != {want}" for k, want in mong.items() if got.get(k) != want]
    assert not bad, "sai:\n" + "\n".join(bad)


def test_trang_video() -> None:
    html = (STATIC / "video.html").read_text(encoding="utf-8")
    files = [str(STATIC / src) for src in re.findall(r'<script src="(motion/[^"]+)"', html)]
    got = _chay(KICH_BAN_TRANG, {"fake": str(ROOT / "tests" / "fake_canvas.js"), "files": files})
    if got is None:
        return
    _so(got, MONG_TRANG)
    print("[OK] xuat sau khi sua loi phai hoi; Ctrl+S luc ban khong mat; loi ve khong chan Luu")


def _cfg_le() -> dict[str, Any]:
    return {"app": str(STATIC / "app.js"), "thu": [str(STATIC / "motion" / n) for n in ("mo_core.js", "mo_align.js", "mo_record.js")]}


def test_nap_file_va_micro() -> None:
    got = _chay(KICH_BAN_LE, _cfg_le())
    if got is None:
        return
    _so(got, {"g5_xoa": [False, "none", 1], "g5_don": [False, "none", 1], "g5_nap_lai": ["📦 2 file", "block"], "g5_tha_luc_don": [0, 3, "📦 3 file"],
              "g6_bo": "bỏ"})
    assert "micro" in got["g6_rot"] and "ngắt" in got["g6_rot"], got["g6_rot"]
    print("[OK] xoa danh sach thi ngung nap; micro rot luc dem co bao ly do")


def test_tach_tu_mot_lan() -> None:
    files = [str(STATIC / "motion" / n) for n in ("mo_core.js", "mo_align.js")]
    got = _chay(KICH_BAN_TACH, {"files": files})
    if got is None:
        return
    assert got["it"], f"tach tu {got['dem']} lan cho 40 canh va 120 doan"
    _so(got, {"lan_2": 0, "doi": [[["a", False]], [["a", True]], [["b", True]], [None]], "lap": [[True], [False], [True]]})
    print("[OK] moi loi chi tach tu 1 lan, doi loi thi tinh lai")


if __name__ == "__main__":
    test_trang_video()
    test_nap_file_va_micro()
    test_tach_tu_mot_lan()
    print("ALL TESTS PASSED")
