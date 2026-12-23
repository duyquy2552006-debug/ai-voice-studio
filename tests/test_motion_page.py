"""Test thao tác của static/motion/mo_page.js (V8 + DOM và máy chủ giả): lưu, tranh chấp 2 cửa sổ, chuyển dự án khi đang gõ."""

from __future__ import annotations

import json
import os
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
const [core, page, out] = JSON.parse(process.env.AVS_FILES);

function node() {
  const h = {};
  return { value: "", textContent: "", className: "", disabled: false, kids: [],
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
const window = { confirm() { asked++; return answer; }, addEventListener() {} };
const ctx = { window, fetch: fetchFake, setTimeout, clearTimeout,
  document: { getElementById: $, createElement: node, addEventListener() {} } };
vm.createContext(ctx);
const wait = () => new Promise((r) => setTimeout(r, 5));
const type = (id, v) => { $(id).value = v; $(id).fire("input"); };
const status = () => $("moStatus").textContent;

(async () => {
  const mk = (id, script) => ({ id, title: id, aspect: "16:9", script, scenes: [], segments: [{ take: id }], rev: 1 });
  db.p1 = mk("p1", "- a"); db.p2 = mk("p2", "- b");
  const r = {};
  vm.runInContext(fs.readFileSync(core, "utf8"), ctx);
  vm.runInContext(fs.readFileSync(page, "utf8"), ctx);
  await wait();
  r.mo_trang = [$("moScript").value, status()];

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
  fs.writeFileSync(out, JSON.stringify(r));
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
"""

MONG_DOI = {
    "mo_trang": ["- a", "Đã lưu"],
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
        files = [str(ROOT / "static" / "motion" / n) for n in ("mo_core.js", "mo_page.js")] + [str(out)]
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_FILES": json.dumps(files)}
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
