/* MotionApi — gọi máy chủ và nhớ tốc độ đọc của bạn. */
(function (global) {
  "use strict";

  const BASE = "/api/motion/projects";

  // fetch chỉ ném lỗi khi không tới được máy chủ (TypeError "Failed to fetch"); lỗi HTTP vẫn trả res.
  function offline(err) {
    throw err.name === "AbortError" ? err : new Error("Không nối được máy chủ. Mở lại chay_voice_studio.bat rồi thử lại.");
  }

  // body: object → gửi JSON; raw: nội dung file. Lỗi: Error có .status, .message đọc được.
  async function call(method, path, body, raw) {
    const res = await fetch(BASE + path, {
      method,
      headers: body ? { "Content-Type": "application/json" } : {},
      body: raw || (body ? JSON.stringify(body) : undefined)
    }).catch(offline);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const d = data.detail;
      // 422: detail là danh sách lỗi của từng trường.
      const msg = Array.isArray(d) ? "dữ liệu không hợp lệ (" + d.map((x) => (x.loc || []).slice(1).join(".") + ": " + x.msg).join("; ").slice(0, 200) + ")"
        : d || "máy chủ báo lỗi " + res.status;
      throw Object.assign(new Error(msg), { status: res.status });
    }
    return data;
  }

  // Tốc độ đọc đo từ lần thu trước (âm tiết/giây), để video nháp chạy vừa miệng bạn.
  function readingRate() {
    try { return Number(localStorage.getItem("avs_motion_rate")) || undefined; } catch (err) { return undefined; }
  }

  function keepRate(rate) {
    const old = readingRate();
    try {
      localStorage.setItem("avs_motion_rate", String(Math.min(8, Math.max(2, old ? (old + rate) / 2 : rate))));
    } catch (err) { /* không lưu được thì lần sau dùng mặc định */ }
  }

  global.MotionApi = { BASE, call, offline, readingRate, keepRate };
})(window);
