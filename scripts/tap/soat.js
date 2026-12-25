"use strict";
// Máy soát, phần chạy trong trang vẽ: 0,1 giây một lần ghi mọi chữ hiện trên khung và lúc hình đổi nhiều. Luật nằm ở soat.py.
function soatTap(B, NGUONG_DOI) {
  const phongNen = ["san", "vanPhong", "pho", "phongNgu"], khung = [], doi = [], cu = {};   // chữ trên phông nền (biển hiệu) là trang trí, bỏ qua
  let nen = 0, laPhuDe = false, ghi = [];
  for (const ten of phongNen) { cu[ten] = window[ten]; window[ten] = (...a) => { nen++; try { return cu[ten](...a); } finally { nen--; } }; }
  cu.phuDe = window.phuDe;
  window.phuDe = (t) => { laPhuDe = true; try { cu.phuDe(t); } finally { laPhuDe = false; } };
  // Độ tương phản giữa màu chữ và nền ngay dưới nó (1 = chìm hẳn, 21 = đen trên trắng), đo trên 1 hàng điểm giữa chữ.
  const sang = (r, v, b) => { const [x, y, z] = [r, v, b].map((c) => (c /= 255) <= .03928 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4)); return .2126 * x + .7152 * y + .0722 * z; };
  function noi(o) {
    const mau = /^#([\da-f]{2})([\da-f]{2})([\da-f]{2})$/i.exec(ctx.fillStyle), x0 = Math.max(0, o[0]), rong = Math.min(W, o[2]) - x0, y = Math.round(o[1] * .4 + o[3] * .6);
    if (!mau || rong < 1 || y < 0 || y >= H) return 21;
    const chu = sang(...mau.slice(1).map((c) => parseInt(c, 16))), d = ctx.getImageData(x0, y, rong, 1).data, k = [];
    for (let i = 0; i < d.length; i += 4) { const n = sang(d[i], d[i + 1], d[i + 2]); k.push((Math.max(chu, n) + .05) / (Math.min(chu, n) + .05)); }
    return k.sort((a, b) => a - b)[k.length >> 1];
  }
  const goc = ctx.fillText;
  ctx.fillText = function (s, x, y) {
    if (!nen && String(s).trim()) {
      const m = this.getTransform(), co = parseFloat(/([\d.]+)px/.exec(this.font)[1]), w = this.measureText(s).width;
      const x0 = x - (this.textAlign === "center" ? w / 2 : this.textAlign === "right" ? w : 0);
      const goc4 = [[x0, y - co * .75], [x0 + w, y - co * .75], [x0, y + co * .2], [x0 + w, y + co * .2]].map(([a, b]) => [m.a * a + m.c * b + m.e, m.b * a + m.d * b + m.f]);
      const X = goc4.map((p) => p[0]), Y = goc4.map((p) => p[1]);
      const o = [Math.min(...X), Math.min(...Y), Math.max(...X), Math.max(...Y)].map(Math.round);
      ghi.push({ s: String(s), co: co * Math.hypot(m.b, m.d), ro: this.globalAlpha, o, pd: laPhuDe, noi: laPhuDe ? 21 : noi(o) });
    }
    return goc.call(this, s, x, y);
  };
  // So với khung mốc: đổi quá NGUONG_DOI số điểm thì tính là «hình đã khác», lấy khung đó làm mốc mới. Không tính vùng phụ đề (dưới 1400).
  const n = new OffscreenCanvas(54, 70), nx = n.getContext("2d", { willReadFrequently: true });
  let moc = null;
  for (let i = 0; i * B < DU.dai; i++) {
    const t = Math.round(i * B * 100) / 100;
    ghi = [];
    render(t);
    khung.push({ t, chu: ghi });
    nx.drawImage(cv, 0, 0, W, 1400, 0, 0, 54, 70);
    const d = nx.getImageData(0, 0, 54, 70).data;
    let khac = 0;
    if (moc) for (let j = 0; j < d.length; j += 4) khac += Math.abs(d[j] - moc[j]) + Math.abs(d[j + 1] - moc[j + 1]) + Math.abs(d[j + 2] - moc[j + 2]) > 60 ? 1 : 0;
    if (!moc || khac > NGUONG_DOI * 54 * 70) { doi.push(t); moc = d; }
  }
  delete ctx.fillText;
  for (const ten in cu) window[ten] = cu[ten];
  return JSON.stringify({ khung, doi });
}
