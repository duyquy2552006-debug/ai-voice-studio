"""Test nền video kiến thức: static/motion/mo_core.js (V8) + routes/motion*.py. Tự chạy được, chạy được trên Ubuntu CI."""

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
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from fastapi import HTTPException  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from routes import motion, motion_store  # noqa: E402
from test_studio_e2e import _find_js_runtime  # noqa: E402

MOTION_JS = ROOT / "static" / "motion"
CU_PHAP = ("mo_core.js", "mo_types.js", "mo_lib.js", "mo_types2.js")

# (tên ca, biểu thức JS dùng M = MotionCore, kết quả mong đợi)
JS_CASES: list[tuple[str, str, Any]] = [
    ("mau: loai canh", "types(M.SAMPLE_SCRIPT)",
     ["title", "bullets", "stat", "compare", "cycle", "quote", "kinetic"]),
    ("mau: so nhip", "M.parseScript(M.SAMPLE_SCRIPT).scenes.map(s=>s.beats.length)", [1, 4, 1, 3, 3, 1, 1]),
    ("mau: ten + khong canh bao", "(r=>[r.title,r.warnings.length])(M.parseScript(M.SAMPLE_SCRIPT))",
     ["3 mẹo học nhanh gấp đôi", 0]),
    ("rong", "M.parseScript('')", {"title": "", "scenes": [], "warnings": []}),
    ("null khong vo", "M.parseScript(null).scenes", []),
    ("loi nhieu dong noi lai", "says('# A\\nmột\\nhai')", ["một hai"]),
    ("loi gan dung nhip", "says('## H\\nmở\\n- a\\nnói a\\n- b')", ["mở", "nói a", ""]),
    ("tieu de phan thanh nhip heading", "kinds('## H\\n- a')", [["heading", "bullet"]]),
    ("# khong bi nhap vao canh sau", "types('# T\\n- a')", ["title", "bullets"]),
    ("hai ## lien tiep", "types('## A\\n## B')", ["title", "title"]),
    ("doi loai thi tach canh, giu ten phan", "M.parseScript('## H\\n- a\\n> q').scenes.map(s=>[s.type,s.title,s.beats.length])",
     [["bullets", "H", 2], ["quote", "H", 1]]),
    ("CRLF + dong trong + thut dau dong", "texts('\\r\\n\\r\\n  - a  \\r\\n\\r\\n\\t- b\\r\\n')", ["a", "b"]),
    ("ky hieu la -> loi doc + canh bao", "(r=>[r.scenes[0].beats[0].say,r.warnings.map(w=>w.line)])(M.parseScript('- a\\n[xyz] gì'))",
     ["[xyz] gì", [2]]),
    ("loi truoc nhip dau", "(r=>[r.scenes.map(s=>s.type),r.scenes[0].beats[0].text,r.warnings.length])(M.parseScript('chào'))",
     [["kinetic"], "chào", 1]),
    ("bai khong ky hieu: dong dau van la loi doc", "(b=>[b.text,b.say])(P('{tiền} một\\nhai\\nba')[0].beats[0])", ["một", "một hai ba"]),
    ("dong dau chi co the hinh: khong dem the 2 lan", "(b=>[b.text,b.cues.length,b.pic])(P('{tiền}\\nnói về {não} trí nhớ')[0].beats[0])", ["nói về trí nhớ", 2, None]),
    ("so sanh: hang", "M.parseScript('[so sánh] A | B\\n- x | y\\n- z').scenes[0].beats.map(b=>[b.kind,b.left,b.right])",
     [["head", "A", "B"], ["row", "x", "y"], ["row", "z", ""]]),
    ("the khong dau / HOA", "types('[so sanh] A|B\\n[SO DO] X->Y\\n[so] 5 | c')", ["compare", "diagram", "stat"]),
    ("so do: 3 kieu mui ten", "texts('[sơ đồ] A -> B → C =>  D')", ["A", "B", "C", "D"]),
    ("moi so do 1 canh", "types('[sơ đồ] A->B\\n[sơ đồ] C->D')", ["diagram", "diagram"]),
    ("the rong khong vo", "M.parseScript('- a\\n[số]\\n[sơ đồ] ->').warnings.length", 2),
    ("hai so chung canh", "kinds('[số] 1 | a\\n[số] 2 | b')", [["stat", "stat"]]),
    ("chu chot", "texts('**Chốt**')", ["Chốt"]),
    ("chu dam giua dong khong phai chu chot", "types('- a\\n**x** và **y**')", ["bullets"]),
    ("so dong nguon", "M.parseScript('\\n- a\\n\\n- b').scenes[0].beats.map(b=>b.line)", [2, 4]),
    ("so: nghin kieu Viet", "stat('1.200')", [1200, 0, "", ""]),
    ("so: thap phan phay", "stat('3,5x')", [3.5, 1, "", "x"]),
    ("so: tien to + cham", "stat('$2.5')", [2.5, 1, "$", ""]),
    ("so: trieu", "stat('1.200.000 đồng')", [1200000, 0, "", " đồng"]),
    ("so: 3 chu so thap phan", "['0,125%','0.125','3,142','1,200,000','1,200.5'].map(v=>M.parseStatValue(v).num)",
     [0.125, 0.125, 3.142, 1200000, 1200.5]),
    ("vuot gioi han -> canh bao", "[200,201].map(n=>M.parseScript('- a\\n'.repeat(n)).warnings.length)"
     ".concat([300,301].map(n=>M.parseScript('**a**\\n'.repeat(n)).warnings.length))", [0, 1, 0, 1]),
    ("gioi han trung server", "[M.LIMITS.scenes,M.LIMITS.beats]", [motion_store.MAX_SCENES, motion_store.MAX_BEATS]),
    ("so: khong co so", "stat('nhiều')", [None, 0, "", ""]),
    ("hien so dung kieu da go", "[[1100.5,'1.200,5đ'],[2019,'2024'],[3.4,'3.5x'],[-1234567,'-9.999.999'],[-0.2,'-5'],[1999,'$1,234,567']].map(([n,v])=>M.formatLike(n,{value:v,...M.parseStatValue(v)}))",
     ["1.100,5đ", "2019", "3.4x", "-1.234.567", "0", "$1,999"]),
    ("am tiet", "['Xin chào các bạn','75%','API','','**chữ** chốt','chào'.normalize('NFD')].map(M.countSyllables)",
     [4, 5, 3, 0, 2, 1]),
    ("gio uoc tinh", "(t=>[t.total,t.scenes.map(s=>[s.start,s.dur])])(M.estimateTiming("
     "M.parseScript('# A\\n- một hai ba bốn năm sáu bảy tám').scenes,{rate:4,minBeat:1,beatGap:0.25,sceneGap:0.5}))",
     [4, [[0, 1.25], [1.75, 2.25]]]),
    ("gio: nhip lien nhau trong canh", "(b=>Math.abs(b[0].start+b[0].dur-b[1].start)<0.002)"
     "(M.estimateTiming(M.parseScript('- a\\n- b').scenes).scenes[0].beats)", True),
    ("gio: uu tien loi doc", "M.estimateTiming(M.parseScript('- a\\nmột hai ba bốn năm sáu bảy tám').scenes).scenes[0].beats[0].syllables", 8),
    ("gio: toc do sai -> mac dinh", "[0,-1,'abc',NaN].map(r=>M.estimateTiming([],{rate:r}).rate)", [4, 4, 4, 4]),
    ("gio: khong co canh", "M.estimateTiming([]).total", 0),
    ("gio: khong sua dau vao", "(s=>{const a=JSON.stringify(s);M.estimateTiming(s);return a===JSON.stringify(s)})"
     "(M.parseScript(M.SAMPLE_SCRIPT).scenes)", True),
    ("ngau nhien lap lai duoc", "(()=>{const f=s=>{const r=M.makeRng(s);return [r(),r(),r()]};"
     "return [String(f('a'))===String(f('a')),String(f('a'))===String(f('b')),f('a').every(x=>x>=0&&x<1)]})()",
     [True, False, True]),
    ("easing: dau 0 cuoi 1, kep ngoai khoang", "M.EASE_NAMES.map(n=>[M.ease(n,-1),M.ease(n,2)]).every(([a,b])=>Math.abs(a)<1e-9&&Math.abs(b-1)<1e-9)", True),
    ("bang loai canh du muc", "new Set(M.SCENE_TYPES.map(t=>t.id)).size===M.SCENE_TYPES.length&&M.SCENE_TYPES.every(t=>t.label&&t.syntax&&t.rule)", True),
]

JS_HELPERS = (
    "const P=s=>M.parseScript(s).scenes;"
    "const types=s=>P(s).map(x=>x.type);"
    "const kinds=s=>P(s).map(x=>x.beats.map(b=>b.kind));"
    "const texts=s=>P(s).flatMap(x=>x.beats.map(b=>b.text));"
    "const says=s=>P(s).flatMap(x=>x.beats.map(b=>b.say));"
    "const stat=v=>{const r=M.parseStatValue(v);return [r.num,r.decimals,r.prefix,r.suffix]};"
)


def _chay_js() -> dict[str, Any] | None:
    runtime = _find_js_runtime()
    if not runtime:
        return None
    tmp = Path(tempfile.mkdtemp(prefix="avs_motion_"))
    try:
        out, script = tmp / "out.json", tmp / "run.js"
        body = ",".join(f"()=>({expr})" for _n, expr, _w in JS_CASES)
        script.write_text(
            "const fs=require('fs'),vm=require('vm');const ctx={window:{}};vm.createContext(ctx);"
            f"{json.dumps([str(MOTION_JS / n) for n in CU_PHAP])}.forEach(f=>vm.runInContext(fs.readFileSync(f,'utf8'),ctx));"
            f"const M=ctx.window.MotionCore;{JS_HELPERS}"
            f"const got=[{body}].map(f=>{{try{{return {{v:f()}}}}catch(e){{return {{err:String(e)}}}}}});"
            f"new vm.Script(fs.readFileSync({json.dumps(str(MOTION_JS / 'mo_page.js'))},'utf8'));"
            f"fs.writeFileSync({json.dumps(str(out))},JSON.stringify({{got,scenes:P(M.SAMPLE_SCRIPT),script:M.SAMPLE_SCRIPT}}));",
            encoding="utf-8",
        )
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1"}
        proc = subprocess.run([runtime, str(script)], env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=20, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay mo_core.js loi: {proc.stderr}"
        return json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_mo_core(r: dict[str, Any] | None) -> None:
    if r is None:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    bad = [f"'{name}': {got} != {want}" for (name, _e, want), got in zip(JS_CASES, r["got"]) if got != {"v": want}]
    assert not bad, "mo_core.js sai:\n" + "\n".join(bad)
    print(f"[OK] {len(JS_CASES)} ca V8 mo_core.js")


def test_trang_video() -> None:
    core = (MOTION_JS / "mo_core.js").read_text(encoding="utf-8")
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", core, flags=re.S)
    assert not re.search(r"Math\.random|Date\.now|new Date", code), "mo_core.js phai cho ket qua lap lai duoc"
    html = (ROOT / "static" / "video.html").read_text(encoding="utf-8")
    page = (MOTION_JS / "mo_page.js").read_text(encoding="utf-8")
    ids = set(re.findall(r'id="([^"]+)"', html))
    refs = set(re.findall(r'"(mo[A-Z]\w*)"', page))
    assert refs and refs <= ids, f"video.html thieu id {refs - ids}"
    assert 0 < html.find("motion/mo_core.js") < html.find("motion/mo_page.js"), "mo_core.js phai nap truoc mo_page.js"
    print("[OK] video.html khop mo_page.js")


def _loi(fn: Any, *args: Any) -> int:
    try:
        fn(*args)
    except HTTPException as exc:
        return exc.status_code
    return 200


def test_api_du_an(r: dict[str, Any] | None) -> None:
    scenes = r["scenes"] if r else [{"type": "stat", "title": "H", "line": 1,
                                     "beats": [{"kind": "stat", "text": "75%", "say": "", "line": 1, "num": 75}]}]
    body = {"title": "Bài 1", "aspect": "9:16", "subs": True, "script": r["script"] if r else "[số] 75%", "scenes": scenes,
            "segments": [{"take": "t1.wav", "in": 0.5, "out": 2.0, "gain": 1.2, "key": "bảy mươi", "beats": [0.0], "weak": [0]}]}
    tmp = Path(tempfile.mkdtemp(prefix="avs_motion_api_"))
    try:
        with patch.object(motion_store, "MOTION_DIR", tmp / "motion"):
            assert motion.list_motion_projects() == {"projects": [], "broken": 0}, "chua co thu muc thi danh sach rong"
            made = motion.create_motion_project(motion_store.ProjectIn())["project"]
            pid = made["id"]
            assert motion_store.ID_RE.fullmatch(pid) and made["title"] == "Video mới"

            saved = motion.save_motion_project(pid, motion_store.ProjectIn.model_validate(body))["project"]
            got = motion.get_motion_project(pid)["project"]
            assert got == saved and got["created"] == made["created"] and got["id"] == pid
            assert {k: got[k] for k in body} == body, "luu -> doc lai phai y nguyen (ca truong rieng cua nhip)"

            put = motion.save_motion_project
            assert _loi(put, pid, motion_store.ProjectIn(rev=made["rev"])) == 409, "ban cu khong duoc de ban moi"
            assert motion.get_motion_project(pid)["project"] == got, "409 thi khong ghi gi"
            again = put(pid, motion_store.ProjectIn.model_validate({**body, "rev": got["rev"]}))["project"]
            assert again["rev"] == got["rev"] + 1

            (tmp / "motion" / "hong").mkdir()
            (tmp / "motion" / "hong" / "project.json").write_text("{", encoding="utf-8")
            lst = motion.list_motion_projects()["projects"]
            assert [p["id"] for p in lst] == [pid] and lst[0]["scenes"] == len(scenes), "du an hong khong lam hong danh sach"
            assert _loi(motion.get_motion_project, "hong") == 500

            for bad in ("../x", "..", "A", "a/b", "a\\b", "", "-a", "a\n", "a" * 65):
                assert _loi(motion.get_motion_project, bad) == 400, f"id {bad!r} phai bi chan"
                assert _loi(motion.save_motion_project, bad, motion_store.ProjectIn()) == 400
            assert _loi(motion.get_motion_project, "khong-co") == 404
            assert _loi(motion.save_motion_project, "khong-co", motion_store.ProjectIn()) == 404
            assert not (tmp / "motion" / "khong-co").exists(), "PUT id la khong duoc tao thu muc"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for name, bad_body in (
        ("khung la", {"aspect": "1:1"}),
        ("kich ban qua dai", {"script": "x" * (motion_store.MAX_SCRIPT + 1)}),
        ("out < in", {"segments": [{"take": "a.wav", "in": 2, "out": 1}]}),
        ("take la ..", {"segments": [{"take": "..", "in": 0, "out": 1}]}),
        ("take co duong dan", {"segments": [{"take": "../a.wav", "in": 0, "out": 1}]}),
    ):
        try:
            motion_store.ProjectIn.model_validate(bad_body)
        except ValidationError:
            continue
        raise AssertionError(f"'{name}' phai bi tu choi")
    print("[OK] API du an: tao/luu/doc y nguyen, chan id la")


def main() -> None:
    r = _chay_js()
    test_mo_core(r)
    test_trang_video()
    test_api_du_an(r)
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
