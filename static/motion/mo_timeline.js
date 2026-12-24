/* MotionTimeline — sóng âm cả video và các mốc cảnh/nhịp kéo được. Kéo mốc chỉ đổi chỗ hình đổi theo giọng, không cắt file thu. */
(function (global) {
  "use strict";

  const Align = global.MotionAlign;
  const MIN = 0.1;      // giây: 2 mốc không được sát nhau hơn
  const GRAB = 8;       // điểm ảnh: bấm gần mốc chừng này là nắm được
  const TOP = 18;       // chừa chỗ ghi số cảnh
  const TAG = 17;       // nhãn hình của kho, ngay dưới số cảnh
  const r3 = (x) => Math.round(x * 1000) / 1000;

  // ---------- phần tính (hàm thuần) ----------
  // 2 cảnh liền nhau trong cùng 1 lượt thu: ranh giới dời được mà không mất tiếng nào.
  function joined(a, b) {
    return !!a && !!b && a.seg !== b.seg && a.take === b.take && Math.abs(a.out - b.in) < 0.002;
  }

  // Mốc bắt đầu của mọi nhịp → [{i: cảnh, j: nhịp, t: giây, drag: kéo được, weak: máy chưa chắc}]
  function marksOf(timing) {
    const out = [], uses = new Map();   // cảnh trùng lời dùng chung 1 đoạn thu: kéo ranh giới sẽ đổi cả cảnh kia nên không cho
    timing.scenes.forEach((sc) => { if (sc.voice) uses.set(sc.voice.seg, (uses.get(sc.voice.seg) || 0) + 1); });
    const own = (v) => !!v && uses.get(v.seg) === 1;
    timing.scenes.forEach((sc, i) => {
      const v = sc.voice, prev = i ? timing.scenes[i - 1].voice : null;
      out.push({ i, j: 0, t: sc.start, drag: own(prev) && own(v) && joined(prev, v), weak: !!v && v.weak.includes(0) });
      if (v) sc.beats.forEach((b, j) => { if (j) out.push({ i, j, t: b.start, drag: true, weak: v.weak.includes(j) }); });
    });
    return out;
  }

  // Mốc m được phép nằm trong [từ, tới]: không vượt qua 2 mốc hai bên.
  function limits(timing, m) {
    const sc = timing.scenes[m.i], v = sc.voice;
    const before = m.j ? sc.beats[m.j - 1] : timing.scenes[m.i - 1].beats.slice(-1)[0];
    const after = sc.beats[m.j + 1];
    return [before.start + MIN, (after ? after.start : sc.start + v.out - v.in) - MIN];
  }

  // Giờ t của mốc m sau khi hút vào chỗ lặng gần hơn near giây và chặn trong limits.
  function place(timing, m, t, sound, near) {
    const [lo, hi] = limits(timing, m), sc = timing.scenes[m.i], zero = sc.start - sc.voice.in;
    if (hi < lo) return m.t;
    let best = t, gap = near;
    for (const [s, e] of sound ? sound.pauses : []) {
      const x = Math.max(s, e - Align.LEAD) + zero, d = Math.abs(x - t);
      if (d < gap && x >= lo && x <= hi) { best = x; gap = d; }
    }
    return r3(Math.min(hi, Math.max(lo, best)));
  }

  // Dời mốc m tới giây t (t = m.t: chỉ xác nhận mốc đã đúng) → danh sách đoạn thu mới, không sửa danh sách cũ.
  // Chỉ gỡ cảnh báo của đúng nhịp đó: nhịp bên cạnh chưa ai nghe lại.
  function move(segments, timing, m, t) {
    const v = timing.scenes[m.i].voice, prev = m.i ? timing.scenes[m.i - 1].voice : null, d = t - m.t;
    const weak = (v.seg.weak || []).filter((k) => k !== m.j);
    let next, left = null;
    if (m.j) {
      next = { ...v.seg, beats: v.seg.beats.map((b, k) => (k === m.j ? r3(b + d) : b)), weak };
    } else {
      const from = r3(v.seg.in + d);
      next = { ...v.seg, in: from, beats: v.seg.beats.map((b, k) => (k ? r3(b - d) : b)), weak };
      if (m.drag) left = { ...prev.seg, out: from };
    }
    return segments.map((s) => (s === v.seg ? next : left && s === prev.seg ? left : s));
  }

  // Hình và hiệu ứng của kho đặt trong lời đọc (kéo được) → [{cue, t, lo, hi, name}]. stage: MotionStage.plan
  function cuesOf(timing, stage) {
    return (stage || []).flatMap((st, i) => (st ? [...st.pics, ...st.fx] : []).filter((c) => c.drag).map((cue) => {
      const sc = timing.scenes[i], name = cue.pic ? global.MotionLib.BY_ICON[cue.pic].name : global.MotionLib.EFFECTS.find((e) => e.id === cue.fx).name;
      const lo = Math.max(sc.start, cue.early - 9);
      return { cue, t: cue.start, lo, hi: Math.max(lo, Math.min(sc.start + sc.dur - 0.3, cue.early + 9)), end: sc.start + sc.dur, name };   // 9 giây: giới hạn độ trễ của thẻ
    }));
  }

  // ---------- phần vẽ và chuột ----------
  /* dom: {box, scroll, wide, canvas, head, zoomIn, zoomOut}
     hooks: {info(take), segments(), canEdit(), onSeek(giây), onMove(đoạn thu mới, giây của mốc), onCue(thẻ, độ trễ mới, giây, giây nên cho xem)} */
  function create(dom, hooks) {
    const ctx = dom.canvas.getContext("2d");
    let timing = null, marks = [], cues = [], drag = null, now = 0;
    let pps = 60;   // điểm ảnh mỗi giây

    function resize() {
      const w = dom.scroll.clientWidth;
      if (!timing || !w) return;
      const fit = w / Math.max(0.1, timing.total);
      pps = Math.min(Math.max(400, fit), Math.max(fit, pps));
      dom.wide.style.width = Math.floor(timing.total * pps) + "px";
      dom.head.style.transform = "translateX(" + now * pps + "px)";
      draw();
    }

    function wave(sc, x0, x1, left, h) {
      const v = sc.voice, info = hooks.info(v.take);
      if (!info) return;
      const { step, max } = info.peaks, mid = (TOP + h) / 2, tall = (h - TOP) / 2 - 4;
      for (let x = Math.max(0, Math.ceil(x0)); x < x1; x++) {
        const a = v.in + (x + left) / pps - sc.start, to = Math.min(max.length, Math.ceil((a + 1 / pps) / step));
        let top = 0;
        for (let k = Math.max(0, Math.floor(a / step)); k < to; k++) if (max[k] > top) top = max[k];
        const y = Math.max(0.5, Math.min(1, top * v.gain * 1.6) * tall);
        ctx.fillRect(x, mid - y, 1, y * 2);
      }
    }

    function draw() {
      const w = dom.scroll.clientWidth, h = dom.canvas.clientHeight, left = dom.scroll.scrollLeft, dpr = global.devicePixelRatio || 1;
      if (!timing || !w || !h) return;
      const pw = Math.round(w * dpr), ph = Math.round(h * dpr);
      if (dom.canvas.width !== pw || dom.canvas.height !== ph) { dom.canvas.width = pw; dom.canvas.height = ph; }
      dom.canvas.style.width = w + "px";
      const css = global.getComputedStyle(dom.canvas), color = (name) => css.getPropertyValue("--" + name).trim() || "#888";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      ctx.font = "12px sans-serif";
      timing.scenes.forEach((sc, i) => {
        const next = timing.scenes[i + 1], x0 = sc.start * pps - left, x1 = Math.min(w, (next ? next.start : timing.total) * pps - left);
        if (x1 <= 0 || x0 >= w) return;
        if (i % 2) { ctx.fillStyle = color("primary-soft"); ctx.fillRect(x0, 0, x1 - x0, h); }
        ctx.fillStyle = color("primary");
        if (sc.voice) wave(sc, x0, x1, left, h);
        ctx.fillStyle = color("text-muted");
        ctx.fillText((i + 1) + (sc.voice ? "" : " · chưa thu"), Math.max(0, x0) + 6, 13);
      });
      for (const m of marks) {
        const x = (drag && drag.m === m ? drag.t : m.t) * pps - left;
        if (x < -GRAB || x > w + GRAB) continue;
        ctx.fillStyle = color(m.weak ? "warning" : m.drag ? "text" : "text-muted");
        ctx.fillRect(x - (m.j ? 0.5 : 1), m.j ? TOP : 0, m.j ? 1 : 2, h);
        if (m.drag || m.weak) ctx.fillRect(x - 4, h - 10, 8, 10);
      }
      for (const c of cues) {
        const x = (drag && drag.c === c ? drag.t : c.t) * pps - left;
        c.w = ctx.measureText(c.name).width + 10;
        if (x < -c.w || x > w) continue;
        ctx.fillStyle = color("accent");
        ctx.fillRect(x, TOP, 2, h - TOP);
        ctx.fillRect(x, TOP, c.w, TAG);
        ctx.fillStyle = color("bg");
        ctx.fillText(c.name, x + 5, TOP + 13);
      }
    }

    function set(t, stage) {
      timing = t;
      cues = cuesOf(t, stage);
      marks = marksOf(t);
      drag = null;
      dom.box.hidden = !t.scenes.some((s) => s.voice);
      resize();
    }

    // Vạch đang phát; ra ngoài khung nhìn thì cuộn theo. Giờ không đổi (trang chỉ vẽ lại) thì để yên chỗ bạn đang xem.
    function at(t) {
      const moved = t !== now;
      now = t;
      const x = t * pps, w = dom.scroll.clientWidth, left = dom.scroll.scrollLeft;
      dom.head.style.transform = "translateX(" + x + "px)";
      if (moved && !drag && w && (x < left || x > left + w - 2)) dom.scroll.scrollLeft = x - w * 0.15;
    }

    function zoom(k) {
      pps *= k;
      resize();
      dom.scroll.scrollLeft = now * pps - dom.scroll.clientWidth / 2;
      draw();
    }

    const timeOf = (x) => (x + dom.scroll.scrollLeft) / pps;
    function hit(x) {
      let best = null, gap = GRAB + 0.1;
      for (const m of marks) {
        const d = Math.abs(m.t * pps - dom.scroll.scrollLeft - x);
        if ((m.drag || m.weak) && d < gap) { best = m; gap = d; }
      }
      return best;
    }

    // Nhãn hình ở chỗ (x, y); nhãn vẽ sau nằm trên.
    function chip(x, y) {
      if (y < TOP || y > TOP + TAG) return null;
      return cues.findLast((c) => { const at = c.t * pps - dom.scroll.scrollLeft; return x >= at - 2 && x <= at + c.w; }) || null;
    }

    dom.canvas.addEventListener("pointerdown", (e) => {
      if (!timing || e.button) return;
      const c = hooks.canEdit() ? chip(e.offsetX, e.offsetY) : null;
      if (c) {
        drag = { c, t: c.t, x: e.offsetX, moved: false };
        dom.canvas.setPointerCapture(e.pointerId);
        return;
      }
      const m = hooks.canEdit() ? hit(e.offsetX) : null;
      if (!m) { hooks.onSeek(Math.min(timing.total, timeOf(e.offsetX))); return; }
      drag = { m, t: m.t, x: e.offsetX, moved: false };
      dom.canvas.setPointerCapture(e.pointerId);
    });
    dom.canvas.addEventListener("pointermove", (e) => {
      if (!drag) {
        if (chip(e.offsetX, e.offsetY)) { dom.canvas.style.cursor = "ew-resize"; return; }
        const m = hit(e.offsetX);
        dom.canvas.style.cursor = m ? (m.drag ? "ew-resize" : "pointer") : "";
        return;
      }
      if (drag.c) {
        if (!drag.moved && Math.abs(e.offsetX - drag.x) < 3) return;
        drag.moved = true;
        drag.t = Math.min(drag.c.hi, Math.max(drag.c.lo, drag.c.t + (e.offsetX - drag.x) / pps));
        draw();
        return;
      }
      if (!drag.m.drag || (!drag.moved && Math.abs(e.offsetX - drag.x) < 3)) return;
      drag.moved = true;
      const info = hooks.info(timing.scenes[drag.m.i].voice.take);
      drag.t = place(timing, drag.m, drag.m.t + (e.offsetX - drag.x) / pps, info && info.sound, GRAB / pps);
      draw();
    });
    dom.canvas.addEventListener("pointerup", () => {
      const d = drag;
      drag = null;
      if (!d) return;
      if (d.c) {
        if (d.moved && hooks.canEdit()) hooks.onCue(d.c.cue, d.t - d.c.cue.early, d.t, Math.min(d.t + (d.c.cue.fx === "tia" ? 0.3 : 1), d.c.end));
        else { draw(); hooks.onSeek(d.c.t); }
        return;
      }
      if ((d.t !== d.m.t || (d.m.weak && !d.moved)) && hooks.canEdit()) hooks.onMove(move(hooks.segments(), timing, d.m, d.t), d.t);
      else { draw(); hooks.onSeek(d.m.t); }
    });
    dom.canvas.addEventListener("pointercancel", () => { drag = null; draw(); });
    dom.scroll.addEventListener("scroll", draw);
    dom.zoomIn.addEventListener("click", () => zoom(1.6));
    dom.zoomOut.addEventListener("click", () => zoom(1 / 1.6));
    if (global.ResizeObserver) new global.ResizeObserver(resize).observe(dom.scroll);

    return { set, at };
  }

  global.MotionTimeline = { create, marksOf, cuesOf, limits, place, move };
})(window);
