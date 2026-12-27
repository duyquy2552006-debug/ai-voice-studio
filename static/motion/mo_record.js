/* MotionRecord — thu giọng: đếm 3-2-1, chạy video nháp + chữ nhắc lời, đọc một mạch, bấm Xong.
   Không cần bấm phím khi đọc (DECISIONS 15/12): máy tự chia nhịp sau. */
(function (global) {
  "use strict";

  const Align = global.MotionAlign;
  const COUNT = 3;
  const MAX_SEC = 19.5 * 60;   // máy chủ nhận tối đa 20 phút: tự dừng trước đó để không mất công đọc

  function micError(err) {
    const name = err && err.name;
    if (name === "NotAllowedError" || name === "SecurityError") {
      return new Error("trình duyệt đang chặn micro. Bấm biểu tượng bên trái ô địa chỉ → cho phép Micro. Nếu đang mở trong VS Code, hãy mở trang này bằng Edge hoặc Chrome.");
    }
    if (name === "NotFoundError") return new Error("không thấy micro nào. Cắm micro rồi thử lại.");
    if (name === "NotReadableError") return new Error("micro đang bị ứng dụng khác dùng. Tắt ứng dụng đó rồi thử lại.");
    return err;
  }

  // Mở micro: tắt hết phần trình duyệt tự sửa tiếng, để giữ giọng thật.
  // onChunk nhận từng khúc Float32Array, và null sau flush() khi mọi khúc đã tới.
  async function openMic(onChunk, onLost) {
    if (!global.navigator.mediaDevices || !global.AudioWorkletNode) {
      throw new Error("khung này không dùng được micro. Hãy mở trang này bằng Edge hoặc Chrome.");
    }
    let stream = null, ctx = null;
    const close = () => {
      if (stream) stream.getTracks().forEach((t) => { t.onended = null; t.stop(); });
      if (ctx) ctx.close();
    };
    try {
      stream = await global.navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false }
      });
      ctx = new global.AudioContext({ sampleRate: 48000 });
      await ctx.audioWorklet.addModule("motion/mo_rec_worklet.js");
      await ctx.resume();
      const node = new global.AudioWorkletNode(ctx, "mo-recorder", { numberOfOutputs: 0, channelCount: 1, channelCountMode: "explicit" });
      node.port.onmessage = (e) => onChunk(e.data);
      ctx.createMediaStreamSource(stream).connect(node);
      stream.getTracks().forEach((t) => { t.onended = onLost; });
      return { sampleRate: ctx.sampleRate, close, flush: () => node.port.postMessage("stop") };
    } catch (err) {
      close();
      throw micError(err);
    }
  }

  // dom: {box, count, prev, now, next, level, note, stop, cancel}; player: MotionPlayer đang hiện bản nháp
  function create(dom, player) {
    /* prompts: [{t, text}] lời từng nhịp theo giờ nháp. → {wav: ArrayBuffer} khi bấm Xong, null khi bấm Bỏ. */
    function capture(prompts) {
      return new Promise((resolve, reject) => {
        const chunks = [];
        let mic = null, recording = false, done = false, peak = 0, loudest = 0, shown = -2, began = null, timer = 0, length = 0;

        const finish = (result, err) => {
          if (done) return;
          done = true;
          clearTimeout(timer);
          player.pause();
          if (mic) mic.close();
          dom.box.hidden = true;
          dom.stop.onclick = dom.cancel.onclick = null;
          if (err) reject(err); else resolve(result);
        };
        const pack = () => finish({ wav: Align.encodeWav(chunks, mic.sampleRate) });
        const stop = () => {
          if (!recording) { finish(null); return; }
          if (dom.stop.disabled) return;
          dom.stop.disabled = true;
          player.pause();
          dom.note.textContent = "Đang gom bản thu…";
          mic.flush();
          timer = setTimeout(pack, 10000);   // luồng thu không trả lời (micro bị rút): dùng phần đã có
        };

        const show = (i) => {
          if (i === shown) return;
          shown = i;
          const text = (k) => (prompts[k] ? prompts[k].text : "");
          dom.prev.textContent = text(i - 1);
          dom.now.textContent = text(i);
          dom.next.textContent = text(i + 1);
        };
        const loop = (now) => {
          if (done) return;
          if (began === null) began = now;
          loudest = Math.max(loudest, peak);
          dom.level.value = Math.min(1, peak * 1.5);
          peak *= 0.9;
          if (recording && !dom.stop.disabled) {
            const t = player.time();
            let i = 0;
            while (i + 1 < prompts.length && prompts[i + 1].t <= t) i++;
            show(i);
            dom.note.textContent = loudest < 0.01 && now - began > 3000 ? "⚠ Chưa nghe thấy tiếng, kiểm tra micro."
              : player.isPlaying() ? "Cứ đọc tự nhiên, hình không cần khớp ngay." : "Đọc xong thì bấm Xong.";
          }
          global.requestAnimationFrame(loop);
        };
        const countdown = (n) => {
          if (done) return;
          dom.count.textContent = n ? String(n) : "";
          if (n) { timer = setTimeout(() => countdown(n - 1), 1000); return; }
          recording = true;
          dom.stop.disabled = false;
          began = null;
          player.play(true);
        };

        dom.count.textContent = "…";
        dom.note.textContent = "Đang mở micro…";
        dom.stop.disabled = true;
        dom.stop.onclick = stop;
        dom.cancel.onclick = () => finish(null);
        dom.box.hidden = false;
        show(0);
        // Micro rớt lúc đang đếm thì chưa có gì để gom: phải nói lý do. Đang thu thì dùng phần đã có.
        const lost = () => {
          if (recording) stop();
          else finish(null, new Error("micro bị ngắt trước khi bắt đầu thu (lỏng dây hoặc ứng dụng khác chiếm). Cắm lại micro rồi thu lại."));
        };
        openMic((c) => {
          if (!c) { pack(); return; }
          for (let i = 0; i < c.length; i++) { const x = Math.abs(c[i]); if (x > peak) peak = x; }
          if (!recording) return;
          chunks.push(c);
          length += c.length;
          if (length > MAX_SEC * mic.sampleRate) stop();
        }, lost).then((m) => {
          mic = m;
          if (done) { m.close(); return; }
          dom.note.textContent = "Chuẩn bị đọc dòng to ở giữa.";
          global.requestAnimationFrame(loop);
          countdown(COUNT);
        }).catch((err) => finish(null, err));
      });
    }

    return { capture };
  }

  global.MotionRecord = { create };
})(window);
