/* MotionExportUi — phần hiện của việc xuất: thanh tiến độ, nút hủy, link xem/tải video và phụ đề. */
(function (global) {
  "use strict";

  const { mmss } = global.MotionList;

  // $: lấy phần tử theo id · onStatus(chữ)
  function create($, onStatus) {
    let signal = null;

    // got: {url, name, srt_url, path} của video vừa xuất, hoặc của lần xuất gần nhất khi mở lại dự án
    function done(got) {
      $("moLink").href = $("moDownload").href = got.url;
      $("moDownload").download = got.name;
      $("moSrt").hidden = !got.srt_url;
      if (got.srt_url) { $("moSrt").href = got.srt_url; $("moSrt").download = got.name.replace(/mp4$/, "srt"); }
      $("moPath").textContent = got.path;
      $("moDone").hidden = false;
    }

    // job: tham số của MotionExport.run (chưa có onProgress, signal) → video vừa xuất, hỏng thì null
    async function run(job, note) {
      const began = performance.now();
      signal = { cancelled: false };
      $("moDone").hidden = true;
      $("moExporting").hidden = false;
      try {
        const got = await global.MotionExport.run({
          ...job, signal,
          onProgress: (p, text) => {
            $("moProgress").value = p;
            $("moExportNote").textContent = text + " " + Math.round(p * 100) + "%";
            $("moExportCancel").disabled = p > 0.9;   // máy chủ đang ghép: không dừng được nữa
          }
        });
        done(got);
        onStatus("Đã xuất video " + mmss(got.duration_sec) + " (mất " + mmss((performance.now() - began) / 1000) + ")" + note() + (got.warning ? " · ⚠ " + got.warning : ""));
        return got;
      } catch (err) {
        onStatus("Lỗi: " + err.message);
        return null;
      } finally {
        signal = null;
        $("moExporting").hidden = true;
      }
    }

    $("moExportCancel").addEventListener("click", () => { if (signal) signal.cancelled = true; });
    return { run, done };
  }

  global.MotionExportUi = { create };
})(window);
