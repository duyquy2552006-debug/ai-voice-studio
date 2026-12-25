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
  return { value: "", textContent: "", className: "", disabled: false, kids: [], dataset: {}, selectionStart: 0, style: {}, clientWidth: 600, clientHeight: 96, scrollLeft: 0,
    getContext: () => pen.ctx, setPointerCapture() {},
    append(...k) { this.kids.push(...k); }, replaceChildren(...k) { this.kids = k; },
    addEventListener(t, f) { h[t] = f; }, fire(t, e) { return h[t](e || {}); } };
}
const els = {}, $ = (id) => (els[id] = els[id] || node());
$("moTlCanvas").getContext = () => fake().ctx;   // sóng âm có bút riêng, không lẫn vào khung xem trước
const db = {};
const nhan = [];   // bản thu máy chủ đã nhận
let answer = true, asked = 0, hold = null, force = null;

const kho = {}, xinAnh = [];   // ảnh máy chủ đã nhận
async function anhFake(url, o) {
  if (o) { const ten = "anh-" + (Object.keys(kho).length + 1) + ".png"; kho[ten] = o.body; return { ok: true, status: 200, json: async () => ({ name: ten }) }; }
  const ten = url.split("/").pop(); xinAnh.push(ten);
  return { ok: ten in kho, blob: async () => kho[ten] };
}
async function fetchFake(url, o) {
  if (/\/assets?[/?]/.test(url)) return anhFake(url, o);
  const [duong, hoi] = url.split("?"), id = duong.split("/projects")[1].slice(1), body = o.body && !hoi ? JSON.parse(o.body) : null;
  const res = (status, data) => ({ ok: status < 400, status, json: async () => JSON.parse(JSON.stringify(data)) });
  if (hold && o.method === "GET" && id) await hold;
  if (force) return res(force[0], { detail: force[1] });
  if (duong.endsWith("/luat")) return res(200, { video: { name: "v.mp4", script: db[id.split("/")[0]].script, theme: "bang", aspect: "9:16", giay: 5, uoc: false, giong: { may: 3, mic: 0, khong_ro: 0 } }, truoc: [] });
  if (hoi) { nhan.push([id, hoi, o.body]); return res(200, { take: "t" + nhan.length + ".wav" }); }
  if (o.method === "GET" && !id) return res(200, { projects: Object.values(db) });
  if (o.method === "GET") return res(200, { project: db[id] });
  if (o.method === "POST") { const p = { ...body, id: "p" + (Object.keys(db).length + 1), rev: 1 }; db[p.id] = p; return res(200, { project: p }); }
  if (body.rev !== null && body.rev !== db[id].rev) return res(409, { detail: "Vừa lưu ở cửa sổ khác." });
  db[id] = { ...body, id, rev: db[id].rev + 1 };
  return res(200, { project: db[id] });
}
let frames = [];   // khung hình đang chờ của requestAnimationFrame
const window = { confirm() { asked++; return answer; }, addEventListener() {}, requestAnimationFrame(f) { frames.push(f); },
  getComputedStyle: () => ({ getPropertyValue: () => "#111" }) };
const nextFrame = (ms) => { const f = frames; frames = []; f.forEach((g) => g(ms)); };
const ctx = { window, performance, fetch: fetchFake, setTimeout, clearTimeout, createImageBitmap: async () => ({ width: 200, height: 100 }),
  document: { getElementById: $, createElement: node, addEventListener() {}, fonts: { load: async () => [{}] } } };
vm.createContext(ctx);
const wait = () => new Promise((r) => setTimeout(r, 5));
const type = (id, v) => { $(id).value = v; $(id).fire("input"); };
const status = () => $("moStatus").textContent;

(async () => {
  const mk = (id, script) => ({ id, title: id, aspect: "16:9", theme: "bang", script, scenes: [], segments: [{ take: id }], rev: 1 });
  db.p1 = mk("p1", "- a"); db.p2 = mk("p2", "- b");
  const r = {};
  // Micro và loa giả: thay 2 module chạm phần cứng, giữ thật mọi phần còn lại.
  let giong = null, loi_nhac = [], tieng = [];
  const ghi = { load: async () => ({ sampleRate: 48000, getChannelData: () => giong }), setParts: async (l) => { if (hong_tieng) throw new Error("tải hỏng"); tieng = l; }, start: () => null, stop() {}, info: () => null, reset() { r.dung_tieng = true; } };
  let hong_tieng = false;
  cfg.files.forEach((f) => {
    if (f.endsWith("mo_page.js")) {
      ctx.window.MotionVoice.create = () => ghi;
      ctx.window.MotionRecord.create = () => ({ capture: async (p) => { loi_nhac = p; r.dang_thu = [$("moPlay").textContent, $("moPlay").disabled, $("moSeek").value]; return giong && { wav: "WAV" }; } });
    }
    vm.runInContext(fs.readFileSync(f, "utf8"), ctx);
  });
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

  // Thu giọng: bỏ giữa chừng, thu cả bài, gửi hỏng rồi gửi lại, sửa lời sau khi thu, thu lại 1 cảnh.
  const doc = (giay) => { const a = []; [-0.5, ...giay.flatMap((g) => [g, -0.5])].forEach((s) => { for (let i = 0; i < Math.abs(s) * 48000; i++) a.push(s > 0 ? 0.3 * Math.sin(i * 0.02) : 0); }); return Float32Array.from(a); };
  const canh = () => $("moScenes").kids.map((c) => { const h = c.kids[c.kids.length - 1]; return h.kids[0].textContent.slice(0, 5); });
  const nut = (i) => { const c = $("moScenes").kids[i].kids; return c[c.length - 1].kids[1]; };
  r.chua_co_canh = [$("moRecord").disabled, $("moImport").disabled];
  type("moScript", "- mèo con ngủ trưa\n**chó con chạy**"); await cho();
  $("moPlay").fire("click"); nextFrame(0); nextFrame(900);   // hình đang chạy thì bấm thu: nháp phải về đầu
  $("moRecord").fire("click"); await wait();
  r.dang_thu_khi_dang_phat = r.dang_thu;
  r.bo_luot_thu = [status(), canh(), $("moScript").readOnly, nhan.length, loi_nhac.map((p) => p.text)];
  giong = doc([1, 0.75]);
  $("moRecord").fire("click"); await wait();
  r.thu_ca_bai = [status().startsWith("Đã lưu giọng"), canh(), nhan[0].join(), db.p4.segments.map((s) => s.take), tieng.length, $("moTotal").textContent.includes("đã thu 2/2")];
  const truoc2 = db.p4.segments.length, luu = fetchFake;   // chỉ hỏng lúc gửi bản thu
  ctx.fetch = async (u, o) => (u.includes("?") ? { ok: false, status: 500, json: async () => ({ detail: "đĩa đầy" }) } : luu(u, o));
  nut(1).fire("click"); await wait();
  r.gui_hong = [status(), $("moRetry").hidden, db.p4.segments.length === truoc2];
  answer = false; $("moFile").files = [{ name: "b.wav" }]; $("moFile").fire("change"); await wait(); answer = true;
  r.nap_file_khong_mat_ban_cu = $("moRetry").hidden;
  ctx.fetch = luu; giong = doc([0.75]);
  $("moRetry").fire("click"); await wait();
  r.gui_lai = [status().startsWith("Đã lưu giọng"), $("moRetry").hidden, db.p4.segments.map((s) => s.take)];
  // Bỏ lượt vừa thu → có lại giọng cũ; thu lại rồi kéo ranh giới 2 cảnh, bỏ lần kéo, lưu.
  const nutUndo = () => [$("moUndo").hidden, $("moUndo").textContent];
  r.nut_bo_luot = nutUndo();
  $("moUndo").fire("click"); await wait();
  r.bo_luot = [$("moUndo").hidden, status()]; await $("moSave").fire("click"); await wait(); r.bo_luot.push(db.p4.segments.map((s) => s.take));
  giong = doc([1, 0.75]); $("moRecord").fire("click"); await wait();
  const goc = JSON.stringify(db.p4.segments), pps = parseFloat($("moTlWide").style.width) / Number($("moSeek").max), x = db.p4.segments[0].out - db.p4.segments[0].in;
  const chuot = (t, s) => $("moTlCanvas").fire(t, { offsetX: s * pps - $("moTlScroll").scrollLeft, button: 0, pointerId: 1 });
  chuot("pointerdown", x); chuot("pointermove", x - 0.3); chuot("pointerup", x - 0.3); await wait();
  const [a1, b1] = [$("moSeek").value, status()];
  $("moPlay").fire("click"); nextFrame(0); const tu1 = Number($("moSeek").value); $("moPlay").fire("click"); frames = [];
  await $("moSave").fire("click"); await wait();
  const s4 = db.p4.segments;
  r.keo_ranh_gioi = [Math.abs(x - 0.3 + 0.01 - a1) < 0.01, b1, Math.abs(a1 - 1.01 - tu1) < 0.02, Math.abs(s4[0].out - s4[1].in) < 1e-9, Math.abs(JSON.parse(goc)[0].out - s4[0].out - 0.3) < 0.01, nutUndo()[1]];
  $("moUndo").fire("click"); await $("moSave").fire("click"); await wait();
  r.bo_lan_keo = [JSON.stringify(db.p4.segments) === goc, nutUndo()[1]];
  chuot("pointerdown", 0.6); chuot("pointerup", 0.6); r.bam_song_am = $("moSeek").value;
  type("moScript", "- mèo con ngủ say\n**chó con chạy**\n> thêm"); await cho();
  r.sua_loi = canh();
  $("moFile").files = [{ name: "Ghi âm.M4A" }]; giong = doc([1, 0.75, 0.5]);
  $("moFile").fire("change"); await wait();
  r.nap_file = [canh(), nhan[nhan.length - 1][1], loi_nhac.length];
  const nutDay = $("moScenes").kids.map((c) => c.kids[c.kids.length - 1].kids.length);
  giong = doc([0.75, 0.5]); $("moScenes").kids[1].kids.slice(-1)[0].kids[2].fire("click"); await wait();
  r.thu_tu_day = [nutDay, loi_nhac.map((p) => p.text), db.p4.segments.map((s) => s.take.slice(0, -4)).map((t, _, l) => l.indexOf(t + "") && t === l[1])];
  giong = Float32Array.from({ length: 48000 }, () => 0);
  nut(0).fire("click"); await wait();
  r.thu_im_lang = [status().includes("không nghe thấy giọng"), canh(), $("moRetry").hidden, $("moUndo").hidden];

  // Xuất MP4: hỏi khi còn cảnh câm, chạy, hủy, lỗi.
  let xin = null;
  $("moSubs").checked = true; $("moSubs").fire("input"); await cho();
  ctx.window.MotionExport.run = async (o) => { xin = o; o.onProgress(0.5, "Đang vẽ hình"); return { url: "/v.mp4", srt_url: "/v.srt", name: "v.mp4", path: "C:/v.mp4", duration_sec: 61 }; };
  await $("moExport").fire("click"); await wait();
  r.xuat = [status().slice(0, 17), $("moLink").href, $("moDownload").download, $("moPath").textContent, $("moDone").hidden, $("moExporting").hidden, xin.parts.length > 0, xin.id];
  const noi = () => $("moLuatOut").kids.filter((k) => k.kids.length).map((k) => k.kids[0].textContent);
  r.bang_luat = [$("moLuat").hidden, noi(), $("moMoTa").value.includes("tạo bằng AI từ giọng của chính tôi"), xin.theme, xin.aspect];
  r.xuat_phu_de = [db.p4.subs, xin.srt.split("\n")[2], xin.model.subs.length, $("moSrt").href, $("moSrt").download, $("moSrt").hidden];
  $("moSubs").checked = false; $("moSubs").fire("input"); await cho();
  await $("moExport").fire("click"); await wait(); r.xuat_tat_phu_de = [xin.model.subs, xin.srt.length > 20, db.p4.subs];
  hong_tieng = true; xin = null; const kb = $("moScript").value; type("moScript", kb.split("\n").reverse().join("\n")); await cho();
  await $("moExport").fire("click"); await wait(); r.xuat_khi_hong_tieng = [status().includes("chưa nạp được giọng"), xin === null]; hong_tieng = false;
  type("moScript", "**chưa thu cảnh này**"); await cho(); answer = false; asked = 0; xin = null;
  await $("moExport").fire("click"); await wait(); answer = true;
  r.xuat_canh_cam = [asked, xin === null, $("moExport").disabled];
  // Đang xuất: viết tiếp + lưu được, không đổi dự án / thu được.
  let xong; ctx.window.MotionExport.run = async (o) => { o.onProgress(0.95, "x"); await new Promise((f) => { xong = f; }); return { url: "", name: "", path: "", duration_sec: 5 }; };
  $("moExport").fire("click"); await wait();
  type("moScript", "**viết tiếp lúc xuất**"); await cho();
  r.dang_xuat = ["moSave", "moProject", "moRecord", "moImport", "moExport", "moExportCancel"].map((id) => $(id).disabled);
  await $("moSave").fire("click"); await wait(); r.luu_khi_xuat = db.p4.script;
  nut(0).fire("click"); r.thu_khi_xuat = status().startsWith("Đang xuất");
  type("moScript", "**viết thêm nữa**"); xong(); await wait();
  r.xuat_xong_con_sua = [status().endsWith("chưa lưu"), $("moExport").disabled];
  ctx.window.MotionExport.run = async (o) => { $("moExportCancel").fire("click"); if (o.signal.cancelled) throw new Error("Đã hủy xuất video"); };
  await $("moExport").fire("click"); await wait();
  r.xuat_huy = [status(), $("moDone").hidden, $("moExporting").hidden];
  // Thêm ảnh: chèn dòng sau con trỏ, vẽ được ngay, xuất kèm ảnh; ảnh thiếu thì hỏi trước.
  type("moScript", "- một\nlời một\n- hai"); await cho(); $("moScript").selectionStart = 2;
  $("moPic").files = [{ name: "Ảnh chụp.png" }]; $("moPic").fire("change"); await wait();
  r.them_anh = [$("moScript").value, status().startsWith("Đã thêm ảnh anh-1.png"), xinAnh.join(), pen.log.filter((x) => x[0] === "drawImage").length > 0];
  xin = null; ctx.window.MotionExport.run = async (o) => { xin = o; return { url: "", name: "", path: "", duration_sec: 5 }; };
  await $("moExport").fire("click"); await wait(); r.xuat_co_anh = [xin.model.images.has("anh-1.png")];
  type("moScript", "[ảnh] mat.png | x"); await cho(); let hoiGi = ""; const cu = ctx.window.confirm; ctx.window.confirm = (s) => { hoiGi = s; return false; };
  xin = null; await $("moExport").fire("click"); await wait(); ctx.window.confirm = cu;
  r.xuat_thieu_anh = [hoiGi.includes("Chưa có ảnh: mat.png"), xin === null];
  // Chủ đề nhạy cảm: hiện ngay lúc viết, sửa đi là hết.
  type("moScript", "- một\n- Lãi suất ngân hàng"); await cho();
  r.chu_de = [$("moChuDe").hidden, $("moChuDe").kids[0].includes("tiền bạc (dòng 2)")];
  type("moScript", "[ảnh] mat.png | x"); await cho(); r.chu_de.push($("moChuDe").hidden, $("moChuDe").kids.length);
  // Nhờ AI: từ chối thì giữ kịch bản cũ, đồng ý thì thay và vẽ lại ngay.
  $("moAiAnswer").value = "Chào bạn\n```\n# Tên\n- ý\n```"; answer = false; $("moAiUse").fire("click"); const giu = $("moScript").value;
  answer = true; $("moAiUse").fire("click"); await cho();
  r.nho_ai = [giu, $("moScript").value, $("moScenes").kids.length, status()];
  // Tự chia cảnh: chưa thu thì chia ngay và thành chưa lưu; đã thu thì hỏi, bấm Hủy là giữ nguyên.
  const dai = "- mèo con ngủ\n" + "Hôm nay trời đẹp nên mèo con ra sân nằm phơi nắng thật lâu. ".repeat(8).trim();
  type("moScript", dai); await cho(); await $("moSave").fire("click"); await wait(); asked = 0;
  const nhac = $("moWarnings").kids.map((k) => k.textContent.includes("Tự chia cảnh"));
  $("moSplit").fire("click"); const chia1 = $("moScript").value; await cho();
  r.chia_canh = [nhac, chia1 !== dai, asked, status(), $("moScenes").kids.length, $("moWarnings").kids.length];
  answer = false; $("moProject").value = "p1"; $("moProject").fire("change"); await wait();
  r.chia_canh_chua_luu = [asked, $("moScript").value === chia1]; answer = true;
  $("moSplit").fire("click"); r.chia_lan_2 = [$("moScript").value === chia1, status().slice(0, 14)];
  type("moScript", dai); await cho(); giong = doc([1]); $("moRecord").fire("click"); await wait(); asked = 0;
  const da_thu = canh(); answer = false; $("moSplit").fire("click");
  r.chia_da_thu_huy = [da_thu, asked, $("moScript").value === dai];
  answer = true; $("moSplit").fire("click"); r.chia_da_thu_dong_y = [asked, $("moScript").value === chia1]; await cho();
  // Tiếng của máy không chạy: sau 2 giây phải dừng và báo, không đứng im.
  $("moPlay").fire("click"); $("moPlay").fire("click"); frames = []; ghi.start = (t) => () => t;
  $("moPlay").fire("click"); nextFrame(0); nextFrame(1500); const dang = $("moPlay").textContent; nextFrame(2100);
  r.ket_tieng = [dang, $("moPlay").textContent, status().includes("Bấm Phát lại"), r.dung_tieng, frames.length]; delete r.dung_tieng;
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
    "chua_co_canh": [True, True],
    "bo_luot_thu": ["Đã bỏ lượt thu", ["Chưa ", "Chưa "], False, 0, ["mèo con ngủ trưa", "chó con chạy"]],
    "thu_ca_bai": [True, ["✓ Đã ", "✓ Đã "], "p4/take,ext=wav&nguon=mic,WAV", ["t1.wav", "t1.wav"], 1, True],
    "gui_hong": ["Lỗi: đĩa đầy", False, True],
    "nap_file_khong_mat_ban_cu": False,
    "dang_thu_khi_dang_phat": ["▶ Phát", True, "0"],
    "gui_lai": [True, True, ["t1.wav", "t2.wav"]],
    "nut_bo_luot": [False, "↩ Bỏ lượt vừa thu"],
    "bo_luot": [True, "Có thay đổi chưa lưu", ["t1.wav", "t1.wav"]],
    "keo_ranh_gioi": [True, "Có thay đổi chưa lưu", True, True, True, "↩ Bỏ lần kéo mốc"],
    "bo_lan_keo": [True, "↩ Bỏ lượt vừa thu"],
    "bam_song_am": "0.6",
    "thu_tu_day": [[3, 4, 3], ["chó con chạy", "thêm"], [False, True, True]],
    "xuat_phu_de": [True, "mèo con ngủ say", 3, "/v.srt", "v.srt", False],
    "xuat_tat_phu_de": [None, True, False],
    "sua_loi": ["⚠ Lời", "✓ Đã ", "Chưa "],
    "nap_file": [["✓ Đã ", "✓ Đã ", "✓ Đã "], "ext=M4A", 2],
    "thu_im_lang": [True, ["✓ Đã ", "✓ Đã ", "✓ Đã "], True, True],
    "xuat_khi_hong_tieng": [True, True],
    "xuat": ["Đã xuất video 1:0", "/v.mp4", "v.mp4", "C:/v.mp4", False, True, True, "p4"],
    "bang_luat": [False, ["YouTube: ", "YouTube: ", "Facebook: ", "Facebook: ", "Facebook: ", "TikTok: ", "TikTok: ", "TikTok: ", "Việt Nam: "], True, "sang", "16:9"],
    "chu_de": [False, True, True, 0],
    "xuat_canh_cam": [1, True, False],
    "dang_xuat": [False, True, True, True, True, True],
    "luu_khi_xuat": "**viết tiếp lúc xuất**",
    "thu_khi_xuat": True,
    "xuat_xong_con_sua": [True, False],
    "ket_tieng": ["⏸ Dừng", "▶ Phát", True, True, 0],
    "xuat_huy": ["Lỗi: Đã hủy xuất video", True, True],
    "them_anh": ["- một\nlời một\n[ảnh] anh-1.png | \n- hai", True, "anh-1.png", True],
    "xuat_co_anh": [True],
    "xuat_thieu_anh": [True, True],
    "nho_ai": ["[ảnh] mat.png | x", "# Tên\n- ý", 2, "Có thay đổi chưa lưu"],
    "chia_canh": [[True], True, 0, "Đã chia thành 5 cảnh. Bấm tiếp «✨ Tự ghép hình». Không ưng thì bấm Ctrl+Z trong ô kịch bản.", 5, 0],
    "chia_canh_chua_luu": [1, True],
    "chia_lan_2": [True, "Không có đoạn "],
    "chia_da_thu_huy": [["✓ Đã "], 1, True],
    "chia_da_thu_dong_y": [2, True],
    "luu_kieu_hinh": ["vo", "9:16"],
    "du_an_rong": [True, "0:00 / 0:00", "sang"],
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
                              encoding="utf-8", errors="replace", timeout=60, check=False)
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
