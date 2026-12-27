/* MotionAlign — ghép giọng thu với kịch bản: tìm chỗ lặng, chia nhịp, giờ thật của từng cảnh. Hàm thuần, không đụng trang. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const FRAME = 0.01;       // giây mỗi khung đo độ to
  const MIN_PAUSE = 0.12;   // chỗ lặng ngắn nhất được tính
  const LEAD = 0.15;        // hình đổi trước tiếng một chút cho thuận mắt
  const HEAD = 0.3, TAIL = 0.5;   // chừa trước tiếng đầu / sau tiếng cuối của lượt thu

  // ---------- nghe: chỗ nào có tiếng, chỗ nào lặng ----------
  function levels(pcm, sr) {
    const hop = Math.max(1, Math.round(sr * FRAME));
    const db = new Float32Array(Math.floor(pcm.length / hop));
    for (let i = 0; i < db.length; i++) {
      let sum = 0;
      for (let k = i * hop, end = k + hop; k < end; k++) sum += pcm[k] * pcm[k];
      db[i] = 10 * Math.log10(sum / hop + 1e-10);
    }
    return { db, step: hop / sr };
  }

  // Đoạn liền nhau cùng giá trị trong mảng 0/1 → [giá trị, từ, tới)
  function runs(a) {
    const out = [];
    for (let i = 0, from = 0; i < a.length; i++) {
      if (i + 1 === a.length || a[i + 1] !== a[i]) { out.push([a[i], from, i + 1]); from = i + 1; }
    }
    return out;
  }

  // → {start, end, pauses: [[từ, tới]…], rms, peak, noisy, dur} (giây) hoặc null khi không nghe thấy tiếng.
  function analyse(pcm, sr) {
    const { db, step } = levels(pcm, sr);
    if (!db.length) return null;
    const sorted = Float32Array.from(db).sort();
    const at = (p) => sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * p))];
    const loud = at(0.95), floor = at(0.05);
    if (loud < -55) return null;
    // Ngưỡng: dưới tiếng nói 26 dB, nhưng phải trên tiếng nền 8 dB.
    const cut = Math.min(loud - 10, Math.max(loud - 26, floor + 8));
    const on = new Uint8Array(db.length);
    db.forEach((v, i) => { on[i] = v > cut ? 1 : 0; });
    // Tiếng lách cách ngắn (bấm chuột, chạm micro) không phải tiếng nói.
    for (const [v, a, b] of runs(on)) if (v && (b - a) * step < 0.06) on.fill(0, a, b);
    const parts = runs(on).filter((r) => r[0]);
    if (!parts.length) return null;
    const first = parts[0][1], last = parts[parts.length - 1][2];
    const pauses = [];
    for (let i = 1; i < parts.length; i++) {
      const a = parts[i - 1][2] * step, b = parts[i][1] * step;
      if (b - a >= MIN_PAUSE - 1e-6) pauses.push([a, b]);
    }
    let sum = 0, n = 0, peak = 0;
    on.forEach((v, i) => { if (v) { sum += Math.pow(10, db[i] / 10); n++; } });
    for (let i = 0; i < pcm.length; i++) { const x = Math.abs(pcm[i]); if (x > peak) peak = x; }
    return { start: first * step, end: last * step, pauses, rms: Math.sqrt(sum / n), peak, noisy: loud - floor < 15, dur: pcm.length / sr };
  }

  // Độ to từng 10 ms (0..1), để vẽ sóng âm.
  function peaks(pcm, sr) {
    const hop = Math.max(1, Math.round(sr * FRAME)), out = new Float32Array(Math.ceil(pcm.length / hop));
    for (let i = 0; i < pcm.length; i++) {
      const k = Math.floor(i / hop), x = Math.abs(pcm[i]);
      if (x > out[k]) out[k] = x;
    }
    return { step: hop / sr, max: out };
  }

  // Bù to/nhỏ giữa các lượt thu: đưa tiếng nói về −20 dBFS, không để vỡ tiếng.
  function speechGain(a) {
    const g = Math.min(0.1 / a.rms, 0.98 / Math.max(a.peak, 1e-4));
    return Math.round(Math.min(8, Math.max(0.1, g)) * 1000) / 1000;
  }

  // ---------- chia nhịp ----------
  /* syl: số âm tiết từng nhịp; a: kết quả analyse. Quy hoạch động: chọn chỗ lặng làm ranh giới sao cho
     thời gian CÓ TIẾNG của mỗi nhịp hợp với số âm tiết, ưu tiên chỗ lặng dài. Nhịp nào không có chỗ lặng để cắt
     thì gộp với nhịp kề rồi chia theo âm tiết, và đánh dấu "weak" (cần nghe lại).
     → {starts: giây bắt đầu từng nhịp, weak: [số thứ tự nhịp]} */
  function alignBeats(syl, a) {
    const N = syl.length;
    // Trục "thời gian có tiếng": bỏ hết chỗ lặng, để ngắt lâu hay mau không làm sai phép chia.
    let gone = 0;
    const cuts = a.pauses.map(([s, e]) => {
      const c = { cum: s - a.start - gone, s, e, len: e - s };
      gone += e - s;
      return c;
    });
    const V = a.end - a.start - gone;
    const all = syl.reduce((x, y) => x + y, 0);
    const pre = [0];
    syl.forEach((s) => pre.push(pre[pre.length - 1] + s / all * V));   // giờ mong đợi, cộng dồn
    const toTime = (cum) => {
      let t = a.start + cum;
      for (const c of cuts) { if (c.cum >= cum - 1e-6) break; t += c.len; }
      return t;
    };
    const misfit = (v, e) => { const d = (v - e) / (0.25 + 0.18 * e); return d * d > 25 ? 25 : d * d; };

    // Nút: 0 = đầu bài, 1..P = chỗ lặng, P+1 = hết bài. best[b][j] = chi phí khi nhịp thứ b bắt đầu ở nút j.
    const nodes = [{ cum: 0, len: 0 }, ...cuts, { cum: V, len: 0 }];
    const P = nodes.length - 1, MERGE = 6;
    const best = [], from = [];
    for (let b = 0; b <= N; b++) { best.push(new Float64Array(P + 1).fill(Infinity)); from.push(new Int32Array(P + 1).fill(-1)); }
    const cum = Float64Array.from(nodes, (n) => n.cum), reach = V * 0.2 + 15;   // chỉ xét chỗ lặng gần giờ mong đợi: bài dài vẫn nhanh
    best[0][0] = 0;
    for (let b = 1; b <= N; b++) {
      for (let j = b === N ? P : 1; j <= (b === N ? P : P - 1); j++) {
        if (b < N && Math.abs(cum[j] - pre[b]) > reach) continue;
        const bonus = j === P ? 0 : 1.2 * Math.min(1, nodes[j].len / 0.6);
        const mMax = Math.min(MERGE, b), bestB = best[b], fromB = from[b];
        for (let m = 1; m <= mMax; m++) {
          const want = pre[b] - pre[b - m], row = best[b - m];
          for (let i = j - 1; i >= 0; i--) {
            const v = cum[j] - cum[i];
            if (v > want * 2.5 + 4) break;
            const cost = row[i] + misfit(v, want) + 3 * (m - 1) - bonus;
            if (cost < bestB[j]) { bestB[j] = cost; fromB[j] = i * (MERGE + 1) + m; }
          }
        }
      }
    }

    const starts = new Array(N).fill(0), weak = new Set();
    const spread = (b0, b1, c0, c1) => {   // các nhịp b0+1..b1-1 không có chỗ lặng riêng
      for (let b = b0 + 1; b < b1; b++) {
        starts[b] = toTime(c0 + (pre[b] - pre[b0]) / (pre[b1] - pre[b0]) * (c1 - c0));
        weak.add(b - 1);
        weak.add(b);
      }
    };
    if (from[N][P] < 0) {
      spread(0, N, 0, V);
    } else {
      for (let b = N, j = P; b > 0;) {
        const i = Math.floor(from[b][j] / (MERGE + 1)), m = from[b][j] % (MERGE + 1);
        const v = nodes[j].cum - nodes[i].cum, want = pre[b] - pre[b - m];
        spread(b - m, b, nodes[i].cum, nodes[j].cum);
        if (Math.abs(v - want) > 0.5 + 0.35 * want) for (let k = b - m; k < b; k++) weak.add(k);
        b -= m;
        j = i;
        if (b > 0) starts[b] = Math.max(nodes[j].s, nodes[j].e - LEAD);
      }
    }
    starts[0] = Math.max(0, a.start - HEAD);
    return { starts, weak: [...weak].sort((x, y) => x - y) };
  }

  // ---------- cảnh ↔ đoạn thu ----------
  // Dấu nhận ra cảnh = lời đọc của các nhịp, bỏ qua hoa/thường và dấu câu ở 2 đầu từ (sửa dấu phẩy không làm mất giọng).
  // Giữ ký hiệu đọc thành lời: -5 khác 5, C++ khác C.
  function plain(text) {
    const words = text.normalize("NFC").toLowerCase().split(/\s+|[;!?…]+|[,.:](?!\d)|(?<!\d)[,.:]/)
      .map((w) => (/^[-–—.,;:!?…]+$/.test(w) ? "" : w.replace(/^["“”'‘’(\[{…]+|["“”'‘’)\]}.,;:!?…]+$/g, ""))).filter(Boolean);
    return words.join(" ") || text;
  }

  function sceneKey(sc) {
    return sc.beats.map((b) => plain(Core.spokenText(b))).join("|");
  }

  // Lời có gì để máy đọc không: chỉ biểu tượng, dấu câu hay thẻ <laugh> thì máy chủ bỏ qua (routes/motion_read.py).
  // TAG phải giống vi_text.INLINE_TAG_PATTERN: chỉ thẻ chữ không dấu, còn <Tiếng Việt> vẫn được đọc.
  const TAG = /<\/?[A-Za-z](?:[A-Za-z0-9 .'’\-]{0,78}[A-Za-z0-9.'’\-])?>/g;
  // Thẻ có khoảng trắng sát ngoặc (< laugh >): chỉ nhận đúng các thẻ của Gemini (vi_text.GEMINI_VOCAL_TAGS, test so 2 bên).
  const VOCAL =
    "argh, breath, heavy breath, exhale, exhales, cackle, cheer, chuckle, chuckles, cough, cry, gasp, giggle, groan, growl, " +
    "grunt, grr, hiss, laugh, laughs, laughter, moan, pant, pff, phew, scream, shout, shriek, sigh, sighs, sneeze, snicker, " +
    "snort, sob, throat-clearing, tsk, whimper, whispers, whispering, yawn, pause, short pause, long pause";
  const TAG_WIDE = new RegExp("<[ \\t]*/?(?:" + VOCAL.split(", ").join("|").replace(/ /g, "[ \\t]+") + ")[ \\t]*>", "gi");
  function speaks(text) { return /[\p{L}\p{N}]/u.test(String(text).replace(TAG, " ").replace(TAG_WIDE, " ")); }

  /* Cắt 1 lượt thu thành đoạn cho từng cảnh → {segments, rate, warn}. Không nghe thấy tiếng thì báo lỗi.
     machine: tiếng máy đọc, nhịp không có lời thì không có tiếng → bắt đầu cùng lúc với nhịp có lời kế tiếp
     trong cảnh; đứng cuối cảnh thì hiện trước khi hết cảnh một lát. */
  function splitTake(pcm, sr, scenes, take, machine) {
    const a = analyse(pcm, sr);
    if (!a) throw new Error("không nghe thấy giọng trong bản thu. Kiểm tra micro rồi thu lại.");
    const syl = [], at = [];   // at: nhịp thứ mấy của cả lượt (tính cả nhịp không lời)
    let all = 0;
    scenes.forEach((sc) => sc.beats.forEach((b) => {
      const text = Core.spokenText(b);
      if (!machine || speaks(text)) { syl.push(Math.max(1, Core.countSyllables(text))); at.push(all); }
      all++;
    }));
    if (!syl.length) throw new Error("chưa có lời nào để đọc.");
    const cut = alignBeats(syl, a), end = Math.min(a.dur, a.end + TAIL), gain = speechGain(a);
    const starts = new Array(all).fill(null), weak = cut.weak.map((k) => at[k]);
    at.forEach((i, k) => { starts[i] = cut.starts[k]; });
    for (let s = scenes.length - 1, stop = all, limit = end; s >= 0; s--) {   // cảnh s = nhịp top..stop-1, hết ở giây limit
      const top = stop - scenes[s].beats.length;
      let last = stop - 1;
      while (last >= top && starts[last] === null) last--;   // nhịp có lời cuối cùng của cảnh
      const tail = stop - 1 - last, from = last >= top ? starts[last] : limit, step = Math.min(0.8, (limit - from) / 2 / Math.max(1, tail));
      for (let i = last + 1; i < stop; i++) starts[i] = limit - step * (stop - i);
      for (let i = last - 1; i >= top; i--) if (starts[i] === null) starts[i] = starts[i + 1];
      if (stop > top) limit = starts[top];
      stop = top;
    }
    const r3 = (x) => Math.round(x * 1000) / 1000;
    let n = 0;
    const segments = scenes.map((sc) => {
      const top = n;
      n += sc.beats.length;
      const from = r3(starts[top]), to = r3(n < starts.length ? starts[n] : end);
      return {
        take, in: from, out: Math.max(from, to), gain, key: sceneKey(sc),
        beats: starts.slice(top, n).map((t) => r3(t - from)),
        weak: weak.filter((k) => k >= top && k < n).map((k) => k - top)
      };
    });
    const D = Core.TIMING_DEFAULTS, total = syl.reduce((x, y) => x + y, 0);
    const rate = total / Math.max(0.5, a.end - a.start - D.beatGap * (syl.length - 1) - D.sceneGap * (scenes.length - 1));
    const warn = rate < 1.6 || rate > 9 ? "Bản thu " + (rate > 9 ? "ngắn" : "dài") + " hơn kịch bản nhiều: có thể đọc " + (rate > 9 ? "thiếu" : "lặp") + " đoạn."
      : a.noisy ? "Tiếng nền to nên máy chia nhịp có thể sai." : "";
    return { segments, rate, syllables: total, warn };
  }

  // Các từ của 1 lời đọc: n = tổng số từ, count = mỗi từ mấy lần. Mỗi lời chỉ tách 1 lần, dùng lại cho cả lượt vẽ
  // và các lần sau: nhớ theo chính lời đó, nên lời đổi là thành mục khác, không bao giờ dùng nhầm bản cũ.
  const tach = new Map();
  function wordsOf(key) {
    if (tach.has(key)) return tach.get(key);
    const list = key.split(/[ |]+/), count = new Map();
    for (const w of list) count.set(w, (count.get(w) || 0) + 1);
    if (tach.size > 5000) tach.clear();   // gõ lâu thì lời cũ dồn lại
    const out = { n: list.length, count };
    tach.set(key, out);
    return out;
  }

  // Tỉ lệ từ giống nhau giữa 2 lời đọc (0..1).
  function likeness(a, b) {
    let same = 0;
    for (const [w, k] of a.count) same += Math.min(k, b.count.get(w) || 0);
    return same / Math.max(a.n, b.n);
  }

  /* Cảnh nào dùng đoạn thu nào: khớp theo lời đọc (đổi chỗ, chèn cảnh vẫn đúng). Cảnh sửa lời ít (còn từ nửa số từ,
     vẫn đủ số nhịp) → giữ giọng cũ, đánh dấu stale. Hai cảnh trùng lời mà chỉ thu 1 → dùng chung. → [{seg, stale} | null] theo thứ tự cảnh. */
  function matchSegments(scenes, segments) {
    const left = segments.filter((s) => s.key && s.beats && s.beats.length);
    const keys = scenes.map(sceneKey);
    const out = keys.map((key) => {
      const j = left.findIndex((s) => s.key === key);
      return j < 0 ? null : { seg: left.splice(j, 1)[0], stale: false };
    });
    return out.map((m, i) => {
      if (m || !scenes[i].beats.length) return m;
      const twin = segments.find((s) => s.key === keys[i] && s.beats.length);
      if (twin) return { seg: twin, stale: false };
      let top = 0.5, j = -1;
      left.forEach((s, k) => {
        const v = s.beats.length === scenes[i].beats.length ? likeness(wordsOf(keys[i]), wordsOf(s.key)) : 0;
        if (v > top || (v === top && j < 0)) { top = v; j = k; }
      });
      return j < 0 ? null : { seg: left.splice(j, 1)[0], stale: true };
    });
  }

  // Đặt các đoạn vừa thu vào đúng cảnh: cảnh from, from+1…, kịch bản đã sửa từ lúc thu thì tìm cảnh cùng lời.
  // Đoạn không còn cảnh nào dùng thì để cuối danh sách (viết lại lời cũ là có lại giọng).
  function putSegments(scenes, segments, from, fresh) {
    const now = matchSegments(scenes, segments).map((m) => m && m.seg), keys = scenes.map(sceneKey);
    const kept = new Set(now), extra = [];
    fresh.forEach((s, k) => {
      const i = keys[from + k] === s.key ? from + k : keys.indexOf(s.key);
      if (i < 0) extra.push(s); else now[i] = s;
    });
    return [...now.filter(Boolean), ...extra, ...segments.filter((s) => !kept.has(s)).slice(0, 1500)];
  }

  // Giờ của cả video: cảnh đã thu theo giọng thật, cảnh chưa thu theo giờ ước tính.
  function voiceTiming(scenes, segments, opts) {
    const est = Core.estimateTiming(scenes, opts), match = matchSegments(scenes, segments || []);
    const r3 = (x) => Math.round(x * 1000) / 1000;
    let t = 0;
    const out = scenes.map((sc, i) => {
      const start = r3(t), e = est.scenes[i], m = match[i];
      if (!m) {
        t = start + e.dur + (i < scenes.length - 1 ? Core.TIMING_DEFAULTS.sceneGap : 0);
        return { start, dur: e.dur, beats: e.beats.map((b) => ({ ...b, start: r3(b.start - e.start + start) })), voice: null };
      }
      const { take, in: from, out: to, gain, beats, weak } = m.seg, len = to - from;
      t = start + len;
      return {
        start,
        dur: r3(Math.max(beats[beats.length - 1] + 0.2, len - 0.3)),   // chừa chỗ cho hình mờ đi trước cảnh sau
        beats: beats.map((b, k) => ({ start: r3(start + b), dur: r3((k + 1 < beats.length ? beats[k + 1] : len) - b), syllables: e.beats[k].syllables })),
        voice: { take, in: from, out: to, gain, stale: m.stale, weak: weak || [], seg: m.seg }
      };
    });
    return { rate: est.rate, total: r3(t), scenes: out };
  }

  // Cảnh đọc nhanh/chậm khác hẳn các cảnh kia (thường do đọc thiếu, lặp lời, hoặc cắt sai chỗ) → "nhanh" | "cham" | "" từng cảnh.
  function oddPace(timing) {
    const D = Core.TIMING_DEFAULTS;
    const rows = timing.scenes.map((s) => (!s.voice || s.voice.stale ? null : {
      syl: s.beats.reduce((a, b) => a + b.syllables, 0),
      talk: Math.max(0.2, s.voice.out - s.voice.in - D.beatGap * (s.beats.length - 1) - D.sceneGap)
    }));
    const rates = rows.filter((r) => r && r.syl >= 6).map((r) => r.syl / r.talk).sort((a, b) => a - b);
    if (rates.length < 3) return rows.map(() => "");   // ít cảnh quá thì không biết đâu là bình thường
    const usual = rates[Math.floor(rates.length / 2)];
    return rows.map((r) => {
      const want = r && r.syl / usual;
      return !r ? "" : r.talk > want * 1.4 + 0.6 ? "cham" : r.talk < want * 0.6 - 0.3 ? "nhanh" : "";
    });
  }

  // Các đoạn tiếng cần phát/xuất; đoạn liền nhau của cùng 1 lượt thu thì nối lại để không có vết cắt.
  function audioParts(timing) {
    const out = [];
    timing.scenes.forEach((sc) => {
      const v = sc.voice;
      if (!v) return;
      const last = out[out.length - 1];
      if (last && last.take === v.take && Math.abs(last.out - v.in) < 0.002 && Math.abs(last.at + last.out - last.in - sc.start) < 0.005) last.out = v.out;
      else out.push({ take: v.take, in: v.in, out: v.out, gain: v.gain, at: sc.start });
    });
    return out;
  }

  // ---------- WAV 16-bit mono ----------
  function encodeWav(chunks, sr) {
    const n = chunks.reduce((a, c) => a + c.length, 0);
    const buf = new ArrayBuffer(44 + n * 2), v = new DataView(buf);
    const text = (at, s) => { for (let i = 0; i < s.length; i++) v.setUint8(at + i, s.charCodeAt(i)); };
    text(0, "RIFF"); v.setUint32(4, 36 + n * 2, true); text(8, "WAVEfmt ");
    v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
    v.setUint32(24, sr, true); v.setUint32(28, sr * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
    text(36, "data"); v.setUint32(40, n * 2, true);
    let at = 44;
    for (const c of chunks) {
      for (let i = 0; i < c.length; i++, at += 2) {
        const x = Math.max(-1, Math.min(1, c[i]));
        v.setInt16(at, Math.round(x * 32767), true);
      }
    }
    return buf;
  }

  global.MotionAlign = {
    LEAD, analyse, peaks, speechGain, alignBeats, sceneKey, splitTake, speaks, VOCAL, matchSegments, putSegments, voiceTiming, oddPace, audioParts, encodeWav
  };
})(window);
