/* MotionScenes (phần 2) — vẽ cảnh ảnh, biểu đồ cột, khối code. Cú pháp ở mo_types.js. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Draw = global.MotionDraw;
  const { PAINT, kit } = global.MotionScenes;
  const { ease, progress, lerp } = Core;
  const MONO = 'Consolas, "Courier New", monospace';
  const TOKENS = new RegExp([
    "(//.*|/\\*.*?\\*/|(?:^|\\s)#\\s.*|--\\s.*|<!--.*?-->)",
    "(\"[^\"]*\"|'[^']*'|`[^`]*`)",
    "\\b(and|as|async|await|break|case|class|const|def|do|elif|else|except|export|false|False|finally|for|from|function|if|import|in|is|let|new|None|not|null|or|pass|print|public|return|select|SELECT|FROM|WHERE|static|switch|this|throw|true|True|try|var|void|while|with|yield)\\b"
  ].join("|"), "g");

  // ---------- ảnh ----------
  function missing(c, box, file) {
    const { ctx, th } = c;
    Draw.box(ctx, box.x, box.y, box.w, box.h, 24, th.box, th.muted, 4);
    const L = Draw.layout(ctx, "Chưa có ảnh: " + file, { size: 48, min: 26, maxW: box.w - 80, maxH: box.h - 40, weight: 600 });
    Draw.drawText(ctx, L, box.x + box.w / 2, box.y + (box.h - L.h) / 2, { align: "center", color: th.muted });
  }

  PAINT.image = function (c) {
    const { ctx, F, th } = c;
    const area = kit.header(c), first = c.items[0], now = c.items[c.pos];
    const notes = c.items.map((it) => (it.beat.kind === "image" ? it.beat.caption : it.beat.note) || "");
    const o = { size: F.vertical ? 56 : 52, min: 28, maxW: area.w, maxH: F.vertical ? 230 : 140, weight: 600 };
    const Ls = notes.map((s) => (s ? Draw.layout(ctx, s, o) : null)), noteH = Math.max(0, ...Ls.map((L) => (L ? L.h + 28 : 0)));
    const box = { x: area.x, y: area.y, w: area.w, h: area.h - noteH };
    const p = kit.appear(c, first, 0.5), pic = c.images && c.images.get(first.beat.file);
    // Ảnh dẹt trong khung dọc: chú thích đi sát dưới ảnh, không rớt xuống đáy khung.
    const k = pic ? Math.min(box.w / pic.w, box.h / pic.h) : 0, w = pic ? pic.w * k : box.w, h = pic ? pic.h * k : box.h;
    const x = box.x + (box.w - w) / 2, y = box.y + (box.h - h) / 2;
    kit.faded(ctx, p, () => {
      if (!pic) { missing(c, box, first.beat.file); return; }
      ctx.save();
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, 20);
      ctx.clip();
      // Phóng rất chậm vào giữa cho hình không đứng im; khung tô sáng phóng theo nên vẫn đúng chỗ.
      const z = 1 + 0.05 * progress(c.t, first.start, Math.max(3, c.tm.dur));
      ctx.translate(x + w / 2, y + h / 2);
      ctx.scale(z, z);
      ctx.translate(-w / 2, -h / 2);
      ctx.drawImage(pic.img, 0, 0, w, h);
      if (now.beat.zone) {
        const q = ease("inOutCubic", progress(c.t, now.start, 0.45)), prev = c.items[c.pos - 1].beat.zone, to = now.beat.zone;
        const from = prev || { x: 0, y: 0, w: 1, h: 1 };   // khung đầu tiên thu từ cả ảnh vào
        const [zx, zy, zw, zh] = ["x", "y", "w", "h"].map((n, i) => lerp(from[n], to[n], q) * (i % 2 ? h : w));
        kit.faded(ctx, prev ? 0.55 : 0.55 * q, () => {
          ctx.fillStyle = "#000000";
          ctx.fillRect(0, 0, w, zy);
          ctx.fillRect(0, zy + zh, w, h - zy - zh);
          ctx.fillRect(0, zy, zx, zh);
          ctx.fillRect(zx + zw, zy, w - zx - zw, zh);
        });
        // Phóng ảnh đẩy mép ra ngoài khung cắt: kéo viền vào phần còn thấy.
        const mx = w / 2 * (1 - 1 / z) + 4, my = h / 2 * (1 - 1 / z) + 4;
        const x0 = Math.max(zx, mx), y0 = Math.max(zy, my), x1 = Math.min(zx + zw, w - mx), y1 = Math.min(zy + zh, h - my);
        Draw.box(ctx, x0, y0, Math.max(1, x1 - x0), Math.max(1, y1 - y0), 14, null, th.accent, 8);
      }
      ctx.restore();
    });
    const zone = now.beat.zone || { x: 0, y: 0, w: 1, h: 1 };
    c.mark(now, x + zone.x * w, y + zone.y * h, zone.w * w, zone.h * h);
    const L = Ls[c.pos];
    if (L) Draw.drawText(ctx, L, area.x + area.w / 2, y + h + 28, { align: "center", color: th.text, em: th.accent, word: Draw.rise(c.t - now.start, Draw.pace(0.06, now.dur, L.count), 24) });
  };

  // ---------- biểu đồ cột ----------
  PAINT.chart = function (c) {
    const { ctx, F, th } = c;
    const area = kit.header(c), list = kit.page(c, c.items, c.pos, F.vertical ? 5 : 7);
    const top = Math.max(...c.items.map((it) => it.beat.num), 1e-9), cw = area.w / list.length, bw = Math.min(200, cw * 0.62);
    // Mọi cột cùng cỡ chữ: lấy cỡ nhỏ nhất. Số đang chạy có thể rộng hơn số cuối nên thử cả chữ số béo nhất.
    const same = (texts, o) => {
      const size = Math.min(...texts.map((s) => Draw.layout(ctx, s, o).size));
      return { ...o, size };
    };
    const lo = same(list.map((it) => it.beat.label), { size: 46, min: 24, maxW: cw * 0.92, maxH: 130, weight: 600 });
    const vo = same(list.flatMap((it) => [it.beat.value, it.beat.value.replace(/\d/g, "8")]), { size: 64, min: 26, maxW: cw * 0.96, maxH: 90, weight: 800 });
    const labels = list.map((it) => Draw.layout(ctx, it.beat.label, lo)), values = list.map((it) => Draw.layout(ctx, it.beat.value, vo));
    const lh = Math.max(...labels.map((L) => L.h)), vh = Math.max(...values.map((L) => L.h));
    const base = area.y + area.h - lh - 24, tall = area.h - lh - 24 - vh - 14;
    Draw.chalk(ctx, area.x, base, area.x + area.w, base - 3, ease("outCubic", progress(c.t, list[0].start, 0.5)), th.muted, 6, c.seed);
    list.forEach((it, i) => {
      const b = it.beat, cx = area.x + cw * (i + 0.5), run = ease("outCubic", progress(c.t, it.start, Math.min(1.1, Math.max(0.5, it.dur * 0.6))));
      kit.faded(ctx, kit.appear(c, it, 0.25), () => {
        const h = Math.max(0, b.num / top) * tall * run, on = it.k === c.pos;
        if (h > 2) Draw.box(ctx, cx - bw / 2, base - 4 - h, bw, h, Math.min(14, h / 2), on ? th.accent : th.second);
        const V = run < 1 ? Draw.layout(ctx, Core.formatLike(b.num * run, b), { ...vo, min: vo.size, live: true }) : values[i];
        c.mark(it, cx - V.w / 2, base - 14 - h - vh, V.w, vh);
        Draw.drawText(ctx, V, cx, base - 14 - h - vh, { align: "center", color: on ? th.accent : th.text });
        Draw.drawText(ctx, labels[i], cx, base + 20, { align: "center", color: th.text, em: th.accent });
      });
    });
  };

  // ---------- code ----------
  // Tách 1 dòng code thành [chữ, loại]: 1 = chú thích, 2 = chuỗi, 3 = từ khóa, 0 = còn lại.
  function tokens(line) {
    const out = [];
    let at = 0;
    for (const m of line.matchAll(TOKENS)) {
      if (m.index > at) out.push([line.slice(at, m.index), 0]);
      out.push([m[0], m[1] ? 1 : m[2] ? 2 : 3]);
      at = m.index + m[0].length;
    }
    if (at < line.length) out.push([line.slice(at), 0]);
    return out;
  }

  PAINT.code = function (c) {
    const { ctx, F, th } = c;
    const area = kit.header(c), it = c.items[0], pad = 44;
    const rows = it.beat.code.replace(/\t/g, "  ").split("\n").slice(0, global.MotionTypes.CODE_ROWS);
    ctx.font = "600 100px " + MONO;
    const em = ctx.measureText("0").width / 100, longest = Math.max(1, ...rows.map((r) => Array.from(r).length));
    const size = Math.max(24, Math.min(F.vertical ? 44 : 52, (area.w - pad * 2) / longest / em, (area.h - pad * 2) / rows.length / 1.45));
    const lineH = Math.min(size * 1.45, (area.h - pad * 2) / rows.length), cw = size * em, fit = Math.floor((area.w - pad * 2) / cw + 1e-6);
    const w = Math.min(area.w, Math.max(longest * cw + pad * 2, area.w * 0.6)), h = rows.length * lineH + pad * 2;
    const x = area.x + (area.w - w) / 2, y = area.y + (area.h - h) * 0.45, step = Math.min(0.25, it.dur * 0.5 / rows.length);
    const color = [th.text, th.muted, th.second, th.accent];
    c.mark(it, x, y, w, h);
    kit.faded(ctx, kit.appear(c, it, 0.35), () => {
      Draw.box(ctx, x, y, w, h, 24, th.box, th.muted, 3);
      ctx.textBaseline = "alphabetic";
      ctx.textAlign = "left";
      rows.forEach((row, i) => {
        const chars = Array.from(row), text = chars.length > fit ? chars.slice(0, fit - 1).join("") + "…" : row;
        kit.faded(ctx, progress(c.t, it.start + 0.15 + i * step, 0.25), () => {
          ctx.font = "600 " + size + "px " + MONO;
          let col = 0;
          for (const [s, kind] of tokens(text)) {
            ctx.fillStyle = color[kind];
            if (s.trim()) ctx.fillText(s, x + pad + col * cw, y + pad + i * lineH + lineH * 0.72);
            col += Array.from(s).length;
          }
        });
      });
    });
  };

  global.MotionScenes.tokens = tokens;
})(window);
