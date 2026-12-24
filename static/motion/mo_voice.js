/* MotionVoice — nạp và phát giọng đã thu, làm đồng hồ cho khung xem trước (hình chạy theo tiếng). */
(function (global) {
  "use strict";

  const Align = global.MotionAlign;
  const FADE = 0.01;   // giây mờ 2 mép đoạn, để chỗ nối không có tiếng "tạch"

  // url(take) → địa chỉ file giọng sạch
  function create(url) {
    let ctx = null;
    let parts = [];
    let playing = [];
    const buffers = new Map();   // take → AudioBuffer
    const infos = new Map();     // take → {sound: MotionAlign.analyse, peaks: MotionAlign.peaks}

    function audio() {
      if (!ctx) {
        if (!global.AudioContext) throw new Error("trình duyệt này không phát được tiếng. Hãy mở bằng Edge hoặc Chrome.");
        ctx = new global.AudioContext({ sampleRate: 48000 });
      }
      return ctx;
    }

    async function load(take) {
      if (buffers.has(take)) return buffers.get(take);
      const res = await global.fetch(url(take)).catch(global.MotionApi.offline);
      if (!res.ok) throw new Error("không tải được bản thu " + take + " (lỗi " + res.status + ").");
      const buffer = await audio().decodeAudioData(await res.arrayBuffer());
      const pcm = buffer.getChannelData(0);
      infos.set(take, { sound: Align.analyse(pcm, buffer.sampleRate), peaks: Align.peaks(pcm, buffer.sampleRate) });
      buffers.set(take, buffer);
      return buffer;
    }

    // Đặt các đoạn tiếng của video (MotionAlign.audioParts) và nạp sẵn file; file không còn dùng thì bỏ khỏi bộ nhớ.
    async function setParts(list) {
      stop();
      parts = list;
      const need = new Set(list.map((p) => p.take));
      for (const take of [...buffers.keys()]) if (!need.has(take)) { buffers.delete(take); infos.delete(take); }
      await Promise.all([...need].map(load));
    }

    // Phát từ giây t. Trả về đồng hồ () → giây hiện tại; không có tiếng nào thì trả null.
    function start(t) {
      stop();
      const list = parts.filter((p) => p.at + p.out - p.in > t && buffers.has(p.take));
      if (!list.length) return null;
      const c = audio();
      c.resume();
      const zero = c.currentTime + 0.06;
      for (const p of list) {
        const skip = Math.max(0, t - p.at), at = zero + Math.max(0, p.at - t), len = p.out - p.in - skip;
        const src = c.createBufferSource(), vol = c.createGain();
        src.buffer = buffers.get(p.take);
        vol.gain.setValueAtTime(0, at);
        vol.gain.linearRampToValueAtTime(p.gain, at + Math.min(FADE, len / 2));
        vol.gain.setValueAtTime(p.gain, at + Math.max(len / 2, len - FADE));
        vol.gain.linearRampToValueAtTime(0, at + len);
        src.connect(vol);
        vol.connect(c.destination);
        src.start(at, p.in + skip, len);
        playing.push(src);
      }
      // Trừ độ trễ của loa (loa bluetooth trễ nhiều) để hình không chạy trước tiếng.
      return () => t + Math.max(0, c.currentTime - zero - (c.outputLatency || 0));
    }

    function stop() {
      playing.forEach((s) => { s.stop(); s.disconnect(); });
      playing = [];
    }

    // Đường tiếng bị kẹt: bỏ đi, lần phát sau mở đường mới (file đã nạp vẫn dùng được).
    function reset() {
      stop();
      if (ctx) ctx.close();
      ctx = null;
    }

    // Sóng âm và chỗ lặng của lượt thu đã nạp; chưa nạp thì null.
    function info(take) { return infos.get(take) || null; }

    return { load, setParts, start, stop, reset, info };
  }

  global.MotionVoice = { create };
})(window);
