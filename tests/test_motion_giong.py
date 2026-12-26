"""Test trang «đọc bằng giọng của tôi» (static/motion/mo_giong.js, V8 + DOM và máy chủ giả, không gọi Google):
ô cài key, giá, chia lô, chỉ đọc cảnh thiếu, hỏng giữa chừng thì không mua lại, khóa nút lúc đang đọc."""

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

sys.path.insert(0, str(ROOT))

import vi_text  # noqa: E402
from test_studio_e2e import _find_js_runtime  # noqa: E402

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG), fake = require(cfg.fake);
const pen = fake();

function node() {
  const h = {};
  return { value: "", textContent: "", title: "", className: "", disabled: false, readOnly: false, open: false, kids: [], dataset: {},
    selectionStart: 0, style: {}, clientWidth: 600, clientHeight: 96, scrollLeft: 0,
    getContext: () => pen.ctx, setPointerCapture() {}, showModal() { this.open = true; }, close() { this.open = false; },
    append(...k) { this.kids.push(...k); }, replaceChildren(...k) { this.kids = k; },
    addEventListener(t, f) { h[t] = f; }, fire(t, e) { return h[t](e || {}); } };
}
const els = {}, $ = (id) => (els[id] = els[id] || node());

// Máy chủ giả. goi: mọi lời gọi [kiểu, đuôi địa chỉ, thân]. hong: đổi cách trả lời để thử lỗi.
const db = {}, goi = [], tieng = {}, hong = {};
let cauHinh = { has_paid_key: false, has_my_voice: false }, giu = null, soTieng = 0;   // đếm lại từ 1 ở mỗi dự án mới
let tuDien = { GPU: "gi pi iu" };
const luuTu = [];
const SR = 8000;
function giong(lines, cam) {   // mỗi nhịp 1 tiếng dài theo số âm tiết, cách nhau 0,5 giây; nhịp không có chữ thì bỏ như máy chủ thật
  lines = lines.filter((t) => /[\p{L}\p{N}]/u.test(t));
  const a = [], them = (giay, co) => { for (let i = 0; i < giay * SR; i++) a.push(co ? 0.3 * Math.sin(i * 0.3) : 0); };
  them(0.3);
  lines.forEach((t) => { them(Math.max(0.4, ctx.window.MotionCore.countSyllables(t) / 4), !cam); them(0.5); });
  return Float32Array.from(a);
}
async function fetchFake(url, o) {
  const res = (status, data) => ({ ok: status < 400, status, json: async () => JSON.parse(JSON.stringify(data)) });
  if (url.endsWith("/voice-config")) {
    const body = o.body ? JSON.parse(o.body) : null;
    goi.push([o.method, "config", body]);
    if (hong.config) return res(hong.config, { detail: "Not Found" });
    if (body) cauHinh = { has_paid_key: cauHinh.has_paid_key || !!body.gemini_paid_key, has_my_voice: cauHinh.has_my_voice || !!body.my_voice_id };
    return res(200, cauHinh);
  }
  if (url.endsWith("/abbreviations")) {
    if (hong.tudien) return res(500, {});
    if (o.body) { luuTu.push(JSON.parse(o.body).abbreviations); tuDien = luuTu[luuTu.length - 1]; }
    return res(200, { abbreviations: tuDien, defaults: {} });
  }
  const id = url.split("?")[0].split("/projects")[1].split("/")[1];
  if (url.endsWith("/read")) {
    const { scenes, ...them } = JSON.parse(o.body), n = goi.filter((g) => g[1] === "read").length + 1;
    goi.push(["POST", "read", scenes, them]);
    if (giu) await giu;
    if (hong.dai && scenes.length > hong.dai) return res(413, { detail: "Lời quá dài cho 1 lượt đọc." });
    if (hong.read === n) return res(502, { detail: "Google đang bận, thử lại sau." });
    const take = "may" + (++soTieng) + ".wav";
    tieng[take] = giong(scenes.flat(), hong.cam === n);
    return res(200, { take, duration_sec: tieng[take].length / SR });
  }
  const body = o.body ? JSON.parse(o.body) : null;
  if (o.method === "GET" && !id) return res(200, { projects: Object.values(db) });
  if (o.method === "GET") return res(200, { project: db[id] });
  goi.push([o.method, "luu", body.segments.map((s) => s.take)]);
  if (hong.luu && goi.filter((g) => g[1] === "read").length >= hong.luu) return res(500, { detail: "đĩa đầy" });
  const key = id || "p" + (Object.keys(db).length + 1);
  db[key] = { ...body, id: key, rev: (body.rev || 0) + 1 };
  return res(200, { project: db[key] });
}

let answer = true, asked = 0, roiTrang = null;
const kho = { avs_motion_rate: "5.5" };
const window = { confirm() { asked++; return answer; }, addEventListener(t, f) { if (t === "beforeunload") roiTrang = f; },
  requestAnimationFrame() {}, getComputedStyle: () => ({ getPropertyValue: () => "#111" }) };
const ctx = { window, performance, fetch: fetchFake, setTimeout, clearTimeout, createImageBitmap: async () => ({ width: 2, height: 2 }),
  localStorage: { getItem: (k) => kho[k] || null, setItem: (k, v) => { kho[k] = String(v); } },
  document: { getElementById: $, createElement: node, addEventListener() {}, fonts: { load: async () => [{}] } } };
window.fetch = fetchFake;
vm.createContext(ctx);
const wait = () => new Promise((r) => setTimeout(r, 5));
const cho = () => new Promise((r) => setTimeout(r, 260));
const status = () => $("moStatus").textContent;
const go = async (text) => { $("moScript").value = text; $("moScript").fire("input"); await cho(); };
const bam = async (id) => { await $(id).fire("click"); await wait(); };
const nut = (i, cls) => $("moScenes").kids[i].kids.slice(-1)[0].kids.find((k) => (k.className || "").includes(cls));
const doc = () => goi.filter((g) => g[1] === "read").map((g) => g[2]);
const kem = () => goi.filter((g) => g[1] === "read").map((g) => g[3]);   // phần gửi thêm ngoài lời
const xoa = () => { goi.length = 0; for (const k in hong) delete hong[k]; };
const duAnMoi = async () => { answer = true; await bam("moNew"); xoa(); soTieng = 0; };
const hienTai = () => db[$("moProject").value];
const taiLen = () => (hienTai() ? hienTai().segments.map((s) => s.take) : []);
const moiChu = () => Object.values(els).flatMap(function all(e) { return [e.value, e.textContent, e.title, ...e.kids.flatMap((k) => (typeof k === "string" ? [k] : all(k)))]; }).join(" ");

(async () => {
  const r = {};
  let hong_nap = 0;
  const loa = { load: async (t) => { if (hong_nap-- > 0) throw new Error("không tải được bản thu"); return { sampleRate: SR, getChannelData: () => tieng[t] }; },
    setParts: async () => {}, start: () => null, stop() {}, info: () => null, reset() {} };
  cfg.files.forEach((f) => {
    if (f.endsWith("mo_page.js")) {
      ctx.window.MotionVoice.create = () => loa;
      ctx.window.MotionRecord.create = () => ({ capture: async () => null });
    }
    vm.runInContext(fs.readFileSync(f, "utf8"), ctx);
  });
  const { MotionCore: M, MotionGiong: G } = ctx.window;
  await wait();
  r.mo_trang_khong_hoi = [goi.length, $("moDocHet").disabled];

  // Giá: 230đ/phút, từ 1/1/2027 là 470đ; làm tròn lên hàng chục; không theo tốc độ đọc của bạn.
  const dai = M.parseScript("- " + "một ".repeat(236).trim()).scenes;   // 236 âm tiết ÷ 4 + 0,25 = 59,25 giây
  r.gia = [G.cost(dai, new Date(2026, 11, 31, 23, 59)), G.cost(dai, new Date(2027, 0, 1)), G.cost([], new Date())];

  // Bài thô: nhiều dòng CRLF, có thẻ {hình}. Chưa cài → mở ô cài, không đọc, không lưu.
  await go("# Bài {sách} thử\r\nXin chào {tiền} bạn nhé.\r\n\r\n- Ý **thứ nhất** | phụ\r\nlời riêng của ý một\r\n- Ý hai");
  const nhan = () => $("moDocHet").textContent;
  r.nut_gia = [/^🔊 Đọc bằng giọng của tôi \(≈ [\d.]+đ\)$/.test(nhan()), nut(0, "mo-doc").textContent, /≈ \d+đ\)/.test(nut(0, "mo-doc").title)];
  await bam("moDocHet");
  r.chua_cai = [$("moGiong").open, doc().length, goi.map((g) => g[0]).join(), $("moGiongNote").textContent, $("moScript").readOnly];
  $("moGiong").close(); xoa();
  await nut(1, "mo-doc").fire("click"); await wait();
  r.chua_cai_nut_canh = [$("moGiong").open, doc().length];
  xoa(); await bam("moGiongSave");
  r.luu_o_trong = [goi.length, $("moGiongNote").textContent.startsWith("Chưa nhập gì")];
  $("moGiongKey").value = "  KHOA-BI-MAT  "; await bam("moGiongSave");
  r.luu_key = [goi[0][2], $("moGiongKey").value, $("moGiongNote").textContent];
  xoa(); $("moGiongMa").value = "ma-BI_MAT"; await bam("moGiongSave");
  r.luu_ma = [goi[0][2], $("moGiongMa").value];
  r.khong_con_bi_mat = [/BI.MAT/.test(moiChu()), /BI.MAT/.test(JSON.stringify(kho))];
  $("moGiongKey").value = "KHOA-BI-MAT"; await bam("moGiongClose");
  r.dong_thi_xoa = [$("moGiongKey").value, $("moGiong").open];
  await bam("moGiongOpen");
  r.mo_lai = [$("moGiong").open, $("moGiongKey").value, $("moGiongNote").textContent.includes("đã có · Mã giọng: đã có")];
  $("moGiong").close(); hong.config = 404; await bam("moDocHet");
  r.may_chu_cu = [status().includes("bản cũ"), doc().length];

  // Từ điển: tải khi mở ô cài, lỗi tải thì không cho lưu đè, dòng sai thì không lưu, đang sửa dở thì giữ chữ.
  $("moGiong").close(); xoa(); await bam("moGiongOpen");
  r.tu_dien_tai = [$("moDict").value, $("moDict").disabled, $("moDictSave").disabled];
  $("moDict").value = "GPU = gi pi iu\r\n# ghi chú\n\n4K=bốn ca\nthiếu dấu"; await bam("moDictSave");
  r.tu_dien_sai = [luuTu.length, $("moDictNote").textContent];
  await bam("moGiongOpen"); r.tu_dien_giu_chu = $("moDict").value.includes("thiếu dấu");
  $("moDict").value = "GPU = gi pi iu\n4K=bốn ca\na = b = c"; await bam("moDictSave");
  r.tu_dien_luu = [luuTu[0], $("moDict").value, $("moDictNote").textContent.startsWith("Đã lưu 3 từ")];
  // Đang gõ dở thì cửa sổ khác thêm KOL, sửa GPU → lưu vẫn giữ cả hai; từ mình xóa thì mất.
  tuDien = { ...tuDien, KOL: "kây âu eo", GPU: "gờ pu" };
  $("moDict").value = "GPU = gi pi iu\n4K=bốn ca nhé"; await bam("moDictSave");
  r.tu_dien_gop = luuTu.pop();
  hong.tudien = 1; await bam("moGiongOpen"); await bam("moDictSave");
  r.tu_dien_hong = [luuTu.length, $("moDict").disabled, $("moDictSave").disabled, $("moDictNote").textContent.includes("Chưa tải được")];
  $("moGiong").close();

  // Đã cài: đọc cả bài. Thẻ hình và ** không lọt vào lời gửi đi.
  xoa(); await bam("moDocHet");
  r.doc_bai_tho = [doc(), taiLen(), status(), nhan(), $("moDocHet").disabled, $("moRetry").hidden, $("moScript").readOnly];
  // Sửa 1 cảnh → chỉ đọc cảnh đó; giọng cảnh kia còn nguyên.
  xoa(); await go($("moScript").value.replace("Ý hai", "Ý hai đã sửa khác hẳn đi"));
  await bam("moDocHet");
  r.chi_doc_canh_sua = [doc().length, doc()[0].length, doc()[0][0].slice(-1)[0], taiLen()];
  // Nút 🔊 của cảnh: đọc lại đúng cảnh đó dù đã có giọng.
  xoa(); await nut(0, "mo-doc").fire("click"); await wait();
  r.doc_lai_1_canh = [doc().length, doc()[0], new Set(taiLen()).size];

  // Một dòng rất dài, không ký hiệu; cảnh > 750 ký tự → không gọi gì, không lưu.
  await duAnMoi(); await go("Hôm nay trời đẹp nên mèo con ra sân nằm phơi nắng thật lâu. ".repeat(14).trim()); await bam("moDocHet");
  r.qua_dai = [doc().length, goi.filter((g) => g[1] === "luu").length, status().includes("cảnh 1 dài quá"), status().includes("✂ Tự chia cảnh")];
  await go("Một ngắn.\n**hai**\n**" + "ba ".repeat(260).trim() + "**"); xoa(); await bam("moDocHet");
  r.canh_sau_qua_dai = [doc().length, status().includes("cảnh 3 dài quá")];

  // Chia lô: cảnh liền nhau gộp tới 200 ký tự và 3 cảnh; cảnh dài hơn đứng riêng.
  const chu = (n, c) => "**" + (c + " ").repeat(n).trim() + "**";   // cảnh dài n*(len+1)-1 ký tự
  const bai = [chu(25, "mèo"), chu(25, "chó"), chu(100, "cá"), chu(40, "gà"), chu(5, "bò")].join("\n");
  await duAnMoi(); await go(bai);
  const giaTruoc = nhan();
  await bam("moDocHet");
  r.chia_lo = [doc().map((l) => l.length), taiLen(), kho.avs_motion_rate, giaTruoc.includes("≈ " + G.cost(M.parseScript(bai).scenes) + "đ")];
  r.chia_lo_luu_tung_lo = goi.filter((g) => g[1] === "read" || g[1] === "luu").map((g) => g[1]).join();
  // Hoàn tác chỉ bỏ được lô cuối.
  await bam("moUndo");
  r.hoan_tac = [$("moUndo").hidden, $("moScenes").kids.map((c) => c.kids.slice(-1)[0].kids[0].textContent.startsWith("✓"))];

  // Lô 2 hỏng: lô 1 còn và đã lưu, không mua lô 3.
  await duAnMoi(); await go(bai); hong.read = 2; await bam("moDocHet");
  r.lo_2_hong = [doc().length, taiLen(), status(), $("moRetry").hidden, $("moScript").readOnly];

  // Có tiếng rồi mà chia nhịp hỏng (tiếng câm) → giữ tiếng, thử lại không gọi /read.
  await duAnMoi(); await go(bai); hong.cam = 2; await bam("moDocHet");
  r.chia_nhip_hong = [doc().length, taiLen(), $("moRetry").hidden, $("moRetry").textContent, status().includes("không tốn tiền")];
  tieng["may2.wav"] = giong(doc()[1].flat()); xoa(); await bam("moRetry");
  r.thu_lai_chia = [doc().length, taiLen(), $("moRetry").hidden, $("moRetry").textContent];
  // Nạp tiếng hỏng cũng vậy. Còn tiếng chờ mà bấm đọc thì hỏi trước.
  await duAnMoi(); await go("- mèo con ngủ trưa"); hong_nap = 1; await bam("moDocHet");
  asked = 0; answer = false; await bam("moDocHet"); answer = true;
  r.con_cho_thi_hoi = [asked, doc().length, $("moRetry").hidden];
  xoa(); await bam("moRetry");
  r.thu_lai_nap = [doc().length, taiLen().length, $("moRetry").hidden];
  // Lưu hỏng → thử lại chỉ lưu: không mua lại, không ghép 2 lần, không thêm mục hoàn tác.
  await duAnMoi(); await go("- mèo con ngủ trưa"); hong.luu = 1; await bam("moDocHet");
  r.luu_hong = [doc().length, taiLen(), $("moRetry").hidden, status().includes("đĩa đầy")];
  xoa(); await bam("moRetry");
  r.thu_lai_luu = [doc().length, taiLen().length, $("moRetry").hidden];
  await bam("moUndo");
  r.hoan_tac_1_lan = $("moUndo").hidden;

  // Cảnh trùng lời chỉ mua 1 lần.
  await duAnMoi(); await go("**xin chào**\n**tạm biệt**\n**xin chào**"); await bam("moDocHet");
  r.trung_loi = [doc().flat(), $("moDocHet").disabled];

  // Cảnh chỉ có biểu tượng/dấu câu: không gửi đi, không làm kẹt cảnh sau, không có nút 🔊.
  await duAnMoi(); await go("**❤️**\n**xin chào bạn**\n**???**\n**tạm biệt nhé**"); await bam("moDocHet");
  r.canh_khong_chu = [doc().flat(), $("moDocHet").disabled, !!nut(0, "mo-doc"), !!nut(1, "mo-doc"), status()];
  // Nhịp không chữ nằm giữa cảnh: không lấy mất đầu nhịp sau (bắt đầu cùng lúc).
  await duAnMoi(); await go("- một hai ba bốn\n- ❤️\n- năm sáu bảy tám"); await bam("moDocHet");
  { const s = hienTai().segments[0]; r.nhip_khong_chu = [s.beats.length, s.beats[1] === s.beats[2], Math.abs(s.beats[2] - 1.5) < 0.15, s.weak]; }
  // Nhịp không chữ ở cuối cảnh vẫn kịp hiện trước khi sang cảnh sau (và trước khi hết video).
  await duAnMoi(); await go("- một hai ba bốn\n- ❤️\n\n**năm sáu bảy tám**"); await bam("moDocHet");
  { const s = hienTai().segments[0], het = s.out - s.in; r.nhip_cuoi_canh = [doc().flat().length, s.beats.length, s.beats[1] > s.beats[0] + 0.3, het - s.beats[1] >= 0.3]; }
  await duAnMoi(); await go("- một hai ba bốn\n- ❤️\n- 🎉"); await bam("moDocHet");
  { const s = hienTai().segments[0], het = s.out - s.in; r.nhip_cuoi_video = [s.beats[0] < s.beats[1], s.beats[1] < s.beats[2], het - s.beats[2] >= 0.2]; }
  const { speaks } = ctx.window.MotionAlign;
  r.the_ngoac = ["<Tiếng Việt>", "<laugh>", "<short pause>", "a < b", "</b>", "<3", "< laugh >", "<short  pause >", "< Việt >"].map(speaks);
  r.the_gemini = ctx.window.MotionAlign.VOCAL;
  // Nhiều nhịp ngắn: thẻ nghỉ cũng tính vào độ dài. Máy chủ vẫn báo quá dài thì chẻ đôi, không dừng.
  await duAnMoi(); await go(Array(9).fill(0).map((_, i) => "[sơ đồ] Học" + i + " -> Ôn -> Thi -> Nghỉ -> Chơi -> Ăn -> Ngủ -> Đi -> Về -> Xem -> Nghe -> Viết -> Vẽ -> Hát").join("\n")); await bam("moDocHet");
  r.nhieu_nhip = [Math.max(...doc().map((l) => l.length)), doc().every((l) => l.flat().reduce((n, t) => n + t.length + 15, 0) <= 600), doc().flat().length, $("moDocHet").disabled];
  await duAnMoi(); await go("- " + Array(60).fill("a").join("\n- ")); await bam("moDocHet");
  r.canh_nhieu_nhip = [doc().length, status().includes("cảnh 1 dài quá")];
  await duAnMoi(); await go("**một con mèo**\n**hai con chó**\n**ba con gà**"); hong.dai = 1; await bam("moDocHet");
  r.che_doi = [doc().map((l) => l.length), taiLen().length, status(), $("moScript").readOnly];

  // Lô ngắn mấy cũng tối đa 3 cảnh; 200 ký tự vừa đủ thì gộp, 201 thì tách.
  await duAnMoi(); await go(Array(7).fill(0).map((_, i) => "**con số " + i + "**").join("\n")); await bam("moDocHet");
  r.toi_da_3_canh = [doc().map((l) => l.length), kem()];
  const canh = (...n) => M.parseScript(n.map((x) => "**" + "a".repeat(x) + "**").join("\n")).scenes;
  r.tran_200 = [G.batches(canh(100, 100), [0, 1]).length, G.batches(canh(100, 101), [0, 1]).length];

  // Bảng lượt của lệnh làm tập: gộp theo số lượt (bỏ trần 200 ký tự và 3 cảnh), gửi đúng kiểu.
  const bang = (kieu, ...lo) => lo.map((l, i) => ({ lo: l, kieu: kieu[i] }));
  const nam = [chu(25, "mèo"), chu(25, "chó"), chu(25, "bê"), chu(5, "bò"), chu(5, "dê")].join("\n");
  r.lo_mac_dinh = G.lo;
  await duAnMoi(); await go(nam); G.lo = bang(["hai", "hai", "hai", "hai", "nen"], 1, 1, 1, 1, 2); await bam("moDocHet");
  r.lo_theo_bang = [doc().map((l) => l.length), kem(), doc()[0].flat().join("").length > 200, taiLen().length];
  // 1 cảnh đã có tiếng → chạy lại chỉ mua phần thiếu, vẫn đúng lượt.
  await duAnMoi(); await go(nam); G.lo = null; await nut(1, "mo-doc").fire("click"); await wait();
  xoa(); G.lo = bang(["hai", "hai", "hai", "hai", "nen"], 1, 1, 1, 1, 2); await bam("moDocHet");
  r.lo_chi_phan_thieu = [doc().map((l) => l.length), kem(), $("moDocHet").disabled];
  // Bảng lệch số cảnh → báo lỗi, không mua gì, không lưu.
  await duAnMoi(); await go(nam); G.lo = bang(["nen"], 1); await bam("moDocHet");
  r.lo_sai_do_dai = [goi.filter((g) => g[0] === "POST" || g[0] === "PUT").length, status(), $("moScript").readOnly];
  // Lượt quá SAFE vẫn tách; máy chủ báo quá dài thì chẻ đôi, 2 nửa giữ kiểu.
  r.lo_giu_safe = G.batches(M.parseScript([chu(100, "cá"), chu(100, "bê")].join("\n")).scenes, [0, 1], bang(["nen", "nen"], 1, 1)).length;
  await duAnMoi(); await go("**một con mèo**\n**hai con chó**\n**ba con gà**"); G.lo = bang(["hai", "hai", "hai"], 1, 1, 1); hong.dai = 1; await bam("moDocHet");
  r.lo_che_doi = [doc().map((l) => l.length), kem().every((t) => t.kieu === "hai"), taiLen().length];
  G.lo = null;

  // Đang đọc: khóa nút, ô kịch bản, đóng trang thì hỏi; bấm đúp chỉ 1 lần gọi.
  await duAnMoi(); await go("- mèo con ngủ trưa\n**chó con chạy**");
  let mo; giu = new Promise((f) => { mo = f; });
  const chay = $("moDocHet").fire("click"); $("moDocHet").fire("click"); nut(0, "mo-doc").fire("click"); await wait();
  let hoi = 0; roiTrang({ preventDefault: () => hoi++ });
  r.dang_doc = [doc().length, ["moDocHet", "moGiongOpen", "moRecord", "moImport", "moExport", "moNew", "moProject", "moRetry", "moSave"].map((i) => $(i).disabled),
    [nut(0, "mo-doc").disabled, nut(0, "mo-thu").disabled], $("moScript").readOnly, hoi, status()];
  $("moTheme").value = "vo"; $("moTheme").fire("input"); await cho();   // vẽ lại danh sách lúc đang đọc
  r.ve_lai_van_khoa = [nut(1, "mo-doc").disabled, nut(1, "mo-thu").disabled];
  mo(); giu = null; await chay; await wait();
  r.doc_xong_mo_khoa = [nut(0, "mo-doc").disabled, nut(0, "mo-thu").disabled, $("moRecord").disabled, $("moScript").readOnly, doc().length];

  // Đang xuất thì không đọc.
  let xong; ctx.window.MotionExport.run = async () => { await new Promise((f) => { xong = f; }); return { url: "", name: "", path: "", duration_sec: 1 }; };
  $("moCanvas").dataset.font = "ok";
  $("moExport").fire("click"); await wait(); xoa();
  nut(0, "mo-doc").fire("click"); await wait();
  r.dang_xuat = [goi.length, nut(0, "mo-doc").disabled, $("moDocHet").disabled, status().startsWith("Đang xuất video")];
  xong(); await wait();
  r.xuat_xong = nut(0, "mo-doc").disabled;

  fs.writeFileSync(cfg.out, JSON.stringify(r));
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
"""

MONG_DOI = {
    "mo_trang_khong_hoi": [0, True],
    "gia": [230, 470, 0],
    "nut_gia": [True, "🔊", True],
    "chua_cai": [True, 0, "GET", "Key trả phí: chưa có · Mã giọng: chưa có", False],
    "chua_cai_nut_canh": [True, 0],
    "luu_o_trong": [0, True],
    "luu_key": [{"gemini_paid_key": "KHOA-BI-MAT"}, "", "Key trả phí: đã có · Mã giọng: chưa có"],
    "luu_ma": [{"my_voice_id": "ma-BI_MAT"}, ""],
    "khong_con_bi_mat": [False, False],
    "dong_thi_xoa": ["", False],
    "mo_lai": [True, "", True],
    "may_chu_cu": [True, 0],
    "tu_dien_tai": ["GPU = gi pi iu", False, False],
    "tu_dien_sai": [0, "Chưa lưu. Dòng 5 sai, cần viết: từ = cách đọc"],
    "tu_dien_giu_chu": True,
    "tu_dien_luu": [{"GPU": "gi pi iu", "4K": "bốn ca", "a": "b = c"}, "GPU = gi pi iu\n4K = bốn ca\na = b = c", True],
    "tu_dien_gop": {"GPU": "gờ pu", "4K": "bốn ca nhé", "KOL": "kây âu eo"},
    "tu_dien_hong": [1, True, True, True],
    "qua_dai": [0, 0, True, True],
    "canh_sau_qua_dai": [0, True],
    "chia_lo": [[2, 1, 2], ["may1.wav", "may1.wav", "may2.wav", "may3.wav", "may3.wav"], "5.5", True],
    "chia_lo_luu_tung_lo": "luu,read,luu,read,luu,read,luu",
    "hoan_tac": [True, [True, True, True, False, False]],
    "lo_2_hong": [2, ["may1.wav", "may1.wav"], "Lỗi: Google đang bận, thử lại sau. · Đã đọc và lưu được 2/5 cảnh.", True, False],
    "chia_nhip_hong": [2, ["may1.wav", "may1.wav"], False, "Thử lại, không tốn tiền", True],
    "thu_lai_chia": [0, ["may1.wav", "may1.wav", "may2.wav"], True, "Gửi lại bản thu vừa rồi"],
    "con_cho_thi_hoi": [1, 1, False],
    "thu_lai_nap": [0, 1, True],
    "luu_hong": [1, [], False, True],
    "thu_lai_luu": [0, 1, True],
    "hoan_tac_1_lan": True,
    "trung_loi": [[["xin chào"], ["tạm biệt"]], True],
    "canh_khong_chu": [[["xin chào bạn"], ["tạm biệt nhé"]], True, False, True, "Đã đọc 2 cảnh. Bấm Phát để nghe."],
    "nhip_khong_chu": [3, True, True, []],
    "nhip_cuoi_canh": [2, 2, True, True],
    "nhip_cuoi_video": [True, True, True],
    "the_ngoac": [True, False, False, True, False, True, False, False, True],
    "the_gemini": ", ".join(vi_text.GEMINI_VOCAL_TAGS),
    "nhieu_nhip": [2, True, 9, True],
    "canh_nhieu_nhip": [0, True],
    "che_doi": [[3, 2, 1, 1, 1], 3, "Đã đọc 3 cảnh. Bấm Phát để nghe.", False],
    "toi_da_3_canh": [[3, 3, 1], [{}, {}, {}]],
    "tran_200": [1, 2],
    "lo_mac_dinh": None,
    "lo_theo_bang": [[4, 1], [{"kieu": "hai"}, {}], True, 5],
    "lo_chi_phan_thieu": [[1, 2, 1], [{"kieu": "hai"}, {"kieu": "hai"}, {}], True],
    "lo_sai_do_dai": [0, "Lỗi: bảng lượt đọc có 1 dòng, kịch bản có 5 cảnh.", False],
    "lo_giu_safe": 2,
    "lo_che_doi": [[3, 2, 1, 1, 1], True, 3],
    "dang_doc": [1, [True] * 9, [True, True], True, 1, "Đang đọc lô 1/1…"],
    "ve_lai_van_khoa": [True, True],
    "doc_xong_mo_khoa": [False, False, False, False, 1],
    "dang_xuat": [0, True, True, True],
    "xuat_xong": False,
}


def test_doc_bang_giong() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_giong_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        html = (ROOT / "static" / "video.html").read_text(encoding="utf-8")
        files = [str(ROOT / "static" / src) for src in re.findall(r'<script src="(motion/[^"]+)"', html)]  # đúng thứ tự trang nạp
        cfg = {"fake": str(ROOT / "tests" / "fake_canvas.js"), "files": files, "out": str(out)}
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=40, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay mo_giong.js loi: {proc.stderr}"
        got = json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    _kiem_bai_tho(got)
    bad = [f"{k}: {got.get(k)} != {want}" for k, want in MONG_DOI.items() if got.get(k) != want]
    assert not bad, "mo_giong.js sai:\n" + "\n".join(bad)
    print(f"[OK] {len(MONG_DOI) + 3} tinh huong doc bang giong cua ban")


def _kiem_bai_tho(got: dict) -> None:
    """Lời gửi đi của bài thô (CRLF, thẻ {hình}, **đậm**, gạch đứng): đủ lời, không lọt ký hiệu."""
    lines, takes, status, label, locked, hidden, read_only = got["doc_bai_tho"]
    flat = [line for call in lines for scene in call for line in scene]
    assert flat == ["Xin chào bạn nhé.", "lời riêng của ý một", "Ý hai"], flat
    assert len(takes) == 2 and set(takes) == {"may1.wav"}, takes
    assert status == "Đã đọc 2 cảnh. Bấm Phát để nghe.", status
    assert (label, locked, hidden, read_only) == ("🔊 Đọc bằng giọng của tôi", True, True, False)
    count, scenes, last, takes = got["chi_doc_canh_sua"]
    assert (count, scenes, last) == (1, 1, "Ý hai đã sửa khác hẳn đi"), got["chi_doc_canh_sua"]
    assert takes == ["may1.wav", "may2.wav"], takes
    count, call, takes = got["doc_lai_1_canh"]
    assert count == 1 and call == [["Xin chào bạn nhé."]] and takes == 2, got["doc_lai_1_canh"]


if __name__ == "__main__":
    test_doc_bang_giong()
    print("ALL TESTS PASSED")
