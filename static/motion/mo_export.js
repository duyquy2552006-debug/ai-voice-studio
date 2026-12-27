/* MotionExport — vẽ từng khung bằng đúng hàm của khung xem trước, mã hóa trong trình duyệt (WebCodecs), gửi dần về máy chủ ghép tiếng. */
(function (global) {
  "use strict";

  const Scenes = global.MotionScenes;
  const Api = global.MotionApi;
  const FPS = 30;
  const CHUNK = 4 * 1024 * 1024;   // gom chừng này byte rồi gửi 1 lần
  const MAX_SEC = 3600;            // bằng MAX_FRAMES của máy chủ: báo ngay, không để vẽ xong mới từ chối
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

  /* Các cách mã hóa máy này làm được, theo thứ tự ưu tiên. "realtime" không có khung B nhưng được phép bỏ khung khi quá tải;
     gặp bỏ khung thì chuyển sang cách sau. */
  async function codecs(W, H) {
    if (!global.VideoEncoder) throw new Error("trình duyệt này không xuất được video. Hãy mở trang bằng Edge hoặc Chrome.");
    const base = { width: W, height: H, framerate: FPS, bitrate: 10_000_000 }, h264 = { ...base, codec: "avc1.640028", avc: { format: "annexb" } };
    const out = [];
    for (const [name, config] of [
      ["h264", { ...h264, latencyMode: "realtime" }],
      ["h264", { ...h264, latencyMode: "quality" }],
      ["h264", { ...h264, codec: "avc1.42E028", latencyMode: "quality" }],
      ["vp9", { ...base, codec: "vp09.00.40.08", latencyMode: "quality" }]
    ]) {
      const got = await global.VideoEncoder.isConfigSupported(config).catch(() => null);
      if (got && got.supported) out.push({ name, config });
    }
    if (!out.length) throw new Error("trình duyệt này không mã hóa được video. Hãy cập nhật Edge hoặc Chrome.");
    return out;
  }

  // Nhường máy cho trang vẽ nút bấm. Không dùng setTimeout: tab chạy nền bị ép còn 1 lần/giây.
  function breathe() {
    return new Promise((r) => { const c = new global.MessageChannel(); c.port1.onmessage = () => r(); c.port2.postMessage(0); });
  }

  // Vẽ + mã hóa + gửi cả video bằng 1 cách mã hóa → mã lần xuất. Trình duyệt bỏ khung hoặc đảo thứ tự khung → lỗi có .dropped.
  async function encode(o, path, frames, { name: codec, config }) {
    const { W, H } = o.model.frame;
    const job = Array.from(global.crypto.getRandomValues(new Uint8Array(8)), (x) => x.toString(16).padStart(2, "0")).join("");
    let queue = [], size = 0, no = 0, made = 0, failed = null, wake = null;

    const push = (bytes) => { queue.push(bytes); size += bytes.length; };
    const send = async () => {
      if (!size) return;
      const body = new global.Blob(queue);
      queue = [];
      size = 0;
      await Api.call("POST", path + "chunk?job=" + job + "&no=" + no++ + "&codec=" + codec, null, body);
    };
    const dropped = () => Object.assign(new Error("trình duyệt bỏ mất khung hình. Đóng bớt ứng dụng rồi xuất lại."), { dropped: true });
    const check = () => {
      if (o.signal.cancelled) throw new Error(CANCELLED);
      if (failed) throw failed;
    };

    const encoder = new global.VideoEncoder({
      output: (chunk) => {
        if (Math.abs(chunk.timestamp - made * 1e6 / FPS) > 5e5 / FPS) { failed = failed || dropped(); return; }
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
        if (Scenes.choKhung) await Scenes.choKhung(f / FPS);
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
      if (made !== frames) throw dropped();
      await send();
      check();
      return job;
    } catch (err) {
      if (no) Api.call("DELETE", path + job).catch(() => {});   // dọn phần đã gửi; lỗi gốc mới là thứ cần báo
      throw err;
    } finally {
      if (encoder.state !== "closed") encoder.close();
    }
  }

  /* o: {id, title, model, parts, srt, script, mark, theme, aspect, onProgress(0..1, chữ), signal: {cancelled}} → {name, url, srt_url, path, duration_sec, warning: tiếng lệch độ to, "" khi đạt}.
     Từ 0,9 trở đi máy chủ đang ghép, không hủy được nữa. */
  async function run(o) {
    const frames = Math.max(1, Math.ceil(o.model.timing.total * FPS - 1e-6));
    if (frames > MAX_SEC * FPS) throw new Error("video dài quá 1 giờ. Hãy chia thành nhiều video.");
    const path = "/" + o.id + "/export/", list = await codecs(o.model.frame.W, o.model.frame.H);
    let job = null;
    for (let i = 0; !job; i++) {
      job = await encode(o, path, frames, list[i]).catch((err) => {
        if (!err.dropped || i + 1 >= list.length) throw err;
        return null;
      });
    }
    o.onProgress(0.92, "Đang ghép tiếng");
    return Api.call("POST", path + "finish", { job, frames, title: o.title, parts: o.parts, srt: o.srt || "", script: o.script || "", mark: o.mark || "",
      theme: o.theme || "", aspect: o.aspect || "" });
  }

  global.MotionExport = { run, ivfHeader, ivfFrame, FPS };
})(window);
