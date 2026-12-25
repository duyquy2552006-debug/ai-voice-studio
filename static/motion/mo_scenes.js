/* MotionScenes — vẽ từng loại cảnh theo giây. renderFrame(ctx, model, t) dùng chung cho xem trước và xuất video.
   Thêm loại cảnh: 1 mục trong Core.SCENE_TYPES (cú pháp) + 1 hàm cùng id trong PAINT (ở đây hoặc mo_scenes2.js). */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Draw = global.MotionDraw;
  const { ease, progress, lerp } = Core;
  const EXIT = 0.35;   // giây cảnh mờ đi trước khi sang cảnh sau (nằm trong khoảng nghỉ giữa cảnh)

  // ---------- bối cảnh của 1 khung hình ----------
  // c: {ctx, F, th, sc, tm, t, seed, no, items, pos, images, mark} — items: nhịp nội dung (bỏ nhịp tiêu đề phần), pos: nhịp đang đọc.
  // mark(nhịp, x, y, rộng, cao): báo nội dung của nhịp nằm đâu, để MotionStage khoanh tròn, gạch chân… đúng chỗ.
  function appear(c, it, dur, name) { return ease(name || "outCubic", progress(c.t, it.start, dur || 0.45)); }

  // Nhịp đã đọc qua thì mờ bớt để mắt theo nhịp đang đọc.
  function dim(c, k) {
    const next = c.items[k + 1];
    return next ? lerp(1, 0.5, progress(c.t, next.start, 0.4)) : 1;
  }

  // Nhiều nhịp hơn 1 khung chứa được → sang trang theo nhịp đang đọc. overlap: trang sau lặp lại mục cuối trang trước.
  function page(c, items, pos, per, overlap) {
    const step = overlap ? per - 1 : per;
    const no = overlap ? Math.floor(Math.max(0, pos - 1) / step) : Math.floor(pos / step);
    return items.slice(no * step, no * step + per);
  }

  function faded(ctx, a, fn) {
    if (a <= 0) return;
    ctx.save();
    ctx.globalAlpha *= a;
    fn();
    ctx.restore();
  }

  // Tên phần ở đầu cảnh. Có nhịp 'heading' → hiện to giữa khung khi đọc, rồi thu lên góc nhường chỗ cho nội dung.
  function header(c) {
    if (c.th.look) return global.MotionLook.head(c);
    const { ctx, F, th, sc } = c;
    const own = sc.beats.length > 0 && sc.beats[0].kind === "heading";
    const text = own ? sc.beats[0].text : sc.title;
    if (!text) return { x: F.x, y: F.y, w: F.w, h: F.h };
    const big = 1.6;
    const L = Draw.layout(ctx, text, {
      size: own ? (F.vertical ? 72 : 68) : 46, min: 28, maxW: F.w / big, maxH: F.h * 0.2, weight: own ? 800 : 600
    });
    if (own) {
      const b0 = c.tm.beats[0], b1 = c.tm.beats[1];
      const k = b1 ? ease("inOutCubic", progress(c.t, b1.start - 0.25, 0.5)) : 0;
      const s = lerp(big, 1, k), y = lerp(F.y + (F.h - L.h * big) / 2, F.y, k);
      c.mark({ j: 0 }, F.x, y, L.w * s, L.h * s);
      ctx.save();
      ctx.translate(F.x, y);
      ctx.scale(s, s);
      Draw.drawText(ctx, L, 0, 0, { color: th.text, em: th.accent, word: Draw.rise(c.t - b0.start, Draw.pace(0.06, b0.dur, L.count), 30) });
      Draw.chalk(ctx, 0, L.h + 12, Math.min(L.w, 340), L.h + 8, ease("outCubic", progress(c.t, b0.start + 0.35, 0.5)), th.accent, 9, c.seed);
      ctx.restore();
    } else {
      faded(ctx, progress(c.t, c.tm.start, 0.3), () => Draw.drawText(ctx, L, F.x, F.y, { color: th.muted }));
    }
    const top = L.h + (own ? 64 : 56);
    return { x: F.x, y: F.y + top, w: F.w, h: F.h - top };
  }

  // Hộp của sơ đồ và vòng lặp. pics: trong cảnh có hộp kèm hình → chừa chỗ (hộp cao: hình trên chữ, hộp dẹt: hình bên trái).
  function nodeText(c, texts, bw, bh, pics) {
    const tall = bh >= 240, ps = !pics ? 0 : tall ? Math.min(190, bh * 0.48) : Math.min(120, bh * 0.75, bw * 0.3);
    const o = { min: 24, maxW: bw - (c.th.look ? 40 : 56) - (tall ? 0 : ps), maxH: bh - (c.th.look ? 20 : 40) - (tall ? ps : 0), weight: 600, tall, ps };
    return { ...o, size: Math.min(...texts.map((s) => Draw.layout(c.ctx, s, { size: 66, ...o }).size)) };
  }

  function node(c, it, x, y, bw, bh, o) {
    const { ctx, th } = c, now = it.k === c.pos, p = progress(c.t, it.start, 0.4), i = it.k % 4;
    const color = !now ? th.text : th.look ? th.on[i] : th.onAccent, hot = th.look ? th.colors[i] : th.accent;   // kiểu mới: mỗi hộp 1 màu
    faded(ctx, progress(p, 0, 0.4), () => {
      const s = lerp(0.8, 1, ease("outBack", p)), L = Draw.layout(ctx, it.beat.text, o), ps = it.beat.pic ? o.ps : 0;
      ctx.translate(x + bw / 2, y + bh / 2);
      ctx.scale(s, s);
      Draw.box(ctx, -bw / 2, -bh / 2, bw, bh, 26, now ? hot : th.box, now || th.look ? hot : th.muted, 5);
      const px = o.tall ? 0 : -bw / 2 + 24 + ps / 2, py = o.tall ? -(L.h + ps) / 2 + ps / 2 - (th.look ? ps * 0.05 : 0) : 0;
      if (ps) global.MotionPics.draw(ctx, it.beat.pic, px, py, th.look ? ps * 0.86 : ps, c.t - it.start, th, { quiet: true, tone: i, color: now && !th.look ? th.onAccent : hot });
      Draw.drawText(ctx, L, o.tall ? 0 : ps / 2, -L.h / 2 + (o.tall ? ps / 2 : 0), { align: "center", color });
    });
    // Mũi tên: sơ đồ ngang thì chỉ từ dưới lên; còn lại từ phía mép khung, không đứng giữa 2 hộp.
    const F = c.F, flat = c.sc.type === "diagram" && !F.vertical;
    global.MotionPics.mark(c, it, x, y, bw, bh, { fill: now ? hot : null, free: flat ? { x, y: F.y, w: bw, h: F.h } : { x: F.x - 76, y, w: F.w + 152, h: bh },
      order: flat ? ["down", "up"] : x + bw / 2 < F.x + F.w / 2 - 1 ? ["left"] : ["right"] });
  }

  // ---------- từng loại cảnh ----------
  const PAINT = {
    title(c) {
      const { ctx, F, th } = c;
      const b = c.items[0];
      const level2 = b.beat.level === 2;
      const L = Draw.layout(ctx, b.beat.text, {
        size: (F.vertical ? 128 : 156) * (level2 ? 0.8 : 1), min: 44, maxW: F.w, maxH: F.h * 0.78, weight: 800
      });
      const y = F.y + (F.h - L.h) / 2, step = Draw.pace(0.07, b.dur, L.count);
      Draw.drawText(ctx, L, F.x, y, { color: th.text, em: th.accent, word: Draw.rise(c.t - b.start, step, 60) });
      c.mark(b, F.x, y, L.w, L.h);
      const last = L.lines[L.lines.length - 1];
      const from = b.start + Math.min(0.9, L.count * step) + 0.15;
      Draw.chalk(ctx, F.x, y + L.h + 22, F.x + (last ? last.width : 0), y + L.h + 12,
        ease("outCubic", progress(c.t, from, 0.6)), th.accent, 16, c.seed);
    },

    bullets(c) {
      const { ctx, F, th } = c;
      const area = header(c);
      const list = page(c, c.items, c.pos, F.vertical ? 7 : 5);
      const pics = list.some((it) => it.beat.pic), indent = pics ? 150 : 92;
      const S = Draw.stack(ctx, list.map((it) => it.beat.text), {
        size: F.vertical ? 76 : 92, min: 30, w: area.w - indent, h: area.h, gap: 0.6, weight: 600
      });
      let y = area.y + Math.max(0, area.h - S.h) * 0.45;
      list.forEach((it, k) => {
        const L = S.items[k], p = appear(c, it), top = y;
        faded(ctx, p * dim(c, it.k), () => {
          if (it.beat.pic) global.MotionPics.draw(ctx, it.beat.pic, area.x + 60, top + L.lineH / 2, Math.min(130, L.lineH + S.gap * 0.7), c.t - it.start, th, { quiet: true });
          else Draw.chalk(ctx, area.x, top + L.lineH * 0.53, area.x + 52, top + L.lineH * 0.5,
            ease("outCubic", progress(c.t, it.start, 0.3)), th.accent, 10, c.seed + it.k);
          Draw.drawText(ctx, L, area.x + indent + (1 - p) * 40, top, { color: th.text, em: th.accent });
        });
        c.mark(it, area.x + indent, top, L.w, L.h);
        y += L.h + S.gap;
      });
    },

    quote(c) {
      const { ctx, F, th } = c;
      const area = header(c);
      const list = page(c, c.items, c.pos, 4);
      const S = Draw.stack(ctx, list.map((it) => it.beat.text), {
        size: F.vertical ? 92 : 116, min: 34, w: area.w - 40, h: area.h - 190, gap: 0.35, weight: 600
      });
      const y0 = area.y + Math.max(0, area.h - 190 - S.h) * 0.45;
      // Dấu ngoặc kép vẽ bằng 2 nét phấn, không phụ thuộc hình chữ của font.
      const q = ease("outBack", progress(c.t, c.items[0].start, 0.4));
      for (let i = 0; i < 2; i++) {
        Draw.chalk(ctx, area.x + 56 + i * 62, y0 + 20, area.x + 28 + i * 62, y0 + 108, q, th.accent, 30, c.seed + i);
      }
      let y = y0 + 160;
      list.forEach((it, k) => {
        const L = S.items[k];
        Draw.drawText(ctx, L, area.x, y, { color: th.text, em: th.accent, word: Draw.rise(c.t - it.start, Draw.pace(0.14, it.dur, L.count), 24) });
        global.MotionPics.mark(c, it, area.x, y, L.w, L.h, { free: { x: area.x, y, w: area.w + 110, h: L.h } });
        y += L.h + S.gap;
      });
    },

    stat(c) {
      const { ctx, F, th } = c;
      const area = header(c);
      const list = page(c, c.items, c.pos, 3);
      const n = list.length;
      const cw = F.vertical ? area.w : area.w / n, ch = F.vertical ? area.h / n : area.h;
      const w = cw * (n > 1 ? 0.88 : 1);
      const o = { size: n > 1 ? 200 : 340, min: 48, maxW: w, maxH: ch * 0.5, weight: 800 };
      // Các số cạnh nhau cùng cỡ và cùng hàng: lấy cỡ nhỏ nhất, chiều cao lớn nhất.
      // Lúc chạy, số có thể rộng hơn số cuối (1111 → 1088): thử cả khi mọi chữ số là số béo nhất.
      const wide = (v) => [v, ...["0", "4", "8"].map((d) => v.replace(/\d/g, d))];
      o.size = Math.min(...list.flatMap((it) => wide(it.beat.value)).map((v) => Draw.layout(ctx, v, o).size));
      const Vs = list.map((it) => Draw.layout(ctx, it.beat.value, o));
      const Ls = list.map((it) => Draw.layout(ctx, it.beat.label || "", { size: n > 1 ? 46 : 60, min: 28, maxW: w * 0.92, maxH: ch * 0.3, weight: 600 }));
      const isShare = (b) => typeof b.num === "number" && /^\s*%/.test(b.suffix || "") && b.num >= 0 && b.num <= 100;   // "phần của 100" mới vẽ thanh
      const vh = Math.max(...Vs.map((V) => V.h)), barH = list.some((it) => isShare(it.beat)) ? 22 : 0;
      const total = vh + (barH ? barH + 44 : 0) + 10 + Math.max(...Ls.map((L) => L.h));
      list.forEach((it, k) => {
        const b = it.beat;
        const cx = area.x + (F.vertical ? cw / 2 : cw * (k + 0.5));
        const y = area.y + (F.vertical ? ch * k : 0) + (ch - total) / 2;
        const V = Vs[k], label = Ls[k], counts = typeof b.num === "number";
        const p = appear(c, it, 0.3);
        c.mark(it, cx - V.w / 2, y + vh * 0.12, V.w, vh * 0.74);   // bỏ khoảng trống trên dưới số: vòng khoanh không chạm nhãn
        const run = ease("outCubic", progress(c.t, it.start, Math.min(1.4, Math.max(0.7, it.dur * 0.6))));
        faded(ctx, p * dim(c, it.k), () => {
          // Số đang chạy xếp bằng đúng cỡ của số cuối, nên không giật cỡ chữ.
          const now = counts ? Core.formatLike(b.num * run, b) : b.value;
          const N = counts && run < 1 ? Draw.layout(ctx, now, { size: V.size, min: V.size, maxW: w, maxH: V.h, weight: 800, live: true }) : V;
          Draw.drawText(ctx, N, cx, y + (vh - V.h) / 2, { align: "center", color: th.accent });
          const at = y + vh + (barH ? barH + 44 : 0);
          if (isShare(b)) {
            const bw = w * 0.72;
            Draw.box(ctx, cx - bw / 2, y + vh + 14, bw, barH, barH / 2, th.box, th.muted, 2);
            const fill = bw * b.num / 100 * run;
            if (fill > barH) Draw.box(ctx, cx - bw / 2, y + vh + 14, fill, barH, barH / 2, th.accent);
          }
          Draw.drawText(ctx, label, cx, at + 10, { align: "center", color: th.text, em: th.accent });
        });
      });
    },

    compare(c) {
      const { ctx, F, th } = c;
      const area = header(c);
      const head = c.items[0];
      const rows = page(c, c.items.slice(1), Math.max(0, c.pos - 1), F.vertical ? 5 : 4);
      const gap = F.vertical ? 56 : 110, w = (area.w - gap) / 2;
      const X = [area.x, area.x + w + gap];
      const o = { size: F.vertical ? 66 : 92, min: 30, maxW: w, maxH: area.h * 0.26, weight: 800 };
      const titles = [head.beat.left, head.beat.right];
      o.size = Math.min(...titles.map((s) => Draw.layout(ctx, s, o).size));   // 2 tiêu đề cùng cỡ
      const H = titles.map((s) => Draw.layout(ctx, s, o));
      const headH = Math.max(H[0].h, H[1].h);
      const each = Math.min((area.h - headH - 60) / Math.max(1, rows.length), F.vertical ? 260 : 200);
      area.y += Math.max(0, area.h - headH - 60 - each * rows.length) * 0.4;
      const p = appear(c, head);
      c.mark(head, area.x, area.y, area.w, headH);
      faded(ctx, p, () => {
        [th.second, th.accent].forEach((color, i) => {
          Draw.drawText(ctx, H[i], X[i] + (i ? 1 : -1) * (1 - p) * 50, area.y, { color });
          Draw.chalk(ctx, X[i], area.y + headH + 14, X[i] + w, area.y + headH + 10, ease("outCubic", progress(c.t, head.start + 0.2, 0.5)), color, 8, c.seed + i);
        });
      });
      const top = area.y + headH + 60;
      if (!rows.length) return;
      // 2 cột cùng 1 cỡ chữ: lấy cỡ nhỏ nhất vừa mọi ô.
      const cells = rows.map((it) => [it.beat.left, it.beat.right]);
      const small = { min: 26, maxW: w, maxH: each - 24, weight: 600 };
      const size = Math.min(...cells.flat().map((s) => Draw.layout(ctx, s, { size: F.vertical ? 56 : 76, ...small }).size));
      rows.forEach((it, k) => {
        const a = appear(c, it), y = top + each * k;
        c.mark(it, area.x, y, area.w, each - 24);
        faded(ctx, a * dim(c, it.k), () => {
          cells[k].forEach((s, i) => {
            const L = Draw.layout(ctx, s, { size, ...small });
            Draw.drawText(ctx, L, X[i], y + (each - 24 - L.h) / 2 + (1 - a) * 30, { color: th.text, em: th.accent });
          });
        });
        if (k > 0) faded(ctx, a * 0.35, () => Draw.box(ctx, area.x, y - 13, area.w, 2, 1, th.muted));
      });
    },

    diagram(c) {
      const { ctx, F, th } = c;
      const area = header(c);
      const list = page(c, c.items, c.pos, F.vertical ? 5 : 4, true);
      const n = list.length, link = F.vertical ? 92 : 120;
      const bw = F.vertical ? area.w * 0.86 : Math.min(480, (area.w - link * (n - 1)) / n);
      const pics = list.some((it) => it.beat.pic);
      const bh = F.vertical ? Math.min(180, (area.h - link * (n - 1)) / n) : Math.min(pics ? 380 : 300, area.h * (pics ? 0.7 : 0.6));
      const x0 = F.vertical ? area.x + (area.w - bw) / 2 : area.x + (area.w - bw * n - link * (n - 1)) / 2;
      const y0 = F.vertical ? area.y + (area.h - bh * n - link * (n - 1)) / 2 : area.y + (area.h - bh) * 0.45;
      const o = nodeText(c, list.map((it) => it.beat.text), bw, bh, pics);
      list.forEach((it, k) => {
        const x = F.vertical ? x0 : x0 + (bw + link) * k, y = F.vertical ? y0 + (bh + link) * k : y0;
        if (k > 0) {
          // Mũi tên chạy tới trước khi hộp hiện.
          const a = progress(c.t, it.start - 0.2, 0.3);
          const [x1, y1, x2, y2] = F.vertical
            ? [x + bw / 2, y - link + 16, x + bw / 2, y - 18] : [x - link + 18, y + bh / 2, x - 20, y + bh / 2];
          Draw.chalk(ctx, x1, y1, x2, y2, a, th.muted, 8, c.seed + it.k);
          if (a >= 1) {
            const d = 22;
            for (const s of [-1, 1]) {
              Draw.chalk(ctx, x2, y2, F.vertical ? x2 + s * d : x2 - d, F.vertical ? y2 - d : y2 + s * d, 1, th.muted, 8, c.seed + it.k + s);
            }
          }
        }
        node(c, it, x, y, bw, bh, o);
      });
    },

    kinetic(c) {
      const b = c.items[0];
      // Tên phần đọc trước: hiện to rồi nhường cả khung cho chữ chốt.
      if (c.sc.beats[0].kind === "heading") faded(c.ctx, 1 - progress(c.t, b.start - 0.05, 0.2), () => header(c));
      const at = global.MotionKinetic.draw(c.ctx, c.F, c.th, b.beat.text, c.t - b.start, b.dur, c.no);
      if (at) c.mark(b, at.x, at.y, at.w, at.h);
    }
  };

  // ---------- cả video ----------
  // Gom mọi thứ cần để vẽ. timing: giờ thật sau khi thu; không có thì dùng giờ ước tính. subs: phụ đề (MotionSubs.cuesOf), null = tắt.
  // infoOf(lượt thu): kết quả nghe (MotionAlign.analyse), để hình của kho hiện đúng từ; không có thì chia đều theo âm tiết.
  // images: Map tên ảnh → {img, w, h} (MotionAssets), ảnh chưa có thì vẽ khung báo thiếu.
  function buildModel(scenes, o) {
    const opt = o || {};
    let chot = 0;
    const timing = opt.timing || Core.estimateTiming(scenes), theme = Draw.themeOf(opt.theme), Look = global.MotionLook;
    const stage = global.MotionStage.plan(scenes, timing, opt.infoOf), frame = Look.frame(Draw.frameOf(opt.aspect, !!opt.subs), theme, !!opt.subs);
    return {
      scenes,
      timing,
      stage,
      look: Look.plan(scenes, theme, stage, timing, frame.vertical),   // null = kiểu cũ
      subs: opt.subs || null,
      images: opt.images || null,
      frame,
      theme,
      kineticNo: scenes.map((s) => (s.type === "kinetic" ? chot++ : 0))
    };
  }

  function sceneAt(model, t) {
    const list = model.timing.scenes;
    let i = 0;
    while (i + 1 < list.length && list[i + 1].start <= t) i++;
    return i;
  }

  // Nhịp của dòng kịch bản này: at = giây chữ đã hiện xong (để xem lúc dừng), from = giây bắt đầu nhịp (để bấm phát).
  function spotAtLine(model, line) {
    let spot = { at: 0, from: 0 };
    model.scenes.forEach((sc, i) => sc.beats.forEach((b, j) => {
      const tm = model.timing.scenes[i].beats[j];
      if (b.line <= line || (i === 0 && j === 0)) spot = { at: tm.start + tm.dur * 0.95, from: tm.start };
    }));
    return spot;
  }

  // Phụ đề: tối đa 2 dòng trên nền mờ, nằm dưới phần hình.
  function subtitle(ctx, F, th, text) {
    const L = Draw.layout(ctx, text, { size: F.vertical ? 50 : 46, min: 30, maxW: F.w - 60, maxH: 132, weight: 600 });
    const cx = F.x + F.w / 2, y = F.subY - L.h / 2;
    faded(ctx, 0.88, () => Draw.box(ctx, cx - L.w / 2 - 28, y - 8, L.w + 56, L.h + 16, 18, th.box));
    Draw.drawText(ctx, L, cx, y, { align: "center", color: th.text });
  }

  function renderFrame(ctx, model, t) {
    const { frame: F, theme: th } = model;
    ctx.save();
    ctx.globalAlpha = 1;
    Draw.background(ctx, F, th, t);
    const i = model.scenes.length ? sceneAt(model, t) : -1;
    let view = F;   // vùng nội dung, để phụ đề đứng giữa đó chứ không vắt qua cột màu
    if (i >= 0 && model.scenes[i].beats.length && PAINT[model.scenes[i].type]) {
      const sc = model.scenes[i], tm = model.timing.scenes[i];
      const items = [];
      sc.beats.forEach((beat, j) => {
        if (beat.kind !== "heading") items.push({ beat, start: tm.beats[j].start, dur: tm.beats[j].dur, k: items.length, j });
      });
      let pos = 0;
      items.forEach((it, k) => { if (it.start <= t) pos = k; });
      const last = i === model.scenes.length - 1;
      const out = last ? 0 : progress(t, tm.start + tm.dur, EXIT);
      const c = { ctx, F, th, sc, tm, t, seed: "canh" + i + "-", no: model.kineticNo[i], items, pos, images: model.images, mark() {} };
      const paint = (model.look && global.MotionLookVe[sc.type]) || PAINT[sc.type];
      const st = model.look ? model.look[i].stage : model.stage[i];
      if (model.look) {
        global.MotionLook.begin(c, model.look, i, out);
        view = c.F0;
      }
      faded(ctx, 1 - out, () => {
        ctx.translate(0, -40 * out * out);
        if (model.look) global.MotionLook.guard(c, st);
        if (!items.length) header(c);
        else if (st) global.MotionStage.show(c, st, paint);
        else paint(c);
      });
    }
    const cue = model.subs && global.MotionSubs.cueAt(model.subs, t);
    if (cue) subtitle(ctx, view, th, cue.text);
    ctx.restore();
  }

  global.MotionScenes = { PAINT, kit: { header, faded, page, appear, dim, node, nodeText }, buildModel, sceneAt, spotAtLine, renderFrame };
})(window);
