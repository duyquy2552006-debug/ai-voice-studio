"""Test 3 kiểu hình mới (mo_look, mo_look_ve): nghĩa của câu không đổi, biểu đồ đúng tỉ lệ, nét nhấn luôn thấy rõ, mũi tên không đè thẻ khác."""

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
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import test_motion_draw as goc  # noqa: E402

# Bài dài dễ bị cắt chữ, cách nhau bằng ===
DAI = """## Chia lương thế nào?
- 50% Thiết yếu: nhà ở, ăn uống, xăng xe, điện nước và tiền học cho con
- 30% Sở thích: phim ảnh, du lịch, cà phê cuối tuần với bạn bè
- 20% Để dành: gửi tiết kiệm, trả nợ, quỹ phòng khi ốm đau {heo đất}
Lời.
===
## Chia lương thế nào?
- 50% Thiết yếu: nhà ở, ăn uống, xăng xe, điện nước và tiền học cho con
- 30% Sở thích: phim ảnh, du lịch, cà phê cuối tuần với bạn bè
- 20% Để dành: gửi tiết kiệm, trả nợ, quỹ phòng khi ốm đau
===
## Bốn thói quen
- Dậy sớm: có thêm một giờ yên tĩnh để làm việc quan trọng nhất trong ngày
- Tập thể dục: chỉ cần hai mươi phút là não đã tỉnh táo hơn hẳn
- Đọc sách: mỗi ngày mười trang là một năm mười hai cuốn
- Ngủ đủ: thiếu ngủ làm trí nhớ giảm và dễ cáu gắt
===
## Sáu điều nên nhớ
- Ghi lại mọi khoản chi trong ngày, kể cả những khoản rất nhỏ như gửi xe hay ly trà đá vỉa hè
- Ghi lại mọi khoản chi trong ngày, kể cả những khoản rất nhỏ như gửi xe hay ly trà đá vỉa hè
- Ghi lại mọi khoản chi trong ngày, kể cả những khoản rất nhỏ như gửi xe hay ly trà đá vỉa hè
- Ghi lại mọi khoản chi trong ngày, kể cả những khoản rất nhỏ như gửi xe hay ly trà đá vỉa hè
- Ghi lại mọi khoản chi trong ngày, kể cả những khoản rất nhỏ như gửi xe hay ly trà đá vỉa hè
- Ghi lại mọi khoản chi trong ngày, kể cả những khoản rất nhỏ như gửi xe hay ly trà đá vỉa hè
===
## Hai điều
- Khi nhận lương, hãy chuyển ngay một phần vào tài khoản tiết kiệm trước khi bắt đầu tiêu bất cứ khoản nào khác trong tháng, dù chỉ là một số tiền rất nhỏ
- Sau đó mới trả các hóa đơn cố định và chia phần còn lại cho từng tuần để không bị cháy túi vào những ngày cuối tháng
===
## Hai cách học
[so sánh] Đọc đi đọc lại nhiều lần | Tự kiểm tra trí nhớ
- Cảm giác quen thuộc khiến ta tưởng mình đã nhớ bài | Phải cố nhớ lại nên não ghi sâu hơn hẳn
- Tốn nhiều giờ mà một tuần sau quên gần hết | Mất ít giờ hơn, một tháng sau vẫn còn nhớ
- Dễ chán, dễ buồn ngủ | Giống như một trò chơi
- Hợp với đêm trước ngày thi | Hợp với việc học lâu dài
===
## Hai cách học
[so sánh] Đọc đi đọc lại nhiều lần | Tự kiểm tra trí nhớ
- Cảm giác quen thuộc khiến ta tưởng mình đã nhớ bài | Phải cố nhớ lại nên não ghi sâu hơn hẳn
- Tốn nhiều giờ mà một tuần sau quên gần hết | Mất ít giờ hơn, một tháng sau vẫn còn nhớ {não}
- Dễ chán, dễ buồn ngủ | Giống như một trò chơi
===
## Nhớ được bao nhiêu
[biểu đồ] Nghe giảng trên lớp 5% | Đọc sách giáo khoa ở nhà 10% | Thảo luận nhóm cùng bạn 50% | Thực hành ngay sau khi học 75% | Dạy lại cho người khác 90%
Lời {não} thêm.
===
## Chia thu nhập
[biểu đồ] Nhà ở và các khoản cố định 40% | Ăn uống hằng ngày của cả nhà 25% | Xăng xe đi lại 15% | Học thêm kỹ năng mới 10% | Vui chơi giải trí 6% | Khoản phát sinh khác 4%
Lời {ví tiền} thêm.
===
## Chia thu nhập
[biểu đồ] Nhà ở và các khoản cố định 40% | Ăn uống hằng ngày của cả nhà 25% | Xăng xe đi lại 15% | Học thêm kỹ năng mới 10% | Vui chơi giải trí 6% | Khoản phát sinh khác 4%
===
## Con số
[số] 1.200.000 đồng | học phí trung bình mỗi năm của một sinh viên đại học công lập ở thành phố lớn
[số] 45% | số người dùng điện thoại hơn năm giờ mỗi ngày theo khảo sát gần đây
[số] 3,5 lần | nguy cơ mất ngủ tăng lên so với người ít dùng
Lời {điện thoại} thêm.
===
## Quy trình
[sơ đồ] Lập kế hoạch chi tiêu cho cả tháng -> Ghi lại từng khoản mỗi ngày -> Xem lại vào cuối tuần -> Điều chỉnh cho tháng sau
Lời {lịch} thêm.
===
## Lịch sử
[dòng thời gian] 1760 | Máy hơi nước ra đời ở nước Anh và thay đổi cách sản xuất -> 1870 | Điện và dây chuyền lắp ráp hàng loạt -> 1969 | Máy tính bước vào nhà máy -> 2010 | Trí tuệ nhân tạo và dữ liệu lớn
Lời {rô bốt} thêm.
===
## Nhu cầu
[kim tự tháp] Ăn, ngủ, nghỉ ngơi đầy đủ mỗi ngày -> An toàn về tiền bạc và sức khỏe -> Có bạn bè, gia đình yêu thương -> Được tôn trọng và công nhận -> Làm điều mình thật sự muốn
Lời {cúp} thêm.
===
## Vòng
[vòng lặp] Tín hiệu nhắc ta nhớ tới thói quen -> Thèm muốn phần thưởng quen thuộc -> Hành động gần như tự động -> Nhận phần thưởng và ghi nhớ
Lời {não} thêm.
===
## Lời hay
> Thành công không phải là đích đến cuối cùng, thất bại cũng không phải là dấu chấm hết: điều quan trọng nhất là lòng can đảm để tiếp tục đi về phía trước mỗi ngày.
Lời {núi} thêm.
===
## Bốn bước
- Bước đầu: mở sổ
- Mỗi tối trước khi đi ngủ hãy ghi lại ba khoản đã tiêu trong ngày và lý do mình đã mua nó nhé
- Cuối tuần trước khi đi ngủ hãy ghi lại ba khoản đã tiêu trong ngày và lý do mình đã mua nó nhé
- Đầu tháng trước khi đi ngủ hãy ghi lại ba khoản đã tiêu trong ngày và lý do mình đã mua nó nhé
===
## Chia lương
- 50% Thiết yếu: nhà ở, ăn uống, xăng xe, điện nước và tiền học cho các con
- 30% Sở thích
- 20% Để dành
- Nhớ xem lại mỗi tháng một lần để biết mình đang tiêu ra sao"""

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG);
const fake = require(cfg.fake);
const ctx = { window: {} };
vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const { MotionCore: M, MotionDraw: D, MotionScenes: S, MotionPics: P, MotionLook: Look, MotionLookVe: Ve } = ctx.window;
const model = (src, o) => S.buildModel(M.parseScript(src).scenes, o || {});
const ve = (m, t) => { const c = fake(); S.renderFrame(c.ctx, m, t); return c; };
const MOI = Object.keys(D.THEMES).filter((k) => D.THEMES[k].look), KHUNG = ["16:9", "9:16"], loi = [], r = {};
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const sang = (h) => { const [a, b, c] = rgb(h).map((v) => v / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)); return 0.2126 * a + 0.7152 * b + 0.0722 * c; };
const tuong_phan = (a, b) => (Math.max(sang(a), sang(b)) + 0.05) / (Math.min(sang(a), sang(b)) + 0.05);

// ---------- số ở đầu câu ----------
r.giu_nghia = ["20% đến 30% thu nhập là mức tốt", "5% cũng được, miễn là đều", "10% lãi suất mỗi năm là quá cao", "90% startup thất bại", "50% – 70% người trẻ không có quỹ",
  "30% Người Việt không có quỹ dự phòng nào cả", "20% Đủ rồi. Đừng thêm", "Nhớ kỹ một điều này trước khi làm: ngủ"].filter((s) => { const p = Ve.cut(s); return p.val || p.head !== s || p.note; });
r.tach = ["50% Thiết yếu: nhà, ăn", "20% Để dành, trả nợ", "50% **Thiết yếu**: nhà", "Đọc sách: mười trang", "50% thiết yếu: nhà, ăn"].map((s) => Object.values(Ve.cut(s)).join("/"));
// Chữ trên hình đọc từ trái sang phải, trên xuống dưới phải đúng thứ tự câu.
r.dung_thu_tu = MOI.flatMap((theme) => KHUNG.map((aspect) => { const c = ve(model("- 20% đến 30% là tốt\n- 5% Tên", { theme, aspect }), 99), q = c.texts.filter((x) => x.alpha > 0.5);
  const a = q.find((x) => x.s === "20%"), b = q.find((x) => x.s === "đến"); return !!a && !!b && a.size === b.size && (a.y0 < b.y0 - 5 || a.x0 < b.x0); })).every(Boolean);

// ---------- biểu đồ ----------
const thanh = (src, theme) => { const m = model(src, { theme }), th = D.THEMES[theme], q = ve(m, m.timing.total).shapes.filter((x) => x.op === "fill");
  return th.colors.map((c, i) => { const nen = q.find((x) => x.color === th.soft[i]), to = q.find((x) => x.color === c && nen && x.y0 >= nen.y0 - 1 && x.y1 <= nen.y1 + 1 && x.x0 >= nen.x0 - 1); return nen && to ? (to.x1 - to.x0) / (nen.x1 - nen.x0) : null; }).filter((v) => v !== null); };
r.thang_100 = MOI.map((theme) => thanh("[biểu đồ] Sách 25% | Video 50% | Bài báo 10%", theme).map((v) => Math.round(v * 100)));
r.thang_lon_nhat = thanh("[biểu đồ] A 25 | B 50", "sang").map((v) => Math.round(v * 100));
r.mot_phan_tram = thanh("[biểu đồ] A 1% | B 50%", "sang")[0] < 0.04;
const cung = (src, theme) => { const m = model(src, { theme }); return ve(m, m.timing.total).log.filter((x) => x[0] === "arc" && x[3] > 100 && x[5] - x[4] < 6.283).map((x) => (x[5] - x[4]) / 2 / Math.PI); };
r.vong_tron = ["A 33,3% | B 33,3% | C 33,3%", "A 33,4% | B 33,4% | C 33,3%", "A 50,1% | B 50%", "A 33% | B 33% | C 33%", "A 50% | B 50,3%"].map((s) => cung("[biểu đồ] " + s, "toi").length);
r.kin_vong = Math.abs(cung("[biểu đồ] A 33,3% | B 33,3% | C 33,3%", "toi").reduce((a, b) => a + b, 0) - (1 - 3 * 0.006 / 1)) < 0.002;
// 6 phần: không cặp màu nào giống nhau.
r.sau_mau = MOI.map((theme) => { const th = D.THEMES[theme], q = [...th.colors, ...th.more], gan = []; q.forEach((a, i) => q.slice(i + 1).forEach((b) => gan.push(Math.hypot(...rgb(a).map((v, k) => v - rgb(b)[k]))))); 
  const m = model("[biểu đồ] A 30% | B 20% | C 20% | D 10% | E 10% | F 10%", { theme }), dung = new Set(ve(m, m.timing.total).shapes.filter((x) => x.op === "stroke" && x.width > 40).map((x) => x.color)); return Math.min(...gan) > 70 && q.every((x) => dung.has(x)); });

// ---------- nét nhấn: thấy rõ, mũi tên không đè thẻ khác ----------
const CANH = { so: "[số] 80% | người @ bỏ lỡ điều này", nhieu_so: "[số] 5 | năm\n[số] 12.000.000 đồng | lương @ tháng\n[số] 7 | bảy", y: "- Ý thứ nhất dài một chút\n- Ý thứ hai cũng dài một chút\n- Ý @ thứ ba cuối cùng cần chỉ vào",
  y_giua: "- Một\n- Ý @ thứ hai cũng dài một chút nữa để chữ gần kín cả thẻ này\n- Ba", y_dai: "- Một\n- Hai\n- Ba\n- Bốn\n- Năm @ dài thêm chút", so_sanh: "[so sánh] Cách @ cũ | Cách mới\n- Đọc | Hỏi\n- Hai | Ba", so_sanh_dong: "[so sánh] Cách cũ | Cách mới\n- Đọc @ lại | Tự hỏi\n- Hai | Ba",
  vong: "[biểu đồ] Nhà 50% | Ăn @ uống 30% | Để dành 20%", vong_sau: "[biểu đồ] Nhà 40% | Ăn @ uống 25% | Xăng 15% | Học 10% | Chơi 6% | Khác 4%", thanh: "[biểu đồ] Nhà 50 | Ăn @ uống 30", so_do: "[sơ đồ] Học @ bài -> Nhớ -> Giỏi", so_do_cuoi: "[sơ đồ] Học -> Nhớ -> Giỏi @ thật",
  vong_lap: "[vòng lặp] Học -> Ghi @ nhớ -> Giỏi -> Nghỉ @ ngơi", ten: "" };
let xet = 0, thap = 99;
const goi = P.effect;
let ghi = null;
P.effect = (c, id, b, age, ...a) => { const n = ghi.shapes.length; goi(c, id, b, age, ...a); ghi.out.push({ b, id, shapes: ghi.shapes.slice(n), truoc: ghi.shapes.slice(0, n) }); };
const trong = (q, x, y) => x > q.x0 && x < q.x1 && y > q.y0 && y < q.y1;
for (const theme of MOI) for (const aspect of KHUNG) for (let tone = 0; tone < 4; tone++) for (const [ten, than] of Object.entries(CANH)) for (const fx of ["khoanh tròn", "gạch bỏ", "gạch chân", "mũi tên"]) {
  const src = Array.from({ length: tone }, (_, i) => "# T" + i).join("\n") + "\n## " + (ten === "ten" ? "Tên @ phần\n- ý" : "Phần\n" + than);
  const m = model(src.replace(/@/g, "{" + fx + "}"), { theme, aspect }), th = D.THEMES[theme], i = m.scenes.length - 1, F = m.frame;
  for (const f of m.stage[i].fx) {
    f.end = f.start + 3;   // giữ nét ở yên để soi, không soi lúc đang tắt
    const c = fake(); ghi = { shapes: c.shapes, out: [] };
    S.renderFrame(c.ctx, m, f.start + 0.72);
    const cho = [theme, aspect, "màu " + tone, ten, fx].join(" · "), e = ghi.out.find((x) => x.shapes.length);
    if (!e) { loi.push(cho + ": không có nét nhấn"); continue; }
    const net = e.shapes.filter((x) => x.op === "stroke"), nen = e.truoc.filter((x) => x.op === "fill" && x.alpha > 0.9 && /^#[0-9a-f]{6}$/i.test(x.color));
    // Từng điểm trên nét: ít nhất 1 lớp (nét hoặc viền của nét) phải tương phản với mảng ngay bên dưới.
    const diem = new Map();
    net.forEach((s) => s.pts.forEach(([x, y]) => { const k = Math.round(x) + "," + Math.round(y), duoi = [...nen].reverse().find((q) => trong(q, x, y)); const v = tuong_phan(s.color, duoi ? duoi.color : th.bg); diem.set(k, Math.max(diem.get(k) || 0, v)); }));
    const ds = [...diem.values()], mo = ds.filter((v) => v < 2.3).length / ds.length;
    xet++; thap = Math.min(thap, ...ds.slice().sort((a, b) => a - b).slice(Math.floor(ds.length * 0.1), Math.floor(ds.length * 0.1) + 1));
    if (mo > 0.1) loi.push(cho + ": nét chìm " + Math.round(mo * 100) + "% " + [...new Set(net.map((s) => s.color))]);
    if (fx !== "mũi tên") continue;
    const b = e.b, the = e.truoc.filter((q) => q.op === "fill" && q.alpha > 0.2 && q.x1 - q.x0 > 90 && q.y1 - q.y0 > 90 && !(q.x0 < b.x + b.w - 4 && q.x1 > b.x + 4 && q.y0 < b.y + b.h - 4 && q.y1 > b.y + 4) && !(q.x1 - q.x0 >= F.W / 2 - 1 && q.y1 - q.y0 > F.H / 2));   // thẻ, ô hình không chứa chữ đang chỉ
    const de = net.flatMap((s) => s.pts).filter(([x, y]) => the.some((q) => trong({ x0: q.x0 + 4, x1: q.x1 - 4, y0: q.y0 + 4, y1: q.y1 - 4 }, x, y)));
    if (de.length) loi.push(cho + ": mũi tên đè thẻ khác " + de[0].map(Math.round));
    if (net.some((s) => s.x0 < 0 || s.x1 > F.W || s.y0 < 0 || s.y1 > F.H)) loi.push(cho + ": mũi tên ra ngoài khung");
  }
}
r.xet = xet; r.thap = thap;
P.effect = goi;

// ---------- không cắt chữ ----------
// Bài nào kiểu cũ «Bảng phấn» hiện đủ chữ thì kiểu mới cũng phải hiện đủ, không được có «…».
const cut = (src, o) => { const m = model(src, o), q = new Set(); m.timing.scenes.forEach((s, i) => s.beats.forEach((b, j) => ve(m, b.start + b.dur - 0.05).texts.forEach((x) => { if (x.s.endsWith("…")) q.add("cảnh " + (i + 1) + " " + x.s); }))); return [...q]; };
let so_bai = 0;
for (const src of [M.SAMPLE_SCRIPT, cfg.kho, cfg.hep, ...cfg.dai.split("\n===\n")]) for (const aspect of KHUNG) for (const subs of [null, []]) {
  const cu = new Set(cut(src, { aspect, subs, theme: "bang" }).map((s) => s.split(" ")[1]));   // cảnh mà kiểu cũ cũng phải cắt thì thôi
  for (const theme of MOI) { so_bai++; const q = cut(src, { aspect, subs, theme }).filter((s) => !cu.has(s.split(" ")[1])); if (q.length) loi.push([theme, aspect, subs ? "có phụ đề" : "", src.split("\n").slice(0, 2).join(" ").slice(0, 60)].join(" · ") + ": cắt chữ " + q.slice(0, 3)); }
}
r.so_bai = so_bai;
// Lát rất nhỏ của vòng tròn vẫn phải vẽ ra.
r.lat_nho = ["A 99,5% | B 0,5%", "A 99,9% | B 0,1%"].map((s) => { const q = cung("[biểu đồ] " + s, "sang"); return [q.length, q[1] > 0]; });
// Nét nhấn ở tên phần nằm đúng chỗ tên phần, kể cả khi {hình} trong lời làm nội dung dời đi.
r.nhan_ten_phan = KHUNG.flatMap((aspect) => MOI.flatMap((theme) => ["gạch chân", "khoanh tròn"].map((fx) => {
  const m = model("## Chia {" + fx + "} thu nhập\n- Một ý\n- Hai ý\nLời đọc thêm một chút {tiền} nữa nhé", { theme, aspect }), f = m.stage[0].fx[0], c = fake(); f.end = f.start + 3;
  let tu = 0; P.effect = (...a) => { tu = c.shapes.length; goi(...a); }; S.renderFrame(c.ctx, m, f.start + 0.8); P.effect = goi;
  const net = c.shapes.slice(tu), chu = c.texts.filter((x) => ["Chia", "thu", "nhập"].includes(x.s) && x.alpha > 0.5), y0 = Math.min(...chu.map((x) => x.y0)), y1 = Math.max(...chu.map((x) => x.y1)), s0 = Math.min(...net.map((x) => x.y0)), s1 = Math.max(...net.map((x) => x.y1));
  const dung = fx === "gạch chân" ? s0 > y1 - 40 && s1 < y1 + 60 : s0 < y0 + 10 && s1 > y1 - 10 && s0 > y0 - 90 && s1 < y1 + 90; return net.length && chu.length === 3 && dung ? null : [theme, aspect, fx, y0, y1, s0, s1].join(" "); }))).filter(Boolean);

// ---------- cột của kiểu Khối màu ----------
// Hình trong cột: sang cảnh cùng phần thì mờ dần chứ không tắt phụt; {hình} thứ hai thay {hình} thứ nhất cũng vậy.
const dam = (m, t) => Math.max(0, ...ve(m, t).shapes.filter((x) => x.op === "stroke" && x.x1 < Look.SIDE && x.y0 > 500).map((x) => x.alpha));
r.hinh_cot_mo_dan = (() => { const m = model("## Phần\n- a\n- {não} b\n[sơ đồ] c -> d", { theme: "khoi" }), s = m.timing.scenes, het = s[0].start + s[0].dur, d = [-0.1, 0.12, 0.24, 0.35].map((x) => dam(m, het + x)); return [d[0] > 0.9, d[1] < d[0] && d[1] > 0.3, d[2] < d[1] && d[2] > 0, d[3] < 0.01]; })();
r.hinh_cot_doi = (() => { const m = model("## Phần\n- a\nMột hai ba {não} bốn năm sáu bảy tám chín mười {tiền} một hai ba bốn năm", { theme: "khoi" }), p = m.look[0].icons; return [p.length, dam(m, p[0].end - 0.4) > 0.9, dam(m, p[0].end - 0.06) < 0.4]; })();
r.hinh_muc_khong_hinh = (() => { const m = model("## Phần\n- {não} a\n- b", { theme: "khoi" }), b = m.timing.scenes[0].beats[2]; return [dam(m, b.start - 0.4) > 0.9, dam(m, b.start + 0.05)]; })();
// Phụ đề dài đứng trong vùng nội dung, không vắt qua cột màu.
r.phu_de = [["khoi", "16:9"], ["sang", "16:9"], ["khoi", "9:16"]].map(([theme, aspect]) => { const chu = "Lời đọc nghe đã thật là thích rồi nên ta nghe thêm một chút nữa cho đủ dài nhé các bạn ơi nghe tiếp đi nào";
  const src = "## Phần\n- a\n" + chu, sc = M.parseScript(src).scenes, tm = M.estimateTiming(sc), m = S.buildModel(sc, { theme, aspect, timing: tm, subs: [{ start: 0, end: 99, text: chu }] });
  const q = ve(m, tm.total - 0.2).texts.filter((x) => x.y0 > m.frame.y + m.frame.h - 10), x0 = Math.min(...q.map((x) => x.x0)), x1 = Math.max(...q.map((x) => x.x1)); return [q.length > 5, x0 >= (theme === "khoi" && aspect === "16:9" ? Look.SIDE : m.frame.x), Math.round((x0 + x1) / 2)]; });
fs.writeFileSync(cfg.out, JSON.stringify({ loi: loi.slice(0, 25), so_loi: loi.length, r }));
"""

MONG_DOI: dict[str, Any] = {
    "giu_nghia": [],
    "tach": ["50%/Thiết yếu/nhà, ăn", "20%/Để dành, trả nợ/", "50%/**Thiết yếu**/nhà", "/Đọc sách/mười trang", "/50% thiết yếu/nhà, ăn"],
    "dung_thu_tu": True,
    "thang_100": [[25, 50, 10]] * 3, "thang_lon_nhat": [50, 100], "mot_phan_tram": True,
    "vong_tron": [3, 3, 2, 0, 0], "kin_vong": True, "sau_mau": [True, True, True],
    "lat_nho": [[2, True], [2, True]], "nhan_ten_phan": [],
    "hinh_cot_mo_dan": [True, True, True, True], "hinh_cot_doi": [2, True, True], "hinh_muc_khong_hinh": [True, 0],
    "phu_de": [[True, True, 1248], [True, True, 960], [True, True, 534]],
}


def chay(js_dir: Path = goc.MOTION_JS) -> dict[str, Any] | None:
    runtime = goc._find_js_runtime()
    if not runtime:
        return None
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_kieu_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        cfg = {"fake": str(ROOT / "tests" / "fake_canvas.js"), "files": [str(js_dir / m) for m in goc.MODULES], "out": str(out), "kho": goc.KHO, "hep": goc.HEP, "dai": DAI}
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay kieu hinh loi: {proc.stderr[-800:]}"
        return json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_kieu_hinh() -> None:
    data = chay()
    if data is None:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    r = data["r"]
    bad = [f"{k}: {r.get(k)} != {want}" for k, want in MONG_DOI.items() if r.get(k) != want]
    assert not bad, "kieu hinh sai:\n" + "\n".join(bad)
    assert not data["loi"], f"{data['so_loi']} loi ve:\n" + "\n".join(data["loi"])
    print(f"[OK] {len(MONG_DOI)} ca rieng; {r['xet']} net nhan (3 kieu x 2 khung x 4 mau): thay ro, mui ten khong de the khac; {r['so_bai']} luot bai dai khong cat chu")


if __name__ == "__main__":
    test_kieu_hinh()
    print("ALL TESTS PASSED")
