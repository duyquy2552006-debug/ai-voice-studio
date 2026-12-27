"""Cờ của loại cảnh (Core.SCENE_TYPES) và kiểu hình (Draw.THEMES): thêm loại hay kiểu mà quên cờ thì đỏ, nói rõ thiếu gì.
Tự chạy được, chạy được trên Ubuntu CI."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, get_args

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from routes import motion_store  # noqa: E402
import test_motion_draw as goc  # noqa: E402

# Cờ mọi loại cảnh phải khai (nghĩa của từng cờ: chú thích trên SCENE_TYPES ở mo_core.js).
CO_CANH: dict[str, Any] = {
    "shape": ("", "intro", "punch", "split", "panel"),
    "colIcons": (True, False),
    "autoPics": (True, False),
    "textOnly": (True, False),
    "item": str,
    "tagHead": ("", "pic", "file", "rows"),
    "demo": (True, False),
}
# Khóa mọi kiểu hình phải có; kiểu mới (look khác "") cần thêm các khóa màu của thẻ, cột.
CO_KIEU: dict[str, Any] = {"look": str, "ground": ("", "dots", "glow"), "blocks": (True, False)}
CHUNG = ("label", "bg", "glow", "glow2", "rule", "text", "muted", "accent", "second", "onAccent", "box")
KIEU_MOI = ("card", "shadow", "mark", "vsBg", "vsInk", "track", "ringOn")
BON_MAU = ("colors", "ink", "soft", "on")

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG);
const ctx = { window: {} };
vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const { MotionCore: M, MotionDraw: D, MotionScenes: S } = ctx.window;
fs.writeFileSync(cfg.out, JSON.stringify({ canh: M.SCENE_TYPES, kieu: D.THEMES, ve: Object.keys(S.PAINT), mau: Object.keys(ctx.window.MotionKho.SCENES) }));
"""


def thieu_co_canh(loai: list[dict[str, Any]], co_ham_ve: list[str]) -> list[str]:
    loi = []
    for t in loai:
        for co, kieu in CO_CANH.items():
            if co not in t:
                loi.append(f"loại cảnh «{t['id']}» thiếu cờ {co}")
            elif not (isinstance(t[co], kieu) if isinstance(kieu, type) else t[co] in kieu):
                loi.append(f"loại cảnh «{t['id']}»: cờ {co} = {t[co]!r} không hợp lệ (nhận {kieu})")
        if t["id"] not in co_ham_ve:
            loi.append(f"loại cảnh «{t['id']}» thiếu hàm vẽ PAINT.{t['id']}")
    return loi


def thieu_co_kieu(kieu: dict[str, dict[str, Any]]) -> list[str]:
    loi = []
    for ten, th in kieu.items():
        can = [*CHUNG, *CO_KIEU]
        if th.get("look"):
            can += [*KIEU_MOI, *BON_MAU, "more"]
        loi += [f"kiểu hình «{ten}» thiếu cờ {k}" for k in can if k not in th]
        loi += [f"kiểu hình «{ten}»: cờ {k} = {th[k]!r} không hợp lệ (nhận {v})" for k, v in CO_KIEU.items()
                if k in th and not (isinstance(th[k], v) if isinstance(v, type) else th[k] in v)]
        loi += [f"kiểu hình «{ten}»: {k} phải đủ 4 màu" for k in BON_MAU if k in th and len(th[k]) != 4]
    return loi


def doc_bang() -> dict[str, Any] | None:
    runtime = goc._find_js_runtime()
    if not runtime:
        return None
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_co_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        cfg = {"files": [str(goc.MOTION_JS / m) for m in [*goc.MODULES, "mo_list.js", "mo_kho.js"]], "out": str(out)}
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=False)
        assert proc.returncode == 0 and out.exists(), f"doc bang co loi: {proc.stderr[-800:]}"
        return json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_co_du() -> None:
    bang = doc_bang()
    if bang is None:
        assert not os.environ.get("CI"), "CI thieu V8"
        print("[BO QUA] khong co V8")
        return
    loi = thieu_co_canh(bang["canh"], bang["ve"]) + thieu_co_kieu(bang["kieu"])
    loi += [f"loại cảnh «{t['id']}»: cờ demo lệch với mẫu trong MotionKho.SCENES" for t in bang["canh"] if t.get("demo") != (t["id"] in bang["mau"])]
    assert not loi, "; ".join(loi)
    # Chính test phải bắt được: bỏ 1 cờ là đỏ và lời báo nêu đúng tên.
    bot = [{k: v for k, v in bang["canh"][0].items() if k != "shape"}]
    assert thieu_co_canh(bot, bang["ve"]) == [f"loại cảnh «{bot[0]['id']}» thiếu cờ shape"]
    for ten in ("bang", "toi"):
        mat = {ten: {k: v for k, v in bang["kieu"][ten].items() if k != "blocks"}}
        assert thieu_co_kieu(mat) == [f"kiểu hình «{ten}» thiếu cờ blocks"]
    may_chu = set(get_args(motion_store.ProjectIn.model_fields["theme"].annotation))
    assert may_chu == set(bang["kieu"]), f"routes/motion_store.py lệch THEMES của mo_draw.js: {may_chu ^ set(bang['kieu'])}"
    print(f"[OK] {len(bang['canh'])} loai canh, {len(bang['kieu'])} kieu hinh du co; may chu khop")


def test_khong_viet_cung_ten() -> None:
    """Ngoài bảng (mo_core.js, mo_types*.js) không được hỏi thẳng tên loại cảnh hay tên kiểu hình: dùng cờ."""
    mau = re.compile(r"""(?:\b(?:type|sc\.type|s\.type)|\.look|\.theme)\s*[!=]==?\s*["'][a-z]|["'](?:title|bullets|quote|kinetic|compare|diagram|pic|image|chart|timeline|cycle|pyramid)["'][^\]\n]*\]\.includes\(\w+\.type\)|(?:key|trim\(\))\s*[!=]==?\s*["'](?:hinh|anh)\b|\[["']dong thoi gian""")
    loi = [f"{p.name}:{i} {d.strip()[:80]}" for p in sorted(goc.MOTION_JS.glob("mo_*.js")) if not p.name.startswith(("mo_core", "mo_types"))
           for i, d in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if mau.search(d)]
    assert not loi, "viet cung ten loai canh / kieu hinh, hay them co vao bang: " + "; ".join(loi)
    print("[OK] khong file nao viet cung ten loai canh, kieu hinh")


def test_moi_thu_mot_ban() -> None:
    ma = {p.name: p.read_text(encoding="utf-8") for p in sorted(goc.MOTION_JS.glob("mo_*.js"))}
    mot = {
        "isShare": r"(?:const|function) isShare\b",
        "wide": r"const wide = \(v\)",
        "cỡ chữ chung nhỏ nhất": r"Math\.min\((?:o\.size, )?\.\.\.[\w.() =>]*\.map\(\(\w\) => (?:Draw\.)?layout\(ctx",
        "nhận khối ```": r"\^(?:\\s\*)?```\[",
        "faded": r"if \(a <= 0\) return;\s*ctx\.save\(\)",
        "gọi máy chủ": r"fetch\([^\n]*(?:\n[^\n]*){0,6}?\.catch\([\w.]*offline\)",
    }
    loi = []
    for ten, mau in mot.items():
        o = [n for n, s in ma.items() for _ in re.finditer(mau, s)]
        if len(o) != 1:
            loi.append(f"{ten}: {len(o)} bản ({', '.join(o)})")
    assert not loi, "; ".join(loi)
    print("[OK] moi ham chung dung 1 ban")


if __name__ == "__main__":
    test_co_du()
    test_khong_viet_cung_ten()
    test_moi_thu_mot_ban()
    print("ALL TESTS PASSED")
