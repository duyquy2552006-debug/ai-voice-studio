"""Test kho đồ họa (mo_lib, mo_pics, mo_stage, mo_types2): thẻ {tên} hiện đúng từ, không đụng giọng đã thu, hình không tràn ô."""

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
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import them_hinh  # noqa: E402
from test_motion_draw import MODULES, MOTION_JS  # noqa: E402
from test_studio_e2e import _find_js_runtime  # noqa: E402

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG), fake = require(cfg.fake);
const ctx = { window: {} };
vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const { MotionCore: M, MotionLib: L, MotionPics: P, MotionStage: G, MotionScenes: S, MotionIcons: I, MotionAlign: A, MotionDraw: D } = ctx.window;
const r = {}, parse = (s) => M.parseScript(s), beat = (s) => parse(s).scenes[0].beats[0];
const pics = L.GROUPS.flatMap((g) => g.pics);

// ---------- danh mục ----------
r.thieu_net = pics.filter((p) => !I[p.icon]).map((p) => p.icon);
r.net_thua = Object.keys(I).filter((k) => !L.BY_ICON[k]);
r.la_chuyen_dong = pics.filter((p) => !P.MOVES[p.move]).map((p) => p.name);
const names = [...pics.map((p) => p.name), ...L.EFFECTS.map((e) => e.name)];
r.trung_ten = names.filter((n, i) => names.indexOf(n) !== i);
r.ten_ra_dung_hinh = pics.filter((p) => L.find(p.name).pic !== p.icon).map((p) => p.name);
r.tu_khoa_trung = (() => { const seen = new Map(); return pics.flatMap((p) => p.words.filter((w) => { const cu = seen.get(w); seen.set(w, p.name); return cu && cu !== p.name; })); })();
r.tim = [L.find("Tiền").pic, L.find("tien").pic, L.find("ý tưởng").pic, L.find("KHOANH").fx, L.find("xyz")];

// ---------- hình nằm trong ô, vẽ lại trùng khớp ----------
function khung() {   // canvas chỉ đo biên của mọi nét, có xoay
  let m = [1, 0, 0, 1, 0, 0], w = 1; const st = [], b = [0, 0]; let n = 0;
  const pt = (x, y) => { if (!isFinite(x + y)) throw new Error("số hỏng"); n++;
    const X = m[0] * x + m[2] * y + m[4], Y = m[1] * x + m[3] * y + m[5], day = w * Math.hypot(m[0], m[1]) / 2;
    b[0] = Math.max(b[0], Math.abs(X) + day); b[1] = Math.max(b[1], Math.abs(Y) + day); };
  const mul = (a, c, d, e, f, g) => { m = [m[0] * a + m[2] * c, m[1] * a + m[3] * c, m[0] * d + m[2] * e, m[1] * d + m[3] * e, m[0] * f + m[2] * g + m[4], m[1] * f + m[3] * g + m[5]]; };
  return { b, dem: () => n, globalAlpha: 1, set lineWidth(v) { w = v; }, get lineWidth() { return w; }, save() { st.push([m, w]); }, restore() { [m, w] = st.pop(); }, beginPath() {}, closePath() {}, stroke() {}, fill() {},
    translate(x, y) { mul(1, 0, 0, 1, x, y); }, scale(x, y) { mul(x, 0, 0, y, 0, 0); }, rotate(a) { mul(Math.cos(a), Math.sin(a), -Math.sin(a), Math.cos(a), 0, 0); }, moveTo: pt, lineTo: pt };
}
r.tran_o = [];
for (const p of pics) for (const quiet of [false, true]) for (let t = 0; t < 6; t += 0.13) {
  const c = khung(); P.draw(c, p.icon, 0, 0, 100, t, D.THEMES.bang, { quiet });
  if (Math.max(...c.b) > 55) { r.tran_o.push(p.name + (quiet ? " nhỏ " : " ") + t.toFixed(1) + ": " + c.b.map(Math.round)); break; }
}
r.chua_hien = (() => { const c = khung(); P.draw(c, "brain", 0, 0, 100, -0.01, D.THEMES.bang); return c.dem(); })();
r.hien_dan = (() => { const net = (t) => { const c = khung(); P.draw(c, "brain", 0, 0, 100, t, D.THEMES.bang, { quiet: true }); return c.dem(); }; return net(0.1) < net(0.3) && net(0.3) < net(0.9); })();

// ---------- thẻ ----------
const b1 = beat("- a\nMỗi ngày {tiền} tiền của bạn, {khoanh tròn +0,5} lại mất.");
r.boc_loi = [b1.say, b1.cues.map((c) => [c.pic || c.fx, c.at, c.delay])];
r.dinh_lien = [beat("- a\nMua sách{sách}, rồi đọc {bút} .").say, beat("- a\nMua sách{sách}, rồi đọc {bút} .").cues.map((c) => c.at)];
r.canh_chu = [beat("- {não} Nhớ").pic, beat("- {não} Nhớ").text, beat("- {não} Nhớ").cues === undefined, parse("[sơ đồ] {sách} A -> B").scenes[0].beats.map((b) => b.pic || "")];
const so = beat("[số] {tiền +0,3} 1.200 đồng | học {sách} phí");
r.so = [so.value, so.num, so.label, so.text, so.prefix, so.cues.length];
r.so_sanh = parse("[so sánh] {sai} Cũ | {đúng} Mới\n- {sách} a | b").scenes[0].beats.map((b) => [b.left, b.right]);
r.chu_chot = ["{tia sáng} **Chốt**", "**Chốt** {mũi tên}", "**{sao} Chốt**"].map((s) => [beat(s).kind, beat(s).text, parse(s).warnings.length]);
r.ten_phan = [parse("# {sách} Tên\n## {não} Phần\n- a\n**b**").title, parse("# {sách} Tên\n## {não} Phần\n- a\n**b**").scenes.map((s) => s.title)];
r.the_la = [beat("- Gõ {id} vào").text, parse("- Gõ {id} vào").warnings.length];
r.code_giu_nguyen = beat("```\nlet a = {tiền};\n```\nđọc").code;
r.khong_the_khong_doi = S.buildModel(parse(cfg.cu).scenes, {}).stage.every((s) => s === null) && !/"(cues|pic)"/.test(JSON.stringify(parse(cfg.cu)));
const co = "## Phần\n- {não} Một ý\n- Hai\nLời {tiền} đọc, dài {khoanh tròn}.\n[số] {tăng} 70% | quên", khong = "## Phần\n- Một ý\n- Hai\nLời đọc, dài.\n[số] 70% | quên";
r.giu_giong = JSON.stringify(parse(co).scenes.map(A.sceneKey)) === JSON.stringify(parse(khong).scenes.map(A.sceneKey));
r.giu_giong_moi_loai = (() => {   // bản thu cũ vẫn khớp sau khi thêm thẻ vào mọi loại cảnh
  const co_the = "# {sao} Tên\n[so sánh] {sai} A | B\n- {tiền} a | b\n[sơ đồ] {sách} A -> B {cúp}\n**{sao} Chốt**\n> Câu {khoanh tròn} hay\n[ảnh] {mắt} a.png | x\n- {mũi tên} phải | Bấm\n[biểu đồ] A {tiền} 3 | B 5 {não -1}\n```\nx\n```\nđọc {tiền} code\n[vòng lặp] {sách} A -> B";
  const cu = parse(co_the.replace(/\{[^}]+\}/g, "")).scenes, moi = parse(co_the).scenes, doan = cu.map((s, i) => ({ take: "t" + i, in: 0, out: 9, gain: 1, key: A.sceneKey(s), beats: s.beats.map((b, j) => j) }));
  return [moi.length, A.matchSegments(moi, doan).every((m, i) => m && m.seg === doan[i] && !m.stale)]; })();
r.phong_to_co_hinh = (() => { const x = S.buildModel(parse("- Hai\nĐây {phóng to} là điều rất quan trọng nhé {tiền} các bạn ơi").scenes, {}), st = x.stage[0], cat = (t) => ve(x, t).log.filter((v) => v[0] === "rect").length;
  return [cat(st.fx[0].start + 0.2), cat(st.pics[0].start + 0.4)]; })();
r.giu_gio = JSON.stringify(M.estimateTiming(parse(co).scenes)) === JSON.stringify(M.estimateTiming(parse(khong).scenes));

// ---------- đúng giây ----------
const doan = "- a\nMột hai ba bốn, {tiền} năm sáu bảy tám.", sc = parse(doan).scenes;
const seg = [{ take: "t1", in: 0, out: 6, gain: 1, key: A.sceneKey(sc[0]), beats: [0.2] }], nghe = () => ({ start: 0.5, end: 5, pauses: [[1.5, 4]] });
const st = G.plan(sc, A.voiceTiming(sc, seg), nghe)[0].pics[0];
r.dung_cho_nghi = [Math.round(st.word * 100) / 100, Math.round((st.word - st.start) * 100) / 100];   // giọng nghỉ tới giây 4 mới đọc "năm"
const m = S.buildModel(parse("- a\nMột hai ba {tiền} bốn năm sáu {não -0,2} bảy tám {gạch bỏ} chín mười").scenes, {}), ke = m.stage[0];
r.thu_tu = [ke.pics.map((p) => p.pic), ke.pics[0].end === ke.pics[1].start, ke.fx[0].start > ke.pics[1].start];
r.trong_canh = (() => { const x = S.buildModel(parse("- a {tiền -9}\n- b\nmột hai {não +9} ba").scenes, {}); const tm = x.timing.scenes[0]; return x.stage[0].pics.every((p) => p.start >= tm.start && p.start < tm.start + tm.dur); })();
function ve(mm, t) { const c = fake(); S.renderFrame(c.ctx, mm, t); return c; }
r.nhuong_cho = (() => { const x0 = (t) => Math.min(...ve(m, t).texts.map((x) => x.x0)); return x0(ke.pics[0].start + 1) < x0(ke.pics[0].start - 0.3); })();
const z = S.buildModel(parse("- Một\n- Hai\nĐây là {phóng to} điều quan trọng nhất hôm nay nhé các bạn").scenes, {}), zf = z.stage[0].fx[0];
r.phong_to = (() => { const cao = (t) => { const x = ve(z, t).texts.filter((k) => k.s === "Hai" && k.alpha > 0.5)[0]; return x.y1 - x.y0; }, a = cao(zf.start - 0.1), b = cao(zf.start + 0.8); return b > a * 1.3; })();
r.hieu_ung_co_net = L.EFFECTS.filter((e) => e.id !== "to").map((e) => { const x = S.buildModel(parse("- Một\nĐây là {" + e.name + "} điều quan trọng nhất nhé").scenes, {}), t = x.stage[0].fx[0].start, net = (k) => ve(x, k).log.filter((v) => v[0] === "stroke").length; return net(t + 0.4) > net(t - 0.05); });
r.phan_trong = ve(S.buildModel(parse("## Chỉ có tên\n[vòng lặp]").scenes, {}), 0.9).texts.length > 0;
r.canh_trong_bi_bo = [parse("[dòng thời gian]\n**a**").scenes.length, parse("[dòng thời gian]\n**a**").warnings.length];
r.muc_rieng_dong = parse("[dòng thời gian]\n- 1945 | Độc lập\nlời một\n- 1975 | Thống nhất").scenes[0].beats.map((b) => [b.head, b.note, b.say]);
r.hinh_lon = [parse("[hình] tiền | a\n[hình] {não}").scenes.map((s) => s.beats.map((b) => [b.pic, b.text])), parse("[hình] abcxyz").warnings.length];

// ---------- lỗi tìm ra khi soát ----------
r.loi_dan = (() => { const d = parse("- a\nlời a\n[dòng thời gian]\nlời dẫn\n- 1945 | b\n- 1975 | c\nriêng"); return [d.scenes[0].beats[0].say, d.scenes[1].beats.map((b) => b.say), "lead" in d.scenes[1]]; })();
r.loi_dan_them = parse("[vòng lặp]\nlời dẫn\n- A\nriêng A\n- B").scenes[0].beats.map((b) => b.say);
r.gach_thuong_sau_vong = parse("[vòng lặp] A -> B\nlời\n- Mẹo\n[kim tự tháp]\n- C\n- D").scenes.map((s) => s.type + s.beats.length);
r.vong_khong_de = [["16:9", ""], ["9:16", ""], ["16:9", "{tiền} "], ["9:16", "{tiền} "]].map(([aspect, the]) => {
  const x = S.buildModel(parse("## Phần\n[vòng lặp] {sách} A -> B -> C -> D -> E -> F\nlời " + the + "đọc").scenes, { aspect }), o = [];
  const c = ve(x, x.timing.total - 0.05), hop = c.log.filter((v) => v[0] === "roundRect").map((v) => [v[9] + v[1] * v[7], v[10] + v[2] * v[8], v[3], v[4]]);
  hop.forEach((a, i) => hop.slice(i + 1).forEach((b) => { if (a[0] < b[0] + b[2] && b[0] < a[0] + a[2] && a[1] < b[1] + b[3] && b[1] < a[1] + a[3]) o.push([a, b]); })); return [hop.length, o.length]; });
r.khoanh_ten_phan = (() => { const x = S.buildModel(parse("## Vì sao\nĐây là {khoanh tròn} câu hỏi rất lớn\n- ý").scenes, {}), f = x.stage[0].fx[0], net = (t) => ve(x, t).log.filter((v) => v[0] === "stroke").length; return net(f.start + 0.4) - net(f.start - 0.05); })();
r.cot_co_the = parse("[biểu đồ] Sách 30% {tiền +0,3} | {não} Video 70%").scenes[0].beats.map((b) => [b.label, b.num, b.text, (b.cues || []).length]);
r.anh_co_the = parse("[ảnh] {mắt} a.png | x\n- {khoanh tròn} phải trên | Bấm").scenes.map((s) => s.beats.map((b) => [b.kind, b.text, b.cues.length, b.file || ""]));
r.keo_sau_hinh = (() => { const s = "[hình] {não}\nlời {tiền} b", c = parse(s).scenes[0].beats[0].cues[0]; return L.retag(s, c.n, c, 0.5); })();
r.chu_constructor = [beat("- Hàm {constructor} của lớp").text, L.find("toString")];
r.hai_the_sat = S.buildModel(parse("- a\nmột hai {tiền} {não} ba bốn năm sáu bảy tám").scenes, {}).stage[0].pics.map((p) => p.end - p.start > 0.8);
r.chi_co_hinh = [beat("- {não}").text, beat("- {não}\nlời").text];

// ---------- sửa kịch bản ----------
const goc = "- {não} a\nlời {tiền} b {tiền} c\n```\n{tiền}\n```\nx {tiền -0,4} y", the = parse(goc).scenes.flatMap((s) => s.beats).flatMap((b) => b.cues || []);
r.keo_the = [the.map((c) => c.n), L.retag(goc, the[1].n, the[1], 0.31), L.retag(goc, the[2].n, the[2], 0).endsWith("x {tiền} y"), L.retag(goc, 0, { pic: "sun" }, 1)];
r.tu_ghep = L.autoPlace("# Tiền bạc\nchào\n- Đọc sách mỗi ngày\n- Hai\n[so sánh] a | b\n- tiền lẻ | c\nBạn nên tiết kiệm tiền bạc.\n[sơ đồ] Não bộ -> Trí nhớ -> Gọi điện thoại\n- {sai} đã có thẻ\n- con mèo\n```\ncon mèo\n```\nxem con mèo");
r.ghep_lai_khong_them = L.autoPlace(r.tu_ghep.text).added;
r.khong_nham_dau = L.autoPlace("- a\ntiến độ tiên tiến, tiền đề, đồng hồ cát chảy").text;
r.ghep_khong_doi_loi = JSON.stringify(parse(M.SAMPLE_SCRIPT.replace(/\{[^}]+\}\s*/g, "")).scenes.map(A.sceneKey)) === JSON.stringify(parse(L.autoPlace(M.SAMPLE_SCRIPT.replace(/\{[^}]+\}\s*/g, "")).text).scenes.map(A.sceneKey));
const Kho = ctx.window.MotionKho, chen = (s, name) => { const at = s.indexOf("^"), x = Kho.insertTag(s.replace("^", ""), at, name || "tiền"); return x.text.slice(0, x.cursor) + "^" + x.text.slice(x.cursor); };
r.chen_the = ["mua sá^ch hay", "mua ^sách", "mua^ sách", "mua sách^", "^- ý", "- ^", "", "[số] ^75% | a", "**Ch^ốt**", "a {não} b^c", "a {n^ão} b", "x\n^\ny"].map((s) => chen(s.includes("^") ? s : s + "^"));
r.chen_mau = ctx.window.MotionAssets.insertBlock("- a\nlời\n[dòng thời gian]\n- 1 | b\n- 2 | c\n\n**d**", 24, "[số] 1\nlời").text;
r.chen_the_hiem = ["đạt {khoanh tròn}^, rồi", "cỡ {khoanh tròn}7^5%", "[hình] bó^ng đèn | Ý", "[hình] ^bóng đèn", "[ảnh] a.png | m^ột", "[dòng thời gian]^\n- 1760 | Máy\n- 1870 | Điện", "[vòng lặp]^\nx", "```\nlet^ a\n```", "a\n```\nb\n```\nc^ d", "^\n- a", "b\n```^"]
  .map((s) => { const at = s.indexOf("^"), x = Kho.insertTag(s.replace("^", ""), at, "tiền"); return x && x.text; });
const mau = (s, id) => { const at = s.indexOf("^"), x = ctx.window.MotionAssets.insertBlock(s.replace("^", ""), at, Kho.SCENES[id]); return parse(x.text).scenes.map((c) => c.type + c.beats.length).join(" "); };
r.chen_mau_hiem = [mau("- Ý một^\n- Ý hai\n- Ý ba", "compare"), mau("[số] 5^\n- a\n- b\n[số] 6", "compare"), mau("[so sánh] A | B\n- 1 | 2^", "bullets"), mau("[dòng thời gian]\n- 1 | a^", "bullets"),
  mau("## Phần^\n- a", "compare"), mau("- a^\n- b", "bullets"), mau("^", "quote"), mau("## Phần^", "cycle"), mau("- a\nlời^ a\n- b", "stat")];
r.mau_canh_dung = Object.entries(Kho.SCENES).filter(([id, src]) => { const d = parse(src); return d.warnings.length || d.scenes.length !== 1 || d.scenes[0].type !== id; }).map((x) => x[0]);
r.ghi = (() => { const o = { value: "abc" }; Kho.write(o, "abXc", 3); return [o.value, o.selectionStart]; })();
r.ghi_giu_ctrl_z = [["lời {tiền +0,3} b", "lời {tiền} b"], ["a b", "a {tiền} b"]].map(([cu, moi]) => { const lenh = [], o = { value: cu, focus() {}, setSelectionRange(a, b) { this.a = a; this.b = b; } };
  ctx.window.document = { execCommand(k, _, s) { lenh.push(k); o.value = o.value.slice(0, o.a) + (s || "") + o.value.slice(o.b); return true; } }; Kho.write(o, moi); delete ctx.window.document; return [o.value === moi, lenh.join()]; });
r.nhan_keo = (() => { const x = S.buildModel(parse("- {sách} a\nmột hai {tiền +0,5} ba bốn năm sáu {khoanh tròn} bảy").scenes, {}); const t = x.timing, T = ctx.window.MotionTimeline;
  return T.cuesOf(t, x.stage).map((c) => [c.name, Math.round((c.t - c.cue.early) * 10) / 10, c.lo <= c.t && c.t <= c.hi, c.cue.n]); })();
r.mau_sach = parse(M.SAMPLE_SCRIPT).warnings;
fs.writeFileSync(cfg.out, JSON.stringify(r));
"""

MONG_DOI: dict[str, Any] = {
    "thieu_net": [], "net_thua": [], "la_chuyen_dong": [], "trung_ten": [], "ten_ra_dung_hinh": [], "tu_khoa_trung": [],
    "tim": ["circle-dollar-sign", "circle-dollar-sign", "lightbulb", "khoanh", None],
    "tran_o": [], "chua_hien": 0, "hien_dan": True,
    "boc_loi": ["Mỗi ngày tiền của bạn, lại mất.", [["circle-dollar-sign", 2, 0], ["khoanh", 5, 0.5]]],
    "dinh_lien": ["Mua sách, rồi đọc.", [1, 4]],
    "canh_chu": ["brain", "Nhớ", True, ["book-open", ""]],
    "so": ["1.200 đồng", 1200, "học phí", "1.200 đồng | học phí", "", 2],
    "so_sanh": [["Cũ", "Mới"], ["a", "b"]],
    "chu_chot": [["kinetic", "Chốt", 0]] * 3,
    "ten_phan": ["Tên", ["", "Phần", "Phần"]],
    "the_la": ["Gõ {id} vào", 1],
    "code_giu_nguyen": "let a = {tiền};",
    "khong_the_khong_doi": True, "giu_giong_moi_loai": [9, True], "phong_to_co_hinh": [0, 1], "giu_giong": True, "giu_gio": True,
    "dung_cho_nghi": [4, 0.12],
    "thu_tu": [["circle-dollar-sign", "brain"], True, True],
    "trong_canh": True, "nhuong_cho": True, "phong_to": True, "hieu_ung_co_net": [True] * 5,
    "phan_trong": True, "canh_trong_bi_bo": [1, 1],
    "muc_rieng_dong": [["1945", "Độc lập", "lời một"], ["1975", "Thống nhất", ""]],
    "hinh_lon": [[[["circle-dollar-sign", "a"], ["brain", "não"]]], 1],
    "keo_the": [[1, 2, 3], "- {não} a\nlời {tiền} b {tiền +0,3} c\n```\n{tiền}\n```\nx {tiền -0,4} y", True, None],
    "loi_dan": ["lời a", ["lời dẫn 1945 | b", "riêng"], False], "loi_dan_them": ["lời dẫn riêng A", ""],
    "gach_thuong_sau_vong": ["cycle2", "bullets1", "pyramid2"], "vong_khong_de": [[6, 0]] * 4, "khoanh_ten_phan": 1,
    "cot_co_the": [["Sách", 30, "Sách 30%", 1], ["Video", 70, "Video 70%", 1]],
    "anh_co_the": [[["image", "x", 1, "a.png"], ["focus", "Bấm", 1, ""]]],
    "keo_sau_hinh": "[hình] {não}\nlời {tiền +0,5} b", "chu_constructor": ["Hàm {constructor} của lớp", None],
    "hai_the_sat": [True, True], "chi_co_hinh": ["não", ""],
    "ghep_lai_khong_them": 0,
    "khong_nham_dau": "- a\ntiến độ tiên tiến, tiền đề, {đồng hồ cát} đồng hồ cát chảy",
    "chen_the": ["mua {tiền} ^sách hay", "mua {tiền} ^sách", "mua {tiền} ^sách", "mua sách {tiền}^", "- {tiền} ^ý", "- {tiền}^", "{tiền}^",
                 "[số] {tiền} ^75% | a", "**{tiền} ^Chốt**", "a {não} {tiền} ^bc", "a {tiền} ^{não} b", "x\n{tiền}^\ny"],
    "chen_the_hiem": ["đạt {tiền} {khoanh tròn}, rồi", "cỡ {tiền} {khoanh tròn}75%", "[hình] bóng đèn | {tiền} Ý", "[hình] bóng đèn | {tiền} bóng đèn", "[ảnh] a.png | {tiền} một",
                      "[dòng thời gian]\n- {tiền} 1760 | Máy\n- 1870 | Điện", None, None, "a\n```\nb\n```\nc {tiền} d", "{tiền}\n- a", None],
    "chen_mau_hiem": ["bullets3 compare2", "stat1 bullets2 compare2 stat1", "compare2 bullets3", "timeline1 bullets3", "bullets2 compare2", "bullets4", "quote1", "cycle4", "bullets2 stat1"],
    "chen_mau": "- a\nlời\n[dòng thời gian]\n- 1 | b\n- 2 | c\n[số] 1\nlời\n\n**d**", "mau_canh_dung": [], "ghi": ["abXc", 3], "ghi_giu_ctrl_z": [[True, "delete"], [True, "insertText"]],
    "nhan_keo": [["tiền", 0.5, True, 1], ["khoanh tròn", 0, True, 2]],
    "ghep_khong_doi_loi": True, "mau_sach": [],
}
TU_GHEP = """# Tiền bạc
chào
- {sách} Đọc sách mỗi ngày
- Hai
[so sánh] a | b
- tiền lẻ | c
Bạn nên {heo đất} tiết kiệm tiền bạc.
[sơ đồ] {não} Não bộ -> Trí nhớ -> {điện thoại} Gọi điện thoại
- {sai} đã có thẻ
- con mèo
```
con mèo
```
xem con mèo"""


def test_kho_do_hoa() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_kho_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        cfg = {"fake": str(ROOT / "tests" / "fake_canvas.js"), "files": [str(MOTION_JS / m) for m in [*MODULES, "mo_align.js", "mo_timeline.js", "mo_assets.js", "mo_list.js", "mo_kho.js"]],
               "out": str(out), "cu": "# A\n- b\nlời\n[số] 5% | c\n**d**"}
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay kho do hoa loi: {proc.stderr[-900:]}"
        r = json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [f"{k}: {r.get(k)} != {want}" for k, want in MONG_DOI.items() if r.get(k) != want]
    if r["tu_ghep"]["text"] != TU_GHEP or r["tu_ghep"]["added"] != 4:
        bad.append(f"tu_ghep: {r['tu_ghep']}")
    assert not bad, "kho do hoa sai:\n" + "\n".join(bad)
    print(f"[OK] kho do hoa: {len(MONG_DOI) + 1} ca")


def test_doi_svg() -> None:
    """Đổi SVG → nét: đủ mọi lệnh của path, cung tròn đúng bán kính."""
    def diem(d: str) -> list[tuple[float, float]]:
        return them_hinh.path_lines(d)[0][0]
    assert diem("M1 1h2v2l-1-1") == [(1, 1), (3, 1), (3, 3), (2, 2)]
    assert diem("m1 1 2 0") == [(1, 1), (3, 1)], "so tiep theo sau m la l"
    tron = diem("M12 2a10 10 0 0110 10")  # cờ viết dính
    assert tron[-1] == (22, 12) and all(abs(((x - 12) ** 2 + (y - 12) ** 2) ** 0.5 - 10) < 1e-6 for x, y in tron), tron[:3]
    assert diem("M0 0C0 1 1 1 1 0S2-1 2 0")[-1] == (2, 0) and diem("M0 0Q1 1 2 0T4 0")[-1] == (4, 0)
    assert [kin for _, kin in them_hinh.path_lines("M0 0L1 0L1 1ZM5 5L6 6")] == [True, False]
    svg = '<svg xmlns="http://www.w3.org/2000/svg"><rect x="2" y="3" width="4" height="5"/><line x1="0" y1="0" x2="1" y2="2"/></svg>'
    assert them_hinh.convert(svg) == "2 3 6 3 6 8 2 8 2 3 z|0 0 1 2", them_hinh.convert(svg)
    print("[OK] doi SVG thanh net")


if __name__ == "__main__":
    test_kho_do_hoa()
    test_doi_svg()
    print("ALL TESTS PASSED")
