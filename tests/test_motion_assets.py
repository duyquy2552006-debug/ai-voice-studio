"""Test cảnh ảnh, biểu đồ cột, khối code: cú pháp (mo_types.js), nạp ảnh (mo_assets.js) và API ảnh (routes/motion_assets.py)."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from fastapi import HTTPException  # noqa: E402

from routes import motion_assets, motion_store  # noqa: E402
from test_studio_e2e import _find_js_runtime  # noqa: E402

TEN = ["Ảnh chụp 1.PNG", "Đồ thị.jpeg", "  a  b.webp ", "---.png", "không đuôi", "x" * 80 + ".jpg", "a.tar.png", "a" * 49 + "-b.png"]

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG), window = {};
let hoi = [], mang = true;
const co = { "a.png": [4000, 1000], "b.png": [100, 50] };
const ctx = { window, console,
  fetch: async (u) => { hoi.push(u); if (!mang) throw new Error("mất mạng"); return { ok: u in co, blob: async () => u }; },
  createImageBitmap: async (x, o) => (typeof x === "string" ? { width: co[x][0], height: co[x][1] } : { width: o.resizeWidth, height: o.resizeHeight }) };
vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const { MotionCore: M, MotionTypes: T, MotionAssets: A } = window;
const P = (s) => M.parseScript(s), B = (s) => P(s).scenes.map((x) => [x.type, x.title, x.beats.map((b) => b.kind)]);
const r2 = (z) => z && [z.x, z.y, z.w, z.h].map((v) => Math.round(v * 100) / 100);
const r = {};
r.ten = cfg.ten.map(T.assetName);
r.vung = ["phải trên", "trên phải", "trái", "dưới", "giữa", "giữa trái", "giữa trên", "60 10 30 20", "60%, 10%, 30%, 20%", "90 90 30 30", "trái phải", "xanh", "10 20 30", "120 0 10 10", "100 100 20 20", ""].map((s) => r2(T.zoneOf(s)));
r.anh = B("## Phần\n[ảnh] Hình 1.png | Chú thích\nlời đọc\n- phải trên | Bấm đây\nlời hai\n- giữa\n- ý thường");
r.anh_loi = P("[ảnh] Hình 1.png | Chú thích\nlời đọc").scenes[0].beats.map((b) => [b.file, b.caption, b.say, M.spokenText(b)]);
r.anh_nhac = P("[ảnh] a.png\n\n[ảnh] b | c\n\n[ảnh] c.png\nđã có lời").warnings.map((w) => w.line + w.msg.slice(0, 12));
r.cot = P("[biểu đồ] Sách 30% | Video 70% | Tự làm 1.200 đồng | 5").scenes[0].beats.map((b) => [b.label, b.value, b.num]);
r.cot_loi = [P("[biểu đồ] Sách | Video 3").warnings.length, P("[biểu đồ] A -5 | B 3").warnings[0].msg.includes("số âm"), B("[biểu đồ] Năm 2024 30%")[0][0]];
const c = P("## Vòng lặp\n```python\n\nfor i in x:\n\n    print(i)\n- không phải ý\n```\nĐoạn này in từng số.\n- ý sau");
r.code = [c.scenes.map((s) => [s.type, s.beats.map((b) => b.kind)]), c.scenes[0].beats[1].code, c.scenes[0].beats[1].say, c.scenes[0].beats[1].line, c.warnings.length];
r.code_thieu_loi = P("```\na\n```").warnings.map((w) => w.msg.slice(0, 22));
r.code_chua_dong = [P("- a\n```\nx = 1\n\ny").warnings.map((w) => w.line), P("- a\n```\nx = 1\n\ny").scenes[1].beats[0].code];
r.code_rong = B("- a\n```\n```\nlời của a");
r.code_mac_dinh = M.spokenText(P("```\nx=1\n```").scenes[0].beats[0]).length > 5;
r.code_dai = P("```\n" + "a\n".repeat(30) + "```\nlời").warnings.map((w) => w.msg.slice(0, 13));
r.chen = [["- a\nlời\n- b", 1], ["", 0], ["- a\n\n- b", 4], ["- a", 3], ["# T\nlời 1\nlời 2", 0],
  ["```\na\n\nb\n```\nlời\n- x", 5], ["```js\na\n```\nlời", 0], ["[ảnh] a.png | x\n- phải | y\nlời\n\n- z", 3], ["[so sánh] A | B\n- 1 | 2\n\n> c", 0], ["[so sánh] A | B\n- 1 | 2\n\n> c", 24]].map(([s, k]) => { const x = A.insertLine(s, k, "h.png"); return [x.text, x.text.slice(0, x.cursor).endsWith("h.png | ")]; });
r.ten_dung = A.namesOf(P("[ảnh] a.png | x\n[ảnh] b.png | y\n[ảnh] a.png | z").scenes);

(async () => {
  const s = A.create((n) => n);
  const lan1 = s.sync(["a.png", "b.png", "go-do"]); await lan1.ready;
  r.nap = [lan1.fresh, [...s.images].map(([n, p]) => [n, p.w, p.h]).sort(), hoi.length];
  r.khong_nap_lai = [s.sync(["a.png"]).fresh, hoi.length];
  await s.sync(["c.png"]).ready; r.khong_co = [s.images.has("c.png"), s.sync(["c.png"]).fresh];
  co["c.png"] = [10, 10]; s.forget("c.png"); await s.sync(["c.png"]).ready; r.them_sau = s.images.has("c.png");
  mang = false; await s.sync(["d.png"]).ready; mang = true; r.mat_mang_thu_lai = s.sync(["d.png"]).fresh;
  co["hong.png"] = null; await s.sync(["hong.png"]).ready; r.anh_hong = s.images.has("hong.png");
  co["det.png"] = [9000, 1]; await s.sync(["det.png"]).ready; r.anh_det = s.images.get("det.png").h;
  s.clear(); const cu = s.sync(["a.png"]).ready; s.clear(); await cu; r.doi_du_an = s.images.size;
  fs.writeFileSync(cfg.out, JSON.stringify(r));
})().catch((e) => { console.error(e); process.exit(1); });
"""

T3 = 0.33
MONG_DOI: dict[str, Any] = {
    "vung": [[0.67, 0, T3, T3], [0.67, 0, T3, T3], [0, 0, T3, 1], [0, 0.67, 1, T3], [T3, T3, T3, T3], [0, T3, T3, T3], [T3, 0, T3, T3],
             [0.6, 0.1, 0.3, 0.2], [0.6, 0.1, 0.3, 0.2], [0.9, 0.9, 0.1, 0.1], None, None, None, None, None, None],
    "anh": [["image", "Phần", ["heading", "image", "focus", "focus"]], ["bullets", "Phần", ["bullet"]]],
    "anh_loi": [["hinh-1.png", "Chú thích", "lời đọc", "lời đọc"]],
    "anh_nhac": ["1Ảnh chưa có ", "3Tên ảnh cần "],
    "cot": [["Sách", "30%", 30], ["Video", "70%", 70], ["Tự làm", "1.200 đồng", 1200], ["", "5", 5]],
    "cot_loi": [2, True, "chart"],
    "code": [[["code", ["heading", "code"]], ["bullets", ["bullet"]]], "for i in x:\n\n    print(i)\n- không phải ý", "Đoạn này in từng số.", 2, 0],
    "code_thieu_loi": ["Khối code chưa có lời "],
    "code_chua_dong": [[2, 2], "x = 1\n\ny"],
    "code_rong": [["bullets", "", ["bullet"]]],
    "code_mac_dinh": True,
    "code_dai": ["Khối code dài"],
    "chen": [["- a\nlời\n[ảnh] h.png | \n- b", True], ["[ảnh] h.png | ", True], ["- a\n[ảnh] h.png | \n- b", True], ["- a\n[ảnh] h.png | ", True],
             ["# T\nlời 1\nlời 2\n[ảnh] h.png | ", True],
             ["```\na\n\nb\n```\nlời\n[ảnh] h.png | \n- x", True], ["```js\na\n```\nlời\n[ảnh] h.png | ", True],
             ["[ảnh] a.png | x\n- phải | y\nlời\n[ảnh] h.png | \n\n- z", True], ["[so sánh] A | B\n- 1 | 2\n[ảnh] h.png | \n\n> c", True],
             ["[so sánh] A | B\n- 1 | 2\n[ảnh] h.png | \n> c", True]],
    "ten_dung": ["a.png", "b.png"],
    "nap": [True, [["a.png", 2560, 640], ["b.png", 100, 50]], 2],
    "khong_nap_lai": [False, 2],
    "khong_co": [False, False],
    "them_sau": True,
    "mat_mang_thu_lai": True,
    "anh_hong": False,
    "anh_det": 1,
    "doi_du_an": 0,
}


def test_cu_phap_va_nap_anh() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_types_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        files = [str(ROOT / "static" / "motion" / n) for n in ("mo_core.js", "mo_types.js", "mo_assets.js")]
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps({"files": files, "out": str(out), "ten": TEN})}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=20, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay mo_types.js loi: {proc.stderr[-800:]}"
        got = json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [f"{k}: {got.get(k)} != {want}" for k, want in MONG_DOI.items() if got.get(k) != want]
    assert not bad, "canh anh/bieu do/code sai:\n" + "\n".join(bad)
    # Trang đoán tên ảnh trước khi máy chủ lưu: 2 bên phải đặt tên giống nhau.
    assert [n.split(".")[0] for n in got["ten"]] == [motion_assets.asset_name(n) for n in TEN], got["ten"]
    print(f"[OK] {len(MONG_DOI) + 1} ca cu phap va nap anh")


class _Req:
    def __init__(self, data: bytes) -> None:
        self.data = data

    async def stream(self) -> Any:
        for i in range(0, len(self.data), 1000):
            yield self.data[i:i + 1000]


def _gui(pid: str, data: bytes, name: str) -> Any:
    try:
        return asyncio.run(motion_assets.add_asset(pid, _Req(data), name))["name"]  # type: ignore[arg-type]
    except HTTPException as exc:
        return exc.status_code


def test_api_anh() -> None:
    png, jpg, webp = b"\x89PNG\r\n\x1a\n" + b"1" * 3000, b"\xff\xd8\xff" + b"2" * 50, b"RIFF1234WEBP" + b"3" * 50
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_asset_"))
    try:
        with patch.object(motion_store, "MOTION_DIR", tmp / "motion"):
            pid = motion_store.create_project(motion_store.ProjectIn())["id"]
            folder = tmp / "motion" / pid / "assets"
            assert _gui(pid, png, "Ảnh chụp 1.PNG") == "anh-chup-1.png"
            assert (folder / "anh-chup-1.png").read_bytes() == png
            assert _gui(pid, png, "ảnh chụp 1.png") == "anh-chup-1.png", "gui lai dung anh do thi dung lai"
            assert _gui(pid, png + b"x", "ảnh chụp 1.png") == "anh-chup-1-2.png", "anh khac trung ten khong duoc de"
            dai = "a" * 49 + " b.png"
            ten = [_gui(pid, png + bytes([i]), dai) for i in range(12)]
            assert len(set(ten)) == 12 and all(motion_assets.asset_name(n) == n[:-4] for n in ten), f"trang phai doc lai dung ten: {ten}"
            assert _gui(pid, jpg, "nham duoi.png") == "nham-duoi.jpg", "duoi theo noi dung that"
            assert _gui(pid, webp, "../../x.webp") == "x.webp"
            truoc = sorted(p.name for p in folder.iterdir())
            assert _gui(pid, b"", "a.png") == 400 and _gui(pid, b"<svg onload=alert(1)>", "a.png") == 400
            with patch.object(motion_assets, "MAX_ASSET", 1000):
                assert _gui(pid, png, "a.png") == 413
            assert _gui("khong-co", png, "a.png") == 404 and _gui("../x", png, "a.png") == 400
            assert sorted(p.name for p in folder.iterdir()) == truoc, "anh hong khong duoc de rac"

            got = motion_assets.get_asset(pid, "nham-duoi.jpg")
            assert Path(got.path) == folder / "nham-duoi.jpg" and got.media_type == "image/jpeg"
            for bad in ("../project.json", "project.json", "..", "a.png", "anh-chup-1.png\n", "..\\project.json"):
                try:
                    motion_assets.get_asset(pid, bad)
                except HTTPException as exc:
                    assert exc.status_code == 404
                else:
                    raise AssertionError(f"'{bad}' phai bi chan")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("[OK] API anh: dat ten, trung ten, chan file la va duong dan la")


if __name__ == "__main__":
    test_cu_phap_va_nap_anh()
    test_api_anh()
    print("ALL TESTS PASSED")
