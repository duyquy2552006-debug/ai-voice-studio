/* MotionList — danh sách cảnh bên phải: chữ từng nhịp, giờ, tình trạng giọng, nút thu lại và nút máy đọc. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Align = global.MotionAlign;

  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function option(value, text) {
    const o = el("option", "", text);
    o.value = value;
    return o;
  }

  function mmss(sec) {
    const s = Math.round(sec);
    return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
  }

  function voiceNote(v, pace) {
    if (!v) return "Chưa thu giọng";
    if (v.stale) return "⚠ Lời đã sửa sau khi thu";
    if (v.weak.length) return "⚠ Nghe lại nhịp " + v.weak.map((k) => k + 1).join(", ") + ": máy chia chưa chắc";
    if (pace) return pace === "nhanh" ? "⚠ Nhanh hơn hẳn các cảnh kia: có thể đọc thiếu" : "⚠ Chậm hơn hẳn các cảnh kia: có thể đọc lặp hoặc nghỉ lâu";
    return "✓ Đã thu";
  }

  function button(text, title, fn, cls) {
    const b = el("button", "btn btn-sm " + cls, text);
    b.type = "button";
    b.title = title;
    b.addEventListener("click", fn);
    return b;
  }

  // on: {play(giây), record(cảnh đầu, số cảnh), read(cảnh), price(cảnh), keep(nút)} → các khối để đặt vào trang.
  function rows(scenes, timing, on) {
    const pace = Align.oddPace(timing), n = scenes.length;
    return scenes.map((sc, i) => {
      const t = timing.scenes[i], v = t.voice;
      const label = Core.SCENE_TYPES.find((x) => x.id === sc.type).label;
      const box = el("div", "mo-scene");
      const head = el("button", "mo-scene-head");
      head.type = "button";
      head.title = "Phát từ cảnh này";
      head.addEventListener("click", () => on.play(t.start));
      head.append(el("span", "", (i + 1) + ". " + label + (sc.title ? " · " + sc.title : "")),
        el("span", "mo-time", mmss(t.start) + "–" + mmss(t.start + t.dur)));
      box.append(head);
      sc.beats.forEach((b, j) => {
        const row = el("div", "mo-beat");
        const left = el("div", "", b.text);
        if (b.say) left.append(el("div", "mo-say", "Đọc: " + b.say));
        row.append(left, el("span", "mo-time", t.beats[j].dur.toFixed(1) + " giây"));
        box.append(row);
      });
      const note = voiceNote(v, pace[i]), foot = el("div", "mo-scene-voice" + (note.startsWith("⚠") ? " warn" : ""));
      foot.append(el("span", "", note), on.keep(button(v ? "Thu lại" : "🎙 Thu cảnh này", "Chỉ thu cảnh này", () => on.record(i, 1), "mo-thu")));
      if (i > 0 && i < n - 1) foot.append(on.keep(button("Thu từ đây", "Thu một mạch từ cảnh này tới hết video", () => on.record(i, n - i), "mo-thu")));
      if (sc.beats.some((b) => Align.speaks(Core.spokenText(b)))) foot.append(on.keep(button("🔊", "Đọc cảnh này bằng giọng của bạn (≈ " + on.price(sc) + ")", () => on.read(i), "mo-doc")));
      box.append(foot);
      return box;
    });
  }

  global.MotionList = { el, option, mmss, rows };
})(window);
