"""Cảnh chỉ có thẻ hình, không có chữ (`- {tiền}`, `[số] {tiền}`): mọi loại cảnh × 5 kiểu hình × 2 khung phải vẽ được.
Lỡ còn lỗi vẽ thì khung xem trước báo ra mà không chặn Lưu, còn xuất video thì phải dừng và báo."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import test_motion_draw as goc  # noqa: E402

# Mỗi mục là 1 kịch bản riêng: lỗi ở mục này không che mục khác.
BAI = [
    "# {tiền}", "## {tiền}", "## {tiền}\n- {não}", "## Phần\n- {tiền}",
    "- {tiền}", "- {tiền}\nLời đọc cho ý này", "- {tiền}\n- {não}\n- {lịch}", "- Một ý\n- {tiền}",
    "- {tiền}\n- {não}\n- {lịch}\n- {cúp}\n- {núi}\n- {tiền}\n- {não}",
    "> {tiền}", "**{tiền} {não}**", "{tiền} **{não}**",
    "[số] {tiền}", "[số] {tiền}\nLời đọc", "[số] {tiền}\n[số] {não}\n[số] {lịch}", "[số] 45%\n[số] {tiền}",
    "[số] {tiền} | học phí", "[số] 45% | {tiền}", "[số] 1200 | {tiền}\n[số] {não} | {lịch}",
    "[so sánh] {tiền} | {não}\n- {lịch} | {cúp}", "[so sánh] {tiền}\n- {não}", "[so sánh] Cũ | {tiền}\n- {não} | Mới",
    "[sơ đồ] {tiền} -> {não}",
    "[ảnh] a.png | {tiền}\n- giữa | {não}", "[ảnh] a.png",
    "[biểu đồ] {tiền} 30% | {não} 70%", "[biểu đồ] 30% | 70%", "[biểu đồ] {tiền} 5 | {não} 7",
    "```\n{tiền}\n```",
    "[hình] tiền | {não}", "[hình] tiền",
    "[dòng thời gian] {tiền} -> {não}", "[vòng lặp] {tiền} -> {não} -> {lịch}", "[kim tự tháp] {tiền} -> {não}",
]

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG);
const fake = require(cfg.fake);
let khung = [];
const ctx = { window: { requestAnimationFrame(f) { khung.push(f); } }, setTimeout, clearTimeout, console: { error() {} } };
vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const { MotionCore: M, MotionDraw: D, MotionScenes: S } = ctx.window;
const loi = [], loai = new Set(), r = { kieu: Object.keys(D.THEMES) };
for (const src of cfg.bai) {
  const doc = M.parseScript(src);
  doc.scenes.forEach((s) => loai.add(s.type));
  for (const theme of r.kieu) for (const aspect of ["16:9", "9:16"]) {
    try {
      const m = S.buildModel(doc.scenes, { theme, aspect });
      const moc = [0, m.timing.total];
      m.timing.scenes.forEach((sc) => sc.beats.forEach((b) => moc.push(b.start + 0.05, b.start + b.dur / 2, b.start + b.dur - 0.02)));
      for (const t of moc) { const c = fake(); S.renderFrame(c.ctx, m, t); if (c.depth()) throw new Error("save/restore lệch"); }
    } catch (e) { loi.push([JSON.stringify(src), theme, aspect, e.message].join(" · ")); }
  }
}
r.thieu_loai = M.SCENE_TYPES.map((t) => t.id).filter((id) => !loai.has(id));

// ---------- lưới đỡ: xem trước báo lỗi mà vẫn chạy, xuất thì dừng ----------
(async () => {
  const pen = fake(), bao = [];
  const nut = () => ({ value: "", textContent: "", addEventListener() {}, disabled: false });
  const canvas = { width: 0, height: 0, getContext: () => pen.ctx };
  const player = ctx.window.MotionPlayer.create({ canvas, play: nut(), seek: nut(), clock: nut(), onError: (s) => bao.push(s) });
  const that = S.renderFrame;
  S.renderFrame = () => { throw new Error("vỡ hình thử"); };
  let nem = "";
  try { player.setModel(S.buildModel(M.parseScript("- a").scenes, {})); player.seek(1); } catch (e) { nem = e.message; }
  r.xem_truoc = [nem, bao.length > 0 && bao[0].includes("vỡ hình thử"), pen.texts.some((x) => x.s.includes("Lỗi vẽ hình"))];
  S.renderFrame = that; bao.length = 0; player.seek(0.5);
  r.het_loi = bao.length;

  // Xuất: cùng lỗi vẽ đó phải làm hỏng lượt xuất, không ghép ra video.
  const goi = [];
  ctx.window.MotionApi = { call: async (...a) => { goi.push(a[1]); return {}; } };
  Object.assign(ctx.window, {
    crypto: { getRandomValues: (a) => a },
    VideoEncoder: class { constructor() { this.encodeQueueSize = 0; this.state = "x"; } static async isConfigSupported() { return { supported: true }; }
      configure() {} encode() {} async flush() {} close() {} },
    VideoFrame: class { close() {} },
    OffscreenCanvas: class { getContext() { return fake().ctx; } },
    MessageChannel: class { constructor() { this.port1 = {}; this.port2 = { postMessage: () => setTimeout(() => this.port1.onmessage(), 0) }; } }
  });
  vm.runInContext(fs.readFileSync(cfg.xuat, "utf8"), ctx);
  S.renderFrame = () => { throw new Error("vỡ hình thử"); };
  r.xuat = await ctx.window.MotionExport.run({ id: "p1", model: S.buildModel(M.parseScript("- a").scenes, {}), signal: {}, onProgress() {} })
    .then(() => "vẫn xuất", (e) => e.message);
  r.xuat_khong_ghep = goi.filter((u) => u.endsWith("finish")).length;
  fs.writeFileSync(cfg.out, JSON.stringify({ loi: loi.slice(0, 20), so_loi: loi.length, r }));
})().catch((e) => { console.error(e); process.exit(1); });
"""


def chay() -> dict[str, Any] | None:
    runtime = goc._find_js_runtime()
    if not runtime:
        return None
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_trong_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        files = [str(goc.MOTION_JS / m) for m in [*goc.MODULES, "mo_player.js"]]
        cfg = {"fake": str(ROOT / "tests" / "fake_canvas.js"), "files": files, "xuat": str(goc.MOTION_JS / "mo_export.js"), "out": str(out), "bai": BAI}
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay canh khong chu loi: {proc.stderr[-800:]}"
        return json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_canh_khong_chu() -> None:
    data = chay()
    if data is None:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    r = data["r"]
    assert len(r["kieu"]) == 5 and not r["thieu_loai"], f"thieu loai canh trong bai thu: {r['thieu_loai']}"
    assert not data["loi"], f"{data['so_loi']} luot ve loi:\n" + "\n".join(data["loi"])
    assert r["xem_truoc"] == ["", True, True] and r["het_loi"] == 0, f"xem truoc: {r['xem_truoc']} {r['het_loi']}"
    assert r["xuat"] == "vỡ hình thử" and r["xuat_khong_ghep"] == 0, f"xuat: {r['xuat']}"
    print(f"[OK] {len(BAI)} bai chi co the hinh x 5 kieu x 2 khung; loi ve: xem truoc bao, xuat thi dung")


if __name__ == "__main__":
    test_canh_khong_chu()
    print("ALL TESTS PASSED")
