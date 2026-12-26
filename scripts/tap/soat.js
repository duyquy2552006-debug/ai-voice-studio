"use strict";
// Máy soát, phần chạy trong trang vẽ: 0,1 giây một lần ghi mọi chữ hiện trên khung và lúc hình đổi nhiều. Luật nằm ở soat.py.
// Trả kết quả từng khúc KHUC khung: video dài mà chạy một mạch thì quá giờ chờ của 1 lệnh gửi trình duyệt.
async function* soatTap(B, NGUONG_DOI, KHUC) {
  const phongNen = ["san", "vanPhong", "pho", "phongNgu"], khung = [], doi = [], cu = {};   // chữ trên phông nền (biển hiệu) là trang trí, bỏ qua
  let nen = 0, laPhuDe = false, ghi = [];
  for (const ten of phongNen) { cu[ten] = window[ten]; window[ten] = (...a) => { nen++; try { return cu[ten](...a); } finally { nen--; } }; }
  cu.phuDe = window.phuDe;
  window.phuDe = (t) => { laPhuDe = true; try { cu.phuDe(t); } finally { laPhuDe = false; } };
  // Độ tương phản giữa màu chữ và nền ngay dưới nó (1 = chìm hẳn, 21 = đen trên trắng), lấy mức giữa của các điểm đo.
  const sang = (r, v, b) => { const [x, y, z] = [r, v, b].map((c) => (c /= 255) <= .03928 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4)); return .2126 * x + .7152 * y + .0722 * z; };
  /* 3 hàng điểm ở trên, giữa, dưới ô chữ: 1 hàng có thể lọt đúng chỗ trống của dấu «?». */
  function doc3(o) {
    const x = Math.max(0, o[0]), rong = Math.min(W, o[2]) - x, y = [.3, .5, .7].map((k) => Math.round(o[1] + (o[3] - o[1]) * k)).filter((v) => v >= 0 && v < H), ra = [];
    if (rong > 0) for (const v of y) ra.push(ctx.getImageData(x, v, rong, 1).data);
    const d = new Uint8ClampedArray(ra.length * rong * 4 || 0);
    ra.forEach((h, i) => d.set(h, i * rong * 4));
    return d;
  }
  const mauChu = (f) => {   // [đỏ, lục, lam, độ đậm]; màu loang (gradient) thì null
    const h = /^#([\da-f]{2})([\da-f]{2})([\da-f]{2})$/i.exec(f), r = /^rgba\((\d+), (\d+), (\d+), ([\d.]+)\)$/.exec(f);
    return h ? [...h.slice(1).map((c) => parseInt(c, 16)), 1] : r ? r.slice(1).map(Number) : null;
  };
  const lech = (a, b, i) => Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]);
  function noi(mau, ro, d) {
    if (!mau) return 21;
    const k = [];
    for (let i = 0; i < d.length; i += 4) {
      const n = sang(d[i], d[i + 1], d[i + 2]), chu = sang(...[0, 1, 2].map((j) => mau[j] * ro + d[i + j] * (1 - ro)));
      k.push((Math.max(chu, n) + .05) / (Math.min(chu, n) + .05));
    }
    return k.sort((a, b) => a - b)[k.length >> 1];
  }
  /* Chữ vẽ xong rồi bị hình khác che, hoặc nằm ngoài vùng cắt: người xem không thấy thì không soát. */
  function conThay(c) {
    if (!c.hang) return true;
    const { truoc, sau } = c.hang, cuoi = doc3(c.o);
    let muc = 0, con = 0;
    for (let i = 0; i < sau.length; i += 4) if (lech(truoc, sau, i) > 12) { muc++; if (lech(cuoi, sau, i) <= 60) con++; }
    return muc ? con >= muc / 2 : c.noi < 2;   // không thấy mực: cùng màu nền thì giữ để báo «chìm», còn lại là bị cắt
  }
  const goc = ctx.fillText;
  ctx.fillText = function (s, x, y) {
    if (nen || !String(s).trim()) return goc.call(this, s, x, y);
    const m = this.getTransform(), co = parseFloat(/([\d.]+)px/.exec(this.font)[1]), w = this.measureText(s).width;
    const x0 = x - (this.textAlign === "center" ? w / 2 : this.textAlign === "right" ? w : 0);
    const goc4 = [[x0, y - co * .75], [x0 + w, y - co * .75], [x0, y + co * .2], [x0 + w, y + co * .2]].map(([a, b]) => [m.a * a + m.c * b + m.e, m.b * a + m.d * b + m.f]);
    const X = goc4.map((p) => p[0]), Y = goc4.map((p) => p[1]), mau = mauChu(this.fillStyle), ro = this.globalAlpha * (mau ? mau[3] : 1);
    const o = [Math.min(...X), Math.min(...Y), Math.max(...X), Math.max(...Y)].map(Math.round), c = { s: String(s), co: co * Math.hypot(m.b, m.d), ro, o, pd: laPhuDe, noi: 21 };
    const truoc = laPhuDe ? [] : doc3(o);
    goc.call(this, s, x, y);
    if (truoc.length) { c.noi = noi(mau, ro, truoc); c.hang = { truoc, sau: doc3(o) }; }
    ghi.push(c);
  };
  // So với khung mốc: đổi quá NGUONG_DOI số điểm thì tính là «hình đã khác», lấy khung đó làm mốc mới. Không tính vùng phụ đề (dưới 1400).
  const n = new OffscreenCanvas(54, 70), nx = n.getContext("2d", { willReadFrequently: true });
  let moc = null;
  for (let i = 0; i * B < DU.dai; i++) {
    const t = Math.round(i * B * 100) / 100;
    ghi = [];
    await choKhung(t);
    render(t);
    khung.push({ t, chu: ghi.filter(conThay).map(({ hang, ...c }) => c), mat: matTai(t) });
    nx.drawImage(cv, 0, 0, W, 1400, 0, 0, 54, 70);
    const d = nx.getImageData(0, 0, 54, 70).data;
    let khac = 0;
    if (moc) for (let j = 0; j < d.length; j += 4) khac += Math.abs(d[j] - moc[j]) + Math.abs(d[j + 1] - moc[j + 1]) + Math.abs(d[j + 2] - moc[j + 2]) > 60 ? 1 : 0;
    if (!moc || khac > NGUONG_DOI * 54 * 70) { doi.push(t); moc = d; }
    if ((i + 1) % KHUC === 0) yield JSON.stringify({ khung: khung.splice(0), doi: doi.splice(0) });
  }
  delete ctx.fillText;
  for (const ten in cu) window[ten] = cu[ten];
  yield JSON.stringify({ khung, doi });
}
