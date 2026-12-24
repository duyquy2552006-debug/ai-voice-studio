/* Trang video kiến thức: chọn/tạo/lưu dự án, gõ kịch bản → danh sách cảnh + xem trước; thu giọng cho cả video hoặc từng cảnh. */
(function () {
  "use strict";

  const { MotionCore: Core, MotionDraw: Draw, MotionScenes: Scenes, MotionAlign: Align, MotionSubs: Subs, MotionAssets: Assets, MotionApi: Api } = window;
  const { el, option, mmss, rows } = window.MotionList;
  const api = Api.call;
  const $ = (id) => document.getElementById(id);

  let current = null;      // dự án đang mở (bản server trả về), null = chưa lưu lần nào
  let parsed = { title: "", scenes: [], warnings: [] };
  let model = null;        // bản dựng hình của parsed (MotionScenes.buildModel)
  let editNo = 0, savedNo = 0;   // tăng mỗi lần sửa; so trước/sau khi lưu để không báo "Đã lưu" nhầm
  let busy = false, recording = false, exporting = false, timer = 0;
  let segments = [];       // giọng đã thu của từng cảnh (MotionAlign)
  let soundKey = "[]";     // các đoạn tiếng đã đưa cho voice, để không nạp lại khi chỉ sửa chữ
  let soundReady = Promise.resolve();   // xong khi tiếng đã nạp: lúc đó mới biết chỗ lặng để đặt phụ đề
  let cues = [];           // phụ đề cả video (MotionSubs)
  let history = [];        // [{segments, take}] để hoàn tác: lượt thu gần nhất, rồi các lần kéo mốc sau nó
  let picsReady = Promise.resolve();    // xong khi mọi ảnh trong kịch bản đã nạp (hoặc máy chủ báo không có)
  let pending = null;      // bản thu chưa xử lý xong {body, ext, from, scenes}: giữ lại để gửi lại được
  const voice = window.MotionVoice.create((take) => Api.BASE + "/" + current.id + "/takes/" + take);
  const infoOf = (take) => { const i = voice.info(take); return i && i.sound; };   // chỗ lặng của lượt thu, để đặt phụ đề và hình đúng từ
  const assets = Assets.create((name) => Api.BASE + "/" + current.id + "/assets/" + name);
  const exportUi = window.MotionExportUi.create($, setStatus);
  const player = window.MotionPlayer.create({ canvas: $("moCanvas"), play: $("moPlay"), seek: $("moSeek"), clock: $("moClock"), onTime: (t) => timeline.at(t),
    onStuck: () => setStatus("Máy chưa phát được tiếng. Bấm Phát lại.") }, voice);
  const timeline = window.MotionTimeline.create({
    box: $("moTimeline"), scroll: $("moTlScroll"), wide: $("moTlWide"), canvas: $("moTlCanvas"), head: $("moTlHead"),
    zoomIn: $("moZoomIn"), zoomOut: $("moZoomOut")
  }, {
    info: (take) => voice.info(take),
    segments: () => segments,
    canEdit: () => !busy && !recording,
    onSeek: (t) => { if (!recording) player.seek(t); },
    onMove: moveMark,
    onCue: moveCue
  });
  const recorder = window.MotionRecord.create({
    box: $("moRec"), count: $("moRecCount"), prev: $("moRecPrev"), now: $("moRecNow"), next: $("moRecNext"),
    level: $("moRecLevel"), note: $("moRecNote"), stop: $("moRecStop"), cancel: $("moRecCancel")
  }, player);

  function setStatus(text) { $("moStatus").textContent = text; }
  function isDirty() { return editNo !== savedNo; }

  // Đang xuất vẫn viết tiếp và lưu được; chỉ khóa việc đổi dự án và thu giọng.
  function syncButtons() {
    const locked = busy || exporting;
    $("moSave").disabled = busy;
    ["moNew", "moProject", "moRetry", "moAddPic"].forEach((id) => { $(id).disabled = locked; });
    ["moRecord", "moImport", "moExport"].forEach((id) => { $(id).disabled = locked || !parsed.scenes.length; });
    $("moRetry").hidden = !pending;
    const last = history[history.length - 1];
    $("moUndo").hidden = !last;
    $("moUndo").disabled = busy;
    if (last) $("moUndo").textContent = last.take ? "↩ Bỏ lượt vừa thu" : "↩ Bỏ lần kéo mốc";
  }

  function render() {
    parsed = Core.parseScript($("moScript").value);
    const timing = Align.voiceTiming(parsed.scenes, segments, { rate: Api.readingRate() });
    cues = Subs.cuesOf(parsed.scenes, timing, infoOf, $("moAspect").value === "9:16");
    model = Scenes.buildModel(parsed.scenes, { aspect: $("moAspect").value, theme: $("moTheme").value, timing, subs: $("moSubs").checked ? cues : null, images: assets.images, infoOf });
    const voiced = timing.scenes.filter((s) => s.voice).length, n = parsed.scenes.length;
    $("moTotal").textContent = !n ? "" : n + " cảnh · " + (voiced === n ? "" : "ước tính ") + mmss(timing.total) + (voiced ? " · đã thu " + voiced + "/" + n : "");
    syncButtons();
    $("moWarnings").replaceChildren(...parsed.warnings.map((w) => el("div", "mo-warn", "Dòng " + w.line + ": " + w.msg)));

    const list = rows(parsed.scenes, timing, { play: (t) => { if (busy) return; player.seek(t); player.play(); }, record });
    if (!list.length) list.push(el("p", "mo-say", "Chưa có cảnh nào. Gõ kịch bản ở bên trái, hoặc bấm “Kịch bản mẫu”."));
    $("moScenes").replaceChildren(...list);
    timeline.set(timing, model.stage);
    player.setModel(model);
    if (current) {
      const pics = assets.sync(Assets.namesOf(parsed.scenes));
      picsReady = pics.ready;
      if (pics.fresh) picsReady.then(() => player.draw());
    }
    loadSound(Align.audioParts(timing));
  }

  function loadSound(parts) {
    const key = JSON.stringify(parts);
    if (key === soundKey) return;
    soundKey = key;
    player.lock(true);
    soundReady = voice.setParts(parts).then(() => {
      if (soundKey !== key) return;
      player.lock(recording);
      if (!recording) render();   // giờ mới có sóng âm và chỗ lặng
    }, (err) => {
      if (soundKey !== key) return;
      soundKey = "";   // lần vẽ sau thử nạp lại
      player.lock(recording);
      setStatus("Lỗi: " + err.message);
    });
  }

  // Đang dừng thì cho xem đúng cảnh của dòng con trỏ đang đứng, lúc chữ đã hiện xong.
  function showCursorScene() {
    if (player.isPlaying() || recording) return;
    const box = $("moScript");
    const line = box.value.slice(0, box.selectionStart).split("\n").length;
    player.still(Scenes.spotAtLine(model, line));
  }

  function remember(take) {
    history = take ? [] : history.slice(-49);   // máy chủ chỉ chắc chắn còn giữ giọng của lượt ngay trước
    history.push({ segments, take });
  }

  // Vừa kéo xong mốc ở giây t: hiện hình ở mốc đó, bấm phát thì nghe từ trước đó 1 giây.
  function moveMark(list, t) {
    remember(false);
    changeVoice(list);
    player.still({ at: t + 0.01, from: Math.max(0, t - 1) });
  }

  // Kéo nhãn hình của kho: ghi độ trễ vào thẻ trong kịch bản, {tiền} → {tiền +0,3}.
  function moveCue(cue, delay, t, look) {
    const text = window.MotionLib.retag($("moScript").value, cue.n, cue, delay);
    if (text === null) { render(); return; }
    window.MotionKho.write($("moScript"), text);
    clearTimeout(timer); changeVoice(segments);
    player.still({ at: look, from: Math.max(0, t - 1) });
  }

  function changeVoice(list) {
    segments = list;
    editNo++;
    setStatus("Có thay đổi chưa lưu");
    render();
  }

  function touch(toCursor) {
    editNo++;
    setStatus("Có thay đổi chưa lưu");
    clearTimeout(timer);
    timer = setTimeout(() => { if (recording) return; render(); if (toCursor) showCursorScene(); }, 200);
  }

  async function refreshList() {
    const { projects } = await api("GET", "");
    const opts = projects.map((p) => option(p.id, p.title || p.id));
    if (!current) opts.unshift(option("", "(dự án mới, chưa lưu)"));
    $("moProject").replaceChildren(...opts);
    $("moProject").value = current ? current.id : "";
    return projects;
  }

  function show(project) {
    current = project;
    segments = project ? project.segments : [];
    pending = null;
    history = [];
    assets.clear();
    $("moDone").hidden = true;
    $("moTitle").value = project ? project.title : "";
    $("moAspect").value = project ? project.aspect : "16:9";
    $("moTheme").value = project ? project.theme : "bang";
    $("moSubs").checked = !!project && !!project.subs;
    $("moScript").value = project ? project.script : "";
    clearTimeout(timer);
    savedNo = editNo;
    setStatus(project ? "Đã lưu" : "Chưa lưu");
    player.pause();
    render();
    player.still(Scenes.spotAtLine(model, 0));
  }

  // Mỗi lúc chỉ 1 thao tác với máy chủ: bấm Lưu 2 lần không tạo 2 dự án.
  async function exclusive(fn) {
    if (busy) return;
    busy = true;
    syncButtons();
    try {
      await fn();
    } catch (err) {
      setStatus("Lỗi: " + err.message);
    } finally {
      busy = false;
      syncButtons();
      $("moProject").value = current ? current.id : "";
    }
  }

  // Gọi bên trong exclusive().
  async function saveNow() {
    clearTimeout(timer);
    render();
    const no = editNo;
    setStatus("Đang lưu…");
    const body = {
      title: Array.from($("moTitle").value.trim() || parsed.title || "Video mới").slice(0, 200).join(""),
      aspect: $("moAspect").value,
      theme: $("moTheme").value,
      subs: !!$("moSubs").checked,
      script: $("moScript").value,
      scenes: parsed.scenes,
      segments,
      rev: current ? current.rev : null
    };
    const send = () => (current ? api("PUT", "/" + current.id, body) : api("POST", "", body));
    const { project } = await send().catch((err) => {
      if (err.status !== 409 || !window.confirm(err.message + " Ghi đè bản đó bằng nội dung đang mở?")) throw err;
      body.rev = null;
      return send();
    });
    current = project;
    savedNo = no;
    if (!$("moTitle").value.trim()) $("moTitle").value = project.title;
    setStatus(isDirty() ? "Có thay đổi chưa lưu" : "Đã lưu");
    await refreshList();
  }

  function save() { return exclusive(saveNow); }

  // Bản thu gửi hỏng chỉ còn trong bộ nhớ: phải hỏi trước khi bỏ.
  // Chưa xóa ngay: bản mới có rồi mới thay, lỡ bước sau hỏng thì bản cũ vẫn còn.
  function okToReplace() {
    return !pending || window.confirm("Bản thu trước chưa gửi được. Bỏ nó để dùng bản mới?");
  }

  // Thu count cảnh liền nhau, bắt đầu từ cảnh from: đọc một mạch theo video nháp.
  function record(from, count) {
    if (exporting) { setStatus("Đang xuất video, đợi xong rồi thu."); return null; }
    return exclusive(async () => {
      if (!okToReplace()) return;
      await saveNow();   // cần mã dự án để cất bản thu
      const scenes = parsed.scenes.slice(from, from + count);
      const timing = Core.estimateTiming(scenes, { rate: Api.readingRate() });
      const prompts = scenes.flatMap((sc, i) => sc.beats.map((b, j) => ({ t: timing.scenes[i].beats[j].start, text: Core.spokenText(b) })));
      if (timing.total > 15 * 60) throw new Error("đọc một mạch hơn 15 phút dễ hỏng cả bài. Hãy thu từng cảnh.");
      recording = true;
      $("moScript").readOnly = true;
      $("moVoiceBar").hidden = $("moTimeline").hidden = true;
      try {
        player.pause();
        player.lock(true);
        player.setModel(Scenes.buildModel(scenes, { aspect: $("moAspect").value, theme: $("moTheme").value, timing, images: assets.images }));
        player.seek(0);
        const wav = await recorder.capture(prompts);
        if (!wav) { setStatus("Đã bỏ lượt thu"); return; }
        pending = { body: wav.wav, ext: "wav", from, scenes };
      } finally {
        recording = false;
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
    const { body, ext, from, scenes } = pending;
    setStatus("Đang làm sạch giọng…");
    const { take } = await api("POST", "/" + current.id + "/take?ext=" + encodeURIComponent(ext), null, body);
    history = [];   // máy chủ vừa dọn lượt thừa: bản thu của lần hoàn tác cũ có thể không còn
    const sound = await voice.load(take);
    pending = null;
    render();
    const cut = Align.splitTake(sound.getChannelData(0), sound.sampleRate, scenes, take);
    remember(true);
    segments = Align.putSegments(parsed.scenes, segments, from, cut.segments);
    if (cut.syllables >= 30 && !cut.warn) Api.keepRate(cut.rate);
    editNo++;
    await saveNow();
    const at = model.timing.scenes[Math.min(from, parsed.scenes.length - 1)];
    if (at) player.seek(at.start);
    setStatus(cut.warn ? "⚠ " + cut.warn : "Đã lưu giọng. Bấm Phát để nghe.");
  }

  // Xuất đúng bản đang xem. Đang xuất vẫn sửa và lưu kịch bản được: chỗ sửa vào lần xuất sau.
  async function exportVideo() {
    let job = null;
    await exclusive(async () => {
      if ($("moCanvas").dataset.font !== "ok") throw new Error("font chữ chưa nạp xong. Đợi vài giây rồi thử lại.");
      await saveNow();
      await soundReady;   // chưa nạp xong tiếng thì phụ đề chưa đúng giờ
      if (!soundKey) throw new Error("chưa nạp được giọng đã thu nên phụ đề sẽ lệch. Thử xuất lại.");
      await picsReady;
      const silent = model.timing.scenes.filter((s) => !s.voice).length, lost = Assets.namesOf(parsed.scenes).filter((n) => !assets.images.has(n));
      const miss = (silent ? "Còn " + silent + " cảnh chưa thu giọng, video sẽ im lặng ở đó. " : "") + (lost.length ? "Chưa có ảnh: " + lost.join(", ") + ". " : "");
      if (miss && !window.confirm(miss + "Vẫn xuất?")) return;
      exporting = true;
      job = { id: current.id, title: $("moTitle").value, model, parts: Align.audioParts(model.timing), srt: Subs.toSrt(cues) };
    });
    if (!job) return;
    player.pause();
    await exportUi.run(job, () => (isDirty() ? " · còn thay đổi chưa lưu" : ""));
    exporting = false;
    syncButtons();
  }

  // Cất ảnh lên máy chủ rồi chèn dòng [ảnh] vào chỗ con trỏ (kịch bản đang nhắc tới ảnh đó rồi thì chỉ nạp lại).
  function addPicture(file) {
    return exclusive(async () => {
      if (!current) await saveNow();
      setStatus("Đang gửi ảnh…");
      const { name } = await api("POST", "/" + current.id + "/asset?name=" + encodeURIComponent(file.name), null, file);
      const used = Assets.namesOf(Core.parseScript($("moScript").value).scenes).includes(name);
      assets.forget(name);
      if (!used) { Assets.insertInto($("moScript"), name); editNo++; }
      render();
      showCursorScene();
      setStatus("Đã thêm ảnh " + name + (used ? "" : ". Viết chú thích sau dấu |"));
    });
  }

  function okToLeave() {
    return (!isDirty() && !pending) || window.confirm(pending ? "Bỏ bản thu chưa gửi được?" : "Bỏ các thay đổi chưa lưu?");
  }

  window.MotionKho.create($, {
    locked: () => $("moScript").readOnly, theme: () => $("moTheme").value, insertBlock: Assets.insertBlock,
    changed: (note, same) => { if (!same) touch(true); setStatus(note); }
  });
  $("moTheme").append(...Object.entries(Draw.THEMES).map(([id, th]) => option(id, th.label)));
  $("moTheme").value = "bang";
  $("moScript").addEventListener("input", () => touch(true));
  ["moTitle", "moAspect", "moTheme", "moSubs"].forEach((id) => $(id).addEventListener("input", () => touch(false)));
  $("moScript").addEventListener("click", showCursorScene);
  $("moSave").addEventListener("click", save);
  $("moNew").addEventListener("click", () => exclusive(async () => {
    if (!okToLeave()) return;
    show(null);
    await refreshList();
  }));
  $("moProject").addEventListener("change", () => {
    const id = $("moProject").value;
    exclusive(async () => {
      if (!id || !okToLeave()) return;
      const no = editNo;
      const { project } = await api("GET", "/" + id);
      if (editNo !== no) throw new Error("bạn vừa gõ tiếp nên chưa chuyển dự án. Hãy lưu rồi chọn lại.");
      show(project);
      await refreshList();
    });
  });
  function replaceScript(text, ask) {
    const box = $("moScript");
    if (box.readOnly || (box.value.trim() && !window.confirm(ask))) return false;
    box.value = text;
    box.selectionStart = box.selectionEnd = 0;   // cho xem cảnh đầu
    touch(true); return true;
  }
  $("moSample").addEventListener("click", () => replaceScript(Core.SAMPLE_SCRIPT, "Thay kịch bản đang có bằng kịch bản mẫu?"));
  window.MotionAi.create($, (text, sum) => replaceScript(text, "Kịch bản của AI có " + sum + ". Thay kịch bản đang có?"));
  $("moRecord").addEventListener("click", () => record(0, parsed.scenes.length));
  $("moUndo").addEventListener("click", () => { if (!busy && history.length) changeVoice(history.pop().segments); });
  $("moExport").addEventListener("click", exportVideo);
  $("moRetry").addEventListener("click", () => exclusive(sendTake));
  $("moImport").addEventListener("click", () => $("moFile").click());
  $("moAddPic").addEventListener("click", () => $("moPic").click());
  $("moPic").addEventListener("change", () => {
    const file = $("moPic").files[0];
    $("moPic").value = "";
    if (file) addPicture(file);
  });
  $("moFile").addEventListener("change", () => {
    const file = $("moFile").files[0];
    $("moFile").value = "";   // chọn lại đúng file đó vẫn nhận
    if (!file) return;
    exclusive(async () => {
      if (!okToReplace()) return;
      await saveNow();
      pending = { body: file, ext: file.name.split(".").pop(), from: 0, scenes: parsed.scenes };
      await sendTake();
    });
  });
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
      e.preventDefault();
      save();
    }
  });
  window.addEventListener("beforeunload", (e) => { if (isDirty() || pending || recording || exporting) e.preventDefault(); });

  // Font tới sau thì vẽ lại: chữ đo bằng font thay thế sẽ xuống dòng khác.
  Draw.loadFonts(document.fonts).then((ok) => {
    $("moCanvas").dataset.font = ok ? "ok" : "loi";
    player.draw();
  });

  // Mở trang: nạp dự án sửa gần nhất.
  render();
  exclusive(async () => {
    const no = editNo;
    const projects = await refreshList();
    if (!projects.length) return;
    const { project } = await api("GET", "/" + projects[0].id);
    if (editNo !== no) return;   // người dùng đã gõ trong lúc chờ: không đè
    show(project);
    await refreshList();
  });
})();
