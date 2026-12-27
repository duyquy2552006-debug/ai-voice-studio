/* MotionLookVe — 6 loại cảnh vẽ lại cho 3 kiểu hình mới: tiêu đề, gạch đầu dòng, số, so sánh, biểu đồ, chữ chốt.
   Khung thẻ hiện mờ ngay từ đầu cảnh nên khung không trống; đọc tới đâu chữ và hình của thẻ đó mới bật ra. Loại khác dùng hàm vẽ cũ. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Draw = global.MotionDraw;
  const Look = global.MotionLook;
  const { kit } = global.MotionScenes;
  const { ease, progress, lerp } = Core;
  const { card, tile, faded } = Look;
  const { mark } = global.MotionPics;
  const GHOST = 0.5;   // độ đậm của thẻ chưa đọc tới

  // ---------- dùng chung ----------
  // Chia trang đều nhau: 6 mục mà 1 trang chứa 5 → 3 + 3, không để rớt 1 thẻ lẻ loi.
  function pageOf(list, pos, per) {
    const size = Math.ceil(list.length / Math.ceil(list.length / Math.max(1, per))) || 1, no = Math.floor(Math.max(0, pos) / size);
    return list.slice(no * size, no * size + size);
  }

  // Thẻ của nhịp it: a = đã hiện bao nhiêu (0 = còn mờ), on = đang được đọc bao nhiêu (nhịp sau bắt đầu thì tắt dần).
  function state(c, it) {
    const next = c.items[it.k + 1];
    return { a: kit.appear(c, it, 0.4), on: progress(c.t, it.start, 0.3) * (next ? 1 - progress(c.t, next.start, 0.3) : 1) };
  }

  // Chữ hiện sau khung thẻ một chút, trồi nhẹ lên.
  function write(c, L, x, y, a, o) {
    faded(c.ctx, a, () => Draw.drawText(c.ctx, L, x, y + (1 - a) * 26, o));
  }

  // Ô vuông đầu thẻ: có {hình} thì hình màu, không thì số thứ tự.
  function badge(c, it, x, y, s, a) {
    const { ctx, th } = c, i = it.k % 4;
    tile(ctx, x, y, s, i, th);
    if (a <= 0) return;
    if (it.beat.pic) { global.MotionPics.draw(ctx, it.beat.pic, x, y, s, c.t - it.start, th, { quiet: true, tone: i }); return; }
    const L = Draw.layout(ctx, String(it.k + 1), { size: Math.max(24, Math.round(s * 0.5)), min: 24, maxW: s, weight: 800 });
    write(c, L, x, y - L.h / 2, a, { align: "center", color: th.ink[i] });
  }

  // "50% Thiết yếu: nhà, ăn" → {val: "50%", head: "Thiết yếu", note: "nhà, ăn"}. Số đứng riêng sang phải thẻ chỉ khi sau nó chắc chắn là 1 cái tên:
  // viết hoa, tối đa 5 từ, không có dấu câu hay số % khác. "20% đến 30% là tốt", "5% cũng được" mà dời số đi là sai nghĩa → để nguyên câu.
  const FEW = (s, n) => s.trim().split(/\s+/).length <= n;
  function cut(text, whole) {
    const m = whole ? null : /^(\d[\d.,]*\s?%)\s+(\S.*)$/.exec(text), split = (s) => { const n = /^([^:]{2,40}):\s+(\S.*)$/.exec(s); return n && FEW(n[1], 6) ? [n[1], n[2]] : [s, ""]; };
    const [name, more] = split(m ? m[2] : text), sure = m && /^(\*\*)?\p{Lu}/u.test(name) && FEW(name, 5) && !/[%.!?;–]/.test(name);
    if (m && !sure) return cut(text, true);
    const out = { val: m ? m[1] : "", head: name, note: more };
    return Object.values(out).some((s) => s.split("**").length % 2 === 0) ? { val: "", head: text, note: "" } : out;   // không cắt giữa **…**
  }

  // Cả danh sách cùng 1 kiểu: 1 mục mở đầu bằng số % mà không tách được thì không mục nào tách.
  function cuts(c) {
    const texts = c.items.map((it) => it.beat.text), all = texts.map((s) => cut(s));
    return texts.some((s, k) => !all[k].val && /^\d[\d.,]*\s?%/.test(s)) ? texts.map((s) => cut(s, true)) : all;
  }

  const wholes = (c) => c.items.map((it) => ({ val: "", head: it.beat.text, note: "" }));

  // Xếp nhiều đoạn chữ cùng 1 cỡ: cỡ nhỏ nhất vừa mọi đoạn (thà nhỏ tới 24 còn hơn bẻ đôi 1 từ). Trả hàm chữ → chữ đã xếp (chữ trống → null);
  // .cut = có đoạn phải bỏ bớt chữ. high(chữ): chiều cao riêng của đoạn đó.
  function same(ctx, texts, o, high) {
    const all = texts.filter(Boolean), own = (s) => (high ? { ...o, maxH: high(s) } : o), lay = () => all.map((s) => Draw.layout(ctx, s, own(s)));
    if (o.min > 24 && lay().some((L) => L.broken)) o = { ...o, min: 24 };
    const size = Math.min(o.size, ...lay().map((L) => L.size));
    const of = (s) => (s ? Draw.layout(ctx, s, { ...own(s), size }) : null);
    of.size = size;
    of.cut = all.some((s) => of(s).cut);
    return of;
  }
  const tall = (L) => (L ? L.h : 0);
  // Chỗ luôn phải có bản xếp (tên thẻ, số): dòng chỉ có thẻ hình thì chữ trống → bản xếp rỗng, không vẽ gì, không chiếm chỗ.
  const EMPTY = { lines: [], w: 0, h: 0, lineH: 0, size: 24, weight: 800, count: 0 };

  // Số đang chạy có thể rộng hơn số cuối (1111 → 1088): thử cả khi mọi chữ số là số béo nhất.
  const wide = (v) => [v, ...["0", "4", "8"].map((d) => v.replace(/\d/g, d))];
  const runOf = (c, it) => ease("outCubic", progress(c.t, it.start, Math.min(1.4, Math.max(0.6, it.dur * 0.6))));
  function value(c, it, V, x, y, run, o) {
    const b = it.beat, live = typeof b.num === "number" && run < 1;
    const L = live ? Draw.layout(c.ctx, Core.formatLike(b.num * run, b), { size: V.size, min: V.size, maxW: o.maxW, maxH: V.h, weight: 800, live: true }) : V;
    Draw.drawText(c.ctx, L, o.right ? x - L.w : x, y, o);
  }
  const isShare = (b) => typeof b.num === "number" && /^\s*%/.test(b.suffix || "") && b.num >= 0 && b.num <= 100;

  function ring(ctx, x, y, r, width, from, to, color) {
    if (to <= from) return;
    ctx.beginPath();
    ctx.arc(x, y, r, from * 2 * Math.PI - Math.PI / 2, to * 2 * Math.PI - Math.PI / 2);
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.lineCap = "butt";
    ctx.stroke();
  }

  function pill(ctx, x, y, w, h, share, track, color) {
    const fw = w * Math.min(1, share), d = Math.max(fw, h * 0.36);
    Draw.box(ctx, x, y, w, h, h / 2, track);
    if (fw >= h) Draw.box(ctx, x, y, fw, h, h / 2, color);
    else if (fw > 0) Draw.box(ctx, x + (h - d) / 2, y + (h - d) / 2, d, d, d / 2, color);   // 1–4%: chấm tròn nằm gọn trong đầu thanh
  }

  // ---------- gạch đầu dòng ----------
  // Cột thẻ: ô hình trên, chữ dưới. Trả false (chưa vẽ gì) nếu tách hay không tách «Tên: ghi chú» đều phải cắt bớt chữ.
  function columns(c, area, list, gap) {
    const { ctx, th } = c, n = list.length, w = (area.w - gap * (n - 1)) / n, h = Math.min(area.h - 16, 780), y0 = area.y + 16 + (area.h - 16 - h) / 2;
    const s = Math.min(n > 2 ? 250 : 300, w * 0.52, h * 0.38), top = 48 + s + 30, room = h - top - 40, tw = w - 64;
    const lay = (parts) => {
      const vh = parts.some((p) => p.val) ? room * 0.36 : 0, nh = (room - vh) * 0.46, noted = new Set(parts.filter((p) => p.note).map((p) => p.head));
      const V = same(ctx, parts.map((p) => p.val), { size: 124, min: 40, maxW: tw, maxH: vh, weight: 800 });
      const H = same(ctx, parts.map((p) => p.head), { size: n > 2 ? 64 : 76, min: 28, maxW: tw, weight: 800 }, (s) => room - vh - (noted.has(s) ? nh : 0));
      const N = same(ctx, parts.map((p) => p.note), { size: Math.max(26, Math.min(46, H.size * 0.85)), min: 26, maxW: tw, maxH: nh, weight: 600 });
      return { parts, V, H, N, cut: V.cut || H.cut || N.cut };
    };
    const plan = [cuts(c), wholes(c)].map(lay).find((p) => !p.cut);
    if (!plan) return false;
    const { parts, V, H, N } = plan;
    const all = Math.max(...parts.map((p) => tall(V(p.val)) + tall(H(p.head)) + tall(N(p.note))));
    list.forEach((it, k) => {
      const { a, on } = state(c, it), i = it.k % 4, x = area.x + (w + gap) * k, y = y0 - 14 * on, cx = x + w / 2, p = parts[k];
      faded(ctx, lerp(GHOST, 1, a) * c.enter, () => {
        card(ctx, x, y, w, h, th);
        if (on > 0) faded(ctx, on, () => Draw.box(ctx, x, y, w, h, 36, null, th.colors[i], 9));
        badge(c, it, cx, y + 48 + s / 2, s, a);
        let at = y + top + (room - all) / 2;
        const from = at, big = Math.max(...[V(p.val), H(p.head), N(p.note)].map((L) => (L ? L.w : 0)));
        for (const [L, color] of [[V(p.val), th.ink[i]], [H(p.head), th.text], [N(p.note), th.muted]]) {
          if (L) write(c, L, cx, at, a, { align: "center", color, em: th.accent });
          at += tall(L);
        }
        mark(c, it, cx - big / 2, from, big, at - from, { free: { x: x + 10, y: from, w: w - 20, h: y + h - 10 - from }, order: ["down", "right", "left"] });
      });
    });
    return true;
  }

  // Hàng thẻ: ô hình bên trái, chữ giữa, số % bên phải.
  function rowPlan(c, area, list, gap, every) {
    const { ctx, F } = c, n = list.length, h = Math.min(n > 1 ? (F.vertical ? 290 : 250) : 480, (area.h - gap * (n - 1)) / n), y0 = area.y + (area.h - h * n - gap * (n - 1)) / 2;
    const s = Math.min(h * (n > 1 ? 0.8 : 0.7), area.w * (n > 1 ? 0.2 : 0.26)), pad = Math.min((h - s) / 2, 48), parts = list.map((it) => every[it.k]), noted = new Set(parts.filter((p) => p.note).map((p) => p.head));
    const V = same(ctx, parts.map((p) => p.val), { size: Math.min(110, h * 0.5), min: 30, maxW: area.w * 0.24, maxH: h * 0.8, weight: 800 });
    const vw = Math.max(0, ...parts.map((p) => (p.val ? V(p.val).w + 44 : 0))), left = pad + s + 36, tw = area.w - left - vw - 36, room = h - 20;
    const H = same(ctx, parts.map((p) => p.head), { size: n > 1 ? Math.min(72, h * 0.42) : 116, min: 28, maxW: tw, weight: 800 }, (s) => (noted.has(s) ? room * 0.56 : room));
    const N = same(ctx, parts.map((p) => p.note), { size: Math.max(26, Math.min(50, h * 0.28, H.size * 0.85)), min: 26, maxW: tw, maxH: room * 0.44, weight: 600 });
    return { list, h, y0, s, pad, left, parts, V, H, N, cut: V.cut || H.cut || N.cut };
  }

  // Mỗi trang tối đa per thẻ. Phải cắt bớt chữ thì thử lần lượt: không tách «Tên: ghi chú», rồi bớt thẻ mỗi trang. Xét mọi trang để cả cảnh cùng 1 cách xếp.
  function rows(c, area, per, gap) {
    const { ctx, th } = c, heads = c.items.map((_, i) => i), plansOf = (m, every) => [...new Set(heads.map((i) => pageOf(c.items, i, m)[0].k))].map((i) => rowPlan(c, area, pageOf(c.items, i, m), gap, every));
    let best = null;
    for (let m = Math.min(per, c.items.length); m >= 1 && !best; m--) best = [cuts(c), wholes(c)].map((every) => plansOf(m, every)).find((ps) => !ps.some((p) => p.cut)) || null;
    const { list, h, y0, s, pad, left, parts, V, H, N } = (best || plansOf(1, wholes(c))).find((p) => p.list.some((it) => it.k === Math.max(0, c.pos)));
    list.forEach((it, k) => {
      const { a, on } = state(c, it), i = it.k % 4, y = y0 + (h + gap) * k, p = parts[k], solid = th.look === "khoi", hot = solid && on > 0.5;   // Khối màu: thẻ đang đọc tô kín
      const L = H(p.head) || EMPTY, M = N(p.note), W = V(p.val), x = area.x + left, top = y + (h - tall(L) - tall(M)) / 2;
      faded(ctx, lerp(GHOST, 1, a) * c.enter, () => {
        card(ctx, area.x, y, area.w, h, th, { r: 32 });
        if (on > 0) faded(ctx, on, () => Draw.box(ctx, area.x, y, area.w, h, 32, solid ? th.colors[i] : null, solid ? null : th.colors[i], 8));
        badge(c, it, area.x + pad + s / 2, y + h / 2, s, a);
        write(c, L, x, top, a, { color: hot ? th.on[i] : th.text, em: hot ? th.on[i] : th.accent });
        if (M) write(c, M, x, top + L.h, a, { color: hot ? th.on[i] : th.muted, em: hot ? th.on[i] : th.accent });
        if (W) write(c, W, area.x + area.w - 40 - W.w, y + (h - W.h) / 2, a, { color: hot ? th.on[i] : th.ink[i] });
      });
      mark(c, it, x, top, Math.max(L.w, M ? M.w : 0), tall(L) + tall(M), { fill: hot ? th.colors[i] : null, free: { x, y, w: area.w - left - (W ? W.w + 50 : 10), h }, out: [area.x + area.w + 18, y + h / 2, 1, 0] });
    });
  }

  const PAINT = {
    title(c) {
      const { ctx, F, th } = c, b = c.items[0], alone = c.F.w === c.F0.w && c.F.h === c.F0.h, small = b.beat.level === 2 ? 0.82 : 1;
      const L = Draw.layout(ctx, b.beat.text, { size: (F.vertical ? 136 : alone ? 176 : 160) * small, min: 44, maxW: alone && !F.vertical ? F.w * 0.88 : F.w, maxH: F.h * 0.78, weight: 800 });
      const age = c.t - b.start, step = Draw.pace(0.07, b.dur, L.count), y = F.y + (F.h - L.h) / 2 - 10, x = alone ? F.x + F.w / 2 : F.x;
      if (alone) Look.garnish(c);
      Draw.drawText(ctx, L, x, y, { align: alone ? "center" : "left", color: th.text, em: th.accent, word: Draw.rise(age, step, 60) });
      const w = Math.min(280, L.w * 0.5) * ease("outCubic", progress(age, Math.min(0.9, L.count * step) + 0.1, 0.5));
      if (w > 18) Draw.box(ctx, alone ? x - w / 2 : x, y + L.h + 26, w, 18, 9, th.accent);
      c.mark(b, alone ? x - L.w / 2 : x, y, L.w, L.h);
    },

    bullets(c) {
      const { F } = c, area = Look.head(c, true), n = c.items.length, gap = 28;
      if (!F.vertical && !c.side && n > 1 && n <= 4 && (area.w - gap * (n - 1)) / n >= 340 && columns(c, area, c.items, gap)) return;
      const fit = Math.min(F.vertical ? 6 : 5, Math.floor((area.h + 24) / (118 + 24)));
      rows(c, area, fit, 24);
    },

    stat(c) {
      const { ctx, F, th } = c, area = Look.head(c, true), list = pageOf(c.items, c.pos, 3), n = list.length, one = c.items.length === 1, gap = 28;
      const down = F.vertical || (n > 1 && (area.w - gap * (n - 1)) / n < 480);   // khung ngang mà mỗi thẻ quá hẹp: xếp chồng để số vẫn to
      const w = down ? area.w : (area.w - gap * (n - 1)) / n, h = down ? Math.min(one ? 900 : 460, (area.h - gap * (n - 1)) / n) : Math.min(area.h, one ? 780 : 640);
      const x0 = area.x, y0 = area.y + (area.h - (down ? h * n + gap * (n - 1) : h)) / 2, solid = one && th.look !== "khoi";
      const share = list.some((it) => isShare(it.beat)), dial = one && share && w > 1000, flat = down && h < 300, tw = dial ? w * 0.46 : flat ? w * 0.48 : w - 80;   // flat: thẻ thấp, tên số đứng bên phải số
        // 1 số %, khung đủ rộng: thêm vòng tròn
      const V = same(ctx, list.flatMap((it) => wide(it.beat.value)), { size: one ? 260 : 150, min: 44, maxW: tw, maxH: flat ? h - 30 - (share ? 60 : 0) : h * 0.44, weight: 800 });
      const N = same(ctx, list.map((it) => it.beat.label), { size: one ? 64 : 48, min: 28, maxW: flat ? w * 0.38 : tw * 0.96, maxH: flat ? h - 40 : h * 0.32, weight: 600 });
      const vh = Math.max(...list.map((it) => tall(V(it.beat.value)))), bar = share && !dial ? 26 : 0, nh = Math.max(...list.map((it) => tall(N(it.beat.label)))), all = vh + (bar ? bar + 34 : 0) + (flat ? 0 : 6 + nh);
      list.forEach((it, k) => {
        const b = it.beat, i = one ? (c.tone + 1) % 4 : it.k % 4, { a, on } = state(c, it), run = runOf(c, it);
        const x = x0 + (down ? 0 : (w + gap) * k), y = y0 + (down ? (h + gap) * k : 0), cx = x + (dial || flat ? w * 0.04 + tw / 2 : w / 2), L = V(b.value) || EMPTY, M = N(b.label), top = y + (h - (flat && !isShare(b) ? vh : all)) / 2;
        const ink = solid ? th.on[i] : th.ink[i];
        faded(ctx, (solid ? 1 : lerp(GHOST, 1, a)) * c.enter, () => {
          card(ctx, x, y, w, h, th, solid ? { fill: th.colors[i], deco: !dial } : {});
          if (!one && on > 0) faded(ctx, on, () => Draw.box(ctx, x, y, w, h, 36, null, th.colors[i], 9));
          if (dial) {
            const r = Math.min(h * 0.34, w * 0.16), rx = x + w - r * 1.21 - w * 0.06, track = solid ? "rgba(255,255,255,.28)" : th.soft[i];
            ring(ctx, rx, y + h / 2, r, r * 0.42, 0, 1, track);
            ring(ctx, rx, y + h / 2, r, r * 0.42, 0, b.num / 100 * run * a, solid ? (th.look === "toi" ? th.on[i] : "#ffffff") : th.colors[i]);
          }
          faded(ctx, a, () => value(c, it, L, cx, top + (vh - L.h) / 2, run, { align: "center", color: ink, maxW: tw }));
          if (bar && isShare(b)) pill(ctx, cx - tw * 0.4, top + vh + 6, tw * 0.8, bar, b.num / 100 * run * a, solid ? "rgba(255,255,255,.28)" : th.soft[i], solid ? th.on[i] : th.colors[i]);
          if (M) write(c, M, flat ? x + w * 0.58 : cx, flat ? y + (h - M.h) / 2 : top + all - nh, a, { align: flat ? "left" : "center", color: solid ? th.on[i] : th.text, em: solid ? th.on[i] : th.accent });
        });
        mark(c, it, cx - L.w / 2, top + vh * 0.12, L.w, vh * 0.74, { fill: solid ? th.colors[i] : null, free: { x: x + 10, y: y + 10, w: dial ? w * 0.94 - Math.min(h * 0.34, w * 0.16) * 2.42 - 20 : flat ? w * 0.54 : w - 20, h: top + vh - y - 10 }, order: ["right", "left", "up"], out: down ? [x + w + 18, y + h / 2, 1, 0] : [cx, top - 6, 0, -1] });
      });
    },

    compare(c) {
      const { ctx, F, th } = c, area = Look.head(c, true), full = c.part === "doi", first = c.items[0], TONE = [0, 2];
      const gap = full ? 0 : F.vertical ? 36 : 56, w = (area.w - gap) / 2, inset = F.vertical ? 20 : 44;
      const X = [area.x, area.x + w + gap], hb = Math.min(F.vertical ? 230 : 190, area.h * 0.26), badgeR = F.vertical ? 48 : 60;
      const side = full ? (F.vertical ? 24 : 64) : inset, cell = w - side * 2 - (full && F.vertical ? 8 : 0), at = (k) => X[k] + (full ? (k ? w - cell : 0) : side);   // 2 nửa kín khung: chữ dạt ra mép ngoài
      const T = same(ctx, [first.beat.left, first.beat.right], { size: F.vertical ? 62 : 78, min: 28, maxW: cell - (full ? 40 : badgeR), maxH: hb - 24, weight: 800 });
      const body = area.h - hb - 36, list = pageOf(c.items.slice(1), c.pos - 1, Math.min(F.vertical ? 5 : 4, Math.floor((body + 20) / 116))), n = Math.max(1, list.length);
      const each = Math.min(F.vertical ? 320 : 240, (body - 20 * (n - 1)) / n), top = area.y + hb + (body - each * n - 20 * (n - 1)) / 2 + 16;
      const C = same(ctx, list.flatMap((it) => [it.beat.left, it.beat.right]), { size: F.vertical ? 50 : 60, min: 26, maxW: cell - 48, maxH: each - 20, weight: 600 });
      const h0 = state(c, first);
      TONE.forEach((i, k) => {
        faded(ctx, c.enter, () => {
          if (!full) {
            card(ctx, X[k], area.y, w, area.h, th);
            ctx.save();
            ctx.beginPath();
            ctx.roundRect(X[k], area.y, w, hb, [36, 36, 0, 0]);
            ctx.fillStyle = th.colors[i];
            ctx.fill();
            ctx.restore();
          }
          const L = T(k ? first.beat.right : first.beat.left);
          if (L) write(c, L, at(k) + cell / 2 + (full ? 0 : (k ? 1 : -1) * badgeR * 0.3), area.y + (hb - L.h) / 2, h0.a, { align: "center", color: th.on[i], em: th.on[i] });
          list.forEach((it, j) => {
            const s = k ? it.beat.right : it.beat.left, a = s ? state(c, it).a : 0, y = top + (each + 20) * j, M = C(s);
            faded(ctx, lerp(full ? 0.3 : 0.45, 1, a), () => {
              Draw.box(ctx, at(k), y, cell, each, 28, full ? th.card : th.soft[i]);
              if (M) write(c, M, at(k) + cell / 2, y + (each - M.h) / 2, a, { align: "center", color: th.text, em: th.ink[i] });
            });
          });
        });
      });
      const p = ease("outBack", progress(c.t, first.start + 0.15, 0.4)), dark = th.look === "sang";
      if (p > 0) {
        const cx = area.x + area.w / 2, cy = area.y + hb / 2, L = Draw.layout(ctx, "VS", { size: badgeR * 0.8, min: 24, maxW: badgeR * 2, weight: 800 });
        ctx.save();
        ctx.translate(cx, cy);
        ctx.scale(p, p);
        Draw.box(ctx, -badgeR, -badgeR, badgeR * 2, badgeR * 2, badgeR, dark ? th.text : "#ffffff");
        Draw.drawText(ctx, L, 0, -L.h / 2, { align: "center", color: dark ? "#ffffff" : th.look === "toi" ? th.on[0] : th.text });
        ctx.restore();
      }
      const both = TONE.map((i) => th.colors[i]), wideX = { x: area.x - 64, w: area.w + 128 };
      mark(c, first, area.x, area.y, area.w, hb, { fill: both, free: { ...wideX, y: area.y, h: hb }, out: [area.x + area.w + 18, area.y + hb / 2, 1, 0] });
      list.forEach((it, j) => mark(c, it, area.x + (full ? 0 : side), top + (each + 20) * j, area.w - (full ? 0 : side * 2), each, { fill: full ? [...both, th.card] : null, free: { ...wideX, y: top, h: each } }));
    },

    chart(c) {
      const area = Look.head(c, true), all = c.items.map((it) => it.beat), n = all.length;
      const sum = all.reduce((s, b) => s + b.num, 0), share = all.every(isShare);
      if (share && n >= 2 && n <= 6 && Math.abs(sum - 100) < 0.151) donut(c, area, sum);   // 33,3% × 3 = 99,9%: vẫn là đủ
      else bars(c, area, share ? 100 : Math.max(...all.map((b) => b.num), 1e-9));   // toàn %: thanh dài đúng phần của 100
    },

    kinetic(c) {
      const { ctx, F, th } = c, b = c.items[0], alone = c.F.w === c.F0.w && c.F.h === c.F0.h;
      if (c.sc.beats[0].kind === "heading") faded(ctx, 1 - progress(c.t, b.start - 0.05, 0.2), () => Look.head(c));
      const age = c.t - b.start;
      if (age < 0) return;
      const L = Draw.layout(ctx, b.beat.text, { size: F.vertical ? 144 : alone ? 176 : 150, min: 48, maxW: F.w * (alone && !F.vertical ? 0.86 : 0.97), maxH: F.h * 0.8, weight: 800 });
      const x = F.x + (alone ? (F.w - L.w) / 2 : 0), y = F.y + (F.h - L.h) / 2, step = Draw.pace(0.09, b.dur, L.count), last = L.lines[L.lines.length - 1];
      if (alone) faded(ctx, progress(age, 0, 0.25), () => Look.garnish(c));
      ctx.save();
      const z = 1 + 0.02 * progress(age, 0, Math.max(2, b.dur)), cx = alone ? F.x + F.w / 2 : F.x, cy = F.y + F.h / 2;   // phóng rất chậm cho hình không đứng im
      ctx.translate(cx, cy);
      ctx.scale(z, z);
      ctx.translate(-cx, -cy);
      const p = ease("outCubic", progress(age, Math.min(b.dur * 0.6, L.count * step) + 0.1, 0.5));   // vệt tô dưới dòng cuối, sau khi chữ hiện xong
      if (last && p > 0) Draw.box(ctx, x + (alone ? (L.w - last.width) / 2 : 0) - 18, y + L.h - L.lineH * 0.5, (last.width + 36) * p, L.lineH * 0.4, L.lineH * 0.2, th.mark);
      const move = [
        (a) => { const s = lerp(0.6, 1, ease("outBack", progress(a, 0, 0.28))); return { a: progress(a, 0, 0.08), sx: s, sy: s }; },
        (a) => { const q = ease("outCubic", progress(a, 0, 0.42)); return { a: q, dy: (1 - q) * 70 }; },
        (a) => { const q = ease("outCubic", progress(a, 0, 0.38)); return { a: q, dx: (q - 1) * 90 }; }
      ][c.no % 3];
      Draw.drawText(ctx, L, alone ? x + L.w / 2 : x, y, { align: alone ? "center" : "left", color: th.text, em: th.accent, word: (i) => move(age - i * step) });
      ctx.restore();
      c.mark(b, x, y, L.w, L.h);
    }
  };

  // ---------- biểu đồ ----------
  // Các phần cộng lại đủ 100% → vòng tròn + thẻ chú giải; đọc tới phần nào phần đó chạy ra.
  function donut(c, area, sum) {
    const { ctx, th } = c, list = c.items, n = list.length, up = area.w < area.h * 1.1;   // khung hẹp: vòng ở trên, chú giải ở dưới
    const d = up ? Math.min(area.w * 0.8, area.h * 0.46) : Math.min(area.h, area.w * (area.w < 1300 ? 0.36 : 0.42), 680), width = d * 0.2, r = d / 2 - width / 2;
    const side = area.w < 1300 ? 48 : 90, cx = up ? area.x + area.w / 2 : area.x + d / 2, cy = up ? area.y + d / 2 : area.y + area.h / 2;
    const box = up ? { x: area.x, y: area.y + d + 32, w: area.w, h: area.h - d - 32 } : { x: area.x + d + side, y: area.y, w: area.w - d - side, h: area.h };
    const cols = up && n > 3 ? 2 : 1, lines = Math.ceil(n / cols), gap = Math.min(24, box.h * 0.04), wide1 = (box.w - gap * (cols - 1)) / cols;   // chú giải nhiều mục thì xếp 2 cột
    const h = Math.min(200, (box.h - gap * (lines - 1)) / lines), y0 = box.y + (up ? 0 : (box.h - h * lines - gap * (lines - 1)) / 2), dot = Math.min(56, h * 0.42, wide1 * 0.09), pad = Math.min(36, wide1 * 0.05);
    const V = same(ctx, list.flatMap((it) => wide(it.beat.value)), { size: Math.min(92, h * 0.52, wide1 * 0.15), min: 26, maxW: wide1 * 0.36, maxH: h * 0.9, weight: 800 });
    const vw = Math.max(...list.map((it) => V(it.beat.value).w)), left = pad + dot + pad * 0.8;
    const N = same(ctx, list.map((it) => it.beat.label), { size: Math.min(58, h * 0.38), min: 24, maxW: wide1 - left - vw - pad * 1.7, maxH: h * 0.86, weight: 600 });
    faded(ctx, c.enter, () => ring(ctx, cx, cy, r, width, 0, 1, th.look === "toi" ? th.card : "#e9e6ee"));
    let from = 0;
    list.forEach((it, k) => {
      const b = it.beat, i = k % 4, { a, on } = state(c, it), run = runOf(c, it), y = y0 + (h + gap) * Math.floor(k / cols), x = box.x + (wide1 + gap) * (k % cols), L = V(b.value), M = N(b.label), share = b.num / sum, color = k > 3 ? th.more[k - 4] : th.colors[i], slit = Math.min(0.003, share * 0.2), ink = k > 3 ? color : th.ink[i];
      ring(ctx, cx, cy, r + on * width * 0.06, width * (1 + on * 0.12), from + slit, from + share * run - slit, color);   // slit: khe giữa 2 lát, lát rất nhỏ thì khe nhỏ theo
      from += share;
      faded(ctx, lerp(GHOST, 1, a) * c.enter, () => {
        card(ctx, x, y, wide1, h, th, { r: 28 });
        if (on > 0) faded(ctx, on, () => Draw.box(ctx, x, y, wide1, h, 28, null, color, 7));
        Draw.box(ctx, x + pad, y + (h - dot) / 2, dot, dot, dot * 0.3, color);
        if (M) write(c, M, x + left, y + (h - M.h) / 2, a, { color: th.text, em: th.accent });
        faded(ctx, a, () => value(c, it, L, x + wide1 - pad * 0.9, y + (h - L.h) / 2, run, { right: true, color: ink, maxW: wide1 * 0.36 }));
      });
      const T = M || L, tx = M ? x + left : x + wide1 - pad * 0.9 - L.w, edge = cols < 2 || k % 2 ? [x + wide1 + 18, y + h / 2, 1, 0] : [x - 18, y + h / 2, -1, 0];
      mark(c, it, tx, y + (h - T.h) / 2, T.w, T.h, { free: M ? { x: tx, y, w: wide1 - left - L.w - 50, h } : { x: x + left, y, w: wide1 - left, h }, out: edge });
    });
    const now = list[c.pos], a = kit.appear(c, now);   // giữa vòng: số đang đọc
    const M = same(ctx, list.map((it) => it.beat.value), { size: d * 0.2, min: 24, maxW: (r - width / 2) * 1.6, maxH: d * 0.4, weight: 800 })(now.beat.value);
    write(c, M, cx, cy - M.h / 2, a, { align: "center", color: th.text });
  }

  // Còn lại: thanh ngang, tên và số nằm trên thanh.
  function bars(c, area, top) {
    const { ctx, F, th } = c, list = pageOf(c.items, c.pos, F.vertical ? 6 : 5), n = list.length;
    const h = Math.min(area.h, 270 * n + 60), y0 = area.y + (area.h - h) / 2, pad = Math.min(60, area.w * 0.05), each = (h - 48) / n, bar = Math.min(84, each * 0.36), w = area.w - pad * 2;
    const room = Math.min(110, each - bar - 14);
    const V = same(ctx, list.flatMap((it) => wide(it.beat.value)), { size: Math.min(76, room * 0.76), min: 26, maxW: w * 0.34, maxH: room, weight: 800 });
    const vw = Math.max(...list.flatMap((it) => wide(it.beat.value)).map((s) => V(s).w));
    const N = same(ctx, list.map((it) => it.beat.label), { size: Math.min(58, room * 0.62), min: 24, maxW: w - vw - 40, maxH: room, weight: 600 });
    faded(ctx, c.enter, () => card(ctx, area.x, y0, area.w, h, th));
    list.forEach((it, k) => {
      const b = it.beat, i = it.k % 4, { a, on } = state(c, it), run = runOf(c, it), y = y0 + 24 + each * k + (each - room - bar) / 2, L = V(b.value), M = N(b.label);
      faded(ctx, c.enter, () => {
        pill(ctx, area.x + pad, y + room, w, bar, Math.max(0, b.num / top) * run * a, th.soft[i], th.colors[i]);
        if (on > 0) faded(ctx, on, () => Draw.box(ctx, area.x + pad - 5, y + room - 5, w + 10, bar + 10, bar / 2 + 5, null, th.colors[i], 5));
        if (M) write(c, M, area.x + pad, y + room - 6 - M.h, a, { color: th.text, em: th.accent });
        faded(ctx, a, () => value(c, it, L, area.x + pad + w, y + room - 4 - L.h, run, { right: true, color: th.ink[i], maxW: w * 0.4 }));
      });
      const T = M || L, tx = area.x + pad + (M ? 0 : w - L.w);
      mark(c, it, tx, y + room - (M ? 6 : 4) - T.h, T.w, T.h, { free: { x: area.x - 60, y, w: pad + 60 + (M ? w - L.w - 10 : w), h: room }, order: M ? ["right", "left"] : ["left"] });
    });
  }

  global.MotionLookVe = { ...PAINT, cut, pageOf };
})(window);
