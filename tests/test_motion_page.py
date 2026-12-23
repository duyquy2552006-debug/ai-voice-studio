"""Test thao tác của static/motion/mo_page.js (V8 + DOM và máy chủ giả): lưu, tranh chấp 2 cửa sổ, chuyển dự án khi đang gõ."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from test_studio_e2e import _find_js_runtime  # noqa: E402

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG), out = cfg.out, fake = require(cfg.fake);
const pen = fake();   // canvas xem trước: mọi lệnh vẽ của trang vào đây
const drawn = () => { const n = pen.texts.length; return () => pen.texts.slice(n).filter((x) => x.alpha > 0.3).map((x) => x.s); };

function node() {
  const h = {};
  return { value: "", textContent: "", className: "", disabled: false, kids: [], dataset: {}, selectionStart: 0,
    getContext: () => pen.ctx,
    append(...k) { this.kids.push(...k); }, replaceChildren(...k) { this.kids = k; },
    addEventListener(t, f) { h[t] = f; }, fire(t) { return h[t]({}); } };
}
const els = {}, $ = (id) => (els[id] = els[id] || node());
const db = {};
let answer = true, asked = 0, hold = null, force = null;

async function fetchFake(url, o) {
  const id = url.split("/projects")[1].slice(1), body = o.body ? JSON.parse(o.body) : null;
  const res = (status, data) => ({ ok: status < 400, status, json: async () => JSON.parse(JSON.stringify(data)) });
  if (hold && o.method === "GET" && id) await hold;
  if (force) return res(force[0], { detail: force[1] });
  if (o.method === "GET" && !id) return res(200, { projects: Object.values(db) });
  if (o.method === "GET") return res(200, { project: db[id] });
  if (o.method === "POST") { const p = { ...body, id: "p" + (Object.keys(db).length + 1), rev: 1 }; db[p.id] = p; return res(200, { project: p }); }
  if (body.rev !== null && body.rev !== db[id].rev) return res(409, { detail: "Vừa lưu ở cửa sổ khác." });
  db[id] = { ...body, id, rev: db[id].rev + 1 };
  return res(200, { project: db[id] });
}
let frames = [];   // khung hình đang chờ của requestAnimationFrame
const window = { confirm() { asked++; return answer; }, addEventListener() {}, requestAnimationFrame(f) { frames.push(f); } };
const nextFrame = (ms) => { const f = frames; frames = []; f.forEach((g) => g(ms)); };
const ctx = { window, fetch: fetchFake, setTimeout, clearTimeout,
  document: { getElementById: $, createElement: node, addEventListener() {}, fonts: { load: async () => [{}] } } };
vm.createContext(ctx);
const wait = () => new Promise((r) => setTimeout(r, 5));
const type = (id, v) => { $(id).value = v; $(id).fire("input"); };
const status = () => $("moStatus").textContent;

(async () => {
  const mk = (id, script) => ({ id, title: id, aspect: "16:9", theme: "bang", script, scenes: [], segments: [{ take: id }], rev: 1 });
  db.p1 = mk("p1", "- a"); db.p2 = mk("p2", "- b");
  const r = {};
  cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
  await wait();
  r.mo_trang = [$("moScript").value, status(), $("moTheme").value, $("moCanvas").dataset.font];

  type("moScript", "- a2"); const dirty = status();
  await $("moSave").fire("click"); await wait();
  r.luu = [dirty, status(), db.p1.script, db.p1.rev, db.p1.scenes.length, db.p1.segments[0].take];

  db.p1 = { ...db.p1, script: "- cua so khac", rev: 9 };
  type("moScript", "- a3"); answer = false;
  await $("moSave").fire("click"); await wait();
  r.tranh_chap_khong_de = [db.p1.script, status().startsWith("Lỗi"), $("moScript").value];
  answer = true;
  await $("moSave").fire("click"); await wait();
  r.tranh_chap_de = [db.p1.script, db.p1.rev, status()];

  let open; hold = new Promise((f) => { open = f; }); asked = 0;
  $("moProject").value = "p2"; $("moProject").fire("change");
  type("moScript", "- dang go"); open(); hold = null; await wait();
  r.go_khi_dang_chuyen = [$("moScript").value, $("moProject").value, status().startsWith("Lỗi"), asked];

  answer = false; $("moProject").value = "p2"; $("moProject").fire("change"); await wait();
  r.tu_choi_bo = [$("moScript").value, $("moProject").value];
  answer = true; $("moProject").value = "p2"; $("moProject").fire("change"); await wait();
  r.dong_y_bo = [$("moScript").value, $("moProject").value, status()];

  force = [422, [{ loc: ["body", "scenes"], msg: "qua dai" }]];
  type("moScript", "- c"); await $("moSave").fire("click"); await wait(); force = null;
  r.loi_422 = status().includes("scenes: qua dai");

  await $("moSave").fire("click"); await $("moNew").fire("click"); await wait();
  r.du_an_moi = [$("moScript").value, status()];
  type("moScript", "# " + "a".repeat(199) + "😀bc");
  $("moSave").fire("click"); $("moSave").fire("click"); await wait();
  r.bam_luu_2_lan = Object.keys(db).length;
  r.ten_cat_emoji = db.p3.title.endsWith("a😀");
  // Xem trước: con trỏ ở dòng nào hiện cảnh dòng đó; ▶ chạy tới hết thì dừng; kéo thanh thì dừng.
  const cho = () => new Promise((f) => setTimeout(f, 260));
  $("moScript").value = "# Mở\n> Kết"; $("moScript").selectionStart = 6;
  let moi = drawn(); $("moScript").fire("input"); await cho();
  r.con_tro = [moi().slice(-1)[0], $("moClock").textContent.split(" / ")[0] !== "0:00"];
  $("moScript").selectionStart = 0; moi = drawn(); $("moScript").fire("click"); r.bam_dong_1 = moi().slice(-1)[0];
  $("moAspect").value = "9:16"; const truoc = $("moSeek").value; $("moAspect").fire("input"); await cho();
  r.phat_tu_dau_nhip = (() => { $("moPlay").fire("click"); nextFrame(0); const s = $("moSeek").value; $("moPlay").fire("click"); frames = []; return s; })();
  $("moScript").fire("click");
  r.doi_khung = [$("moCanvas").width, $("moCanvas").height, $("moSeek").value === truoc];
  $("moScenes").kids[1].kids[0].fire("click"); nextFrame(1000); const a = Number($("moSeek").value); nextFrame(1500);
  r.phat = [$("moPlay").textContent, Math.round((Number($("moSeek").value) - a) * 100) / 100];
  $("moSeek").value = "0.5"; $("moSeek").fire("input"); nextFrame(2000);
  r.keo_thi_dung = [$("moPlay").textContent, $("moSeek").value];
  $("moPlay").fire("click"); nextFrame(0); nextFrame(999000);
  r.het_thi_dung = [$("moPlay").textContent, $("moSeek").value === $("moSeek").max, frames.length];
  $("moTheme").value = "vo"; await $("moSave").fire("click"); await wait();
  r.luu_kieu_hinh = [db.p3.theme, db.p3.aspect];
  $("moNew").fire("click"); await wait();
  r.du_an_rong = [$("moPlay").disabled, $("moClock").textContent, $("moTheme").value];
  fs.writeFileSync(out, JSON.stringify(r));
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
"""

MONG_DOI = {
    "mo_trang": ["- a", "Đã lưu", "bang", "ok"],
    "luu": ["Có thay đổi chưa lưu", "Đã lưu", "- a2", 2, 1, "p1"],
    "tranh_chap_khong_de": ["- cua so khac", True, "- a3"],
    "tranh_chap_de": ["- a3", 10, "Đã lưu"],
    "go_khi_dang_chuyen": ["- dang go", "p1", True, 0],
    "tu_choi_bo": ["- dang go", "p1"],
    "dong_y_bo": ["- b", "p2", "Đã lưu"],
    "loi_422": True,
    "du_an_moi": ["", "Chưa lưu"],
    "bam_luu_2_lan": 3,
    "ten_cat_emoji": True,
    "con_tro": ["Kết", True],
    "bam_dong_1": "Mở",
    "doi_khung": [1080, 1920, True],
    "phat_tu_dau_nhip": "0",
    "phat": ["⏸ Dừng", 0.5],
    "keo_thi_dung": ["▶ Phát", "0.5"],
    "het_thi_dung": ["▶ Phát", True, 0],
    "luu_kieu_hinh": ["vo", "9:16"],
    "du_an_rong": [True, "0:00 / 0:00", "bang"],
}


def test_thao_tac_trang() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_page_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        html = (ROOT / "static" / "video.html").read_text(encoding="utf-8")
        files = [str(ROOT / "static" / src) for src in re.findall(r'<script src="(motion/[^"]+)"', html)]  # đúng thứ tự trang nạp
        cfg = {"fake": str(ROOT / "tests" / "fake_canvas.js"), "files": files, "out": str(out)}
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=20, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay mo_page.js loi: {proc.stderr}"
        got = json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [f"{k}: {got.get(k)} != {want}" for k, want in MONG_DOI.items() if got.get(k) != want]
    assert not bad, "mo_page.js sai:\n" + "\n".join(bad)
    print(f"[OK] {len(MONG_DOI)} tinh huong thao tac trang video")


if __name__ == "__main__":
    test_thao_tac_trang()
    print("ALL TESTS PASSED")
