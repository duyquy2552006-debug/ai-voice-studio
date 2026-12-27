"""Extension VS Code mở/tắt máy chủ: bấm 2 lần liền chỉ mở 1 máy, máy chủ trả lời chậm thì không tự tắt. Chạy V8 với VS Code, mạng, tiến trình giả."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from test_studio_e2e import _find_js_runtime  # noqa: E402

KICH_BAN = r"""
const fs = require("fs"), EventEmitter = require("events");
const cfg = JSON.parse(process.env.AVS_CFG);
const src = fs.readFileSync(cfg.ext, "utf8") + "\nmodule.exports.t = { ensureServerRunning, stopOwnServer };";
// may: máy chủ giả {cong: cổng có người nghe, khoe: health trả gì (null = không trả lời), cham: ms}
function mo(may, dongY) {
  const g = { mo: 0, tat: 0, hoi: 0, cho: [] };
  const ra = () => Object.assign(new EventEmitter(), { stdout: new EventEmitter(), stderr: new EventEmitter(), exitCode: null });
  const gia = {
    vscode: { window: { createOutputChannel: () => ({ appendLine() {} }), showWarningMessage: async (_m, _o, nut) => { g.hoi++; return dongY ? nut : undefined; } },
      workspace: { getConfiguration: () => ({ get: () => cfg.root }) } },
    http: { get(_u, o, cb) {
      const req = new EventEmitter(); req.destroy = () => {}; g.cho.push(o.timeout);
      setImmediate(() => {
        if (!may.cong) return req.emit("error", new Error("refused"));
        if (may.khoe === null || (may.cham || 0) > o.timeout) return req.emit("timeout");
        const res = new EventEmitter(); res.statusCode = 200; cb(res); res.emit("data", JSON.stringify(may.khoe)); res.emit("end");
      });
      return req; } },
    net: { connect() { const s = new EventEmitter(); s.destroy = () => {}; s.setTimeout = () => {}; setImmediate(() => s.emit(may.cong ? "connect" : "error")); return s; } },
    child_process: { spawnSync: () => ({ status: 0 }), spawn() {
      const p = ra(); g.mo++;
      if (may.cong) { setImmediate(() => { p.exitCode = 1; p.emit("exit", 1); }); }        // cổng bận: máy thứ hai thoát ngay
      else if (may.hong) setImmediate(() => { p.exitCode = 1; p.emit("exit", 1); });
      else { may.cong = true; setTimeout(() => { may.khoe = { ok: true }; }, 60); p.kill = () => { g.tat++; may.cong = false; may.khoe = null; p.exitCode = 0; p.emit("exit", 0); }; }
      return p; } },
  };
  const module = { exports: {} };
  new Function("require", "module", "exports", "__dirname", "setTimeout", src)((n) => gia[n] || require(n), module, module.exports, __dirname, (f, ms) => setTimeout(f, ms / 20));
  return Object.assign(g, module.exports.t);
}
(async () => {
  const r = {};
  let may = { cong: false, khoe: null }, x = mo(may);
  const hai = await Promise.all([x.ensureServerRunning(), x.ensureServerRunning()]);
  r.hai_lan_lien = [hai.map((k) => k.ok), x.mo];
  may.khoe = { busy: true };
  r.dang_ban = [(await x.ensureServerRunning(true)).ok, x.tat, x.hoi];
  may.cham = 4000;   // máy nặng: 4 giây mới trả lời, vẫn phải nghe được là đang bận
  r.cham_ma_ban = [(await x.ensureServerRunning(true)).ok, x.tat, x.hoi, Math.max(...x.cho) >= 10000];
  may.cham = 0; may.khoe = { busy: false };
  r.ranh_thi_mo_lai = [(await x.ensureServerRunning(true)).ok, x.tat, x.mo];
  may.khoe = null;
  r.treo_khong_dong_y = [(await x.ensureServerRunning(true)).ok, x.tat, x.hoi];

  // Cửa sổ .bat đang khởi động cùng lúc: cổng đã giữ, health chưa có. Máy của extension thoát nhưng app vẫn chạy.
  may = { cong: true, khoe: null }; x = mo(may); setTimeout(() => { may.khoe = {}; }, 80);
  r.may_khac_vua_mo = (await x.ensureServerRunning()).ok;
  may = { cong: false, khoe: null, hong: true }; x = mo(may);
  const h = await x.ensureServerRunning();
  r.hong_that = [h.ok, h.reason.includes("tắt ngay")];
  may = { cong: false, khoe: null }; x = mo(may, true); await x.ensureServerRunning(); may.khoe = null;
  r.treo_dong_y = [(await x.ensureServerRunning(true)).ok, x.tat, x.hoi];
  fs.writeFileSync(cfg.out, JSON.stringify(r));
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
"""
MONG = {
    "hai_lan_lien": [[True, True], 1],
    "dang_ban": [False, 0, 0],
    "cham_ma_ban": [False, 0, 0, True],
    "ranh_thi_mo_lai": [True, 1, 2],
    "treo_khong_dong_y": [False, 1, 1],
    "may_khac_vua_mo": True,
    "hong_that": [False, True],
    "treo_dong_y": [True, 1, 1],
}


def test_mo_va_tat_may_chu() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        js, out = Path(tmp) / "run.js", Path(tmp) / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        cfg = {"ext": str(ROOT / "vscode-voice-studio" / "extension.js"), "root": str(ROOT), "out": str(out)}
        p = subprocess.run([runtime, str(js)], env={**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)},
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=False)
        assert p.returncode == 0 and out.exists(), p.stderr[-800:]
        got = json.loads(out.read_text(encoding="utf-8"))
    sai = [f"{k}: {got.get(k)} != {v}" for k, v in MONG.items() if got.get(k) != v]
    assert not sai, "\n".join(sai)
    print("[OK] bam 2 lan chi mo 1 may; dang ban hay khong tra loi thi khong tu tat")


if __name__ == "__main__":
    test_mo_va_tat_may_chu()
    print("ALL TESTS PASSED")
