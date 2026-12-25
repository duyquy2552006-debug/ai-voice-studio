"use strict";
// Bộ vẽ dùng chung cho mọi tập: người, vịt, bong bóng, phông nền, và giờ đọc từng câu / từng chữ.
// Khung 1080x1920, chân nhân vật ở (x, y), cao khoảng 300 đơn vị × s. Cảnh riêng của tập nằm ở workspace_data/tap/<tên>/canh.js.
let g = null, DU = null, BANG = {};
const T = (k) => BANG[k].tu, E = (k) => BANG[k].den;
const sachTu = (s) => s.toLowerCase().normalize("NFC").replace(/[^\p{L}\p{N}]/gu, "");
function Wd(k, cum) {   // giây tuyệt đối lúc đọc tới cụm từ
  const c = cum.split(" ").map(sachTu), d = BANG[k].chu, i = d.findIndex((_, j) => c.every((x, n) => d[j + n] && sachTu(d[j + n][0]) === x));
  if (i < 0) throw new Error("Không thấy «" + cum + "» trong " + k + ": " + BANG[k].loi);
  return d[i][1];
}
const INK = "#2b2440", DA = ["#ffd9b8", "#f3c199", "#e2a878", "#ffe3cb"], AO = ["#6fa8c9", "#7fbf95", "#b08fcf", "#e08f78", "#8d99ae", "#d98cb0"], VANG = "#ffc42e", TOC = ["#2b2440", "#5a3b2e", "#3d3d4f", "#7a4a2c"];
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), lerp = (a, b, p) => a + (b - a) * p, pr = (t, a, d) => clamp((t - a) / d);
const io = (p) => (p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2), ra = (p) => 1 - Math.pow(1 - p, 3), nay = (p) => (p <= 0 ? 0 : 1 + 2.7 * Math.pow(p - 1, 3) + 1.7 * Math.pow(p - 1, 2)), S = Math.sin;
const rng = (s) => () => { s = (s + 0x6d2b79f5) >>> 0; let t = Math.imul(s ^ (s >>> 15), s | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
function trong(f) { g.save(); f(); g.restore(); }
function o(x, y, w, h, r, c, vien = 0, mv = INK) { g.beginPath(); g.roundRect(x, y, w, h, r); if (c) { g.fillStyle = c; g.fill(); } if (vien) { g.lineWidth = vien; g.strokeStyle = mv; g.stroke(); } }
function tron(x, y, r, c, ry = r, vien = 0, mv = INK) { g.beginPath(); g.ellipse(x, y, Math.max(0, r), Math.max(0, ry), 0, 0, 7); if (c) { g.fillStyle = c; g.fill(); } if (vien) { g.lineWidth = vien; g.strokeStyle = mv; g.stroke(); } }
function net(p, w, c = INK) { g.beginPath(); p.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.lineWidth = w; g.strokeStyle = c; g.lineCap = g.lineJoin = "round"; g.stroke(); }
function chu(s, x, y, co, c = INK, canh = "center", nang = 800) { g.font = `${nang} ${co}px BVN`; g.textAlign = canh; g.textBaseline = "alphabetic"; g.fillStyle = c; g.fillText(s, x, y); return g.measureText(s).width; }
function chuVien(s, x, y, co, c, v = "#fff", d = 14) { g.font = `800 ${co}px BVN`; g.textAlign = "center"; g.lineJoin = "round"; g.lineWidth = d; g.strokeStyle = v; g.strokeText(s, x, y); g.fillStyle = c; g.fillText(s, x, y); }
function phong(x, y, k, f) { if (k <= 0) return; trong(() => { g.translate(x, y); g.scale(k, k); f(); }); }
function cam(cx, cy, z, f, tx = 540, ty = 840) { trong(() => { g.translate(tx, ty); g.scale(z, z); g.translate(-cx, -cy); f(); }); }

function vit(x, y, s, t, vay = 0) {   // vịt ngồi, đáy ở (x, y)
  phong(x, y, s, () => {
    tron(0, -34, 58, "#fffdf4", 36, 5); g.beginPath(); g.moveTo(-50, -48); g.lineTo(-84, -74); g.lineTo(-60, -22); g.fillStyle = "#fffdf4"; g.fill(); net([[-50, -52], [-84, -74], [-60, -20]], 5);
    trong(() => { g.translate(-12, -46); g.rotate(-vay * (1 + .5 * S(t * 26))); tron(-14, 8, 30, "#e9e2cc", 17, 4); });
    tron(44, -88, 30, "#fffdf4", 30, 5); g.fillStyle = "#fffdf4"; g.fillRect(18, -72, 36, 26);
    const ha = vay > .1 ? 6 + 5 * S(t * 26) : 0; o(66, -92 - ha / 2, 34, 10, 5, "#ff9a2e", 3); o(66, -82 + ha / 2, 28, 8, 4, "#f07f12", 3);
    tron(52, -96, 5, INK);
  });
}
function mu(loai, t, vay) {   // gốc ở đỉnh đầu
  if (loai === "vit") vit(0, 14, .92, t, vay);
  else if (loai === "non") { g.beginPath(); g.moveTo(-84, 26); g.quadraticCurveTo(0, -84, 84, 26); g.closePath(); g.fillStyle = "#f0dfae"; g.fill(); g.lineWidth = 5; g.strokeStyle = "#b39a5c"; g.stroke(); }
  else if (loai === "luoi") { g.beginPath(); g.arc(0, 26, 58, Math.PI, 0); g.fillStyle = "#e2604a"; g.fill(); o(20, 14, 66, 14, 7, "#b8452f"); }
  else if (loai === "len") { g.beginPath(); g.arc(0, 24, 60, Math.PI, 0); g.fillStyle = "#5d7fb8"; g.fill(); o(-64, 12, 128, 24, 12, "#46659a"); tron(0, -38, 15, "#f4f1ea"); }
}
function toc(k, m) {
  g.fillStyle = m;
  if (k === 0) { g.beginPath(); g.arc(0, -8, 65, Math.PI * 1.02, -.06); g.quadraticCurveTo(20, -42, -8, -30); g.quadraticCurveTo(-40, -22, -64, -4); g.fill(); }
  else if (k === 1) { g.beginPath(); g.arc(0, -6, 66, Math.PI * .92, Math.PI * .08); g.quadraticCurveTo(52, -34, 0, -34); g.quadraticCurveTo(-52, -34, -62, 14); g.fill(); o(-70, -8, 22, 74, 11, m); o(48, -8, 22, 74, 11, m); }
  else if (k === 2) { for (let i = -2; i < 3; i++) tron(i * 25, -46 - (2 - Math.abs(i)) * 7, 25, m); }
  else if (k === 3) { g.beginPath(); g.arc(0, -8, 65, Math.PI, 0); g.quadraticCurveTo(0, -38, -65, -8); g.fill(); tron(0, -76, 23, m); }
  else if (k === 4) { g.beginPath(); for (let i = -3; i < 4; i++) { g.moveTo(i * 17 - 13, -36); g.lineTo(i * 19, -88 + Math.abs(i) * 9); g.lineTo(i * 17 + 13, -36); } g.fill(); g.beginPath(); g.arc(0, -8, 63, Math.PI * 1.08, -.25); g.fill(); }
  else if (k === 5) { trong(() => { g.beginPath(); g.arc(0, -4, 64, Math.PI, 0); g.quadraticCurveTo(0, -30, -64, -4); g.fill(); net([[-14, -62], [-40, -56]], 5, "#fff5"); }); }   // tóc xẹp
}
/* Người. mat: mo|to|nham|nua|cuoi · mieng: cuoi|ngang|run|o|to|meu|huyt · tay [trái, phải]: xuong|vay|gai|om|cao|mong|cam|che */
function nguoi(p, t = 0) {
  const { x, y, s = 1, ao = AO[0], da = DA[0], toc: kt = 0, mt = TOC[0], nhin = [0, 0], mat = "mo", mieng = "cuoi", ho = 0, tay = ["xuong", "xuong"], nghieng = 0, chan = "dung", ph = 0, mu: m = "", kieu = "", vay = 0, kinh = false, mo = 1, dau = 0, lat = 1, bong = true } = p;
  trong(() => {
    g.globalAlpha *= mo; g.translate(x, y); g.scale(s * lat, s);
    if (bong) tron(0, 2, 72, "rgba(43,36,64,.14)", 13);
    const tho = S(t * 2.4 + ph) * 3, di = chan === "di" ? S(t * 9 + ph) : 0;
    if (nghieng) { g.translate(0, -90 * Math.abs(S(nghieng)) * .3); g.rotate(nghieng); }
    if (chan !== "ngoi") for (const k of [-1, 1]) { net([[k * 24, -66], [k * 24 + di * k * 26, -8]], 24, "#4a4568"); o(k * 24 + di * k * 26 - 16, -14, 38, 18, 9, INK); }
    g.translate(0, tho - Math.abs(di) * 8);
    const vaiY = -158, canh = (k, kieuTay) => {
      const X = k * 52; let q = [[X, vaiY], [X + k * 18, -112], [X + k * 14, -74]];
      if (kieuTay === "vay") { const a = S(t * 11 + ph) * 20; q = [[X, vaiY], [X + k * 44, -190], [X + k * 50 + a, -262]]; }
      else if (kieuTay === "gai") { const a = S(t * 16 + ph) * 6; q = [[X, vaiY], [X + k * 50, -200], [X + k * 6 + a, -276]]; }
      else if (kieuTay === "cao") q = [[X, vaiY], [X + k * 14, -230], [X + k * 12, -312]];
      else if (kieuTay === "om") q = [[X, vaiY], [X + k * 46, -196], [k * 58, -236]];
      else if (kieuTay === "che") q = [[X, vaiY], [X + k * 34, -190], [k * 26, -222]];
      else if (kieuTay === "mong") q = [[X, vaiY], [X + k * 34, -110], [k * 34, -66]];
      else if (kieuTay === "cam") q = [[X, vaiY], [X + k * 20, -112], [X - k * 16, -124]];
      net(q, 27, dam(ao)); tron(q[2][0], q[2][1], 16, da);
    };
    const truoc = ["che", "cam", "gai"];
    [-1, 1].forEach((k, i) => { if (!truoc.includes(tay[i])) canh(k, tay[i]); });
    o(-56, -186, 112, 134, 42, ao);
    if (kieu === "trai") { g.setLineDash([9, 8]); net([[-40, -170], [-40, -66]], 4, "#a87400"); net([[40, -170], [40, -66]], 4, "#a87400"); net([[-42, -64], [42, -64]], 4, "#a87400"); g.setLineDash([]); trong(() => { g.translate(6, -168); g.rotate(.12 + S(t * 3) * .05); o(-17, 0, 34, 42, 4, "#fff", 3); net([[-9, 13], [9, 13]], 3, "#999"); net([[-9, 22], [9, 22]], 3, "#999"); chu("M", 0, 38, 14, "#e2512f"); }); }
    if (kieu === "casi") { o(-40, -160, 80, 80, 14, "#fff2a8", 3); tron(0, -128, 27, "#6b3f2a", 26); tron(0, -118, 18, "#ffd9b8", 20); tron(-7, -120, 6, INK); tron(7, -120, 6, INK); net([[-1, -120], [1, -120]], 3); net([[-7, -107], [0, -104], [7, -107]], 3, "#c0392b"); [[-31, -148], [31, -92], [30, -150]].forEach(([a, b]) => { net([[a - 5, b], [a + 5, b]], 3, "#ff5fa2"); net([[a, b - 5], [a, b + 5]], 3, "#ff5fa2"); }); }
    if (kieu === "va") { trong(() => { g.translate(30, -62); o(-16, -8, 34, 26, 4, "#ff8fa8", 3); }); }
    g.translate(0, -236); g.rotate(dau + S(t * 1.7 + ph) * .025);
    tron(-62, 6, 11, da); tron(62, 6, 11, da); tron(0, 0, 63, da, 60);
    if (ho > 0) trong(() => { g.globalAlpha *= ho; tron(-37, 20, 17, "#ff6f61", 12); tron(37, 20, 17, "#ff6f61", 12); if (ho > .8) for (const k of [-1, 1]) for (const d of [-6, 1, 8]) net([[k * 37 + d, 15], [k * 37 + d - 4, 25]], 2.5, "#d8443a"); });
    const [nx, ny] = nhin, chop = mat === "mo" && (t + ph * 1.7) % 3.7 < .12;
    for (const k of [-1, 1]) {
      const ex = k * 23 + nx * 5, ey = 2 + ny * 5;
      if (mat === "to") { tron(ex, ey, 17, "#fff", 19, 3); tron(ex + nx * 6, ey + ny * 6, 6, INK); }
      else if (mat === "nham" || chop) net([[ex - 10, ey], [ex, ey + 4], [ex + 10, ey]], 5);
      else if (mat === "cuoi") net([[ex - 11, ey + 3], [ex, ey - 7], [ex + 11, ey + 3]], 6);
      else if (mat === "nua") { tron(ex, ey, 14, "#fff", 13, 3); g.fillStyle = da; g.fillRect(ex - 17, ey - 18, 34, 16); net([[ex - 14, ey - 2], [ex + 14, ey - 2]], 4); tron(ex + nx * 5, ey + 4, 5.5, INK); }
      else { tron(ex + nx * 4, ey + ny * 3, 7.5, INK, 9.5); tron(ex + nx * 4 + 2.5, ey + ny * 3 - 3, 2.6, "#fff"); }
      if (mat === "to") net([[ex - 12, ey - 30], [ex + 10, ey - 32 - k * -4]], 5);
    }
    if (kinh) for (const k of [-1, 1]) tron(k * 23 + nx * 4, 3, 20, null, 19, 4); if (kinh) net([[-4 + nx * 4, 2], [4 + nx * 4, 2]], 4);
    const mx = nx * 5;
    if (mieng === "cuoi") net([[mx - 13, 27], [mx - 5, 33], [mx + 5, 33], [mx + 13, 27]], 5);
    else if (mieng === "ngang") net([[mx - 11, 31], [mx + 11, 31]], 5);
    else if (mieng === "run") { const a = S(t * 24) * 1.5; net([[mx - 17, 31 + a], [mx - 9, 26 - a], [mx, 32 + a], [mx + 9, 26 - a], [mx + 17, 31 + a]], 5); }
    else if (mieng === "o") tron(mx, 32, 9, INK, 12);
    else if (mieng === "to") { g.beginPath(); g.moveTo(mx - 20, 23); g.quadraticCurveTo(mx, 27, mx + 20, 23); g.quadraticCurveTo(mx + 12, 48, mx, 48); g.quadraticCurveTo(mx - 12, 48, mx - 20, 23); g.fillStyle = "#7c2230"; g.fill(); tron(mx, 43, 8, "#ff7f8e", 5); }
    else if (mieng === "meu") net([[mx - 12, 35], [mx, 28], [mx + 12, 35]], 5);
    else if (mieng === "huyt") tron(mx + 4, 31, 6, INK, 6);
    if (kt >= 0) toc(kt, mt); if (m) trong(() => { g.translate(0, -56); mu(m, t, vay); });
    g.rotate(-dau); g.translate(0, 236); [-1, 1].forEach((k, i) => { if (truoc.includes(tay[i])) canh(k, tay[i]); });
  });
}
function dam(c, k = .84) { const n = parseInt(c.slice(1), 16); return "rgb(" + [n >> 16, (n >> 8) & 255, n & 255].map((v) => Math.round(v * k)).join() + ")"; }
const BAN = { ao: VANG, da: DA[0], toc: 0, mt: TOC[0] }, ONGVIT = { ao: AO[1], da: DA[1], toc: 0, mt: TOC[1], mu: "vit" }, CASI = { ao: "#ff8fb8", da: DA[3], toc: 3, mt: TOC[3], kieu: "casi" };

function bong(x, y, w, h, k, dx, dy, f, nen = "#fff") {   // bong bóng suy nghĩ, tâm (x, y), chấm nối tới đầu (dx, dy)
  if (k <= 0) return;
  trong(() => { g.globalAlpha *= clamp(k * 2); [.3, .55, .78].forEach((q, i) => tron(lerp(dx, x, q), lerp(dy, y + h * .3, q), 9 + i * 7, nen, 9 + i * 7, 5)); });
  phong(x, y, k, () => { o(-w / 2, -h / 2, w, h, Math.min(w, h) * .32, nen, 6); f(); });
}
function thoai(x, y, w, h, k, s, co = 40, duoi = 0, nen = "#fff") { if (k > 0) phong(x, y, k, () => { g.beginPath(); g.moveTo(duoi - 20, h / 2 - 6); g.lineTo(duoi, h / 2 + 42); g.lineTo(duoi + 26, h / 2 - 6); g.closePath(); g.fillStyle = nen; g.fill(); g.lineWidth = 6; g.strokeStyle = INK; g.stroke(); o(-w / 2, -h / 2, w, h, 30, nen, 6); g.fillStyle = nen; g.fillRect(duoi - 15, h / 2 - 8, 36, 10); s.split("|").forEach((d, i, a) => chu(d, 0, (i - (a.length - 1) / 2) * co * 1.2 + co * .36, co)); }); }

// ---------- phông nền (chân đất ở y = 1250) ----------
function san(t) {
  o(-900, -900, 2900, 2300, 0, "#bfe6f2"); tron(880, 200, 90, "#ffe28a"); [[150, 230, 1], [620, 150, .8], [980, 420, .7]].forEach(([x, y, s], i) => phong(x + S(t * .2 + i) * 30, y, s, () => { tron(-60, 0, 50, "#fff"); tron(0, -20, 66, "#fff"); tron(66, 0, 48, "#fff"); }));
  o(-260, 420, 1600, 560, 0, "#f7dfa6"); o(-300, 380, 1680, 56, 10, "#cf6f52"); for (let i = 0; i < 9; i++) for (let j = 0; j < 2; j++) o(-200 + i * 175, 490 + j * 220, 110, 140, 10, "#8fc7da", 7, "#fff"); o(455, 400, 170, 60, 8, "#fff", 5); chu("TRƯỜNG", 540, 443, 32, "#c04f35");
  o(-900, 960, 2900, 1700, 0, "#e9c892"); o(-900, 960, 2900, 26, 0, "#d3ac70");
  [[-90, 1000], [1160, 1010]].forEach(([x, y]) => { o(x - 22, y - 300, 44, 310, 12, "#8a5a3c"); tron(x, y - 400, 170, "#6fb36a"); tron(x - 100, y - 330, 110, "#63a65f"); tron(x + 100, y - 330, 110, "#7cc077"); });
}
function vanPhong(t) {
  o(-900, -900, 2900, 2300, 0, "#f5ead9"); [90, 420, 750].forEach((x) => { o(x, 330, 240, 280, 14, "#bfe3ee", 10, "#fff"); net([[x + 120, 330], [x + 120, 610]], 8, "#fff"); tron(x + 60 + S(t * .15 + x) * 20, 430, 30, "#ffffffbb", 18); });
  tron(960, 250, 48, "#fff", 48, 8); net([[960, 250], [960, 218]], 6); net([[960, 250], [980, 262]], 6);
  o(-900, 960, 2900, 1700, 0, "#d9c4a5"); o(-900, 950, 2900, 22, 0, "#b99e78"); o(-10, 760, 70, 200, 10, "#c97f5b"); [[-30, 700], [25, 660], [80, 705]].forEach(([x, y]) => tron(x, y, 48, "#6fb36a", 70));
}
function pho(t) {
  o(-900, -900, 2900, 2300, 0, "#ffe6cc"); [["#e9a18a", "PHỞ"], ["#94bfc9", "TẠP HÓA"], ["#d9c07a", "CÀ PHÊ"], ["#b6a0d0", "SỬA XE"], ["#8fc09b", "MAY ĐỒ"]].forEach(([c, s], i) => { const x = -330 + i * 350, h = 520 + (i % 2) * 90; o(x, 960 - h, 336, h, 8, c); o(x + 40, 1000 - h, 100, 110, 8, "#fff7", 6, "#fff"); o(x + 190, 1000 - h, 100, 110, 8, "#fff7", 6, "#fff"); o(x + 24, 690, 288, 74, 12, "#fff"); chu(s, x + 168, 743, 44); o(x + 40, 790, 256, 170, 6, "#5b4a55"); for (let j = 0; j < 6; j++) o(x + 14 + j * 52, 764, 52, 34, 4, j % 2 ? "#fff" : "#e2604a"); });
  o(-900, 960, 2900, 330, 0, "#d8cfc4"); o(-900, 1290, 2900, 1400, 0, "#8b8794"); for (let i = -4; i < 9; i++) o(i * 240, 1560, 130, 18, 9, "#f4efe4");
}
function phongNgu(t) {
  o(-900, -900, 2900, 2400, 0, "#2c2a55"); o(620, 300, 330, 380, 20, "#191a3f", 14, "#4c4a82"); tron(840, 410, 52, "#ffeeb0"); tron(818, 398, 46, "#191a3f"); for (let i = 0; i < 9; i++) tron(660 + (i * 97) % 260, 340 + (i * 61) % 310, 3 + S(t * 3 + i) * 1.5, "#fff");
  net([[785, 300], [785, 680]], 10, "#4c4a82"); o(-900, 1210, 2900, 1500, 0, "#23214a"); tron(560, 1345, 400, "#4a4590", 74); tron(560, 1345, 330, "#5a54a6", 54); [[820, 1330], [890, 1340]].forEach(([x, y]) => tron(x, y, 26, "#e08f78", 14));
}
function giuong(x, y, s, t, p = {}) {   // giường ngang, người nằm đầu bên trái
  phong(x, y, s, () => {
    o(-430, -190, 40, 300, 14, "#8a5a3c"); o(-410, 0, 830, 110, 24, "#a66d49"); o(-400, -50, 810, 70, 30, "#f4efe4"); o(-390, -110, 220, 90, 40, "#fff", 5);
    const { chum = 0, mat = "to", mieng = "run", ho = 0, ao = VANG, mu: m = "", vay = 0, kt = 0, da = DA[0], nhin = [.2, -.8] } = p;
    trong(() => { g.translate(-265, -120); g.rotate(-.18); g.translate(0, 236); nguoi({ x: 0, y: 0, ao, da, toc: kt, mat, mieng, ho, nhin, mu: m, vay, chan: "ngoi", bong: false }, t); });
    g.beginPath(); g.moveTo(-190, -8); g.quadraticCurveTo(-190, -130 + S(t * 2) * 5, -60, -128); g.quadraticCurveTo(200, -150, 400, -70); g.lineTo(412, 30); g.lineTo(-200, 30); g.closePath(); g.fillStyle = "#6a74c9"; g.fill(); g.lineWidth = 6; g.strokeStyle = "#4e57a6"; g.stroke();
    if (chum > 0) trong(() => { g.translate(-270, lerp(-460, -190, chum)); g.rotate(S(t * 9) * .04); o(-120, -62, 240, 130, 50, "#fff", 6); });
  });
}
