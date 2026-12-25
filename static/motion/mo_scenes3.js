/* MotionScenes (phần 3) — vẽ các mẫu cảnh của kho đồ họa: hình lớn, dòng thời gian, vòng lặp, kim tự tháp. Cú pháp ở mo_types2.js. */
(function (global) {
  "use strict";

  const Draw = global.MotionDraw;
  const Pics = global.MotionPics;
  const { PAINT, kit } = global.MotionScenes;
  const { ease, progress, lerp } = global.MotionCore;
  const { RING, LAYERS } = global.MotionTypes2;

  // Cỡ chữ chung: nhỏ nhất vừa mọi đoạn.
  function same(ctx, texts, o) { return { ...o, size: Math.min(...texts.map((s) => Draw.layout(ctx, s, o).size)) }; }

  // ---------- hình lớn (1–3 hình cạnh nhau) ----------
  PAINT.pic = function (c) {
    const { ctx, F, th } = c;
    const area = kit.header(c), list = kit.page(c, c.items, c.pos, 3), n = list.length;
    const cw = F.vertical ? area.w : area.w / n, ch = F.vertical ? area.h / n : area.h;
    const o = same(ctx, list.map((it) => it.beat.text), { size: n > 1 ? 54 : 76, min: 28, maxW: cw * 0.9, maxH: ch * 0.26, weight: 600 });
    const Ls = list.map((it) => Draw.layout(ctx, it.beat.text, o)), lh = Math.max(...Ls.map((L) => L.h));
    const size = Math.min(cw * 0.86, ch - lh - 24, 560), total = size + 24 + lh;
    list.forEach((it, k) => {
      const cx = area.x + (F.vertical ? cw / 2 : cw * (k + 0.5)), y = area.y + (F.vertical ? ch * k : 0) + (ch - total) / 2, L = Ls[k];
      kit.faded(ctx, kit.dim(c, it.k), () => {
        if (it.beat.pic) Pics.draw(ctx, it.beat.pic, cx, y + size / 2, size, c.t - it.start, th);
        Draw.drawText(ctx, L, cx, y + size + 24, { align: "center", color: th.text, em: th.accent, word: Draw.rise(c.t - it.start - 0.15, Draw.pace(0.06, it.dur, L.count), 24) });
      });
      Pics.mark(c, it, cx - Math.max(size * 0.78, L.w) / 2, y, Math.max(size * 0.78, L.w), total, { free: { x: cx - cw / 2 - (n > 1 && !F.vertical ? 0 : 76), y: area.y, w: cw + (n > 1 && !F.vertical ? 0 : 152), h: area.h + 60 }, order: n > 1 && !F.vertical ? ["down"] : ["right"] });
    });
  };

  // ---------- dòng thời gian ----------
  PAINT.timeline = function (c) {
    const { ctx, F, th } = c;
    const area = kit.header(c), list = kit.page(c, c.items, c.pos, F.vertical ? 5 : 4, true), n = list.length;
    if (!n) return;
    const pics = list.some((it) => it.beat.pic), heads = list.map((it) => it.beat.head), notes = list.map((it) => it.beat.note);
    const now = list.findIndex((it) => it.k === c.pos);
    const at = (k) => (k + 0.5) / n, grow = (it, k) => (k ? lerp(at(k - 1), at(k), ease("inOutCubic", progress(c.t, it.start - 0.25, 0.45))) : 0);
    const reach = now < 0 ? 0 : Math.max(at(0) * ease("outCubic", progress(c.t, list[0].start, 0.3)), grow(list[now], now));
    const dot = (it, x, y) => {
      const p = ease("outBack", progress(c.t, it.start, 0.35)), r = (it.k === c.pos ? 24 : 17) * p;
      if (r > 0) Draw.box(ctx, x - r, y - r, r * 2, r * 2, r, it.k === c.pos ? th.accent : th.box, th.accent, 6);
    };
    if (F.vertical) {
      const x = area.x + 40, each = area.h / n, ps = pics ? 130 : 0, w = area.w - 110 - ps;
      const ho = same(ctx, heads, { size: 72, min: 30, maxW: w, maxH: each * 0.4, weight: 800 }), no = same(ctx, notes, { size: 50, min: 26, maxW: w, maxH: each * (th.look ? 0.54 : 0.46), weight: 600 });
      Draw.chalk(ctx, x, area.y, x, area.y + area.h * reach, 1, th.muted, 8, c.seed);
      list.forEach((it, k) => {
        const H = Draw.layout(ctx, heads[k], ho), N = notes[k] ? Draw.layout(ctx, notes[k], no) : { h: 0, w: 0 }, cy = area.y + each * (k + 0.5), y = cy - (H.h + N.h) / 2;
        const p = kit.appear(c, it), left = x + 70 + ps + (1 - p) * 40;
        dot(it, x, cy);
        kit.faded(ctx, p * kit.dim(c, it.k), () => {
          if (it.beat.pic) Pics.draw(ctx, it.beat.pic, x + 70 + ps / 2 - 10, cy, ps - 10, c.t - it.start, th, { quiet: true });
          Draw.drawText(ctx, H, left, y, { color: th.accent });
          if (N.h) Draw.drawText(ctx, N, left, y + H.h, { color: th.text, em: th.accent });
        });
        Pics.mark(c, it, x + 70 + ps, y, Math.max(H.w, N.w), H.h + N.h, { free: { x: x + 70 + ps, y, w: w + 110, h: each } });
      });
      return;
    }
    const cw = area.w / n, w = cw * 0.9, ps = pics ? Math.min(210, cw * 0.7, area.h * 0.32) : 0;
    const ho = same(ctx, heads, { size: 84, min: 30, maxW: w, maxH: area.h * 0.24, weight: 800 }), no = same(ctx, notes, { size: 54, min: 26, maxW: w, maxH: area.h * 0.3, weight: 600 });
    const Hs = heads.map((s) => Draw.layout(ctx, s, ho)), Ns = notes.map((s) => (s ? Draw.layout(ctx, s, no) : { h: 0, w: 0 }));
    const hh = Math.max(...Hs.map((L) => L.h)), nh = Math.max(...Ns.map((L) => L.h)), top = area.y + (area.h - ps - hh - nh - 90) * 0.45, y = top + ps + hh + 40;
    Draw.chalk(ctx, area.x, y, area.x + area.w * reach, y, 1, th.muted, 9, c.seed);
    list.forEach((it, k) => {
      const cx = area.x + cw * (k + 0.5), p = kit.appear(c, it), H = Hs[k], N = Ns[k];
      dot(it, cx, y);
      kit.faded(ctx, p * kit.dim(c, it.k), () => {
        if (it.beat.pic) Pics.draw(ctx, it.beat.pic, cx, top + ps / 2, ps, c.t - it.start, th, { quiet: true });
        Draw.drawText(ctx, H, cx, y - 40 - H.h - (1 - p) * 30, { align: "center", color: th.accent });
        if (N.h) Draw.drawText(ctx, N, cx, y + 44 + (1 - p) * 30, { align: "center", color: th.text, em: th.accent });
      });
      Pics.mark(c, it, cx - Math.max(H.w, N.w) / 2, y - 40 - H.h, Math.max(H.w, N.w), H.h + 84 + N.h, { free: { x: cx - cw / 2, y: area.y, w: cw, h: area.h + 60 }, order: ["down"] });
    });
  };

  // ---------- vòng lặp ----------
  PAINT.cycle = function (c) {
    const { ctx, F, th } = c;
    const area = kit.header(c), list = kit.page(c, c.items, c.pos, RING), n = list.length;
    if (!n) return;
    const pics = list.some((it) => it.beat.pic);
    const cx = area.x + area.w / 2, cy = area.y + area.h / 2, turn = (k) => -Math.PI / 2 + k / n * 2 * Math.PI;
    let bw = Math.min(F.vertical ? 330 : 380, area.w * 0.36), bh = Math.min(pics ? 200 : 140, area.h * 0.27), rx, ry;
    const spot = (a) => [cx + Math.cos(a) * rx, cy + Math.sin(a) * ry];
    // Nhiều bước hoặc khung hẹp: thu hộp tới khi 2 hộp cạnh nhau còn chỗ cho mũi tên.
    for (let i = 0; i < 40; i++, bw *= 0.96, bh *= 0.96) {
      rx = Math.min((area.w - bw) / 2, F.vertical ? 400 : 560);
      ry = Math.min((area.h - bh) / 2, F.vertical ? 420 : 400);
      if (list.every((_, k) => { const [a, b] = spot(turn(k)), [x, y] = spot(turn(k + 1)); return n < 2 || Math.abs(a - x) > bw + 40 || Math.abs(b - y) > bh + 40; })) break;
    }
    const inside = (x, y, k) => { const [bx, by] = spot(turn(k)); return Math.abs(x - bx) < bw / 2 + 16 && Math.abs(y - by) < bh / 2 + 16; };
    // Cung nối hộp k-1 → k, chỉ vẽ phần nằm ngoài 2 hộp; hộp cuối xong thì khép vòng.
    const arc = (k, p) => {
      if (p <= 0 || n < 2) return;
      const a0 = turn(k - 1), a1 = turn(k), pts = [];
      for (let i = 0; i <= 60; i++) { const q = spot(lerp(a0, a1, i / 60)); if (!inside(q[0], q[1], k - 1) && !inside(q[0], q[1], k % n)) pts.push(q); }
      if (pts.length < 3) return;
      const cut = pts.slice(0, Math.max(2, Math.round(pts.length * p))), [x, y] = cut[cut.length - 1], [u, v] = cut[Math.max(0, cut.length - 4)], a = Math.atan2(y - v, x - u);
      ctx.strokeStyle = th.muted;
      ctx.lineWidth = 9;
      ctx.lineCap = ctx.lineJoin = "round";
      ctx.beginPath();
      cut.forEach((q, i) => ctx[i ? "lineTo" : "moveTo"](q[0], q[1]));
      for (const s of [-1, 1]) { ctx.moveTo(x, y); ctx.lineTo(x - Math.cos(a + s * 0.6) * 28, y - Math.sin(a + s * 0.6) * 28); }
      ctx.stroke();
    };
    ctx.save();
    list.forEach((it, k) => { if (k) arc(k, progress(c.t, it.start - 0.3, 0.4)); });
    const last = list[n - 1], whole = last.k === c.items.length - 1;
    if (whole && n > 1) arc(n, progress(c.t, last.start + Math.min(0.6, last.dur * 0.4), 0.5));
    ctx.restore();
    const texts = list.map((it) => it.beat.text), o = kit.nodeText(c, texts, bw, bh, pics);
    list.forEach((it, k) => { const [x, y] = spot(turn(k)); kit.node(c, it, x - bw / 2, y - bh / 2, bw, bh, o); });
  };

  // ---------- kim tự tháp (nhịp đầu = tầng đáy) ----------
  PAINT.pyramid = function (c) {
    const { ctx, F, th } = c;
    const area = kit.header(c), list = kit.page(c, c.items, c.pos, LAYERS), n = list.length;
    if (!n) return;
    const pw = F.vertical ? area.w * 0.46 : Math.min(area.w * (th.look && area.w < 900 ? 0.36 : 0.46), area.h * 1.15), ph = Math.min(area.h, pw * (F.vertical ? 1.5 : 1)), top = area.y + (area.h - ph) / 2;
    const cx = area.x + pw / 2, each = ph / n, tx = area.x + pw + 40, tw = area.w - pw - 40, ps = list.some((it) => it.beat.pic) ? Math.min(each * 0.8, 120) : 0;
    const o = same(ctx, list.map((it) => it.beat.text), { size: 64, min: 26, maxW: tw - ps - (ps ? 20 : 0), maxH: each * 0.88, weight: 600 });
    list.forEach((it, k) => {
      const p = progress(c.t, it.start, 0.45), on = it.k === c.pos, y1 = top + ph - each * k - 5, y0 = top + ph - each * (k + 1) + 5;
      if (p <= 0) return;
      const half = (y) => pw / 2 * (y - top) / ph, my = (y0 + y1) / 2, L = Draw.layout(ctx, it.beat.text, o), drop = (1 - ease("outBack", p)) * -40;
      kit.faded(ctx, progress(p, 0, 0.5), () => {
        ctx.beginPath();
        [[-half(y0), y0], [half(y0), y0], [half(y1), y1], [-half(y1), y1]].forEach(([x, y], i) => ctx[i ? "lineTo" : "moveTo"](cx + x, y + drop));
        ctx.closePath();
        const hot = th.look ? th.colors[it.k % 4] : th.accent;   // kiểu mới: mỗi tầng 1 màu
        ctx.fillStyle = on ? hot : th.look ? th.soft[it.k % 4] : th.box;
        ctx.strokeStyle = on || th.look ? hot : th.muted;
        ctx.lineWidth = 5;
        ctx.lineJoin = "round";
        ctx.fill();
        ctx.stroke();
      });
      const x = cx + half(my) + 14;
      Draw.chalk(ctx, x, my, tx - 16, my, ease("outCubic", progress(c.t, it.start + 0.15, 0.3)), on ? th.accent : th.muted, 5, c.seed + it.k);
      kit.faded(ctx, kit.appear(c, it) * kit.dim(c, it.k), () => {
        if (it.beat.pic) Pics.draw(ctx, it.beat.pic, tx + ps / 2, my, ps, c.t - it.start, th, { quiet: true });
        Draw.drawText(ctx, L, tx + ps + (ps ? 20 : 0), my - L.h / 2, { color: th.text, em: th.accent });
      });
      Pics.mark(c, it, tx, my - L.h / 2, ps + (ps ? 20 : 0) + L.w, L.h, { free: { x: tx, y: my, w: tw + 110, h: L.h } });
    });
  };
})(window);
