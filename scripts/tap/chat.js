"use strict";
// Khung chat điện thoại, dùng chung cho mọi tập có cảnh nhắn tin. Gọi trong canh.js: khungChat(t, CHAT, { hien: 0–1 }).
// CHAT = { ten: "" (để trống = thanh xám), mau: màu ảnh đại diện, ngay: "04/02/2022", tin: [{ s, toi: true nếu của người cầm máy, tu: giây hiện }],
//          go: [[từ giây, tới giây, "chữ"], [từ, tới, "chữ", "xoa"]], cham: [[từ, tới]] (ba dấu chấm bên kia đang gõ), chu_cham: "đang gõ…" (chữ cạnh ba dấu chấm, bỏ được) }
// Chữ gõ, chữ xóa neo theo giọng: dùng Wd("K4", "Ê"), T("K4"), E("K4") cho các mốc giây.
const CHAT_MAU = { nen: "#f4f6fb", dau: "#ffffff", vien: "#dfe4ee", mo: "#5f6780", chu: "#23263a", kia: "#dde3f0", toi: "#2f6fe0", o: "#c3cbdd" };

function chuDangGo(t, go) {   // chữ trong ô gõ ở giây t
  let s = "";
  for (const [a, b, chu, cach] of go) {
    if (t < a) break;
    const n = Math.floor(clamp((t - a) / (b - a)) * chu.length + 1e-6);
    s = cach === "xoa" ? chu.slice(0, chu.length - n) : chu.slice(0, n);
  }
  return s;
}

function khungChat(t, c, { x = 90, y = 110, rong = 900, cao = 560, hien = 1 } = {}) {
  if (hien <= 0) return;
  const M = CHAT_MAU, dang = (t % 1.06) < .6, d = chuDangGo(t, c.go || []);
  trong(() => {
    g.globalAlpha = clamp(hien * 1.6);
    g.translate(x + rong / 2, y + cao / 2 + 40 * (1 - ra(clamp(hien)))); g.scale(.94 + .06 * hien, .94 + .06 * hien); g.translate(-rong / 2, -cao / 2);
    trong(() => { g.shadowColor = "rgba(8,10,30,.45)"; g.shadowBlur = 50; g.shadowOffsetY = 18; o(0, 0, rong, cao, 44, M.nen); });
    g.save(); g.beginPath(); g.roundRect(0, 0, rong, cao, 44); g.clip();   // tin cũ trôi lên thì khuất sau thanh tên
    // tin nhắn xếp từ dưới lên, ngay trên ô gõ
    let day = cao - 148;
    if ((c.cham || []).some(([a, b]) => t >= a && t < b)) {
      o(34, day - 100, 170, 100, 44, M.kia);
      [0, 1, 2].forEach((i) => tron(79 + i * 40, day - 50 - 7 * Math.max(0, Math.sin(t * 7 - i * .9)), 11, "#7c859c"));
      if (c.chu_cham) chu(c.chu_cham, 226, day - 33, 48, M.mo, "left", 600);
      day -= 118;
    }
    for (const m of (c.tin || []).filter((m) => t >= (m.tu ?? -1)).reverse()) {
      g.font = "600 56px BVN";
      const w = g.measureText(m.s).width + 72, vao = m.tu == null ? 1 : nay(clamp((t - m.tu) / .3)), x0 = m.toi ? rong - 34 - w : 34;
      phong(m.toi ? rong - 34 : 34, day, vao, () => { o(m.toi ? -w : 0, -100, w, 100, 44, m.toi ? M.toi : M.kia); chu(m.s, (m.toi ? -w : 0) + 36, -31, 56, m.toi ? "#fff" : M.chu, "left", 600); });
      day -= 118;
    }
    if (c.ngay && day > 140) chu(c.ngay, rong / 2, day - 16, 44, M.mo, "center", 600);
    o(0, 0, rong, 104, 0, M.dau); o(0, 102, rong, 3, 0, M.vien);
    tron(70, 52, 33, c.mau || "#b9c2d6");
    if (c.ten) chu(c.ten, 124, 68, 48, M.chu, "left"); else o(124, 39, 210, 26, 13, "#d5dae6");
    g.restore();
    // ô gõ
    o(28, cao - 126, rong - 56, 100, 50, "#ffffff", 3, M.o);
    if (d) chu(d, 66, cao - 56, 56, M.chu, "left", 600);
    g.font = "600 56px BVN";
    if (dang || d) o(68 + (d ? g.measureText(d).width + 4 : 0), cao - 106, 5, 60, 2, M.toi);
  });
}
