/* MotionLook — đồ nghề của 3 kiểu hình mới (Sáng, Tối rực, Khối màu; màu ở Draw.THEMES): nền, cột màu, tên phần, thẻ, ô hình, hình màu.
   Thứ tốn công (bóng mờ, nền, emoji) vẽ sẵn 1 lần ra ảnh rồi dán lại; máy không có OffscreenCanvas thì vẽ thẳng, chỉ mất bóng.
   Cảnh của từng loại ở mo_look_ve.js. Hai kiểu cũ không đi qua file này. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Draw = global.MotionDraw;
  const Lib = global.MotionLib;
  const { ease, progress, lerp } = Core;
  const EMOJI = '"Segoe UI Emoji"';
  const PEN = 0.35;            // giây một mảng màu trượt vào
  const SIDE = 600, TOP = 440; // bề ngang cột màu (khung ngang), chiều cao dải màu (khung dọc) của kiểu Khối màu
  const LEAVE = 0.25;          // giây hình trong cột mờ đi trước khi hình sau vào
  const PANEL = ["quote", "timeline", "pyramid"];   // loại cảnh vẽ kiểu cũ, đặt trên 1 thẻ lớn cho khỏi trống

  // ---------- ảnh vẽ sẵn ----------
  const ROOM = 36e6;   // tổng điểm ảnh được giữ (~144 MB); đầy thì bỏ ảnh lâu không dùng nhất
  const sheets = new Map(), glyphs = new Map();
  let held = 0;
  Draw.onClear(() => { sheets.clear(); glyphs.clear(); held = 0; });

  function sheet(key, w, h, paint, solid) {
    let s = sheets.get(key);
    if (s) {
      sheets.delete(key);
      sheets.set(key, s);
      return s;
    }
    if (!global.OffscreenCanvas) return null;
    s = new global.OffscreenCanvas(w, h);
    paint(s.getContext("2d", { alpha: !solid }));
    held += w * h;
    for (const [k, old] of sheets) {
      if (held <= ROOM) break;
      sheets.delete(k);
      held -= old.width * old.height;
    }
    sheets.set(key, s);
    return s;
  }

  function disc(ctx, x, y, r, color) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, 2 * Math.PI);
    ctx.fill();
  }

  function clipBox(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    ctx.clip();
  }

  // ---------- nền ----------
  function paintGround(ctx, F, th) {
    const { W, H } = F;
    ctx.fillStyle = th.bg;
    ctx.fillRect(0, 0, W, H);
    if (th.look === "sang") {
      disc(ctx, W - 140, 60, 330, th.glow);
      disc(ctx, 90, H - 20, 270, th.glow2);
      for (let i = 0; i < 6; i++) for (let j = 0; j < 4; j++) disc(ctx, W - 280 + i * 40, H - 180 + j * 40, 6, "#e9dcc3");
    } else if (th.look === "toi") {
      const g = ctx.createLinearGradient(0, 0, W, H);
      g.addColorStop(0, "#1a1650");
      g.addColorStop(1, "#0d0b2b");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);
      for (const [x, y, color, a] of [[W * 0.16, H * 0.14, th.glow, 0.45], [W * 0.88, H * 0.9, th.glow2, 0.28]]) {
        const r = ctx.createRadialGradient(x, y, 0, x, y, 800);
        r.addColorStop(0, color);
        r.addColorStop(1, color + "00");
        ctx.save();
        ctx.globalAlpha *= a;
        ctx.fillStyle = r;
        ctx.fillRect(0, 0, W, H);
        ctx.restore();
      }
    }
  }

  function background(ctx, F, th) {
    const s = sheet(["nen", th.look, F.W, F.H].join("|"), F.W, F.H, (g) => paintGround(g, F, th), true);
    if (s) ctx.drawImage(s, 0, 0); else paintGround(ctx, F, th);
  }

  // ---------- hình màu ----------
  // Đo 1 emoji bằng cách tô chữ màu xanh lá rồi đọc điểm ảnh: phông có hình màu thì điểm ảnh ra màu khác; ra đúng xanh lá là phông
  // khác thay thế (nét 1 màu hoặc ô vuông) → coi như không có. Trả {x, y, w, h: khung hình thật ở cỡ chữ 100, rgb: màu trung bình}.
  let probe = null;
  function measure(emo) {
    if (!emo || !global.OffscreenCanvas) return null;
    const n = 220, up = 160;
    probe = probe || new global.OffscreenCanvas(n, n).getContext("2d", { willReadFrequently: true });
    probe.clearRect(0, 0, n, n);
    probe.font = "100px " + EMOJI;
    probe.textAlign = "center";
    probe.textBaseline = "alphabetic";
    probe.fillStyle = "#00ff00";
    probe.fillText(emo, n / 2, up);
    const d = probe.getImageData(0, 0, n, n).data, sum = [0, 0, 0];
    let x0 = n, y0 = n, x1 = -1, y1 = -1, all = 0, color = 0;
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] < 24) continue;
      const p = i / 4, x = p % n, y = (p - x) / n;
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      all++;
      if (d[i] < 40 && d[i + 2] < 40 && d[i + 1] > 200) continue;
      color++;
      for (let k = 0; k < 3; k++) sum[k] += d[i + k];
    }
    if (all < 200 || color < all * 0.5) return null;
    return { x: x0 - n / 2, y: y0 - up, w: x1 - x0 + 1, h: y1 - y0 + 1, rgb: sum.map((v) => v / color) };
  }

  function glyph(icon) {
    if (!glyphs.has(icon)) glyphs.set(icon, measure((Lib.BY_ICON[icon] || {}).emo));
    return glyphs.get(icon);
  }

  const SIZES = [48, 64, 96, 128, 192, 256, 384, 512, 768];
  // Dán hình màu, tâm (x, y), vừa ô size × size. Trả false nếu máy không có hình màu này.
  function emoji(ctx, icon, x, y, size) {
    const g = glyph(icon);
    if (!g) return false;
    const m = ctx.getTransform(), want = size * Math.max(Math.hypot(m.a, m.b), Math.hypot(m.c, m.d));
    const n = SIZES.find((v) => v >= want) || SIZES[SIZES.length - 1];
    const s = sheet("hinh|" + icon + "|" + n, n, n, (p) => {
      const k = n * 0.98 / Math.max(g.w, g.h);
      p.font = 100 * k + "px " + EMOJI;
      p.textAlign = "center";
      p.textBaseline = "alphabetic";
      p.fillText(Lib.BY_ICON[icon].emo, n / 2 - (g.x + g.w / 2) * k, n / 2 - (g.y + g.h / 2) * k);
    });
    ctx.drawImage(s, x - size / 2, y - size / 2, size, size);
    return true;
  }

  const rgbOf = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  // Màu của mảng sau hình lớn: màu khác hẳn hình nhất, để heo hồng không chìm trên mảng hồng. Không có hình màu thì theo thứ tự trong kho.
  function toneOf(icon, th) {
    const g = glyph(icon);
    if (!g) return Math.max(0, Object.keys(Lib.BY_ICON).indexOf(icon)) % 4;
    const far = th.colors.map((c) => rgbOf(c).reduce((a, v, i) => a + (v - g.rgb[i]) ** 2, 0));
    return far.indexOf(Math.max(...far));
  }

  // Mảng màu lớn sau hình, kèm 3 chấm trang trí. Gốc tọa độ ở tâm hình. Trả {size: cỡ hình đặt lên, color: màu nét nếu phải vẽ nét}.
  function slab(ctx, icon, size, age, th) {
    const i = toneOf(icon, th), r = size * 0.42 * (th.hero || 1), p = ease("outBack", progress(age, 0, 0.45)), sway = Math.sin(age * 0.9);
    const pick = (k) => th.colors[(i + k) % 4];
    ctx.save();
    ctx.scale(lerp(0.6, 1, p), lerp(0.6, 1, p));
    if (th.slab) disc(ctx, 0, 0, r * 1.12, th.slab);
    else {
      ctx.save();
      ctx.rotate(-0.12 + 0.02 * sway);
      Draw.box(ctx, -r, -r, r * 2, r * 2, r * 0.55, pick(0));
      ctx.restore();
    }
    const bob = r * 0.04 * sway;
    disc(ctx, -r * 1.08, r * 0.78 + bob, r * 0.15, pick(1));
    disc(ctx, r * 1.08, -r * 0.8 - bob, r * 0.11, pick(2));
    ctx.beginPath();
    ctx.arc(r * 0.98, r * 0.94 - bob, r * 0.13, 0, 2 * Math.PI);
    ctx.strokeStyle = pick(3);
    ctx.lineWidth = r * 0.05;
    ctx.stroke();
    ctx.restore();
    return { size: r * 1.24, color: th.slab ? th.colors[3] : th.on[i] };
  }

  // Ô vuông nhạt màu thứ i, tâm (x, y).
  function tile(ctx, x, y, s, i, th) { Draw.box(ctx, x - s / 2, y - s / 2, s, s, s * 0.28, th.soft[i % 4]); }

  // ---------- thẻ ----------
  const EDGE = 56;   // chừa quanh thẻ cho bóng mờ
  // o: {fill: màu thẻ, r: bo góc, line: màu viền, lw: nét viền, deco: vẽ thêm vòng tròn chìm}
  function card(ctx, x, y, w, h, th, o) {
    const opt = o || {}, fill = opt.fill || th.card;
    x = Math.round(x); y = Math.round(y); w = Math.round(w); h = Math.round(h);
    const r = Math.min(opt.r || 36, h / 2);
    const face = (g, a, b) => {
      Draw.box(g, a, b, w, h, r, fill);
      g.shadowColor = "transparent";
      if (opt.deco) deco(g, a, b, w, h, r);
    };
    const s = sheet(["the", w, h, r, fill, th.shadow, !!opt.deco].join("|"), w + EDGE * 2, h + EDGE * 2, (g) => {
      g.shadowColor = th.shadow;
      g.shadowBlur = 40;
      g.shadowOffsetY = 14;
      face(g, EDGE, EDGE);
    });
    if (s) ctx.drawImage(s, x - EDGE, y - EDGE); else face(ctx, x, y);
    if (opt.line) Draw.box(ctx, x, y, w, h, r, null, opt.line, opt.lw || 8);
  }

  // Vòng tròn trắng chìm ở 2 góc của một mảng màu.
  function deco(ctx, x, y, w, h, r) {
    const R = Math.min(w, h);
    ctx.save();
    if (r) clipBox(ctx, x, y, w, h, r); else { ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip(); }
    ctx.globalAlpha *= 0.12;
    disc(ctx, x + w * 0.94, y + h * 0.92, R * 0.55, "#ffffff");
    disc(ctx, x + w * 0.94, y + h * 0.92, R * 0.36, "#ffffff");
    disc(ctx, x + w * 0.05, y + h * 0.04, R * 0.32, "#ffffff");
    ctx.restore();
  }

  // Mảng màu phẳng có vòng tròn chìm (cột màu, nền kín khung).
  function wash(ctx, x, y, w, h, color) {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
    deco(ctx, x, y, w, h, 0);
  }

  function faded(ctx, a, fn) {
    if (a <= 0) return;
    ctx.save();
    ctx.globalAlpha *= Math.min(1, a);
    fn();
    ctx.restore();
  }

  // ---------- phần dưới cùng của cảnh ----------
  function headOf(sc) { return sc.beats.length && sc.beats[0].kind === "heading" ? sc.beats[0].text : sc.title; }

  /* Mỗi cảnh: tone = màu của phần (cùng tên phần thì cùng màu); part = mảng màu dưới nội dung, chỉ kiểu Khối màu có:
     "kin" kín khung (tiêu đề, chữ chốt) · "doi" 2 nửa (so sánh) · "cot" cột màu mang tên phần · "" không có.
     stage = phần để MotionStage vẽ: khung ngang có cột thì {hình} trong lời vào cột (icons), nội dung không phải nhường chỗ. */
  function plan(scenes, th, stage, timing, vertical) {
    if (!th.look) return null;
    let key = null, tone = -1;
    return scenes.map((sc, i) => {
      const own = sc.type === "title" ? "#" + i : headOf(sc) || "canh" + i, pics = !!stage[i] && stage[i].pics.length > 0;
      if (own !== key) { key = own; tone++; }
      const kind = sc.type === "title" || sc.type === "kinetic" ? "kin" : sc.type === "compare" && !pics ? "doi" : headOf(sc) ? "cot" : "";
      const part = th.look === "khoi" ? kind : "", inside = part === "cot" && pics && !vertical;
      return { tone: tone % 4, part, key, stage: inside ? { ...stage[i], pics: [] } : stage[i], icons: part === "cot" ? shown(sc, timing.scenes[i], inside ? stage[i].pics : []) : [] };
    });
  }

  // Các hình lần lượt hiện trong cột: hình của mục đang đọc, và {hình} trong lời (giữ tới hình sau) → [{icon, start, end, size}].
  function shown(sc, tm, pics) {
    const own = sc.type === "pic" ? [] : sc.beats.flatMap((b, j) => (b.kind === "heading" ? [] : [{ icon: b.pic, own: true, start: tm.beats[j].start, size: 320 }]));
    const out = [];
    let cur = null;
    for (const e of [...own, ...pics.map((p) => ({ icon: p.pic, start: p.start, size: 400 }))].sort((a, b) => a.start - b.start)) {
      if (!e.icon && !(cur && cur.own)) continue;
      if (cur) cur.end = e.start;
      cur = e.icon ? { ...e, end: Infinity } : null;
      if (cur) out.push(cur);
    }
    return out;
  }

  // Khung an toàn: kiểu mới dùng sát mép hơn một chút (vẫn chừa 5%), để hình to và khung đỡ trống. Có phụ đề thì chừa đáy như cũ.
  function frame(F, th, subs) { return th.look && !F.vertical ? { ...F, x: 96, y: 72, w: 1728, h: subs ? 844 : 930 } : F; }

  /* Vẽ phần dưới cùng rồi thu c.F về chỗ còn lại. Đứng ngoài MotionStage nên {phóng to}, {hình} không kéo hay đè lên nó.
     out: 0..1 cảnh đang tắt. Đặt thêm vào c: tone, part, side (chỗ tên phần, để khoanh), th (màu riêng của mảng kín khung),
     th.spots (chỗ ghi mảng màu dưới từng vùng chữ, xem Pics.mark), enter (khung thẻ hiện ra đầu cảnh), F0 (cả vùng nội dung; F nhỏ hơn F0 = đang nhường chỗ cho {hình}). */
  function begin(c, look, i, out) {
    ground(c, look, i, out);
    c.th = { ...c.th, spots: new Map() };
    c.enter = i ? progress(c.t, c.tm.start, 0.25) : 1;
    c.F0 = c.F;
    c.base = c.ctx.getTransform();
  }

  function ground(c, look, i, out) {
    const { ctx, F, th, sc, t, tm } = c, me = look[i];
    const same = (k) => look[k] && me.part === "cot" && look[k].part === "cot" && look[k].key === me.key;   // cảnh kề cùng phần: cột đứng yên
    const p = i === 0 || same(i - 1) ? 1 : ease("outCubic", progress(t, tm.start, PEN)), stay = same(i + 1) ? 1 : 1 - out;
    c.tone = me.tone;
    c.part = me.part;
    const big = sc.type === "title" || sc.type === "kinetic";
    if (big) c.th = { ...th, hero: F.vertical ? 1.25 : 1.2 };
    if (!me.part) return;
    const own = sc.beats[0].kind === "heading", b0 = tm.beats[0], color = th.colors[me.tone];
    faded(ctx, stay, () => {
      if (me.part === "kin") {
        const chot = sc.type === "kinetic", k = chot ? "#ffd23f" : sc.beats[0].level === 1 ? th.colors[3] : color, on = chot ? th.text : k === th.colors[1] ? th.on[1] : "#ffffff";
        c.th = { ...c.th, text: on, slab: chot ? "#ffffff" : k === th.colors[1] ? "#ffffff" : "#ffd23f", accent: chot ? th.accent : on === "#ffffff" ? "#ffd23f" : on, second: chot ? th.second : on };
        wash(ctx, 0, (1 - p) * F.H, F.W, F.H, k);
        return;
      }
      const L = headOf(sc) ? Draw.layout(ctx, headOf(sc), me.part === "cot"
        ? { size: F.vertical ? 76 : 84, min: 32, maxW: F.vertical ? F.w - 250 : SIDE - F.x - 48, maxH: F.vertical ? 204 : 470, weight: 800 }
        : { size: 68, min: 32, maxW: F.w, maxH: 180, weight: 800 }) : null;
      const word = own && t < tm.beats[0].start + b0.dur ? Draw.rise(t - b0.start, Draw.pace(0.06, b0.dur, L.count), 30) : null;
      if (me.part === "doi") {
        const y = L ? F.y + L.h + 36 : 0;
        ctx.fillStyle = th.colors[0];
        ctx.fillRect(-(1 - p) * F.W / 2, y, F.W / 2, F.H - y);
        ctx.fillStyle = th.colors[2];
        ctx.fillRect(F.W / 2 + (1 - p) * F.W / 2, y, F.W / 2, F.H - y);
        if (L) {
          Draw.drawText(ctx, L, F.W / 2, F.y, { align: "center", color: th.text, em: th.accent, word });
          c.side = { x: (F.W - L.w) / 2, y: F.y, w: L.w, h: L.h, spot: { fill: th.bg, free: { x: 20, y: 0, w: F.W - 40, h: y } } };
        }
        const top = L ? y + 40 : F.y + 20;
        c.F = { ...F, y: top, h: F.y + F.h - top };
        return;
      }
      const w = F.vertical ? F.W : SIDE, h = F.vertical ? TOP : F.H, dx = F.vertical ? 0 : -(1 - p) * w, dy = F.vertical ? -(1 - p) * h : 0;
      const s = sheet(["cot", w, h, color].join("|"), w, h, (g) => wash(g, 0, 0, w, h, color), true);
      if (s) ctx.drawImage(s, dx, dy); else wash(ctx, dx, dy, w, h, color);
      const y = F.vertical ? F.y - 14 + (204 - L.h) / 2 : F.y + 24;
      Draw.drawText(ctx, L, F.x + dx, y + dy, { color: th.on[me.tone], em: th.on[me.tone], word });
      c.side = { x: F.x, y, w: L.w, h: L.h, spot: { fill: color, free: { x: 0, y: 0, w: w - 10, h: h - 10 }, order: ["right", "down"] } };
      c.F = F.vertical ? { ...F, y: TOP + 44, h: F.y + F.h - TOP - 44 } : { ...F, x: SIDE + 72, w: F.x + F.w - SIDE - 72 };
      for (const g of me.icons) {
        if (t < g.start || t >= g.end) continue;
        const size = F.vertical ? 190 : Math.min(g.size, F.y + F.h - y - L.h - 60), gone = (same(i + 1) ? 1 - out : 1) * (1 - progress(t, g.end - LEAVE, LEAVE));   // cột đứng yên thì hình tự mờ
        faded(ctx, gone, () => global.MotionPics.draw(ctx, g.icon, F.vertical ? F.x + F.w - 95 : w / 2 + dx, F.vertical ? F.y + 88 + dy : F.y + F.h - size / 2, size, t - g.start, th, { bare: true, quiet: true, color: th.on[me.tone] }));
      }
    });
  }

  // Đang {phóng to}: nội dung chỉ được hiện ngoài mảng màu có tên phần (gọi trước khi MotionStage vẽ).
  function guard(c, st) {
    if (!c.side || !st || !st.fx.some((f) => f.fx === "to" && c.t >= f.start && c.t < f.end + 0.6)) return;
    const { ctx, F } = c, down = F.vertical || c.part === "doi";
    c.zoomed = true;
    ctx.beginPath();
    ctx.rect(down ? 0 : SIDE, down ? F.y - 40 : 0, F.W, F.H);
    ctx.clip();
  }

  // ---------- tên phần ----------
  /* Trả vùng còn lại cho nội dung. still: tên phần đứng luôn ở góc trên (khung bên dưới đã có thẻ);
     không thì lúc đọc hiện to trên 1 thẻ màu kín khung, đọc xong thu lên góc. */
  function head(c, still) {
    const { ctx, F, th, sc, tm, t } = c, own = sc.beats[0].kind === "heading", text = headOf(sc);
    let area = { x: F.x, y: F.y, w: F.w, h: F.h }, k = 1;
    if (c.side) {
      if (own && !c.zoomed) {   // cột đứng yên, còn MotionStage dời nội dung để nhường chỗ {hình}: bù lại phần dời
        const m = ctx.getTransform(), dx = (m.e - c.base.e) / m.a, dy = (m.f - c.base.f) / m.d, { x, y, w, h, spot } = c.side;
        global.MotionPics.mark(c, { j: 0 }, x - dx, y - dy, w, h, { ...spot, free: { ...spot.free, x: spot.free.x - dx, y: spot.free.y - dy } });
      }
    } else if (text) {
      const L = Draw.layout(ctx, text, { size: F.vertical ? 62 : 66, min: 30, maxW: F.w - 52, maxH: F.h * 0.17, weight: 800 });
      const b0 = tm.beats[0], b1 = tm.beats[1], age = t - b0.start, step = (n) => Draw.pace(0.06, b0.dur, n);
      const moving = own && !still;
      if (moving) k = b1 ? ease("inOutCubic", progress(t, b1.start - 0.25, 0.5)) : 0;
      faded(ctx, k, () => {
        const grow = own && still ? ease("outCubic", progress(t, b0.start, 0.35)) : 1, bh = L.h - L.size * 0.36;
        Draw.box(ctx, F.x, F.y + (L.h - bh * grow) / 2, 16, bh * grow, 8, th.colors[c.tone]);
        Draw.drawText(ctx, L, F.x + 48, F.y, { color: th.text, em: th.accent, word: own && still ? Draw.rise(age, step(L.count), 30) : null });
      });
      if (moving) {
        const B = Draw.layout(ctx, text, { size: F.vertical ? 104 : 128, min: 40, maxW: F.w * 0.84, maxH: F.h * 0.7, weight: 800 }), y = F.y + (F.h - B.h) / 2 - 20 * k;
        faded(ctx, 1 - k, () => {
          card(ctx, F.x, F.y, F.w, F.h, th, { fill: th.colors[c.tone], deco: true });
          Draw.drawText(ctx, B, F.x + F.w / 2, y, { align: "center", color: th.on[c.tone], em: th.on[c.tone], word: Draw.rise(age, step(B.count), 40) });
        });
        if (k < 0.5) global.MotionPics.mark(c, { j: 0 }, F.x + (F.w - B.w) / 2, y, B.w, B.h, { fill: th.colors[c.tone], free: { x: F.x + 10, y: F.y + 10, w: F.w - 20, h: F.h - 20 }, order: ["right", "left", "down"] });
      }
      if (own && k >= 0.5) global.MotionPics.mark(c, { j: 0 }, F.x + 48, F.y, L.w, L.h, { fill: th.bg, free: { x: F.x + 48, y: F.y, w: F.w, h: L.h } });
      const top = L.h + 36;
      area = { x: F.x, y: F.y + top, w: F.w, h: F.h - top };
    }
    if (c.side && own && c.items.length && !global.MotionLookVe[sc.type]) {   // cột màu đang đọc tên phần, cảnh vẽ kiểu cũ chưa có gì: 1 thẻ nhạt giữ chỗ
      const a = 1 - progress(t, c.items[0].start - 0.1, 0.3);
      faded(ctx, a * c.enter, () => card(ctx, area.x, area.y, area.w, area.h, th, { fill: th.soft[c.tone], deco: true }));
      k = 1 - a;
    }
    if (!PANEL.includes(sc.type)) return area;
    faded(ctx, k * progress(t, tm.start, 0.25), () => card(ctx, area.x, area.y, area.w, area.h, th));
    const px = Math.min(64, area.w * 0.04), py = Math.min(44, area.h * 0.05);
    return { x: area.x + px, y: area.y + py, w: area.w - px * 2, h: area.h - py * 2 };
  }

  // Hình trang trí quanh khung cho cảnh chỉ có chữ lớn; trôi rất chậm nên hình không đứng im.
  function garnish(c) {
    const { ctx, F, th, t } = c;
    if (c.part) return;   // Khối màu: mảng kín khung đã có vòng tròn chìm
    const u = Math.min(F.W, F.H) / 1080, s = Math.sin(t * 0.8), q = Math.cos(t * 0.6), col = (k) => th.colors[(c.tone + k) % 4];
    const turn = (x, y, r, a, color) => { ctx.save(); ctx.translate(x, y); ctx.rotate(a); Draw.box(ctx, -r, -r, r * 2, r * 2, r * 0.55, color); ctx.restore(); };
    turn(F.W - 60 * u, 70 * u + 8 * s, 170 * u, 0.3 + 0.03 * s, col(0));
    turn(50 * u, F.H - 40 * u - 8 * q, 150 * u, -0.25 + 0.03 * q, col(2));
    disc(ctx, F.W - 300 * u, 90 * u - 10 * q, 26 * u, col(1));
    disc(ctx, 270 * u, F.H - 90 * u + 8 * s, 22 * u, col(3));
    ctx.beginPath();
    ctx.arc(110 * u, 130 * u + 8 * q, 34 * u, 0, 2 * Math.PI);
    ctx.lineWidth = 12 * u;
    ctx.strokeStyle = col(1);
    ctx.stroke();
  }

  global.MotionLook = { background, emoji, glyph, toneOf, slab, tile, card, faded, frame, plan, begin, guard, head, garnish, SIDE, TOP };
})(window);
