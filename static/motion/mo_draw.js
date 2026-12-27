/* MotionDraw — đồ nghề vẽ của trang video kiến thức: khung hình, màu, nền, xếp chữ, nét phấn.
   Toạ độ luôn theo khung thật (1920×1080 hoặc 1080×1920). Cấm Math.random/Date.now: cùng giây → cùng hình. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const FAMILY = "Be Vietnam Pro";
  const FONT = '"' + FAMILY + '", "Segoe UI", sans-serif';
  const WEIGHTS = [600, 800];
  const LINE = 1.3;   // chữ Việt có 2 tầng dấu (ế, ỗ): dòng thấp hơn là dấu chạm dòng trên

  // Vùng an toàn: chừa đáy cho phụ đề (subY = giữa dải phụ đề); khung dọc chừa thêm chỗ nút bấm của Shorts/TikTok,
  // nên khi bật phụ đề thì phần hình phải thấp bớt subRoom.
  const FRAMES = {
    "16:9": { W: 1920, H: 1080, vertical: false, x: 150, y: 96, w: 1620, h: 820, subY: 990, subRoom: 0 },
    "9:16": { W: 1080, H: 1920, vertical: true, x: 84, y: 230, w: 900, h: 1270, subY: 1445, subRoom: 140 }
  };

  // Có look = kiểu mới (mo_look.js): 4 màu xoay vòng theo mục; ink: màu đó khi làm chữ trên thẻ; soft: bản nhạt làm ô hình;
  // Cờ (test_motion_co kiểm): look = tên kiểu mới ("" = kiểu cũ); ground = hoa văn nền; blocks = mảng màu lớn, cột, thẻ đang đọc tô kín.
  // vsBg/vsInk: huy hiệu VS; track: rãnh vòng tròn; ringOn: phần đã đầy của vòng trên thẻ tô kín.
  // on: chữ đặt trên màu đó; more: màu của phần thứ 5, 6 trong vòng tròn; mark: vệt tô dưới chữ chốt. Các khóa còn lại dùng chung với 2 kiểu cũ.
  const THEMES = {
    sang: {
      label: "Sáng", look: "sang", ground: "dots", blocks: false, vsBg: "#1d2340", vsInk: "#ffffff", track: "#e9e6ee", ringOn: "#ffffff", bg: "#fff8ec", glow: "#ffe9c4", glow2: "#d9f2ec", rule: "",
      text: "#1d2340", muted: "#6b7191", accent: "#e04f2c", second: "#0c8577", onAccent: "#ffffff", box: "#ffffff",
      colors: ["#ff6b4a", "#ffb020", "#12a594", "#5b5bd6"], ink: ["#e04f2c", "#b86e00", "#0c8577", "#5b5bd6"],
      soft: ["#ffe4dc", "#fff0cf", "#d3f3ee", "#e3e3fb"], on: ["#ffffff", "#1d2340", "#ffffff", "#ffffff"],
      card: "#ffffff", shadow: "rgba(70,50,20,.16)", mark: "#ffd98a", more: ["#0a5fb0", "#d6418f"]
    },
    toi: {
      label: "Tối rực", look: "toi", ground: "glow", blocks: false, vsBg: "#ffffff", vsInk: "#14113a", track: "#262260", ringOn: "#14113a", bg: "#14113f", glow: "#6a4dff", glow2: "#ff4fa0", rule: "",
      text: "#ffffff", muted: "#b9b6e6", accent: "#ffd166", second: "#ff7eb6", onAccent: "#14113a", box: "#262260",
      colors: ["#ff7eb6", "#ffd166", "#4be3c1", "#7aa8ff"], ink: ["#ff7eb6", "#ffd166", "#4be3c1", "#7aa8ff"],
      soft: ["#4b2a63", "#4d4256", "#23506a", "#2d3c80"], on: ["#14113a", "#14113a", "#14113a", "#14113a"],
      card: "#262260", shadow: "rgba(0,0,0,.4)", mark: "#d92f83", more: ["#c792ff", "#ff8f4d"]
    },
    khoi: {
      label: "Khối màu", look: "khoi", ground: "", blocks: true, vsBg: "#ffffff", vsInk: "#1b1b2f", track: "#e9e6ee", ringOn: "#ffffff", bg: "#f3f3f9", glow: "#ffffff", glow2: "#e6e6ee", rule: "",
      text: "#1b1b2f", muted: "#6d6d80", accent: "#d93036", second: "#23236b", onAccent: "#ffffff", box: "#ffffff",
      colors: ["#e5484d", "#f5a300", "#0e9f6e", "#3e63dd"], ink: ["#d93036", "#b86e00", "#0b875d", "#3e63dd"],
      soft: ["#fde3e3", "#fff0c9", "#d6f5e6", "#e0e8ff"], on: ["#ffffff", "#1b1b2f", "#ffffff", "#ffffff"],
      card: "#ffffff", shadow: "rgba(20,20,60,.14)", mark: "#ffffff", more: ["#8e4ec6", "#0797b9"]
    },
    bang: {
      label: "Bảng phấn", look: "", ground: "", blocks: false, bg: "#123329", glow: "#1f5443", glow2: "#0c241d", rule: "",
      text: "#f6f2e3", muted: "#a9bdb0", accent: "#ffd34e", second: "#ff9b73", onAccent: "#123329", box: "#0e2a22"
    },
    vo: {
      label: "Vở ô ly", look: "", ground: "", blocks: false, bg: "#f6f8f4", glow: "#ffffff", glow2: "#e8eef6", rule: "#2e62be",
      text: "#1b2a52", muted: "#66728f", accent: "#d63a2f", second: "#2e62be", onAccent: "#ffffff", box: "#e9f0fa"
    }
  };

  function frameOf(aspect, subs) {
    const F = FRAMES[aspect] || FRAMES["16:9"];
    return subs && F.subRoom ? { ...F, h: F.h - F.subRoom } : F;
  }
  function themeOf(name) { return THEMES[name] || THEMES.bang; }

  // ---------- nền ----------
  function blob(ctx, F, x, y, r, color, alpha) {
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, color);
    g.addColorStop(1, color + "00");
    ctx.save();
    ctx.globalAlpha *= alpha;
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, F.W, F.H);
    ctx.restore();
  }

  function background(ctx, F, th, t) {
    if (th.look) { global.MotionLook.background(ctx, F, th); return; }
    ctx.fillStyle = th.bg;
    ctx.fillRect(0, 0, F.W, F.H);
    const R = Math.max(F.W, F.H);
    blob(ctx, F, F.W * (0.3 + 0.18 * Math.sin(t * 0.11)), F.H * (0.35 + 0.15 * Math.cos(t * 0.09)), R * 0.6, th.glow, 0.75);
    blob(ctx, F, F.W * (0.85 + 0.1 * Math.cos(t * 0.07)), F.H * (0.9 + 0.08 * Math.sin(t * 0.1)), R * 0.5, th.glow2, 0.8);
    if (!th.rule) return;
    // Ô ly: cứ 4 ô nhỏ có 1 đường đậm.
    const step = 36;
    for (const bold of [false, true]) {
      ctx.save();
      ctx.globalAlpha *= bold ? 0.2 : 0.1;
      ctx.strokeStyle = th.rule;
      ctx.lineWidth = 4;   // mảnh hơn thì mất nét khi khung xem trước bị thu nhỏ
      ctx.beginPath();
      for (let i = 0; i * step <= R; i++) {
        if ((i % 4 === 0) !== bold) continue;
        const p = i * step;
        if (p <= F.W) { ctx.moveTo(p, 0); ctx.lineTo(p, F.H); }
        if (p <= F.H) { ctx.moveTo(0, p); ctx.lineTo(F.W, p); }
      }
      ctx.stroke();
      ctx.restore();
    }
  }

  // ---------- xếp chữ ----------
  function setFont(ctx, size, weight) { ctx.font = weight + " " + size + "px " + FONT; }

  // "a **b**, c" → từng từ, em = từ được nhấn, glue = dính liền mảnh trước (dấu phẩy sau **b**). Dấu ** lẻ cặp thì bỏ, không nhấn.
  function wordsOf(text) {
    const parts = String(text == null ? "" : text).split("**");
    const paired = parts.length % 2 === 1;
    const out = [];
    let open = false;   // mảnh trước kết thúc không có dấu cách
    parts.forEach((part, i) => {
      if (!part) return;
      part.split(/\s+/).filter(Boolean).forEach((w, k) => {
        out.push({ w, em: paired && i % 2 === 1, glue: k === 0 && open && !/^\s/.test(part) });
      });
      open = !/\s$/.test(part);
    });
    return out;
  }

  function breakWord(ctx, tok, maxW) {
    const out = [];
    let cur = "";
    for (const ch of Array.from(tok.w)) {
      if (cur && ctx.measureText(cur + ch).width > maxW) {
        out.push({ w: cur, em: tok.em });
        cur = "";
      }
      cur += ch;
    }
    out.push({ w: cur, em: tok.em });
    return out;
  }

  function wrap(ctx, words, size, weight, maxW) {
    setFont(ctx, size, weight);
    const space = ctx.measureText(" ").width;
    const lines = [];
    let line = null;
    let broken = false;
    let n = 0;
    const add = (tok, gap, need) => {
      const width = ctx.measureText(tok.w).width;
      if (!line || line.width + gap + (need || width) > maxW) {
        line = { toks: [], width: -gap };
        lines.push(line);
      }
      line.toks.push({ w: tok.w, em: tok.em, x: line.width + gap, width, i: n });
      line.width += gap + width;
    };
    for (let k = 0; k < words.length; n++) {
      const unit = [words[k++]];   // các mảnh dính liền đi cùng nhau, không xuống dòng ở giữa
      while (k < words.length && words[k].glue) unit.push(words[k++]);
      const need = unit.reduce((a, u) => a + ctx.measureText(u.w).width, 0);
      if (need <= maxW) {
        unit.forEach((u, j) => add(u, j ? 0 : space, j ? 0 : need));
      } else {
        broken = true;
        unit.forEach((u, j) => breakWord(ctx, u, maxW).forEach((tok, m) => add(tok, j || m ? 0 : space)));
      }
    }
    return { lines, broken, count: n };
  }

  // Chia đều các dòng (cùng số dòng, bề ngang nhỏ nhất) để không rớt 1 từ lẻ loi xuống dòng cuối.
  function balance(ctx, words, size, weight, maxW, r) {
    if (r.lines.length < 2 || r.broken) return r;
    let lo = maxW / 2, hi = maxW, best = r;
    for (let i = 0; i < 7; i++) {
      const mid = (lo + hi) / 2;
      const v = wrap(ctx, words, size, weight, mid);
      if (!v.broken && v.lines.length === r.lines.length) { best = v; hi = mid; } else lo = mid;
    }
    return best;
  }

  function clip(ctx, lines, keep, maxW) {
    const cut = lines.slice(0, keep);
    const last = cut[cut.length - 1];
    if (!last) return cut;
    while (last.toks.length) {
      const tok = last.toks[last.toks.length - 1];
      const width = ctx.measureText(tok.w + "…").width;
      if (tok.x + width <= maxW || last.toks.length === 1) {
        tok.w += "…";
        tok.width = width;
        last.width = tok.x + width;
        break;
      }
      last.toks.pop();
    }
    return cut;
  }

  const cache = new Map(), cleaners = [];
  function onClear(fn) { cleaners.push(fn); }   // file khác có bộ nhớ vẽ sẵn (mo_look.js) thì xóa cùng lúc
  function clearCache() { cache.clear(); cleaners.forEach((fn) => fn()); }

  /* Xếp chữ vừa ô maxW × maxH: thử từ cỡ size nhỏ dần tới min; thà nhỏ chữ còn hơn bẻ đôi 1 từ.
     Tới min vẫn dài thì cắt bằng "…" — không bao giờ tràn ô. */
  function layout(ctx, text, o) {
    const maxH = o.maxH || Infinity;
    const weight = o.weight || 600;
    const min = Math.min(o.min || 24, o.size);
    const key = o.live ? "" : [text, o.size, min, o.maxW, maxH, weight].join("|");
    if (key && cache.has(key)) return cache.get(key);
    const words = wordsOf(text);
    let size = o.size;
    let r;
    for (;;) {
      r = wrap(ctx, words, size, weight, o.maxW);
      if (size <= min || (!r.broken && r.lines.length * size * LINE <= maxH)) break;
      size = Math.max(min, Math.floor(size * 0.94));
    }
    r = balance(ctx, words, size, weight, o.maxW, r);
    const lineH = size * LINE;
    let lines = r.lines;
    const room = Math.max(1, Math.floor(maxH / lineH + 1e-6));
    if (lines.length > room) lines = clip(ctx, lines, room, o.maxW);
    const L = {
      size, weight, lineH, lines, broken: r.broken, cut: r.lines.length > room, count: r.count,   // cut: phải bỏ bớt chữ, thay bằng "…"
      w: lines.reduce((m, l) => Math.max(m, l.width), 0), h: Math.max(1, lines.length) * lineH
    };
    if (key) {
      if (cache.size > 600) cache.clear();
      cache.set(key, L);
    }
    return L;
  }

  // Cỡ chữ chung: cỡ nhỏ nhất vừa mọi đoạn. own(chữ): giới hạn riêng của đoạn đó.
  function sameSize(ctx, texts, o, own) { return Math.min(...texts.map((s) => layout(ctx, s, own ? own(s) : o).size)); }

  // Vẽ fn với độ rõ a (0..1); a ≤ 0 thì bỏ qua.
  function faded(ctx, a, fn) {
    if (a <= 0) return;
    ctx.save();
    ctx.globalAlpha *= a;
    fn();
    ctx.restore();
  }

  // Số đang chạy có thể rộng hơn số cuối (1111 → 1088): thử cả khi mọi chữ số là số béo nhất.
  const wide = (v) => [v, ...["0", "4", "8"].map((d) => v.replace(/\d/g, d))];
  // "Phần của 100" mới vẽ thanh, vòng.
  const isShare = (b) => typeof b.num === "number" && /^\s*%/.test(b.suffix || "") && b.num >= 0 && b.num <= 100;

  // Nhiều đoạn chữ xếp chồng, cùng 1 cỡ, vừa chiều cao h. gap tính theo cỡ chữ.
  function stack(ctx, texts, o) {
    const n = texts.length;
    for (let size = o.size; ; size = Math.max(o.min, Math.floor(size * 0.94))) {
      const gap = size * o.gap;
      const last = size <= o.min;
      const each = last ? Math.max(size * LINE, (o.h - gap * (n - 1)) / n) : Infinity;
      const items = texts.map((s) => layout(ctx, s, { size, min: size, maxW: o.w, maxH: each, weight: o.weight }));
      const h = items.reduce((a, L) => a + L.h, 0) + gap * (n - 1);
      if (last || (h <= o.h && !items.some((L) => L.broken))) return { items, gap, h, size };
    }
  }

  /* Vẽ chữ đã xếp, y = mép trên. align "center": x là tâm.
     word(i, count) → {a, dx, dy, sx, sy} chuyển động từng từ (a = độ đậm). */
  function drawText(ctx, L, x, y, o) {
    ctx.save();
    setFont(ctx, L.size, L.weight);
    ctx.textBaseline = "alphabetic";
    ctx.textAlign = "left";
    L.lines.forEach((line, k) => {
      const left = o.align === "center" ? x - line.width / 2 : x;
      const base = y + k * L.lineH + (L.lineH - L.size) / 2 + L.size * 0.84;
      for (const tok of line.toks) {
        const color = tok.em && o.em ? o.em : o.color;
        const m = o.word ? o.word(tok.i, L.count) : null;
        if (m && m.a <= 0) continue;
        ctx.fillStyle = color;
        if (!m) {
          ctx.fillText(tok.w, left + tok.x, base);
          continue;
        }
        ctx.save();
        ctx.globalAlpha *= Math.min(1, m.a);
        ctx.translate(left + tok.x + tok.width / 2 + (m.dx || 0), base - L.size * 0.34 + (m.dy || 0));
        ctx.scale(m.sx == null ? 1 : m.sx, m.sy == null ? 1 : m.sy);
        ctx.fillText(tok.w, -tok.width / 2, L.size * 0.34);
        ctx.restore();
      }
    });
    ctx.restore();
  }

  // Nhịp hiện từng từ: base giây/từ, dồn nhanh lên khi nhịp ngắn để chữ kịp hiện hết trước khi hết nhịp.
  function pace(base, dur, count) { return Math.min(base, dur * 0.5 / Math.max(1, count)); }

  // Từng từ trồi lên: từ thứ i bắt đầu sau i × step giây.
  function rise(age, step, dy) {
    return (i) => {
      const p = Core.ease("outCubic", (age - i * step) / 0.42);
      return { a: p, dy: (1 - p) * dy };
    };
  }

  // ---------- nét ----------
  // Đường kẻ tay hơi run, hiện dần theo p (0..1). grow: nét dày thêm mà vẫn đúng đường run đó (viền quanh nét).
  function chalk(ctx, x1, y1, x2, y2, p, color, width, seed, grow) {
    if (p <= 0) return;
    const rng = Core.makeRng(seed);
    const len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const n = Math.max(2, Math.min(16, Math.round(len / 60)));   // nét ngắn ít điểm, không bị nguệch ngoạc
    const nx = -(y2 - y1) / len, ny = (x2 - x1) / len;
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = width + (grow || 0);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.beginPath();
    for (let i = 0; i <= n; i++) {
      const k = Math.min(i / n, p);
      const j = (rng() - 0.5) * width * 0.55;
      const px = Core.lerp(x1, x2, k) + nx * j, py = Core.lerp(y1, y2, k) + ny * j;
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      if (i / n >= p) break;
    }
    ctx.stroke();
    ctx.restore();
  }

  function box(ctx, x, y, w, h, r, fill, stroke, width) {
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = width; ctx.stroke(); }
  }

  // Chờ font thật rồi mới vẽ/xuất: vẽ bằng font thay thế sẽ xếp dòng khác hẳn. Trả false nếu không tải được.
  async function loadFonts(fonts) {
    try {
      const got = await Promise.all(WEIGHTS.map((w) => fonts.load(w + ' 40px "' + FAMILY + '"', "Tiếng Việt ắễỗ")));
      clearCache();
      return got.every((faces) => faces.length > 0);
    } catch (err) {
      return false;
    }
  }

  global.MotionDraw = {
    FRAMES, THEMES, LINE, frameOf, themeOf, background, setFont, wordsOf, layout, sameSize, faded, wide, isShare, stack, drawText, pace, rise, chalk, box,
    loadFonts, onClear, clearCache
  };
})(window);
