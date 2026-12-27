/* MotionApi — gọi máy chủ và nhớ tốc độ đọc của bạn. */
(function (global) {
  "use strict";

  const BASE = "/api/motion/projects";

  // fetch chỉ ném lỗi khi không tới được máy chủ (TypeError "Failed to fetch"); lỗi HTTP vẫn trả res.
  function offline(err) {
    throw err.name === "AbortError" ? err : new Error("Không nối được máy chủ. Mở lại chay_voice_studio.bat rồi thử lại.");
  }

  // Mọi yêu cầu của phòng video đi qua đây (trừ nạp ảnh). body: object → gửi JSON; raw: nội dung file. Trả res, lỗi HTTP chưa xét.
  function send(url, method, body, raw) {
    return fetch(url, {
      method,
      headers: body ? { "Content-Type": "application/json" } : {},
      body: raw || (body ? JSON.stringify(body) : undefined)
    }).catch(offline);
  }

  // Câu báo lỗi của máy chủ. detail dạng danh sách (422) chép lại cả dữ liệu gửi đi: không hiện ra.
  const errorText = (res, data) => (typeof data.detail === "string" ? data.detail : "máy chủ báo lỗi " + res.status);

  // Dự án: path tính từ BASE. Lỗi: Error có .status, .message đọc được.
  async function call(method, path, body, raw) {
    const res = await send(BASE + path, method, body, raw);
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

  global.MotionApi = { BASE, call, send, errorText, offline, readingRate, keepRate };
})(window);
