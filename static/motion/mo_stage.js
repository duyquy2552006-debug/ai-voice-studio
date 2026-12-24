/* MotionStage — ghép kho đồ họa vào cảnh đúng lúc đọc tới: giờ của từng thẻ {tên}, khung hình bên cạnh, hiệu ứng nhấn, phóng to.
   Hàm thuần theo giây; cảnh không có thẻ thì không đụng tới. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Subs = global.MotionSubs;
  const Pics = global.MotionPics;
  const { ease, progress, lerp } = Core;
  const EARLY = 0.12;     // hình bắt đầu vẽ trước tiếng một chút, giống mốc cảnh (MotionAlign.LEAD)
  const LEAVE = 0.25;     // giây hình cũ mờ đi trước khi hình sau vào
  const ZOOM = 0.6;       // giây tiến vào / lùi ra
  const PART = { wide: 0.3, tall: 0.27 };   // phần khung dành cho hình

  // Giờ mọi thẻ của video → từng cảnh: null (không có thẻ) hoặc {pics: [{pic, start, end}], fx: [{fx, j: nhịp, start, end}]}.
  // infoOf(lượt thu) → kết quả nghe, để từ sau chỗ nghỉ bắt đầu đúng lúc giọng đọc tiếp.
  function plan(scenes, timing, infoOf) {
    return scenes.map((sc, i) => {
      if (!sc.beats.some((b) => b.cues)) return null;
      const tm = timing.scenes[i], end = tm.start + tm.dur, all = [];
      sc.beats.forEach((b, j) => {
        if (!b.cues) return;
        const { at } = Subs.beatWords(b, tm, j, infoOf), next = tm.beats[j + 1];
        for (const c of b.cues) {
          const word = tm.beats[j].start + (at.length ? at[Math.min(c.at, at.length - 1)][0] : 0);
          // Hiệu ứng nhấn cần nội dung hiện ra rồi mới khoanh được.
          const early = c.fx ? Math.max(word, tm.beats[j].start + 0.5) : word - EARLY;
          const start = Math.max(tm.start, Math.min(end - 0.3, early + c.delay));   // early: giờ khi chưa cộng độ trễ, để kéo trên dòng thời gian
          all.push({ ...c, j, word, early, start, end: c.fx && (c.fx === "to" || c.fx === "ten" || b.kind === "heading") ? Math.max(start + 0.8, next ? next.start - 0.1 : end) : Infinity });
        }
      });
      const pics = all.filter((c) => c.pic).sort((a, b) => a.start - b.start);
      // 2 thẻ sát nhau: hình trước phải kịp vẽ xong rồi hình sau mới vào.
      pics.forEach((p, k) => {
        const next = pics[k + 1];
        if (next) p.end = next.start = Math.min(Math.max(next.start, p.start + Pics.DRAWN + LEAVE), Math.max(next.start, end - 0.3));
      });
      return { pics, fx: all.filter((c) => c.fx) };
    });
  }

  // Chia khung F: phần nội dung và ô đặt hình (khung ngang: cột phải; khung dọc: dải dưới).
  function split(F) {
    if (F.vertical) {
      const h = F.h * PART.tall;
      return { main: { ...F, h: F.h - h - 30 }, slot: { x: F.x, y: F.y + F.h - h, w: F.w, h }, dx: 0, dy: (h + 30) / 2 };
    }
    const w = F.w * PART.wide;
    return { main: { ...F, w: F.w - w - 50 }, slot: { x: F.x + F.w - w, y: F.y, w, h: F.h }, dx: (w + 50) / 2, dy: 0 };
  }

  // Máy quay: phóng quanh vùng b sao cho b vừa đẹp giữa khung, q = 0..1.
  function camera(ctx, F, b, q) {
    const z = lerp(1, Math.max(1, Math.min(1.7, F.w * 0.86 / b.w, F.h * 0.7 / b.h)), q);
    const cx = b.x + b.w / 2, cy = b.y + b.h / 2;
    ctx.translate(lerp(cx, F.x + F.w / 2, q), lerp(cy, F.y + F.h / 2, q));
    ctx.scale(z, z);
    ctx.translate(-cx, -cy);
  }

  /* Vẽ cảnh c (bối cảnh của MotionScenes) kèm thẻ. st: phần của plan cho cảnh này; paint(c) vẽ nội dung cảnh. */
  function show(c, st, paint) {
    const { ctx, F, th, t } = c;
    const boxes = new Map();   // nhịp thứ j → vùng chữ/hình của nó ở khung hình này
    const items = c.items.map((it) => ({ ...it }));
    const inner = { ...c, items, mark: (it, x, y, w, h) => boxes.set(it.j, { x, y, w, h }) };
    const zoom = st.fx.find((f) => f.fx === "to" && t >= f.start && t < f.end + ZOOM);
    ctx.save();
    if (st.pics.length) {
      const part = split(F), k = 1 - ease("inOutCubic", progress(t, st.pics[0].start - 0.2, 0.5));
      inner.F = part.main;
      st.pics.forEach((p) => {
        if (t < p.start) return;
        const out = progress(t, p.end - LEAVE, LEAVE), { slot } = part, size = Math.min(slot.w, slot.h, 520);
        if (out >= 1) return;
        ctx.save();
        ctx.globalAlpha *= 1 - out;
        Pics.draw(ctx, p.pic, slot.x + slot.w / 2, slot.y + slot.h / 2, size * lerp(1, 0.85, out), t - p.start, th);
        ctx.restore();
      });
      if (zoom && t >= st.pics[0].start) {   // phần phóng to không được đè lên hình bên cạnh
        ctx.beginPath();
        ctx.rect(0, 0, F.vertical ? F.W : part.slot.x - 10, F.vertical ? part.slot.y - 5 : F.H);
        ctx.clip();
      }
      ctx.translate(part.dx * k, part.dy * k);   // chưa có hình thì nội dung đứng giữa khung, có hình thì nhường chỗ
    }
    if (zoom) {
      // Vẽ thử lần đầu (trong suốt) chỉ để biết nội dung nằm đâu, rồi mới dời máy quay.
      ctx.save();
      ctx.globalAlpha = 0;
      paint(inner);
      ctx.restore();
      const b = boxes.get(zoom.j);
      if (b) camera(ctx, inner.F, b, ease("inOutCubic", progress(t, zoom.start, ZOOM)) * (1 - ease("inOutCubic", progress(t, zoom.end, ZOOM))));
      boxes.clear();
    }
    paint(inner);
    st.fx.forEach((f, k) => {
      const b = boxes.get(f.j), out = progress(t, f.end - LEAVE, LEAVE);
      if (!b || t < f.start || out >= 1) return;
      ctx.save();
      ctx.globalAlpha *= 1 - out;
      Pics.effect(ctx, f.fx, b, t - f.start, th, c.seed + "fx" + k, inner.F);
      ctx.restore();
    });
    ctx.restore();
  }

  global.MotionStage = { plan, split, show };
})(window);
