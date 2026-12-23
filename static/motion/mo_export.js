/* MotionExport — vẽ từng khung bằng đúng hàm của khung xem trước, mã hóa trong trình duyệt (WebCodecs), gửi dần về máy chủ ghép tiếng. */
(function (global) {
  "use strict";

  const Scenes = global.MotionScenes;
  const Api = global.MotionApi;
  const FPS = 30;
  const CHUNK = 4 * 1024 * 1024;   // gom chừng này byte rồi gửi 1 lần
  const CANCELLED = "Đã hủy xuất video";

  // ---------- IVF: vỏ bọc đơn giản cho VP9 để FFmpeg đọc được ----------
  function ivfHeader(w, h, fps, frames) {
    const b = new Uint8Array(32), v = new DataView(b.buffer);
    "DKIF".split("").forEach((c, i) => { b[i] = c.charCodeAt(0); });
    v.setUint16(6, 32, true);
    "VP90".split("").forEach((c, i) => { b[8 + i] = c.charCodeAt(0); });
    v.setUint16(12, w, true);
    v.setUint16(14, h, true);
    v.setUint32(16, fps, true);
    v.setUint32(20, 1, true);
    v.setUint32(24, frames, true);
    return b;
  }

  function ivfFrame(data, no) {
    const b = new Uint8Array(12 + data.length), v = new DataView(b.buffer);
    v.setUint32(0, data.length, true);
    v.setUint32(4, no, true);
    b.set(data, 12);
    return b;
  }

  // H.264 trước (máy chủ chỉ việc ghép); máy không mã hóa được thì VP9.
  async function pickCodec(W, H) {
    if (!global.VideoEncoder) throw new Error("trình duyệt này không xuất được video. Hãy mở trang bằng Edge hoặc Chrome.");
    const base = { width: W, height: H, framerate: FPS, bitrate: 10_000_000, latencyMode: "realtime" };   // realtime: không có khung B, giờ khung = thứ tự khung
    const tries = [
      ["h264", { ...base, codec: "avc1.640028", avc: { format: "annexb" } }],
      ["h264", { ...base, codec: "avc1.42E028", avc: { format: "annexb" } }],
      ["vp9", { ...base, codec: "vp09.00.40.08" }]
    ];
    for (const [name, config] of tries) {
      const got = await global.VideoEncoder.isConfigSupported(config).catch(() => null);
      if (got && got.supported) return { name, config };
    }
    throw new Error("trình duyệt này không mã hóa được video. Hãy cập nhật Edge hoặc Chrome.");
  }

  // Nhường máy cho trang vẽ nút bấm. Không dùng setTimeout: tab chạy nền bị ép còn 1 lần/giây.
  function breathe() {
    return new Promise((r) => { const c = new global.MessageChannel(); c.port1.onmessage = () => r(); c.port2.postMessage(0); });
  }

  /* o: {id, title, model, parts, onProgress(0..1, chữ), signal: {cancelled}} → {name, url, path, duration_sec} */
  async function run(o) {
    const { W, H } = o.model.frame, total = o.model.timing.total;
    const frames = Math.max(1, Math.ceil(total * FPS - 1e-6));
    const { name: codec, config } = await pickCodec(W, H);
    const job = Array.from(global.crypto.getRandomValues(new Uint8Array(8)), (x) => x.toString(16).padStart(2, "0")).join("");
    const path = "/" + o.id + "/export/";
    let queue = [], size = 0, no = 0, made = 0, failed = null, wake = null;

    const push = (bytes) => { queue.push(bytes); size += bytes.length; };
    const send = async () => {
      if (!size) return;
      const body = new global.Blob(queue);
      queue = [];
      size = 0;
      await Api.call("POST", path + "chunk?job=" + job + "&no=" + no++ + "&codec=" + codec, null, body);
    };
    const check = () => {
      if (o.signal.cancelled) throw new Error(CANCELLED);
      if (failed) throw failed;
    };

    const encoder = new global.VideoEncoder({
      output: (chunk) => {
        const data = new Uint8Array(chunk.byteLength);
        chunk.copyTo(data);
        push(codec === "vp9" ? ivfFrame(data, made) : data);
        made++;
      },
      error: (err) => { failed = new Error("mã hóa hình bị lỗi: " + err.message); if (wake) wake(); }
    });
    encoder.ondequeue = () => { if (wake) wake(); };

    try {
      encoder.configure(config);
      if (codec === "vp9") push(ivfHeader(W, H, FPS, frames));
      const canvas = new global.OffscreenCanvas(W, H), ctx = canvas.getContext("2d");
      for (let f = 0; f < frames; f++) {
        check();
        Scenes.renderFrame(ctx, o.model, f / FPS);
        const frame = new global.VideoFrame(canvas, { timestamp: Math.round(f * 1e6 / FPS), duration: Math.round(1e6 / FPS) });
        encoder.encode(frame, { keyFrame: f % (FPS * 2) === 0 });
        frame.close();
        while (encoder.encodeQueueSize > 6 && !failed) await new Promise((r) => { wake = r; });
        wake = null;
        if (size >= CHUNK) await send();
        if (f % 5 === 0) { o.onProgress(f / frames * 0.9, "Đang vẽ hình"); await breathe(); }
      }
      await encoder.flush();
      check();
      if (made !== frames) throw new Error("trình duyệt bỏ mất " + (frames - made) + " khung hình. Đóng bớt ứng dụng rồi xuất lại.");
      await send();
      o.onProgress(0.92, "Đang ghép tiếng");
      return await Api.call("POST", path + "finish", { job, frames, title: o.title, parts: o.parts });
    } catch (err) {
      if (no) Api.call("DELETE", path + job).catch(() => {});   // dọn phần đã gửi; lỗi gốc mới là thứ cần báo
      throw err;
    } finally {
      if (encoder.state !== "closed") encoder.close();
    }
  }

  global.MotionExport = { run, ivfHeader, ivfFrame, FPS };
})(window);
