// Canvas giả cho test V8: ghi mọi lệnh vẽ, và vị trí thật (sau translate/scale) của từng chữ.
// Bề ngang chữ giả định 0,56 × cỡ chữ mỗi ký tự (gần bằng Be Vietnam Pro đậm).
module.exports = function fakeCanvas() {
  const log = [], texts = [], shapes = [];   // shapes: từng mảng tô và nét vẽ theo thứ tự, tọa độ thật (không tính xoay) – không nằm trong log
  let path = [];
  const at = (x, y) => [x * st.m[0] + st.m[2], y * st.m[1] + st.m[3]];
  function track(k, a) {
    if (k === "beginPath") path = [];
    else if (k === "moveTo" || k === "lineTo") path.push(at(a[0], a[1]));
    else if (k === "roundRect" || k === "rect" || k === "fillRect") path = [...(k === "fillRect" ? [] : path), at(a[0], a[1]), at(a[0] + a[2], a[1] + a[3])];
    else if (k === "arc") path.push(at(a[0] - a[2], a[1] - a[2]), at(a[0] + a[2], a[1] + a[2]));
    if ((k !== "fill" && k !== "stroke" && k !== "fillRect") || !path.length) return;
    const xs = path.map((p) => p[0]), ys = path.map((p) => p[1]);
    shapes.push({ op: k === "stroke" ? "stroke" : "fill", color: k === "stroke" ? st.strokeStyle : st.fillStyle, alpha: st.globalAlpha, width: st.lineWidth, pts: path.slice(),
      x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys) });
  }
  let st = { globalAlpha: 1, font: "600 10px x", fillStyle: "", m: [1, 1, 0, 0] };
  const stack = [];
  const size = () => Number(/([\d.]+)px/.exec(st.font)[1]);
  const width = (s) => Array.from(String(s)).length * size() * 0.56;
  const gradient = { addColorStop(p, c) { log.push(["stop", p, c]); } };
  const special = {
    save() { stack.push({ ...st, m: [...st.m] }); },
    restore() { if (!stack.length) throw new Error("restore thừa"); st = stack.pop(); },
    translate(x, y) { st.m[2] += x * st.m[0]; st.m[3] += y * st.m[1]; },
    scale(x, y) { st.m[0] *= x; st.m[1] *= y; },
    measureText(s) { return { width: width(s) }; },
    createRadialGradient(...a) { log.push(["radial", ...a]); return gradient; },
    createLinearGradient(...a) { log.push(["linear", ...a]); return gradient; },
    getTransform() { return { a: st.m[0], b: 0, c: 0, d: st.m[1], e: st.m[2], f: st.m[3] }; },
    fillText(s, x, y) {
      const [a, d, e, f] = st.m, h = size();
      const box = { s, x0: x * a + e, x1: (x + width(s)) * a + e, y0: (y - h * 0.84) * d + f, y1: (y + h * 0.26) * d + f, alpha: st.globalAlpha, color: st.fillStyle, size: h };
      texts.push(box);
      log.push(["text", box]);
    }
  };
  const ctx = new Proxy({}, {
    get(_o, k) {
      if (special[k]) return special[k];
      if (k in st) return st[k];
      return (...a) => {
        if (a.some((v) => typeof v === "number" && !isFinite(v))) throw new Error(String(k) + " nhận số hỏng: " + a);
        log.push([k, ...a, st.globalAlpha, ...st.m]);
        track(k, a);
      };
    },
    set(_o, k, v) {
      if (k === "globalAlpha" && !(v >= 0 && v <= 1.000001)) throw new Error("globalAlpha hỏng: " + v);
      st[k] = v;
      return true;
    }
  });
  return { ctx, log, texts, shapes, depth: () => stack.length };
};
