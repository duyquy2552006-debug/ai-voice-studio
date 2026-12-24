/* MotionKinetic — chữ chốt chuyển động, 5 kiểu (ý từ steps/kinetic_text.py của app ghép video). Hàm thuần theo giây. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Draw = global.MotionDraw;
  const { ease, progress, lerp } = Core;

  // Mỗi kiểu: (ctx, L, cx, y, age, dur, th, F) — L là chữ đã xếp, cx tâm ngang, y mép trên, age giây từ lúc bắt đầu.
  const STYLES = {
    // nảy: từng từ bật ra, hơi quá cỡ rồi về
    nay(ctx, L, cx, y, age, dur, th) {
      const step = Draw.pace(0.08, dur, L.count);
      Draw.drawText(ctx, L, cx, y, {
        align: "center", color: th.text, em: th.accent,
        word: (i) => {
          const a = age - i * step;
          const s = lerp(0.6, 1, ease("outBack", progress(a, 0, 0.26)));
          return { a: progress(a, 0, 0.05), sx: s, sy: s };
        }
      });
    },
    // bay: cả khối từ dưới lên, vượt nhẹ rồi về
    bay(ctx, L, cx, y, age, dur, th, F) {
      const p = progress(age, 0, 0.45);
      ctx.save();
      ctx.globalAlpha *= progress(age, 0, 0.18);
      ctx.translate(0, (1 - ease("outBack", p)) * F.H * 0.12);
      Draw.drawText(ctx, L, cx, y, { align: "center", color: th.text, em: th.accent });
      ctx.restore();
    },
    // lật: quay quanh trục dọc (bề ngang từ 0 → đủ)
    lat(ctx, L, cx, y, age, dur, th) {
      const s = Math.sin(progress(age, 0, 0.36) * Math.PI / 2);
      if (s <= 0.01) return;
      ctx.save();
      ctx.translate(cx, 0);
      ctx.scale(s, 1);
      Draw.drawText(ctx, L, 0, y, { align: "center", color: th.text, em: th.accent });
      ctx.restore();
    },
    // gõ: hiện từng chữ cái, xong trong nửa thời gian của nhịp
    go(ctx, L, cx, y, age, dur, th) {
      const total = L.lines.reduce((n, l) => n + l.toks.reduce((m, k) => m + Array.from(k.w).length, 0), 0);
      const step = Math.min(0.06, Math.max(0.015, dur / 2 / Math.max(1, total)));
      let left = Math.floor(age / step) + 1;
      ctx.save();
      Draw.setFont(ctx, L.size, L.weight);
      ctx.textBaseline = "alphabetic";
      ctx.textAlign = "left";
      let caret = null;
      L.lines.forEach((line, k) => {
        const x0 = cx - line.width / 2;
        const base = y + k * L.lineH + (L.lineH - L.size) / 2 + L.size * 0.84;
        for (const tok of line.toks) {
          if (left <= 0) return;
          const chars = Array.from(tok.w);
          const part = chars.slice(0, left).join("");
          left -= chars.length;
          ctx.fillStyle = tok.em ? th.accent : th.text;
          ctx.fillText(part, x0 + tok.x, base);
          caret = { x: x0 + tok.x + ctx.measureText(part).width + 14, base };
        }
      });
      // con trỏ: đứng yên khi đang gõ, nhấp nháy khi gõ xong
      const done = age - total * step;
      if (caret && (done < 0 || Math.floor(done / 0.4) % 2 === 0) && done < 2) {
        ctx.fillStyle = th.accent;
        ctx.fillRect(caret.x, caret.base - L.size * 0.8, Math.max(4, L.size * 0.06), L.size * 0.95);
      }
      ctx.restore();
    },
    // xuyên: từ rất to thu về đúng cỡ
    xuyen(ctx, L, cx, y, age, dur, th) {
      const p = progress(age, 0, 0.32);
      const s = lerp(4, 1, ease("outCubic", p));
      const cy = y + L.h / 2;
      ctx.save();
      ctx.globalAlpha *= p * p;
      ctx.translate(cx, cy);
      ctx.scale(s, s);
      Draw.drawText(ctx, L, 0, -L.h / 2, { align: "center", color: th.text, em: th.accent });
      ctx.restore();
    }
  };
  const NAMES = Object.keys(STYLES);

  // no = thứ tự cảnh chữ chốt trong video: mỗi cảnh 1 kiểu, lần lượt, để không lặp.
  function draw(ctx, F, th, text, age, dur, no) {
    if (age < 0) return null;
    const L = Draw.layout(ctx, text, {
      size: F.vertical ? 150 : 190, min: 48, maxW: F.w, maxH: F.h * 0.8, weight: 800
    });
    const cx = F.x + F.w / 2, cy = F.y + F.h / 2, y = cy - L.h / 2;
    ctx.save();
    // phóng rất chậm cho khung hình không đứng im
    const z = 1 + 0.03 * progress(age, 0, Math.max(2, dur));
    ctx.translate(cx, cy);
    ctx.scale(z, z);
    ctx.translate(-cx, -cy);
    STYLES[NAMES[no % NAMES.length]](ctx, L, cx, y, age, dur, th, F);
    const w = Math.min(L.w, F.w) * 0.5;
    Draw.chalk(ctx, cx - w / 2, y + L.h + 26, cx + w / 2, y + L.h + 20, ease("outCubic", progress(age, 0.45, 0.5)),
      th.accent, 12, "chot" + no);
    ctx.restore();
    return { x: cx - L.w / 2, y, w: L.w, h: L.h };
  }

  global.MotionKinetic = { NAMES, draw };
})(window);
