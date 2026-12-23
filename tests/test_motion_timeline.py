"""Test dòng thời gian (mo_timeline.js: mốc, kéo, hút chỗ lặng) và phụ đề (mo_subs.js: giờ từng từ, chia dòng, .srt) bằng V8."""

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

from test_studio_e2e import _find_js_runtime  # noqa: E402

MOTION_JS = ROOT / "static" / "motion"
MODULES = ["mo_core.js", "mo_draw.js", "mo_kinetic.js", "mo_scenes.js", "mo_align.js", "mo_subs.js", "mo_timeline.js"]

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG), fake = require(cfg.fake);
const window = { getComputedStyle: () => ({ getPropertyValue: () => "#123456" }) }, ctx = { window };
vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const { MotionCore: M, MotionAlign: A, MotionSubs: P, MotionTimeline: T, MotionScenes: S } = window;
const r = {}, r2 = (x) => Math.round(x * 100) / 100;

// ---------- phụ đề ----------
const tu = "Một hai, ba bốn. Năm sáu".split(" ");
// Tiếng: 0–1 (2 từ), nghỉ dài, 2–3 (2 từ), nghỉ dài, 4–5 (2 từ).
r.tu_sau_dau_phay = P.wordTimes(tu, [[0, 1], [2, 3], [4, 5]]).map((x) => x.map(r2));
// Đọc nhanh chậm khác nhau: chỗ lặng kéo mốc về đúng dấu câu dù chia theo âm tiết thì lệch.
r.hut_theo_dau_cau = P.wordTimes("a b c, d e f".split(" "), [[0, 2], [2.5, 3.5]]).map((x) => r2(x[0]));
r.lang_ngan_khong_ghep = P.wordTimes("a b, c d".split(" "), [[0, 1.9], [2, 4]]).map((x) => r2(x[0]));
r.khong_co_chu = P.wordTimes(["→"], [[0, 1]]);
r.tang_dan = (() => { const w = M.SAMPLE_SCRIPT.split(/\s+/).filter(Boolean), sp = []; for (let i = 0; i < 40; i++) sp.push([i * 1.3, i * 1.3 + 0.9]);
  const t = P.wordTimes(w, sp); return t.length === w.length && t.every(([a, b], i) => a <= b && (!i || a >= t[i - 1][1] - 1e-9)); })();
r.khoang_tieng = [P.soundSpans({ start: 1, end: 9, pauses: [[2, 3], [5, 6], [8, 8.5]] }, 2.5, 8.2), P.soundSpans(null, 2, 5), P.soundSpans({ start: 0, end: 1, pauses: [] }, 3, 4)];
const dong = (s, max) => P.splitLines(s.split(" "), max).map(([a, b]) => s.split(" ").slice(a, b).join(" "));
r.chia_dong = [dong("Xin chào", 50), dong("Hôm nay trời đẹp, mình ra ngoài chơi", 25), dong("một hai ba bốn năm sáu bảy tám", 16), dong("x".repeat(60) + " y", 50)];
const kb = (s) => M.parseScript(s).scenes;
const mau = kb(M.SAMPLE_SCRIPT), gio = A.voiceTiming(mau, [], {});
for (const doc of [false, true]) {
  const c = P.cuesOf(mau, gio, () => null, doc), max = doc ? 36 : 50;
  r["phu_de_mau_" + (doc ? "doc" : "ngang")] = [c.every((x) => x.text.length <= max), c.every((x, i) => x.end > x.start && (!i || x.start >= c[i - 1].end - 1e-9)), c[c.length - 1].end <= gio.total,
    c.map((x) => x.text).join(" ") === mau.flatMap((s) => s.beats.map(M.spokenText)).join(" ").replace(/\s+/g, " ")];
}
// Cảnh đã thu, đoạn thu bắt đầu ở giây 10 của lượt: giờ phụ đề phải tính theo chỗ lặng của lượt thu rồi đổi về giờ video.
r.phu_de_theo_giong = (() => { const c = kb("# Mở\n> một hai, ba bốn"), l = [{ take: "a", in: 3, out: 5, gain: 1, key: A.sceneKey(c[0]), beats: [0], weak: [] }, { take: "a", in: 10, out: 14, gain: 1, key: A.sceneKey(c[1]), beats: [0], weak: [] }];
  const t = A.voiceTiming(c, l, {}), info = { start: 3.2, end: 13.5, pauses: [[4.4, 10.2], [11.2, 12.5]] };
  return [P.cuesOf(c, t, () => info, false).map((x) => [x.start, x.end, x.text]), P.wordTimes(["một", "hai,", "ba", "bốn"], P.soundSpans(info, 10, 14)).map((x) => r2(x[0]))]; })();
r.srt = P.toSrt([{ start: 0.5, end: 2, text: "Một" }, { start: 3661.0456, end: 3662, text: "Hai" }]);
r.tim_cau = [P.cueAt([{ start: 1, end: 2, text: "a" }], 1).text, P.cueAt([{ start: 1, end: 2, text: "a" }], 2)];

// ---------- mốc ----------
const canh = kb("## Phần một\n- mèo con\n- chó con\n> Câu trích hay\n**Chốt lại nhé**");
const seg = (i, take, a, b, beats, weak) => ({ take, in: a, out: b, gain: 1, key: A.sceneKey(canh[i]), beats, weak: weak || [] });
// Cảnh 1 + 2 cùng lượt t1 (liền nhau), cảnh 3 lượt t2.
const ds = [seg(0, "t1", 1, 5, [0, 1.5, 3], [1, 2]), seg(1, "t1", 5, 7, [0], [0]), seg(2, "t2", 0.2, 2, [0])];
const tm = A.voiceTiming(canh, ds, {}), moc = T.marksOf(tm), tim = (i, j) => moc.find((m) => m.i === i && m.j === j);
r.moc = moc.map((m) => [m.i, m.j, m.t, m.drag, m.weak].join(" "));
r.gioi_han = [T.limits(tm, tim(0, 1)), T.limits(tm, tim(0, 2)), T.limits(tm, tim(1, 0))].map((x) => x.map(r2));
const lang = { pauses: [[2.2, 2.6], [5.3, 5.8]] };   // giây trong lượt thu; trên video sớm hơn 1 giây
r.hut = [T.place(tm, tim(0, 1), 1.4, lang, 0.2), T.place(tm, tim(0, 1), 1.0, lang, 0.2), T.place(tm, tim(0, 1), 99, lang, 0.2), T.place(tm, tim(1, 0), 4.6, lang, 0.2), T.place(tm, tim(0, 1), 1.4, null, 0.2)];
const keo = T.move(ds, tm, tim(0, 1), 1.2);
r.keo_nhip = [keo[0].beats, keo[0].weak, keo[1] === ds[1], ds[0].beats];
const kc = T.move(ds, tm, tim(1, 0), 4.65), tmc = A.voiceTiming(canh, kc, {});
r.keo_canh = [kc[0].out, kc[1].in, kc[0].beats, kc[0].weak, kc[1].weak, tmc.total === tm.total, tmc.scenes.map((s) => s.start), A.audioParts(tmc).length, A.audioParts(tm).length];
{ const l = [seg(0, "t1", 1, 4, [0, 1, 2]), seg(0, "t1", 4, 7, [0, 1, 2])], t2 = A.voiceTiming([canh[0], canh[0]], l, {});
  const m = T.marksOf(t2).find((x) => x.i === 1 && x.j === 0), k = T.move(l, t2, m, m.t + 0.4);
  r.keo_canh_giu_nhip = [m.drag, k[0].out, k[1].in, k[1].beats]; }
const xn = T.move(ds, tm, tim(1, 0), tim(1, 0).t);
r.xac_nhan = [xn[1].weak, xn[1].in, xn[0].weak, A.voiceTiming(canh, xn, {}).total === tm.total];

// Cảnh trùng lời dùng chung 1 đoạn thu: B, B', C → không kéo được ranh giới B'|C.
r.dung_chung_giong = (() => { const c = [canh[1], canh[1], canh[2]], l = [seg(1, "t1", 0, 2, [0]), seg(2, "t1", 2, 4, [0], [0])];
  const t = A.voiceTiming(c, l, {}), m = T.marksOf(t)[2], k = T.move(l, t, m, m.t); return [T.marksOf(t).map((x) => x.drag), k[0] === l[0], k[1].weak]; })();

// ---------- tốc độ đọc khác thường ----------
const bon = kb("> một hai ba bốn năm sáu bảy tám\n**một hai ba bốn năm sáu bảy tám**\n# một hai ba bốn năm sáu bảy tám\n- một hai ba bốn năm sáu bảy tám");
const dai = (l) => A.oddPace(A.voiceTiming(bon.slice(0, l.length), l.map((d, i) => ({ take: "t", in: i * 20, out: i * 20 + d, gain: 1, key: A.sceneKey(bon[i]), beats: [0], weak: [] })), {}));
r.toc_do = [dai([2.5, 2.6, 2.4, 2.5]), dai([2.5, 2.6, 6, 0.9]), dai([2.5, 9])];

// ---------- vẽ + chuột ----------
const pen = fake();
const node = (x) => { const h = {}; return { style: {}, clientWidth: 600, clientHeight: 96, scrollLeft: 0, addEventListener(t, f) { h[t] = f; }, fire(t, e) { h[t](e); }, getContext: () => pen.ctx, setPointerCapture() {}, ...x }; };
const dom = { box: node(), scroll: node(), wide: node(), canvas: node(), head: node(), zoomIn: node(), zoomOut: node() };
const tua = []; let ra = null, cho = true;
const info = { sound: lang, peaks: { step: 0.01, max: new Float32Array(1000).fill(0.4) } };
const line = T.create(dom, { info: (t) => (t === "t1" ? info : null), segments: () => ds, canEdit: () => cho, onSeek: (t) => tua.push(r2(t)), onMove: (l, t) => { ra = [l, t]; } });
line.set(tm);
const pps = parseFloat(dom.wide.style.width) / tm.total, chuot = (t, x) => dom.canvas.fire(t, { offsetX: x, button: 0, pointerId: 1 });
r.ve = [dom.box.hidden, dom.canvas.width, Math.round(pps * tm.total) >= 599, pen.log.length > 300, pen.depth(), pen.texts.map((x) => x.s)];
chuot("pointerdown", 2.5 * pps); chuot("pointerup", 2.5 * pps);
r.bam_cho_trong = [tua.splice(0), ra];
chuot("pointerdown", 1.5 * pps + 2); chuot("pointermove", 1.5 * pps + 2 - 0.12 * pps); chuot("pointerup", 0);
r.keo_that = [ra[0][0].beats, ra[1], tua.length]; ra = null;
chuot("pointerdown", 3 * pps); chuot("pointermove", 3.4 * pps); chuot("pointermove", 3 * pps); chuot("pointerup", 0); r.keo_roi_tra_lai = [ra, tua.splice(0)];
chuot("pointerdown", 6 * pps); chuot("pointermove", 5 * pps); chuot("pointerup", 5 * pps);   // ranh giới 2 lượt thu: không kéo được, chỉ tua
r.khong_keo_giua_2_luot = [ra, tua.splice(0).length];
chuot("pointerdown", 4 * pps); chuot("pointerup", 4 * pps);
r.bam_moc_vang = [ra[0][1].weak, ra[1]]; ra = null;
chuot("pointerdown", 1.5 * pps); chuot("pointermove", 1 * pps); dom.canvas.fire("pointercancel", {}); chuot("pointerup", 0);
cho = false; chuot("pointerdown", 1.5 * pps); chuot("pointermove", 1 * pps); chuot("pointerup", 0);
r.huy_va_khoa = [ra, tua.splice(0).length];
dom.zoomIn.fire("click"); dom.zoomIn.fire("click");
const w1 = parseFloat(dom.wide.style.width); line.at(7); const cuon = dom.scroll.scrollLeft > 0;
dom.scroll.scrollLeft = 5; line.at(7); r.ve_lai_khong_giat = dom.scroll.scrollLeft;
for (let i = 0; i < 9; i++) dom.zoomOut.fire("click");
r.phong_to = [w1 > 1400, cuon, parseFloat(dom.wide.style.width) <= 600];
line.set(A.voiceTiming(canh, [], {})); r.chua_thu_thi_an = dom.box.hidden;
line.set(A.voiceTiming([], [], {}));

// ---------- phụ đề trên hình ----------
r.phu_de_tren_hinh = ["16:9", "9:16"].map((aspect) => {
  const c = P.cuesOf(mau, gio, () => null, aspect === "9:16"), bat = S.buildModel(mau, { aspect, timing: gio, subs: c }), tat = S.buildModel(mau, { aspect, timing: gio });
  const F = bat.frame, loi = [];
  c.forEach((x) => {
    const t = (x.start + x.end) / 2, a = fake(), b = fake();
    S.renderFrame(a.ctx, bat, t);
    S.renderFrame(b.ctx, S.buildModel(mau, { aspect, timing: gio, subs: [] }), t);
    const chu = a.texts.slice(b.texts.length);   // phần thêm = phụ đề
    if (chu.map((k) => k.s).join(" ") !== x.text) loi.push("sai chữ: " + x.text);
    if (chu.some((k) => k.x0 < F.x || k.x1 > F.x + F.w || k.y0 < F.y + F.h || k.y1 > (F.vertical ? 1540 : 1070) || k.size < 30)) loi.push("tràn: " + x.text);
    if (a.depth()) loi.push("save/restore lệch");
  });
  return [loi, F.h < tat.frame.h];
});
fs.writeFileSync(cfg.out, JSON.stringify(r));
"""

MONG_DOI: dict[str, Any] = {
    "tu_sau_dau_phay": [[0, 0.5], [0.5, 1], [2, 2.5], [2.5, 3], [4, 4.5], [4.5, 5]],
    "hut_theo_dau_cau": [0, 0.67, 1.33, 2.5, 2.83, 3.17],
    "lang_ngan_khong_ghep": [0, 0.98, 2.05, 3.03],
    "khong_co_chu": [[0, 1]],
    "tang_dan": True,
    "khoang_tieng": [[[0.5, 2.5], [3.5, 5.5]], [[0, 3]], [[0, 1]]],
    "chia_dong": [["Xin chào"], ["Hôm nay trời đẹp,", "mình ra ngoài chơi"], ["một hai ba bốn", "năm sáu bảy tám"], ["x" * 60, "y"]],
    "phu_de_mau_ngang": [True, True, True, True], "phu_de_mau_doc": [True, True, True, True],
    "phu_de_theo_giong": [[[0.2, 1.8, "Mở"], [2.2, 6, "một hai, ba bốn"]], [0.2, 0.7, 2.5, 3]],
    "srt": "1\n00:00:00,500 --> 00:00:02,000\nMột\n\n2\n01:01:01,046 --> 01:01:02,000\nHai\n",
    "tim_cau": ["a", None],
    "moc": ["0 0 0 false false", "0 1 1.5 true true", "0 2 3 true true", "1 0 4 true true", "2 0 6 false false"],
    "gioi_han": [[0.1, 2.9], [1.6, 3.9], [3.1, 5.9]],
    "hut": [1.45, 1.0, 2.9, 4.65, 1.4],
    "keo_nhip": [[0, 1.2, 3], [2], True, [0, 1.5, 3]],
    "keo_canh": [5.65, 5.65, [0, 1.5, 3], [1, 2], [], True, [0, 4.65, 6], 2, 2],
    "keo_canh_giu_nhip": [True, 4.4, 4.4, [0, 0.6, 1.6]],
    "xac_nhan": [[], 5, [1, 2], True],
    "dung_chung_giong": [[False, False, False], True, []],
    "toc_do": [["", "", "", ""], ["", "", "cham", "nhanh"], ["", ""]],
    "ve": [False, 600, True, True, 0, ["1", "2", "3"]],
    "bam_cho_trong": [[2.5], None],
    "keo_that": [[0, 1.45, 3], 1.45, 0],
    "khong_keo_giua_2_luot": [None, 1],
    "bam_moc_vang": [[], 4],
    "huy_va_khoa": [None, 1],
    "keo_roi_tra_lai": [None, [3]],
    "ve_lai_khong_giat": 5,
    "phong_to": [True, True, True],
    "chua_thu_thi_an": True,
    "phu_de_tren_hinh": [[[], False], [[], True]],
}


def _tron(x: Any) -> Any:
    if isinstance(x, float):
        return round(x, 2)
    return [_tron(v) for v in x] if isinstance(x, list) else x


def test_dong_thoi_gian() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_tl_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        cfg = {"fake": str(ROOT / "tests" / "fake_canvas.js"), "files": [str(MOTION_JS / m) for m in MODULES], "out": str(out)}
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay mo_timeline.js loi: {proc.stderr[-800:]}"
        got = json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [f"{k}: {got.get(k)} != {want}" for k, want in MONG_DOI.items() if _tron(got.get(k)) != want]
    assert not bad, "dong thoi gian / phu de sai:\n" + "\n".join(bad)
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", (MOTION_JS / "mo_subs.js").read_text(encoding="utf-8"), flags=re.S)
    assert not re.search(r"Math\.random|Date\.now|new Date", code)
    print(f"[OK] {len(MONG_DOI)} ca dong thoi gian + phu de")


if __name__ == "__main__":
    test_dong_thoi_gian()
    print("ALL TESTS PASSED")
