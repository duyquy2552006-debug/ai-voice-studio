/* MotionPics — vẽ hình trong kho: nét tự hiện dần như vẽ phấn, rồi chuyển động riêng của từng hình; và 6 hiệu ứng nhấn.
   Hàm thuần theo tuổi (giây từ lúc hiện). Nét ở mo_icons.js, tên và chuyển động ở mo_lib.js. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Draw = global.MotionDraw;
  const Lib = global.MotionLib;
  const { ease, progress, lerp } = Core;
  const BOX = 24;        // khung gốc của nét
  const DRAWN = 0.8;     // giây vẽ xong 1 hình

  // ---------- nét ----------
  const ready = new Map();
  // "x y x y … z" → [{pts, cum: độ dài cộng dồn, len, closed}]
  function shapesOf(icon) {
    if (!ready.has(icon)) {
      ready.set(icon, (global.MotionIcons[icon] || "").split("|").filter(Boolean).map((s) => {
        const closed = s.endsWith("z"), v = s.replace(" z", "").split(" ").map(Number), pts = [], cum = [0];
        for (let i = 0; i < v.length; i += 2) pts.push([v[i], v[i + 1]]);
        for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
        return { pts, cum, len: cum[cum.length - 1], closed };
      }));
    }
    return ready.get(icon);
  }

  // Vẽ phần đầu của nét, dài p × cả nét.
  function trace(ctx, sh, p) {
    const stop = sh.len * p;
    ctx.beginPath();
    ctx.moveTo(sh.pts[0][0], sh.pts[0][1]);
    for (let i = 1; i < sh.pts.length; i++) {
      const [x, y] = sh.pts[i];
      if (sh.cum[i] <= stop) { ctx.lineTo(x, y); continue; }
      const [a, b] = sh.pts[i - 1], k = (stop - sh.cum[i - 1]) / (sh.cum[i] - sh.cum[i - 1]);
      ctx.lineTo(lerp(a, x, k), lerp(b, y, k));
      return;
    }
    if (sh.closed) ctx.closePath();
  }

  // ---------- chuyển động riêng (sau khi vẽ xong) ----------
  // Mỗi kiểu: (ctx, s: cỡ hình, t: giây, k: độ mạnh 0..1) — gốc tọa độ ở tâm hình.
  const wave = (t, every) => Math.sin(t * 2 * Math.PI / every);
  const MOVES = {
    nay(ctx, s, t, k) { ctx.translate(0, -Math.abs(wave(t, 2.4)) * s * 0.05 * k); },
    lac(ctx, s, t, k) { ctx.translate(0, -s * 0.4); ctx.rotate(wave(t, 1.8) * 0.12 * k); ctx.translate(0, s * 0.4); },
    dap(ctx, s, t, k) { const b = 1 + 0.08 * k * Math.pow(Math.max(0, wave(t, 1.1)), 3); ctx.scale(b, b); },
    xoay(ctx, s, t) { ctx.rotate(t * 0.7); },
    lat(ctx, s, t, k) {   // cứ 2,6 giây lật 1 vòng
      const p = ease("inOutCubic", progress(t % 2.6, 0, 0.9)), c = Math.cos(p * 2 * Math.PI);
      ctx.scale(lerp(1, Math.sign(c || 1) * Math.max(0.06, Math.abs(c)), k), 1);
    },
    rung(ctx, s, t, k) { const on = t % 1.8 < 0.5 ? 1 : 0; ctx.rotate(on * Math.sin(t * 50) * 0.07 * k); },
    bay(ctx, s, t, k) { ctx.translate(wave(t, 3.2) * s * 0.05 * k, wave(t + 0.6, 2.3) * s * 0.03 * k); },
    sang(ctx, s, t, k) { const b = 1 + 0.03 * k * wave(t, 1.6); ctx.scale(b, b); }
  };

  // Vòng tia quanh tâm: r0 → r1 (đã nhân cỡ), n tia.
  function rays(ctx, n, r0, r1, turn) {
    ctx.beginPath();
    for (let i = 0; i < n; i++) {
      const a = turn + i / n * 2 * Math.PI, c = Math.cos(a), s = Math.sin(a);
      ctx.moveTo(c * r0, s * r0);
      ctx.lineTo(c * r1, s * r1);
    }
    ctx.stroke();
  }

  /* Kiểu hình mới (th.look): hình màu bật ra trên ô nhạt màu, hoặc trên mảng màu lớn (o.quiet = false).
     o: thêm {tone: màu ô, bare: không vẽ ô}. Máy không có hình màu: vẽ nét như cũ, đặt trên ô/mảng đó. */
  function bright(ctx, icon, cx, cy, size, age, th, opt) {
    const Look = global.MotionLook, meta = Lib.BY_ICON[icon], tone = opt.tone === undefined ? Look.toneOf(icon, th) : opt.tone;
    let s = size * (opt.bare ? 0.92 : 0.62), color = opt.color || th.ink[tone % 4];
    ctx.save();
    ctx.translate(cx, cy);
    if (!opt.quiet) ({ size: s, color } = Look.slab(ctx, icon, size, age, th));
    else if (!opt.bare) Look.tile(ctx, 0, 0, size, tone, th);
    if (Look.glyph(icon)) {
      const pop = lerp(0.5, 1, ease("outBack", progress(age, 0, 0.4)));
      const move = meta && meta.move !== "lat" ? meta.move : "nay";   // lật chỉ hợp hình nét: hình màu bị bóp dẹt trông như lỗi
      if (age > 0.5) (MOVES[move] || MOVES.nay)(ctx, s, age - 0.5, progress(age, 0.5, 0.6));
      ctx.globalAlpha *= progress(age, 0, 0.12);
      ctx.scale(pop, pop);
      Look.emoji(ctx, icon, 0, 0, s);
    } else strokes(ctx, icon, 0, 0, s, age, th, { ...opt, quiet: true, color });
    ctx.restore();
  }

  /* Vẽ hình icon, tâm (cx, cy), vừa ô size × size. age: giây từ lúc hiện (< 0 = chưa hiện).
     o: {color: màu nét, fill: màu tô phần kín, quiet: hình nhỏ cạnh chữ – không tia, chuyển động nhẹ} */
  function draw(ctx, icon, cx, cy, size, age, th, o) {
    if (age < 0 || size <= 0 || !shapesOf(icon).length) return;
    (th.look ? bright : strokes)(ctx, icon, cx, cy, size, age, th, o || {});
  }

  function strokes(ctx, icon, cx, cy, size, age, th, opt) {
    const shapes = shapesOf(icon), color = opt.color || th.accent, meta = Lib.BY_ICON[icon], n = shapes.length;
    // Chừa mép: hình lắc, nảy, bung tia vẫn nằm trong ô.
    const s = size * (opt.quiet ? 0.9 : 0.78), k = s / BOX;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.strokeStyle = th.second;
    const burst = progress(age, DRAWN - 0.25, 0.55);
    if (!opt.quiet && burst > 0 && burst < 1) {
      ctx.save();
      ctx.globalAlpha *= 1 - burst;
      ctx.lineWidth = s * 0.022;
      rays(ctx, 12, s * lerp(0.5, 0.58, ease("outCubic", burst)), s * lerp(0.52, 0.64, ease("outCubic", burst)), 0.26);
      ctx.restore();
    }
    const still = age - DRAWN, strong = progress(still, 0, 0.6) * (opt.quiet ? 0.7 : 1);
    if (still > 0) {
      if (meta && meta.move === "sang" && !opt.quiet) {
        ctx.save();
        ctx.globalAlpha *= strong * (0.35 + 0.3 * wave(still, 1.6));
        ctx.lineWidth = s * 0.03;
        rays(ctx, 12, s * 0.56, s * (0.61 + 0.02 * wave(still, 1.6)), 0);
        ctx.restore();
      }
      (MOVES[meta && meta.move] || MOVES.nay)(ctx, s, still, strong);
    }
    const pop = lerp(0.8, 1, ease("outBack", progress(age, 0, 0.45)));
    ctx.scale(k * pop, k * pop);
    ctx.translate(-BOX / 2, -BOX / 2);
    ctx.lineWidth = opt.quiet ? 2 : 1.5;
    shapes.forEach((sh, i) => {
      const p = ease("inOutCubic", progress(age, i / n * DRAWN * 0.5, DRAWN * 0.5));
      if (p <= 0) return;
      if (sh.closed && p >= 1) {
        ctx.save();
        ctx.globalAlpha *= 0.22 * progress(age, i / n * DRAWN * 0.5 + DRAWN * 0.5, 0.3);
        ctx.fillStyle = opt.fill || color;
        trace(ctx, sh, 1);
        ctx.fill();
        ctx.restore();
      }
      ctx.strokeStyle = color;
      trace(ctx, sh, p);
      ctx.stroke();
    });
    ctx.restore();
  }

  // ---------- vùng chữ của nhịp ----------
  /* Báo vùng chữ của nhịp it để hiệu ứng nhấn vào đúng chỗ. Kiểu mới báo kèm o để nét nổi trên mảng màu và mũi tên không đè thẻ khác:
     fill: màu (hoặc các màu) nằm dưới chữ, không có = màu thẻ · free: vùng mũi tên được đứng · order: thử bên nào trước ·
     out: [x, y, dx, dy] đầu mũi tên khi trong vùng đó hết chỗ. Kiểu cũ không có th.spots nên bỏ qua o. */
  const keyOf = (b) => [b.x, b.y, b.w, b.h].join("|");
  function mark(c, it, x, y, w, h, o) {
    c.mark(it, x, y, w, h);
    if (c.th.spots) c.th.spots.set(keyOf({ x, y, w, h }), o || {});
  }

  function lum(hex) {
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }
  const contrast = (a, b) => (Math.max(lum(a), lum(b)) + 0.05) / (Math.min(lum(a), lum(b)) + 0.05);
  // Màu nét rõ trên mọi mảng fills: màu nhấn của kiểu nếu đủ tương phản (3:1), không thì màu chữ, trắng, xanh đen.
  function penOn(fills, th) {
    const all = [th.second, th.text, "#ffffff", "#14113a"], score = (p) => Math.min(...fills.map((f) => contrast(p, f)));
    return all.find((p) => score(p) >= 3) || all.reduce((a, p) => (score(p) > score(a) ? p : a));
  }

  // Mũi tên chỉ vào vùng b: [x, y của đầu nhọn, hướng ra xa dx, dy, dài].
  function aim(b, F, o) {
    const cx = b.x + b.w / 2, cy = b.y + b.h / 2, len = 130, f = o.free;
    if (!f) {   // đứng bên phải; hết chỗ thì bên trái; hết nữa thì từ dưới chỉ lên
      const right = F.x + F.w - (b.x + b.w) >= len + 30, side = right ? 1 : b.x - F.x >= len + 30 ? -1 : 0;
      return side ? [side > 0 ? b.x + b.w + 24 : b.x - 24, cy, side, 0, len] : [cx, b.y + b.h + 20, 0, 1, len];
    }
    const at = { right: [b.x + b.w + 24, cy, 1, 0], left: [b.x - 24, cy, -1, 0], down: [cx, b.y + b.h + 20, 0, 1], up: [cx, b.y - 20, 0, -1] };
    const room = { right: f.x + f.w - b.x - b.w, left: b.x - f.x, down: f.y + f.h - b.y - b.h, up: b.y - f.y }, order = o.order || ["right", "left"];
    const id = order.find((k) => room[k] >= 118);
    return id ? [...at[id], Math.min(len, room[id] - 48)] : [...(o.out || at[order[0]]), 50];
  }

  // ---------- hiệu ứng nhấn ----------
  // Mỗi hiệu ứng: (ctx, b: {x, y, w, h} vùng nội dung, age, th, seed, F). "phóng to" do MotionStage làm (dời cả khung hình).
  const FX = {
    khoanh(ctx, b, age, th, seed) {
      const rng = Core.makeRng(seed), p = ease("inOutCubic", progress(age, 0, 0.6)), n = 64, from = -2.4 + rng() * 0.4;
      const cx = b.x + b.w / 2, cy = b.y + b.h / 2, rx = b.w / 2 + 26 + Math.min(60, b.w * 0.05), ry = b.h / 2 + 20 + Math.min(30, b.h * 0.12);
      ctx.beginPath();
      for (let i = 0; i <= n * p; i++) {   // đi quá 1 vòng một chút, nét cuối lệch ra ngoài như vẽ tay
        const a = from + i / n * 2 * Math.PI * 1.08, out = 1 + 0.05 * i / n;
        ctx[i ? "lineTo" : "moveTo"](cx + Math.cos(a) * rx * out, cy + Math.sin(a) * ry * out);
      }
      ctx.lineWidth = 9 + th.grow;
      ctx.stroke();
    },
    chan(ctx, b, age, th, seed) {
      const y = b.y + b.h + 6;
      Draw.chalk(ctx, b.x - 6, y, b.x + b.w + 10, y - 4, ease("outCubic", progress(age, 0, 0.35)), th.second, 10, seed, th.grow);
      Draw.chalk(ctx, b.x + b.w * 0.08, y + 18, b.x + b.w * 0.9, y + 14, ease("outCubic", progress(age, 0.25, 0.35)), th.second, 8, seed + "b", th.grow);
    },
    bo(ctx, b, age, th, seed) {
      const d = Math.min(b.h * 0.22, 40);
      Draw.chalk(ctx, b.x - 14, b.y + b.h / 2 + d, b.x + b.w + 14, b.y + b.h / 2 - d, ease("outCubic", progress(age, 0, 0.35)), th.second, 14, seed, th.grow);
    },
    ten(ctx, b, age, th, seed, F) {
      const p = ease("outBack", progress(age, 0, 0.45)), sway = 12 * wave(age, 1.1) * progress(age, 0.45, 0.4), [x, y, dx, dy, len] = aim(b, F, th.spot);
      const tip = [x + dx * sway, y + dy * sway], end = [tip[0] + dx * len * p, tip[1] + dy * len * p];
      Draw.chalk(ctx, end[0], end[1], tip[0], tip[1], progress(age, 0, 0.15), th.second, 13, seed, th.grow);
      for (const s of [-1, 1]) {
        Draw.chalk(ctx, tip[0], tip[1], tip[0] + dx * 36 + dy * s * 30, tip[1] + dy * 36 + dx * s * 30, progress(age, 0.2, 0.15), th.second, 13, seed + s, th.grow);
      }
    },
    tia(ctx, b, age, th) {
      const p = progress(age, 0, 0.7), n = 18, rx = b.w / 2 + 34, ry = b.h / 2 + 26;
      if (p >= 1) return;
      ctx.globalAlpha *= 1 - p * p;
      ctx.lineWidth = 8 + th.grow;
      ctx.beginPath();
      for (let i = 0; i < n; i++) {
        const a = (i + 0.5) / n * 2 * Math.PI, c = Math.cos(a), s = Math.sin(a), r = 50 * ease("outCubic", p), r0 = r * 0.35;
        ctx.moveTo(b.x + b.w / 2 + c * (rx + r0), b.y + b.h / 2 + s * (ry + r0));
        ctx.lineTo(b.x + b.w / 2 + c * (rx + r), b.y + b.h / 2 + s * (ry + r));
      }
      ctx.stroke();
    }
  };

  function effect(ctx, id, b, age, th, seed, F) {
    if (age < 0 || !FX[id]) return;
    const spot = (th.spots && th.spots.get(keyOf(b))) || null, fills = spot ? [].concat(spot.fill || th.card) : [];
    const pass = (color, grow) => {
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      FX[id](ctx, b, age, { ...th, second: color, grow, spot: spot || {} }, seed, F);
      ctx.restore();
    };
    if (fills.length) pass(fills[0], id === "bo" ? 5 : 12);   // viền cùng màu mảng: chìm trên mảng đó, nổi lên ở chỗ nét lấn sang màu khác (gạch bỏ: viền mảnh cho còn đọc được chữ)
    pass(fills.length ? penOn(fills, th) : th.second, 0);
  }

  global.MotionPics = { DRAWN, MOVES, FX, shapesOf, draw, effect, mark, contrast };
})(window);
