/* MotionSubs — phụ đề từ kịch bản: giờ từng từ theo chỗ lặng trong giọng thu, chia dòng, ghi .srt.
   Không nghe ra chữ: chữ lấy từ lời đọc. Cách khớp từ steps/word_timing.py của app ghép video. Hàm thuần. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const ANCHOR = 0.25;      // chỗ lặng dài từ chừng này giây mới coi là ngắt câu
  const TOLERANCE = 0.2;    // dấu câu lệch quá 20% bài so với chỗ lặng thì không ghép
  const STOP = /[.!?…]["”’')\]]*$/, COMMA = /[,;:]["”’')\]]*$/;
  const MAX_CHARS = { wide: 50, tall: 36 };   // chữ mỗi lần hiện

  // Chia các từ (theo trọng số) lên các khoảng có tiếng, bỏ qua chỗ im → [[bắt đầu, kết thúc]…]
  function spread(weights, spans) {
    const total = spans.reduce((a, [s, e]) => a + e - s, 0);
    const sum = weights.reduce((a, w) => a + w, 0) || 1;
    // x giây tiếng nói → giờ thật. late: rơi đúng chỗ lặng thì lấy phía sau (từ mới bắt đầu sau khi nghỉ).
    const at = (x, late) => {
      for (let i = 0; i < spans.length; i++) {
        const [s, e] = spans[i], len = e - s;
        if (x < len - 1e-6 || (x <= len + 1e-6 && (!late || i === spans.length - 1))) return s + Math.min(x, len);
        x -= len;
      }
      return spans[spans.length - 1][1];
    };
    let acc = 0;
    return weights.map((w) => {
      const a = acc / sum * total;
      acc += w;
      return [at(a, true), Math.max(at(a, true), at(acc / sum * total, false))];
    });
  }

  /* Giờ từng từ. spans: các khoảng có tiếng (giây, tăng dần). Chỗ lặng dài ghép với dấu câu gần nhất,
     nên từ sau dấu phẩy bắt đầu đúng lúc giọng đọc tiếp. */
  function wordTimes(words, spans) {
    let weights = words.map((w) => (/[\p{L}\p{N}%]/u.test(w) ? Math.max(1, Core.countSyllables(w)) : 0));
    if (!weights.some(Boolean)) weights = words.map(() => 1);
    const sum = weights.reduce((a, w) => a + w, 0), total = spans.reduce((a, [s, e]) => a + e - s, 0);
    const read = [];   // phần lời đã đọc sau mỗi từ (0..1)
    weights.reduce((a, w) => { read.push((a + w) / sum); return a + w; }, 0);
    const marks = words.map((w, k) => k).filter((k) => k < words.length - 1 && (STOP.test(words[k]) || COMMA.test(words[k])));
    const out = [];
    let w0 = 0, s0 = 0, spoken = 0;
    const take = (w1, s1) => { out.push(...spread(weights.slice(w0, w1), spans.slice(s0, s1))); w0 = w1; s0 = s1; };
    for (let j = 0; j + 1 < spans.length; j++) {
      spoken += spans[j][1] - spans[j][0];
      if (spans[j + 1][0] - spans[j][1] < ANCHOR) continue;
      const pos = spoken / total;
      let best = -1;
      for (const k of marks) if (k >= w0 && (best < 0 || Math.abs(read[k] - pos) < Math.abs(read[best] - pos))) best = k;
      if (best >= 0 && Math.abs(read[best] - pos) <= TOLERANCE) take(best + 1, j + 1);
    }
    take(words.length, spans.length);
    return out;
  }

  // Khoảng có tiếng trong đoạn [a, b) của bản thu, tính từ a. info: MotionAlign.analyse; chưa có thì coi như đọc liền.
  function soundSpans(info, a, b) {
    if (!info) return [[0, b - a]];
    const from = Math.max(a, info.start), to = Math.min(b, info.end), out = [];
    let at = from;
    for (const [s, e] of info.pauses) {
      if (e <= at) continue;
      if (s >= to) break;
      if (s - at > 0.04) out.push([at - a, s - a]);
      at = e;
    }
    if (to - at > 0.04) out.push([at - a, to - a]);
    return out.length ? out : [[0, b - a]];
  }

  // Chia lời của 1 nhịp thành các lần hiện ≤ max chữ: ưu tiên ngắt ở dấu câu, độ dài đều nhau → [[từ, tới)…]
  function splitLines(words, max) {
    const N = words.length, best = [0], from = [0];
    for (let b = 1; b <= N; b++) {
      best.push(Infinity);
      from.push(b - 1);
      const w = words[b - 1], cut = b === N || STOP.test(w) ? 0 : COMMA.test(w) ? 0.1 : 0.5;
      let len = -1;
      for (let a = b - 1; a >= 0; a--) {
        len += words[a].length + 1;
        if (len > max && a < b - 1) break;
        const room = Math.max(0, 1 - len / max), cost = best[a] + 0.4 + room * room + cut;
        if (cost < best[b]) { best[b] = cost; from[b] = a; }
      }
    }
    const out = [];
    for (let b = N; b > 0; b = from[b]) out.unshift([from[b], b]);
    return out;
  }

  // Các từ của nhịp j và giờ từng từ (tính từ đầu nhịp). tm: giờ của cảnh; chưa thu thì coi như đọc đều.
  function beatWords(beat, tm, j, infoOf) {
    const words = Core.spokenText(beat).split(/\s+/).filter(Boolean), v = tm.voice, { start, dur } = tm.beats[j];
    if (!words.length) return { words, at: [] };
    const a = v ? v.in + start - tm.start : 0;
    const spans = v ? soundSpans(infoOf ? infoOf(v.take) : null, a, a + dur) : [[0, Math.max(0.3, dur - Core.TIMING_DEFAULTS.beatGap)]];
    return { words, at: wordTimes(words, spans) };
  }

  /* Phụ đề cả video → [{start, end, text}]. timing: MotionAlign.voiceTiming; infoOf(take) → kết quả analyse của lượt thu (hoặc null). */
  function cuesOf(scenes, timing, infoOf, vertical) {
    const max = vertical ? MAX_CHARS.tall : MAX_CHARS.wide, cues = [];
    scenes.forEach((sc, i) => {
      const tm = timing.scenes[i];
      sc.beats.forEach((beat, j) => {
        const { words, at } = beatWords(beat, tm, j, infoOf), { start } = tm.beats[j];
        if (!words.length) return;
        for (const [x, y] of splitLines(words, max)) {
          cues.push({ start: start + at[x][0], end: start + at[y - 1][1], text: words.slice(x, y).join(" ") });
        }
      });
    });
    const r3 = (x) => Math.round(x * 1000) / 1000;
    return cues.map((c, i) => {
      const next = i + 1 < cues.length ? cues[i + 1].start : timing.total;
      // Nghỉ ngắn thì giữ chữ tới câu sau cho khỏi nháy; nghỉ lâu thì tắt sau 0,4 giây.
      const end = next - c.end < 0.7 ? next : c.end + 0.4;
      return { start: r3(c.start), end: r3(end), text: c.text };
    }).filter((c) => c.end > c.start);
  }

  function cueAt(cues, t) { return cues.find((c) => t >= c.start && t < c.end) || null; }

  function stamp(sec) {
    const ms = Math.round(sec * 1000), p = (n, k) => String(n).padStart(k, "0");
    return p(Math.floor(ms / 3600000), 2) + ":" + p(Math.floor(ms / 60000) % 60, 2) + ":" + p(Math.floor(ms / 1000) % 60, 2) + "," + p(ms % 1000, 3);
  }

  function toSrt(cues) {
    return cues.map((c, i) => (i + 1) + "\n" + stamp(c.start) + " --> " + stamp(c.end) + "\n" + c.text + "\n").join("\n");
  }

  global.MotionSubs = { wordTimes, beatWords, soundSpans, splitLines, cuesOf, cueAt, toSrt };
})(window);
