/* Trang «Làm đẹp giọng» (/): nạp file giọng đã thu → chỉnh → nghe so sánh → tải về. */
(function () {
  "use strict";

  const IS_VSCODE = new URLSearchParams(window.location.search).get("vscode") === "1" || window.parent !== window;
  const CHUA_CO_FILE = "Chưa có file nào. 1 file: nghe so sánh trước/sau. Nhiều file: làm một lượt, tải về .zip. Video chỉ lấy 10 phút tiếng đầu.";
  const NUT_1_FILE = "✨ Làm đẹp và nghe thử";
  const NUT_NHIEU_FILE = "⚡ Làm đẹp tất cả";
  const MAC_DINH = {
    formant_semitones: -0.8, pitch_semitones: -0.6, bass_db: 2.5, presence_db: 1.5, speed: 1.0,
    low_cut: true, denoise: false, deess: false, normalize_lufs: true, target_lufs: -16
  };

  let cleaning = null;   // đang dọn file tạm trên máy chủ: file mới thả phải chờ dọn xong
  let clears = 0;   // tăng mỗi lần xóa danh sách: lượt nạp đang chạy thấy đổi thì thôi
  const state = { file: null, queue: [] };   // file: 1 file đang mở; queue: từ 2 file trở lên

  function $(id) {
    return document.getElementById(id);
  }

  function postToVsCode(payload) {
    if (!IS_VSCODE || window.parent === window) return false;
    window.parent.postMessage({ type: "ags-vscode", ...payload }, "*");
    return true;
  }

  function showToast(msg) {
    const el = $("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => el.classList.remove("show"), 2500);
  }

  // fetch chỉ ném lỗi khi không tới được máy chủ; lỗi HTTP vẫn trả resp.
  function fetchServer(url, options) {
    return fetch(url, options).catch((err) => {
      if (err.name === "AbortError") throw err;
      throw new Error("Không nối được máy chủ. Mở lại chay_voice_studio.bat rồi thử lại.");
    });
  }

  async function apiJson(url, options) {
    const resp = await fetchServer(url, options);
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      throw new Error(data.detail || "Lỗi kết nối máy chủ (" + resp.status + ")");
    }
    return data;
  }

  function postJson(url, body) {
    return apiJson(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // Khung trong VS Code không tự tải file được: nhờ tiện ích lưu hộ.
  function initDownload(link) {
    link.addEventListener("click", function (e) {
      if (link.getAttribute("href") === "#") { e.preventDefault(); return; }
      if (postToVsCode({ action: "downloadUrl", url: link.href, filename: link.download })) e.preventDefault();
    });
  }

  async function checkHealth() {
    const chip = $("serverStatusChip");
    try {
      const info = await apiJson("/api/health");
      if (info.ffmpeg && info.rubberband) chip.textContent = `🟢 Sẵn sàng (${info.temp_size_mb} MB file tạm)`;
      else if (info.ffmpeg) chip.textContent = "🟡 FFmpeg thiếu rubberband, chỉnh giọng kém tự nhiên hơn";
      else chip.textContent = "🟠 Thiếu FFmpeg (cài Gyan.FFmpeg hoặc bỏ vào thư mục bin)";
    } catch (e) {
      chip.textContent = "🔴 Chưa nối được máy chủ";
    }
  }

  function initTopbar() {
    $("themeToggleBtn").addEventListener("click", function () {
      this.textContent = document.body.classList.toggle("light-theme") ? "🌙 Tối" : "☀️ Sáng";
    });
    // Phòng video cần micro, khung VS Code chặn micro: mở ra trình duyệt.
    $("videoLink").addEventListener("click", function (e) {
      if (postToVsCode({ action: "openExternal", url: this.href })) e.preventDefault();
    });
    $("cleanupTempBtn").addEventListener("click", function () {
      if (!cleaning) cleaning = cleanTemp().finally(() => { cleaning = null; });
    });
  }

  async function cleanTemp() {
    try {
      const res = await postJson("/api/cleanup", { max_age_sec: 0 });
      clearAll();   // file đang mở vừa bị xóa trên máy chủ
      showToast(`Đã dọn ${res.deleted_files} file tạm (${res.freed_mb} MB)`);
      checkHealth();
    } catch (err) {
      showToast(err.message);
    }
  }

  async function uploadAudioRaw(file) {
    const data = await apiJson("/api/upload", {
      method: "POST",
      headers: { "Content-Type": "application/octet-stream", "X-Filename": encodeURIComponent(file.name) },
      body: file // Blob: trình duyệt gửi theo luồng, không nạp cả video vào bộ nhớ
    });
    if (data.from_video) showToast("Đã tách tiếng từ video " + file.name + " (" + data.duration_sec + " giây)");
    return data;
  }

  function readDsp() {
    return {
      formant_semitones: Number($("pFormantRange").value),
      pitch_semitones: Number($("pPitchRange").value),
      bass_db: Number($("pBassRange").value),
      presence_db: Number($("pPresenceRange").value),
      speed: Number($("pSpeedRange").value),
      low_cut: $("pLowCutCheck").checked,
      denoise: $("pDenoiseCheck").checked,
      deess: $("pDeessCheck").checked,
      normalize_lufs: $("pLufsCheck").checked,
      target_lufs: Number($("pLufsTargetSelect").value)
    };
  }

  function writeDsp(d) {
    $("pFormantRange").value = d.formant_semitones;
    $("pPitchRange").value = d.pitch_semitones;
    $("pBassRange").value = d.bass_db;
    $("pPresenceRange").value = d.presence_db;
    $("pSpeedRange").value = d.speed;
    $("pLowCutCheck").checked = d.low_cut;
    $("pDenoiseCheck").checked = d.denoise;
    $("pDeessCheck").checked = d.deess;
    $("pLufsCheck").checked = d.normalize_lufs;
    $("pLufsTargetSelect").value = String(d.target_lufs);
    updateBadges();
  }

  function updateBadges() {
    const p = readDsp(), dau = (v) => (v > 0 ? "+" : "") + v.toFixed(1);
    $("pFormantVal").textContent = dau(p.formant_semitones);
    $("pPitchVal").textContent = dau(p.pitch_semitones);
    $("pBassVal").textContent = dau(p.bass_db) + " dB";
    $("pPresenceVal").textContent = dau(p.presence_db) + " dB";
    $("pSpeedVal").textContent = p.speed.toFixed(2) + "x";
  }

  function clearAll() {
    clears++;
    state.file = null;
    state.queue = [];
    render();
  }

  function setAudio(el, url) {
    if (url) { el.src = url; return; }
    el.removeAttribute("src");
    el.load();   // không có dòng này thì bản cũ vẫn phát tiếp dù đã ẩn
  }

  // Vẽ lại phần file theo state: chưa có gì, 1 file (nghe so sánh) hoặc nhiều file (hàng đợi).
  function render() {
    const f = state.file, n = state.queue.length;
    $("polishFileInfo").textContent = f ? `${f.filename} (${f.duration_sec} giây)` : n ? `Đã nạp ${n} file, dùng chung một kiểu chỉnh.` : CHUA_CO_FILE;
    $("polishPlayersBox").style.display = f ? "block" : "none";
    $("polishOutputBox").style.display = "none";
    setAudio($("polishFinalPlayer"), "");
    setAudio($("polishOriginalPlayer"), f ? f.audio_url : "");
    $("runPolishBtn").disabled = !f;
    $("polishBatchBox").style.display = n ? "block" : "none";
    $("polishBatchTitle").textContent = `📦 ${n} file`;
    $("polishBatchResults").innerHTML = "";
    $("downloadBatchZipLink").style.display = "none";
    $("polishBatchQueue").innerHTML = "";
    state.queue.forEach((item, idx) => {
      const row = document.createElement("div");
      row.className = "batch-item";
      row.innerHTML =
        `<span>${idx + 1}. <strong>${escapeHtml(item.filename)}</strong> (${escapeHtml(item.duration_sec)} giây)</span>` +
        `<button class="btn btn-danger btn-xs" type="button">Bỏ</button>`;
      row.querySelector("button").addEventListener("click", () => setFiles(state.queue.filter((q) => q !== item)));
      $("polishBatchQueue").appendChild(row);
    });
  }

  function setFiles(list) {
    state.file = list.length === 1 ? list[0] : null;
    state.queue = list.length > 1 ? list : [];
    render();
  }

  async function addFiles(fileList) {
    const files = Array.from(fileList || []).filter(Boolean);
    while (cleaning) await cleaning;
    const mine = clears;
    for (const f of files) {
      if (clears !== mine) return;
      try {
        const info = await uploadAudioRaw(f);
        if (clears !== mine) return;   // vừa xóa danh sách: không cho file này hiện lại
        setFiles([...(state.file ? [state.file] : state.queue), info]);
      } catch (err) {   // file này hỏng thì vẫn nạp tiếp file sau
        showToast(f.name + ": " + err.message);
      }
    }
  }

  // Khóa nút trong lúc chạy, xong thì trả lại đúng trạng thái.
  async function busy(btn, label, work) {
    btn.disabled = true;
    btn.textContent = "⏳ Đang làm đẹp...";
    try {
      await work();
    } catch (err) {
      showToast(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = label;
      $("runPolishBtn").disabled = !state.file;
    }
  }

  function runOne() {
    const file = state.file;
    if (!file) return;
    busy($("runPolishBtn"), NUT_1_FILE, async () => {
      const res = await postJson("/api/polish", { file_id: file.file_id, dsp: readDsp() });
      if (state.file !== file) return;   // đã đổi file trong lúc chờ
      $("polishOutputMeta").textContent = `Bản đã làm đẹp (${res.duration_sec} giây${res.target_lufs ? ", " + res.target_lufs + " LUFS" : ""})`;
      $("polishFinalPlayer").src = res.audio_url;
      $("downloadPolishLink").href = res.audio_url;
      $("downloadPolishLink").download = file.filename.replace(/\.[^.]+$/, "") + "_lam_dep.wav";
      $("polishOutputBox").style.display = "block";
      $("polishFinalPlayer").play().catch(() => {});
    });
  }

  function runBatch() {
    const queue = state.queue;
    if (queue.length < 2) return;
    busy($("runBatchPolishBtn"), NUT_NHIEU_FILE, async () => {
      const res = await postJson("/api/polish-batch", { file_ids: queue.map((q) => q.file_id), dsp: readDsp() });
      if (state.queue !== queue) return;
      $("polishBatchResults").innerHTML = "";
      res.items.forEach((item) => {
        const row = document.createElement("div");
        row.className = "batch-item";
        row.innerHTML =
          `<span>✅ <strong>${escapeHtml(item.filename)}</strong> (${escapeHtml(item.duration_sec)} giây)</span>` +
          `<a class="btn btn-accent btn-xs" href="${escapeHtml(item.audio_url)}" download="${escapeHtml(item.filename)}">⬇️ Tải</a>`;
        initDownload(row.querySelector("a"));
        $("polishBatchResults").appendChild(row);
      });
      const zip = $("downloadBatchZipLink");
      zip.href = res.zip_url;
      zip.download = res.zip_filename;
      zip.style.display = "inline-flex";
      showToast(`Xong ${res.count} file`);
    });
  }

  function initPolish() {
    const drop = $("polishDropzone"), input = $("polishFileInput");
    drop.addEventListener("click", () => input.click());
    drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
    input.addEventListener("click", (e) => e.stopPropagation());
    input.addEventListener("change", function () {
      const files = Array.from(this.files);   // chép ra trước: xóa value thì danh sách gốc cũng rỗng
      this.value = "";
      addFiles(files);
    });
    drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("dragover"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("dragover"));
    drop.addEventListener("drop", function (e) {
      e.preventDefault();
      drop.classList.remove("dragover");
      addFiles(e.dataTransfer.files);
    });

    $("runPolishBtn").textContent = NUT_1_FILE;
    $("runBatchPolishBtn").textContent = NUT_NHIEU_FILE;
    $("runPolishBtn").addEventListener("click", runOne);
    $("runBatchPolishBtn").addEventListener("click", runBatch);
    $("clearPolishBatchBtn").addEventListener("click", clearAll);
    $("resetPolishBtn").addEventListener("click", () => writeDsp(MAC_DINH));
    ["pFormantRange", "pPitchRange", "pBassRange", "pPresenceRange", "pSpeedRange"].forEach((id) => {
      $(id).addEventListener("input", updateBadges);
    });
    initDownload($("downloadPolishLink"));
    initDownload($("downloadBatchZipLink"));
    writeDsp(MAC_DINH);
    render();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initTopbar();
    initPolish();
    checkHealth();
  });
})();
