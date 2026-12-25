"""Test bộ vẽ video (mo_draw, mo_scenes, mo_kinetic) trên canvas giả: lặp lại được, không tràn khung, đúng chữ đúng lúc."""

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
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from test_studio_e2e import _find_js_runtime  # noqa: E402

MOTION_JS = ROOT / "static" / "motion"
MODULES = ["mo_core.js", "mo_types.js", "mo_lib.js", "mo_types2.js", "mo_draw.js", "mo_look.js", "mo_kinetic.js", "mo_subs.js", "mo_icons.js", "mo_pics.js",
           "mo_stage.js", "mo_scenes.js", "mo_scenes2.js", "mo_scenes3.js", "mo_look_ve.js"]

KHO = """# Tiêu đề video rất dài để thử xem chữ có tự thu nhỏ và xuống dòng mà không tràn ra ngoài khung hình hay không nhé
## Một tiêu đề phần khá dài để xem chữ có tự thu nhỏ và xuống dòng gọn gàng hay không
- Ý thứ nhất có **từ khóa** quan trọng nằm giữa một câu dài hơn bình thường rất nhiều
- Hai
- Ba dài vừa phải thôi
- Bốn
- Năm
- Sáu
- Bảy
- Tám
- Chín
[số] 1.200.000 đồng | học phí trung bình mỗi năm
[số] 3,5x | nhanh hơn
[số] 45% | người dùng điện thoại
[số] nhiều vô kể | chưa đếm được
[sơ đồ] Lập kế hoạch -> Làm thử -> Đo kết quả -> Sửa lỗi -> Nhân rộng cho toàn bộ công ty -> Tổng kết -> Nghỉ
[so sánh] Cách cũ tốn thời gian | Cách mới
- Đọc hết cả cuốn sách từ đầu tới cuối rồi mới bắt đầu làm | Làm ngay
- 10 giờ | 2 giờ
- Chán |
- Khó | Dễ
- Xa | Gần
- Tối | Sáng
> Người thầy **vĩ đại** là người biết truyền cảm hứng cho học trò của mình.
**Một câu**
**Hai câu**
**Ba câu**
**Bốn câu dài hơn hẳn để xuống dòng**
**Năm câu**
## Phần có chữ chốt ngay sau
**Chốt liền, (**nhấn**), xong**
# Tiêu đề rất dài nhưng lời đọc rất ngắn nên từng từ phải hiện dồn cho kịp trước khi sang cảnh sau mới được tính là đạt yêu cầu
Chào.
## Tên phần dài mà lời đọc cũng chỉ có một tiếng thôi nên phải hiện nhanh hơn bình thường nhiều lần
Rồi.
[số] 2024 | năm
[số] 1111 | bốn số một
[số] 3.5x | gõ kiểu Anh
## Phần có ảnh
[ảnh] ngang.png | Chú thích dài hơn bình thường để xem chữ có xuống dòng gọn gàng dưới ảnh hay không nhé các bạn
- phải trên | Bấm nút này
- 0 90 100 10 | Rồi nhìn thanh dưới cùng
- trái
[ảnh] doc.png
- giữa | Chỗ này
[ảnh] chua-co-anh-nay-dau-ten-rat-dai-de-xem-co-tran-khong.png | Ảnh thiếu
[biểu đồ] Sách 30% | Video dài lê thê trên mạng 70,5% | Tự làm 1.200% | Dạy lại người khác 90% | Ngủ 0% | Chơi 5% | Ăn 6% | Nghỉ 7% | Hết 8%
[biểu đồ] 5
## Một đoạn code
```js
// chú thích
function chao(ten) {
	const s = "xin chào";

  return s + ten;
}
```
Đọc phần này.
## Kho đồ họa
- {não} Ý có hình đứng cạnh chữ, dài để xuống dòng xem có đè lên nhau hay không nhé các bạn
- Ý không hình
Lời đọc {tiền} có hình bên cạnh và {khoanh tròn} khoanh tròn, rồi {mũi tên} mũi tên.
[số] {tăng} 1.200.000 đồng | học phí
[so sánh] {sai} Cách cũ | Cách mới
- Đọc lại cả cuốn sách từ đầu tới cuối | Tự kiểm tra
Lời {gạch bỏ} đọc.
[sơ đồ] {sách} Đọc sách mỗi ngày -> {não} Ghi nhớ -> Dạy lại cho người khác cùng nghe -> {cúp} Giỏi
[hình] tiền | Tiền không mua được giấc ngủ ngon mỗi đêm của bạn
[hình] sách
[hình] não | Não
[hình] chưa có | Thiếu
[dòng thời gian] {nhà máy} 1760 | Máy hơi nước ra đời ở nước Anh -> 1870 | Điện -> Không có mốc -> {rô bốt} 2010 | Trí tuệ nhân tạo -> 2026 | Nay -> 2050 | Mai
Lời {đồng hồ} cuối.
[vòng lặp] Học -> {câu hỏi} Tự kiểm tra lại toàn bộ kiến thức -> Ôn -> Nghỉ ngơi -> Lặp lại -> Dạy -> Bảy
[vòng lặp] Một -> Hai
[kim tự tháp] {giường} Ngủ đủ tám tiếng mỗi đêm -> Ăn -> Tập -> Uống -> Chơi -> Khác
Lời {tia sáng} đọc {sao} ở đỉnh.
**Chốt {sao} có hình**
# {tiền} Quy tắc 50/30/20 khiến những nỗi ngỡ ngàng lẫn nghễnh ngãng biến mất
## Mỗi phần dùng làm gì để cuối tháng vẫn còn tiền, dù lương chẳng tăng thêm được đồng nào?
- {bữa ăn} 50% Thiết yếu: nhà, ăn, xăng
- {máy bay} 30% Sở thích: phim ảnh, du lịch và những thứ lặt vặt khác nữa
- 20% Để dành, trả nợ
## Hai ý
- {heo đất} Để dành trước
- Tiêu sau
## Chia thu nhập
[biểu đồ] Thiết yếu 50% | Sở thích của riêng mình 30% | Để dành 20%
Lời đọc về từng phần của thu nhập {ví tiền} mỗi tháng.
[biểu đồ] Nhà 40% | Ăn 25% | Xăng 15% | Học 10% | Chơi 6% | Khác 4%
## Một năm để dành được bao nhiêu?
[số] 28,8 triệu | để dành sau 1 năm, với lương 12 triệu
Lời đọc con số này nghe đã thật thích.
[số] 80% | người nghiễm nhiên bỏ lỡ
[so sánh] Đợi cuối tháng | Ngay khi nhận lương
- Tiêu trước, để dành sau | Để dành trước, tiêu sau
## Tên {khoanh tròn} phần có vòng khoanh
- Chỉ một ý thôi
**Mở {điện thoại} điện thoại, ghi 3 khoản chi lớn nhất**
## Phần cuối
"""
# Bài làm cột của kiểu Khối màu chật chỗ, chữ từng bị bẻ giữa từ. Để riêng khỏi KHO vì KHO còn dùng tính dấu vết 2 kiểu cũ.
HEP = """## Chia thu nhập
[biểu đồ] Nhà ở 40% | Ăn uống 30% | Xăng xe 20% | Để dành 10%
Lời {ví tiền} thêm.
## Lương
[số] 12.000.000 đồng | lương tháng
[số] 12.000.000 đồng | lương tháng
[số] 12.000.000 đồng | lương tháng
Lời {ví tiền} thêm.
## Quy trình
[sơ đồ] Nghiên cứu -> Lập kế hoạch -> Thực hiện -> Nghiệm thu
Lời {ví tiền} thêm.
"""
# Phóng to đẩy chữ ra ngoài khung là đúng ý, nên để riêng khỏi phần soi tràn khung.
PHONG = """## Chia {phóng to} thu nhập
- {bữa ăn} Thiết yếu
Lời {phóng to} đọc về từng phần của thu nhập mỗi tháng.
- {heo đất} Để dành
[số] 28,8 triệu | sau 1 năm
Lời đọc {phóng to} con số này {ví tiền} nghe đã thật thích, nghe thêm chút nữa.
[so sánh] {phóng to} Đợi | Ngay
- Trước | Sau
"""

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm"), crypto = require("crypto");
const cfg = JSON.parse(process.env.AVS_CFG);
const fake = require(cfg.fake);
const ctx = { window: {} };
vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const { MotionCore: M, MotionDraw: D, MotionScenes: S, MotionKinetic: K } = ctx.window;
const loi = [];
const images = new Map([["ngang.png", { img: {}, w: 1600, h: 900 }], ["doc.png", { img: {}, w: 400, h: 2000 }]]);
const model = (src, o) => S.buildModel(M.parseScript(src).scenes, { images, ...o });
const ve = (m, t) => { const c = fake(); S.renderFrame(c.ctx, m, t); if (c.depth()) loi.push("save/restore lệch ở giây " + t); return c; };
const seen = (c) => c.texts.filter((x) => x.alpha > 0.3).map((x) => x.s);
const words = (s) => s.replace(/\*\*/g, " ").replace(/:(?=\s)/g, "")   // kiểu mới: "Thiết yếu: nhà" → 2 dòng, bỏ dấu hai chấm
  .split(/[\s|]+/).filter(Boolean);
let khung = 0;
// Chữ vẽ ra mà bị bẻ đôi giữa 1 từ: chỉ được phép khi từ đó dài hơn cả khung ở cỡ nhỏ nhất.
let be = [];
const veChu = D.drawText;
D.drawText = (c, L, ...a) => { if (L.broken) be.push(L.lines.map((l) => l.toks.map((k) => k.w).join(" ")).join(" / ")); return veChu(c, L, ...a); };

for (const src of [M.SAMPLE_SCRIPT, cfg.kho, cfg.hep]) for (const aspect of ["16:9", "9:16"]) for (const theme of Object.keys(D.THEMES)) {
  const m = model(src, { aspect, theme }), F = m.frame, id = aspect + " " + theme;
  m.scenes.forEach((sc, i) => sc.beats.forEach((b, j) => {
    const tm = m.timing.scenes[i].beats[j];
    const cho = id + " cảnh " + (i + 1) + " " + sc.type + " nhịp " + (j + 1);
    for (const k of [0, 0.1, 0.5]) { ve(m, tm.start + tm.dur * k); khung++; }
    be = [];
    const c = ve(m, tm.start + tm.dur - 0.02); khung++;
    be.filter((s) => !s.includes("chua-co-anh")).forEach((s) => loi.push(cho + ": bẻ giữa từ '" + s + "'"));
    if (src === cfg.hep && c.texts.some((x) => x.s.includes("…"))) loi.push(cho + ": chữ bị cụt");
    // Chữ đã hiện xong: nằm trong khung an toàn (chữ chốt phóng thêm 3%).
    const du = sc.type === "kinetic" ? 40 : 3;
    c.texts.filter((x) => x.alpha > 0.02).forEach((x) => {
      if (x.x0 < F.x - du || x.x1 > F.x + F.w + du || x.y0 < F.y - 20 || x.y1 > F.y + F.h + 20)
        loi.push(cho + ": '" + x.s + "' tràn khung " + [x.x0, x.y0, x.x1, x.y1].map(Math.round));
      if (x.size < 24) loi.push(cho + ": chữ quá nhỏ " + x.size);
    });
    // Kiểu mới có thẻ, ô, cột: chữ đang hiện không được đè lên nhau.
    if (D.THEMES[theme].look) {
      const ro = c.texts.filter((x) => x.alpha > 0.5);
      ro.forEach((a, n) => { const de = ro.slice(n + 1).find((b) => a.x0 < b.x1 - 2 && b.x0 < a.x1 - 2 && a.y0 < b.y1 - 2 && b.y0 < a.y1 - 2); if (de) loi.push(cho + ": '" + a.s + "' đè '" + de.s + "'"); });
    }
    // Đọc xong nhịp nào thì chữ của nhịp đó phải đang hiện đủ.
    const hien = b.kind === "image" ? b.caption : b.kind === "focus" ? b.note : b.kind === "code" ? "" : b.text;
    const co = seen(c), thieu = words(hien).filter((w) => !co.includes(w) && !co.includes(w + ":"));
    if (b.kind === "code" && b.code.replace(/\s/g, "") !== co.slice(-co.length + words(sc.title).length).join("").replace(/\s/g, "")) loi.push(cho + ": code hiện sai " + co);
    if (thieu.length) loi.push(cho + ": thiếu chữ " + thieu);
  }));
  // Lặp lại được: vẽ lại sau khi xóa bộ nhớ đệm vẫn ra đúng từng lệnh.
  for (const t of [0, 1.3, m.timing.total / 2, m.timing.total]) {
    const a = JSON.stringify(ve(m, t).log); D.clearCache();
    if (a !== JSON.stringify(ve(m, t).log)) loi.push(id + ": giây " + t + " vẽ 2 lần khác nhau");
  }
}

const r = { khung };
// Dấu vết 2 kiểu cũ: băm mọi lệnh vẽ (số làm tròn 2 chữ số). Đổi mã này = đổi hình của dự án cũ, phải là cố ý.
r.dau_vet = Object.fromEntries(["bang", "vo"].flatMap((theme) => ["16:9", "9:16"].map((aspect) => {
  const m = model(cfg.kho + cfg.phong, { aspect, theme }), h = crypto.createHash("sha256");
  for (let t = 0; t < m.timing.total + 1; t += 0.37) h.update(JSON.stringify(ve(m, t).log, (_k, v) => (typeof v === "number" ? Math.round(v * 100) / 100 : v)));
  return [theme + " " + aspect, h.digest("hex").slice(0, 16)];
})));
const b = model("## Phần\n- mèo\n- chó"), tb = b.timing.scenes[0].beats;
r.chua_doc_chua_hien = [seen(ve(b, tb[2].start - 0.05)), seen(ve(b, tb[2].start + 0.6))].map((s) => ["mèo", "chó"].map((w) => s.includes(w)));
const st = model("[số] 80% | người"), t0 = st.timing.scenes[0].beats[0];
r.so_chay = [0.05, 0.3, t0.dur - 0.02].map((d) => ve(st, d).texts[0].s);
r.so_khong_am_giua_chung = seen(ve(model("[số] -5 | độ"), 1.9))[0];
r.sang_trang = (() => { const m = model(cfg.kho.split("[số]")[0].split("\n").slice(1).join("\n")), bs = m.timing.scenes[0].beats;
  return seen(ve(m, bs[bs.length - 1].start + 0.6)).filter((w) => ["Hai", "Năm", "Sáu", "Chín"].includes(w)); })();
r.so_do_lap_hop = (() => { const m = model("[sơ đồ] A->B->C->D->E->F"), bs = m.timing.scenes[0].beats;
  return seen(ve(m, bs[4].start + 0.8)); })();
r.moi_loai_co_ham_ve = M.SCENE_TYPES.every((t) => typeof S.PAINT[t.id] === "function");
r.chu_chot_doi_kieu = [K.NAMES.length, model("**a**\n- b\n**c**\n**d**").kineticNo];
r.canh_cu_tat_truoc_khi_sang = (() => { const m = model("**mot**\n**hai**"), a = m.timing.scenes[0]; return seen(ve(m, a.start + a.dur + 0.4)); })();
r.theo_dong = [0, 1, 3, 4, 99].map((n) => S.sceneAt(model("# A\n\n- b\n**c**"), S.spotAtLine(model("# A\n\n- b\n**c**"), n).at));
r.rong = [ve(model(""), 0).texts.length, S.spotAtLine(model(""), 3).at];
r.nhan_manh = ve(model("- a **b** c"), 0.9).texts.map((x) => x.color === D.THEMES.bang.accent);
r.sao_le = ve(model("- a **b c"), 0.9).texts.map((x) => x.s + (x.color === D.THEMES.bang.accent ? "!" : ""));
r.dau_phay_dinh_lien = (() => { const x = ve(model("- a **b**, (**c**) d**e**"), 1.5).texts;
  return x.slice(1).map((w, i) => (Math.abs(w.x0 - x[i].x1) < 0.01 ? "liền" : "cách")); })();
r.khong_xuong_dong_truoc_phay = (() => { const c = fake().ctx, L = D.layout(c, "aaaa **bbbb**, cc", { size: 100, min: 100, maxW: 560 });
  return L.lines.map((l) => l.toks.map((k) => k.w).join("")); })();
r.ngoac_kep_cho_ten_phan = (() => { const m = model("## Phần\n> Câu"), q = m.timing.scenes[0].beats[1].start, net = (t) => ve(m, t).log.filter((x) => x[0] === "stroke").length;
  return net(q + 0.5) - net(q - 0.3); })();
r.so_dang_chay = (() => { const m = model("[số] 2024 | a\n[số] 1111 | b\n[số] 3.5x | c"), bs = m.timing.scenes[0].beats, out = [];
  bs.forEach((b) => { for (let k = 0; k < 40; k++) out.push(...ve(m, b.start + b.dur * k / 40).texts.map((x) => x.s)); });
  return out.filter((s) => s.includes("…") || s.includes(",") || /\d\.\d{3}/.test(s)); })();
r.can_dong = (() => { const c = fake().ctx, L = D.layout(c, "một hai ba bốn năm sáu bảy tám chín", { size: 100, min: 100, maxW: 1750 });
  return L.lines.map((l) => l.toks.length); })();
const lenh = (c, k) => c.log.filter((x) => x[0] === k);
r.anh_vua_khung = ["ngang.png", "doc.png"].map((n) => { const m = model("[ảnh] " + n), c = ve(m, 0.9), x = lenh(c, "drawImage")[0], F = m.frame;
  return [Math.abs(x[4] / x[5] - images.get(n).w / images.get(n).h) < 0.01, x[4] <= F.w + 1 && x[5] <= F.h + 1]; });
r.anh_thieu = [lenh(ve(model("[ảnh] la.png"), 0.9), "drawImage").length, seen(ve(model("[ảnh] la.png"), 0.9)).join(" ")];
r.khung_sang = (() => { const m = model("[ảnh] ngang.png\n- phải dưới | x"), b = m.timing.scenes[0].beats[1], toi = (t) => lenh(ve(m, t), "fillRect").length;
  return toi(b.start + 0.8) - toi(b.start - 0.1); })();   // 4 mảng tối quanh vùng sáng
r.cot_moc = (() => { const m = model("[biểu đồ] A 50 | B 100"), bs = m.timing.scenes[0].beats, cot = (t) => lenh(ve(m, t), "roundRect").map((x) => Math.round(x[4]));
  const [a] = cot(bs[1].start - 0.05), [a2, b2] = cot(bs[1].start + bs[1].dur - 0.02), dau = cot(0.2)[0]; return [dau < a, a === a2, Math.abs(b2 / a2 - 2) < 0.02]; })();
r.cot_sang_trang = seen(ve(model("[biểu đồ] " + "abcdefghi".split("").map((x, i) => x + " " + (i + 1)).join(" | ")), 99)).filter((s) => /[a-z]/.test(s));
r.to_mau = S.tokens('if x == "a b": # ghi').filter((k) => k[1]).map((k) => k.join("~"));
r.khong_to_nham = S.tokens("notify = a#b + url//2").filter((k) => k[1] === 3).length;
r.code_dong_dai = (() => { const m = model("```\n" + "x".repeat(300) + "\n```\nlời"), t = ve(m, 0.9).texts.pop(); return [t.s.endsWith("…"), t.x1 < m.frame.x + m.frame.w]; })();
r.code_hien_dan = (() => { const m = model("```\na\nb\nc\nd\n```\nmột hai ba bốn năm sáu bảy tám"); return [0.3, 1.9].map((t) => seen(ve(m, t)).length); })();

// ---------- 3 kiểu hình mới ----------
const MOI = Object.keys(D.THEMES).filter((k) => D.THEMES[k].look), Look = ctx.window.MotionLook, Ve = ctx.window.MotionLookVe;
r.kieu = Object.keys(D.THEMES).sort();
r.du_khoa = Object.values(D.THEMES).filter((t) => t.look).every((t) => Object.keys(D.THEMES.bang).every((k) => k in t) && ["colors", "ink", "soft", "on"].every((k) => t[k].length === 4));
r.vong_hay_thanh = ["A 50% | B 30% | C 20%", "A 50% | B 30%", "A 50 | B 50", "A 100%", "A 20% | B 20% | C 20% | D 10% | E 10% | F 10% | G 10%", "A 33,3% | B 66,7%"]
  .map((s) => { const m = model("[biểu đồ] " + s, { theme: "toi" }); return lenh(ve(m, m.timing.total), "arc").length > 0 ? "vòng" : "thanh"; });
r.cat_chu = ["50% Thiết yếu: nhà, ăn", "Lúc 10:30 đi ngủ", "**A: b** c", "20% Để dành", "50%"].map((s) => Object.values(Ve.cut(s)).join("/"));
r.chia_trang = [[6, 5, 5], [6, 2, 5], [9, 8, 4], [4, 3, 5]].map(([n, pos, per]) => Ve.pageOf([...Array(n).keys()], pos, per).join(""));
// Đang đọc tên phần thì khung đã có thẻ (loại vẽ lại: đủ số thẻ; loại cũ: 1 thẻ kín khung).
r.ten_phan_co_the = MOI.map((theme) => ["- a\n- b\n- c", "[số] 5 | a\n[số] 6 | b", "[so sánh] a | b\n- 1 | 2", "[biểu đồ] a 1 | b 2", "> câu", "[sơ đồ] a -> b"].map((s) => {
  const m = model("## Phần\n" + s, { theme }), c = ve(m, m.timing.scenes[0].beats[0].dur * 0.6); return lenh(c, "roundRect").length > 0 && seen(c).join("") === "Phần"; }).every(Boolean));
r.khong_hinh_thi_so = seen(ve(model("- {não} a\n- b\n- c", { theme: "sang" }), 99)).filter((s) => /\d/.test(s));
// Cột màu: đứng yên khi nội dung phóng to, nội dung bị cắt ở mép cột, {hình} nằm trong cột; cảnh sau cùng phần thì cột không tắt.
r.cot_dung_yen = (() => {
  const m = model("## Phần\n- Thiết yếu\nLời {phóng to} đọc về từng phần của thu nhập mỗi tháng nhé {tiền} các bạn\n[số] 5 | a", { theme: "khoi" }), st = m.stage[0], f = st.fx[0];
  const cot = (t) => { const x = ve(m, t).texts.find((k) => k.s === "Phần"); return [Math.round(x.x0), Math.round(x.y0), x.size, x.alpha].join(); }, to = (t) => ve(m, t).texts.find((k) => k.s === "Thiết" && k.alpha > 0.5);
  const cao = (x) => x.y1 - x.y0, cat = lenh(ve(m, f.start + 0.8), "rect").some((x) => x[1] === Look.SIDE), n = model("## Phần\n- Thiết yếu\nLời đọc về từng phần {tiền} của thu nhập", { theme: "khoi" }), hinh = (d) => ve(n, n.stage[0].pics[0].start + d), rong = (k) => k.texts.find((x) => x.s === "Thiết").x0;
  const trong = hinh(1).shapes.filter((x) => x.op === "stroke").some((x) => x.x1 < Look.SIDE) && Math.abs(rong(hinh(-0.5)) - rong(hinh(1))) < 1;   // {hình} vẽ trong cột, nội dung không phải nhường chỗ
  const s0 = m.timing.scenes[0];
  return [cot(f.start - 0.1) === cot(f.start + 0.8), cao(to(f.start + 0.8)) > cao(to(f.start - 0.1)) * 1.2, cat, trong, cot(s0.start + s0.dur + 0.3) === cot(f.start)];
})();
// Hình màu: phông có màu → dán ảnh; phông thay thế (ra đúng màu chữ) hoặc hình không có emoji → vẽ nét. Xóa bộ nhớ thì vẽ sẵn lại.
r.hinh_mau = (() => {
  let xanh = false, tao = 0;
  ctx.window.OffscreenCanvas = function (w, h) { tao++; const c = fake().ctx; this.width = w; this.height = h; this.getContext = () => new Proxy(c, { get: (o, k) => (k === "getImageData" ? () => {
    const d = new Uint8ClampedArray(w * h * 4); for (let i = 0; i < 4000; i++) d.set(xanh ? [0, 255, 0, 255] : [200, 90, 30, 255], (w * 60 + i) * 4); return { data: d }; } : o[k]), set: (o, k, v) => { o[k] = v; return true; } }); };
  const dem = (icon) => { D.clearCache(); const c = fake(), n = ctx.window.MotionPics.draw(c.ctx, icon, 500, 500, 200, 2, D.THEMES.sang, { quiet: true }); return [lenh(c, "drawImage").length, lenh(c, "stroke").length > 0]; };
  const co = dem("brain"), khong_emoji = dem("cpu"); xanh = true; const khong_phong = dem("brain"); xanh = false;
  const m = model("- {não} a\n- b\n- c", { theme: "sang" }); D.clearCache(); ve(m, 1); const lan1 = tao; ve(m, 1); const lan2 = tao; D.clearCache(); ve(m, 1); const lan3 = tao;
  const cu = lenh(ve(model("- {não} a", { theme: "bang" }), 1), "drawImage").length;
  delete ctx.window.OffscreenCanvas; D.clearCache();
  return [co, khong_emoji, khong_phong, lan2 === lan1, lan3 > lan2, cu];
})();
r.du_hinh_mau = (() => { const p = Object.values(ctx.window.MotionLib.BY_ICON), e = p.map((x) => x.emo).filter(Boolean); return [p.length, p.filter((x) => !x.emo).map((x) => x.icon), new Set(e).size === e.length, e.every((x) => /\p{Extended_Pictographic}/u.test(x))]; })();
fs.writeFileSync(cfg.out, JSON.stringify({ loi: loi.slice(0, 12), so_loi: loi.length, r }));
"""

MONG_DOI: dict[str, Any] = {
    "dau_vet": {"bang 16:9": "c5fe467b02f6fde5", "bang 9:16": "e1ecd1ee72f6e171", "vo 16:9": "a64821bf34e71723", "vo 9:16": "f2137c823ff60f4d"},
    "kieu": ["bang", "khoi", "sang", "toi", "vo"], "du_khoa": True,
    "vong_hay_thanh": ["vòng", "thanh", "thanh", "thanh", "thanh", "vòng"],
    "cat_chu": ["50%/Thiết yếu/nhà, ăn", "/Lúc 10:30 đi ngủ/", "/**A: b** c/", "20%/Để dành/", "/50%/"],
    "chia_trang": ["345", "012", "678", "0123"],
    "ten_phan_co_the": [True, True, True], "khong_hinh_thi_so": ["2", "3"],
    "cot_dung_yen": [True, True, True, True, True],
    "hinh_mau": [[1, False], [0, True], [0, True], True, True, 0],
    "du_hinh_mau": [118, ["cpu"], True, True],
    "chua_doc_chua_hien": [[True, False], [True, True]],
    "so_khong_am_giua_chung": "-5",
    "sang_trang": ["Sáu", "Chín"],
    "so_do_lap_hop": ["D", "E"],
    "moi_loai_co_ham_ve": True,
    "chu_chot_doi_kieu": [5, [0, 0, 1, 2]],
    "canh_cu_tat_truoc_khi_sang": [],
    "theo_dong": [0, 0, 1, 2, 2],
    "rong": [0, 0],
    "nhan_manh": [False, True, False],
    "sao_le": ["a", "b", "c"],
    "can_dong": [5, 4],
    "dau_phay_dinh_lien": ["cách", "liền", "cách", "liền", "liền", "cách", "liền"],
    "khong_xuong_dong_truoc_phay": ["aaaa", "bbbb,cc"],
    "ngoac_kep_cho_ten_phan": 2,
    "so_dang_chay": [],
    "anh_vua_khung": [[True, True], [True, True]],
    "anh_thieu": [0, "Chưa có ảnh: la.png"],
    "khung_sang": 4,
    "cot_moc": [True, True, True],
    "cot_sang_trang": ["h", "i"],
    "to_mau": ["if~3", '"a b"~2', " # ghi~1"],
    "khong_to_nham": 0,
    "code_dong_dai": [True, True],
    "code_hien_dan": [1, 4],
}


def test_bo_ve() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_draw_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        cfg = {"fake": str(ROOT / "tests" / "fake_canvas.js"), "files": [str(MOTION_JS / m) for m in MODULES],
               "out": str(out), "kho": KHO, "phong": PHONG, "hep": HEP}
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay bo ve loi: {proc.stderr[-800:]}"
        data = json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert not data["loi"], f"{data['so_loi']} loi ve:\n" + "\n".join(data["loi"])
    r = data["r"]
    bad = [f"{k}: {r.get(k)} != {want}" for k, want in MONG_DOI.items() if r.get(k) != want]
    assert not bad, "bo ve sai:\n" + "\n".join(bad)
    so = [int(re.sub(r"\D", "", s)) for s in r["so_chay"]]
    assert so[0] < so[1] < so[2] == 80, f"so phai chay tang dan toi 80: {r['so_chay']}"
    print(f"[OK] {r['khung']} khung hinh: khong tran, du chu, ve lai trung khop; {len(MONG_DOI) + 1} ca rieng")


def test_khong_ngau_nhien() -> None:
    for name in MODULES:
        code = re.sub(r"/\*.*?\*/|//[^\n]*", "", (MOTION_JS / name).read_text(encoding="utf-8"), flags=re.S)
        m = re.search(r"Math\.random|Date\.now|new Date|performance\.", code)
        assert not m, f"{name}: cam {m.group(0) if m else ''} (ban xuat phai trung ban xem truoc)"
    print("[OK] bo ve khong dung gio may / so ngau nhien")


def test_may_chu_nhan_kieu() -> None:
    """Máy chủ nhận đúng các kiểu mà trang có; dự án cũ thiếu khóa thì vẫn là «Bảng phấn»; tên lạ bị từ chối."""
    from pydantic import ValidationError

    from routes.motion_store import ProjectIn

    assert ProjectIn().theme == "bang"
    for ten in MONG_DOI["kieu"]:
        assert ProjectIn(theme=ten).theme == ten
    for la in ("neon", "", "Sang"):
        try:
            ProjectIn(theme=la)
        except ValidationError:
            continue
        raise AssertionError(f"may chu nhan kieu la: {la!r}")
    print("[OK] may chu nhan 5 kieu hinh, tu choi ten la")


if __name__ == "__main__":
    test_bo_ve()
    test_may_chu_nhan_kieu()
    test_khong_ngau_nhien()
    print("ALL TESTS PASSED")
