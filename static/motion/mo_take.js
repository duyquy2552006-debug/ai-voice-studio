/* MotionTake — thu giọng của trang video: thu, nạp file, gửi máy chủ làm sạch, chia nhịp, gửi lại khi hỏng. Trạng thái dùng chung S do mo_page.js giữ. */
(function (global) {
  "use strict";

  const { MotionCore: Core, MotionScenes: Scenes, MotionAlign: Align, MotionApi: Api } = global;
  const api = Api.call;

  // page: {$, S, player, assets, voice, recorder, setStatus, render, remember}; project: MotionProject
  function create(page, project) {
    const { $, S, player, assets, voice, recorder, setStatus, render, remember } = page;
    const { exclusive, saveNow } = project;

    // Bản thu gửi hỏng chỉ còn trong bộ nhớ: phải hỏi trước khi bỏ.
    // Chưa xóa ngay: bản mới có rồi mới thay, lỡ bước sau hỏng thì bản cũ vẫn còn.
    function okToReplace() {
      return !S.pending || global.confirm("Bản thu trước chưa gửi được. Bỏ nó để dùng bản mới?");
    }

    // Thu count cảnh liền nhau, bắt đầu từ cảnh from: đọc một mạch theo video nháp.
    function record(from, count) {
      if (S.exporting) { setStatus("Đang xuất video, đợi xong rồi thu."); return null; }
      return exclusive(async () => {
        if (!okToReplace()) return;
        await saveNow();   // cần mã dự án để cất bản thu
        const scenes = S.parsed.scenes.slice(from, from + count);
        const timing = Core.estimateTiming(scenes, { rate: Api.readingRate() });
        const prompts = scenes.flatMap((sc, i) => sc.beats.map((b, j) => ({ t: timing.scenes[i].beats[j].start, text: Core.spokenText(b) })));
        if (timing.total > 15 * 60) throw new Error("đọc một mạch hơn 15 phút dễ hỏng cả bài. Hãy thu từng cảnh.");
        S.recording = true;
        $("moScript").readOnly = true;
        $("moVoiceBar").hidden = $("moTimeline").hidden = true;
        try {
          player.pause();
          player.lock(true);
          player.setModel(Scenes.buildModel(scenes, { aspect: $("moAspect").value, theme: $("moTheme").value, timing, images: assets.images }));
          player.seek(0);
          const wav = await recorder.capture(prompts);
          if (!wav) { setStatus("Đã bỏ lượt thu"); return; }
          S.pending = { body: wav.wav, ext: "wav", from, scenes };
        } finally {
          S.recording = false;
          $("moScript").readOnly = false;
          $("moVoiceBar").hidden = false;
          player.lock(false);
          render();
        }
        await sendTake();
      });
    }

    // Gửi bản thu đang giữ → máy chủ làm sạch → chia nhịp → lưu. Gửi hỏng thì bản thu vẫn còn để gửi lại.
    async function sendTake() {
      const { body, ext, from, scenes } = S.pending;
      setStatus("Đang làm sạch giọng…");
      const { take } = await api("POST", "/" + S.current.id + "/take?ext=" + encodeURIComponent(ext), null, body);
      S.history = [];   // máy chủ vừa dọn lượt thừa: bản thu của lần hoàn tác cũ có thể không còn
      const sound = await voice.load(take);
      S.pending = null;
      render();
      const cut = Align.splitTake(sound.getChannelData(0), sound.sampleRate, scenes, take);
      remember(true);
      S.segments = Align.putSegments(S.parsed.scenes, S.segments, from, cut.segments);
      if (cut.syllables >= 30 && !cut.warn) Api.keepRate(cut.rate);
      S.editNo++;
      await saveNow();
      const at = S.model.timing.scenes[Math.min(from, S.parsed.scenes.length - 1)];
      if (at) player.seek(at.start);
      setStatus(cut.warn ? "⚠ " + cut.warn : "Đã lưu giọng. Bấm Phát để nghe.");
    }

    $("moRecord").addEventListener("click", () => record(0, S.parsed.scenes.length));
    $("moRetry").addEventListener("click", () => exclusive(sendTake));
    $("moImport").addEventListener("click", () => $("moFile").click());
    $("moFile").addEventListener("change", () => {
      const file = $("moFile").files[0];
      $("moFile").value = "";   // chọn lại đúng file đó vẫn nhận
      if (!file) return;
      exclusive(async () => {
        if (!okToReplace()) return;
        await saveNow();
        S.pending = { body: file, ext: file.name.split(".").pop(), from: 0, scenes: S.parsed.scenes };
        await sendTake();
      });
    });

    return { record };
  }

  global.MotionTake = { create };
})(window);
