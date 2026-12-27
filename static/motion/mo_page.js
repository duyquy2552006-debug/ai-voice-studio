/* Trang video kiến thức: gõ kịch bản → danh sách cảnh + xem trước, kéo mốc, thêm ảnh, xuất. Dự án/lưu: mo_project.js; thu giọng: mo_take.js; máy đọc: mo_giong.js. */
(function () {
  "use strict";

  const { MotionCore: Core, MotionDraw: Draw, MotionScenes: Scenes, MotionAlign: Align, MotionSubs: Subs, MotionAssets: Assets, MotionApi: Api } = window;
  const { el, option, mmss, rows } = window.MotionList;
  const api = Api.call;
  const $ = (id) => document.getElementById(id);

  // Trạng thái dùng chung với mo_project.js (dự án, lưu), mo_take.js (thu giọng), mo_giong.js (máy đọc). Chỉ 4 file này được sửa S.
  const S = {
    current: null,     // dự án đang mở (bản server trả về), null = chưa lưu lần nào
    parsed: { title: "", scenes: [], warnings: [] },
    model: null,       // bản dựng hình của parsed (MotionScenes.buildModel)
    editNo: 0, savedNo: 0,   // tăng mỗi lần sửa; so trước/sau khi lưu để không báo "Đã lưu" nhầm
    busy: false, recording: false, exporting: false, reading: false, timer: 0,
    segments: [],      // giọng đã thu của từng cảnh (MotionAlign)
    history: [],       // [{segments, take}] để hoàn tác: lượt thu gần nhất, rồi các lần kéo mốc sau nó
    pending: null      // bản thu chưa xử lý xong {body, ext, from, scenes}, tiếng đã mua thì có take thay body: giữ để thử lại
  };
  let soundKey = "[]";     // các đoạn tiếng đã đưa cho voice, để không nạp lại khi chỉ sửa chữ
  let soundReady = Promise.resolve();   // xong khi tiếng đã nạp: lúc đó mới biết chỗ lặng để đặt phụ đề
  let cues = [];           // phụ đề cả video (MotionSubs)
  let picsReady = Promise.resolve();    // xong khi mọi ảnh trong kịch bản đã nạp (hoặc máy chủ báo không có)
  const voice = window.MotionVoice.create((take) => Api.BASE + "/" + S.current.id + "/takes/" + take);
  const infoOf = (take) => { const i = voice.info(take); return i && i.sound; };   // chỗ lặng của lượt thu, để đặt phụ đề và hình đúng từ
  const assets = Assets.create((name) => Api.BASE + "/" + S.current.id + "/assets/" + name);
  const exportUi = window.MotionExportUi.create($, setStatus);
  const luat = window.MotionLuat.create($, {   // bảng «📋 Trước khi đăng» và cảnh báo chủ đề lúc viết
    isOpen: (id) => !!S.current && S.current.id === id, title: () => $("moTitle").value, total: () => S.model.timing.total
  });
  const review = window.MotionReview.create($, {
    mark: () => JSON.stringify([$("moScript").value, S.segments.map((s) => s && [s.take, s.in, s.out, s.beats || []])]),   // lời hoặc giọng đổi thì số giây của video cũ hết đúng
    script: () => $("moScript").value,
    isOpen: (id) => !!S.current && S.current.id === id,
    done: (v) => { exportUi.done(v); luat.show(S.current.id, v.name); }, setStatus,
    seek: (t) => {
      if (S.busy || S.recording) return;
      player.seek(t);
      $("moCanvas").scrollIntoView({ block: "center" });
    }
  });
  const player = window.MotionPlayer.create({ canvas: $("moCanvas"), play: $("moPlay"), seek: $("moSeek"), clock: $("moClock"), onTime: (t) => timeline.at(t),
    onStuck: () => setStatus("Máy chưa phát được tiếng. Bấm Phát lại."), onError: (text) => setStatus(text) }, voice);
  const timeline = window.MotionTimeline.create({
    box: $("moTimeline"), scroll: $("moTlScroll"), wide: $("moTlWide"), canvas: $("moTlCanvas"), head: $("moTlHead"),
    zoomIn: $("moZoomIn"), zoomOut: $("moZoomOut")
  }, {
    info: (take) => voice.info(take),
    segments: () => S.segments,
    canEdit: () => !S.busy && !S.recording,
    onSeek: (t) => { if (!S.recording) player.seek(t); },
    onMove: moveMark,
    onCue: moveCue
  });
  const recorder = window.MotionRecord.create({
    box: $("moRec"), count: $("moRecCount"), prev: $("moRecPrev"), now: $("moRecNow"), next: $("moRecNext"),
    level: $("moRecLevel"), note: $("moRecNote"), stop: $("moRecStop"), cancel: $("moRecCancel")
  }, player);
  const page = { $, S, player, assets, voice, recorder, setStatus, isDirty, syncButtons, render, remember, opened: review.reopen };
  const project = window.MotionProject.create(page), { exclusive, saveNow } = project;
  const take = window.MotionTake.create(page, project), { record } = take;
  const giong = window.MotionGiong.create(page, project, take);

  function setStatus(text) { $("moStatus").textContent = text; }
  function isDirty() { return S.editNo !== S.savedNo; }

  // Đang xuất vẫn viết tiếp và lưu được; chỉ khóa việc đổi dự án và thu giọng.
  function syncButtons() {
    const locked = S.busy || S.exporting;
    $("moSave").disabled = S.busy;
    ["moNew", "moProject", "moRetry", "moAddPic"].forEach((id) => { $(id).disabled = locked; });
    ["moRecord", "moImport", "moExport"].forEach((id) => { $(id).disabled = locked || !S.parsed.scenes.length; });
    $("moRetry").hidden = !S.pending;
    $("moRetry").textContent = S.pending && S.pending.take ? "Thử lại, không tốn tiền" : "Gửi lại bản thu vừa rồi";
    const last = S.history[S.history.length - 1];
    $("moUndo").hidden = !last;
    $("moUndo").disabled = S.busy;
    if (last) $("moUndo").textContent = last.take ? "↩ Bỏ lượt vừa thu" : "↩ Bỏ lần kéo mốc";
    giong.sync();
  }

  function render() {
    S.parsed = Core.parseScript($("moScript").value);
    const timing = Align.voiceTiming(S.parsed.scenes, S.segments, { rate: Api.readingRate() });
    cues = Subs.cuesOf(S.parsed.scenes, timing, infoOf, $("moAspect").value === "9:16");
    S.model = Scenes.buildModel(S.parsed.scenes, { aspect: $("moAspect").value, theme: $("moTheme").value, timing, subs: $("moSubs").checked ? cues : null, images: assets.images, infoOf });
    const voiced = timing.scenes.filter((s) => s.voice).length, n = S.parsed.scenes.length;
    $("moTotal").textContent = !n ? "" : n + " cảnh · " + (voiced === n ? "" : "ước tính ") + mmss(timing.total) + (voiced ? " · đã thu " + voiced + "/" + n : "");
    $("moWarnings").replaceChildren(...S.parsed.warnings.map((w) => el("div", "mo-warn", "Dòng " + w.line + ": " + w.msg)));

    luat.viet($("moScript").value);

    const list = rows(S.parsed.scenes, timing, { play: (t) => { if (S.busy) return; player.seek(t); player.play(); }, record, ...giong.listHooks() });
    if (!list.length) list.push(el("p", "mo-say", "Chưa có cảnh nào. Gõ kịch bản ở bên trái, hoặc bấm “Kịch bản mẫu”."));
    $("moScenes").replaceChildren(...list);
    syncButtons();   // sau khi vẽ danh sách: nút mới cũng phải khóa đúng
    timeline.set(timing, S.model.stage);
    player.setModel(S.model);
    if (S.current) {
      const pics = assets.sync(Assets.namesOf(S.parsed.scenes));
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
      player.lock(S.recording);
      if (!S.recording) render();   // giờ mới có sóng âm và chỗ lặng
    }, (err) => {
      if (soundKey !== key) return;
      soundKey = "";   // lần vẽ sau thử nạp lại
      player.lock(S.recording);
      setStatus("Lỗi: " + err.message);
    });
  }

  // Đang dừng thì cho xem đúng cảnh của dòng con trỏ đang đứng, lúc chữ đã hiện xong.
  function showCursorScene() {
    if (player.isPlaying() || S.recording) return;
    const box = $("moScript");
    const line = box.value.slice(0, box.selectionStart).split("\n").length;
    player.still(Scenes.spotAtLine(S.model, line));
  }

  function remember(take) {
    S.history = take ? [] : S.history.slice(-49);   // máy chủ chỉ chắc chắn còn giữ giọng của lượt ngay trước
    S.history.push({ segments: S.segments, take });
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
    clearTimeout(S.timer); changeVoice(S.segments);
    player.still({ at: look, from: Math.max(0, t - 1) });
  }

  function changeVoice(list) {
    S.segments = list;
    S.editNo++;
    setStatus("Có thay đổi chưa lưu");
    render();
  }

  function touch(toCursor) {
    S.editNo++;
    setStatus("Có thay đổi chưa lưu");
    clearTimeout(S.timer);
    S.timer = setTimeout(() => { if (S.recording) return; render(); if (toCursor) showCursorScene(); }, 200);
  }

  // Xuất đúng bản đang xem. Đang xuất vẫn sửa và lưu kịch bản được: chỗ sửa vào lần xuất sau.
  async function exportVideo() {
    let job = null, from = null;
    await exclusive(async () => {
      if ($("moCanvas").dataset.font !== "ok") throw new Error("font chữ chưa nạp xong. Đợi vài giây rồi thử lại.");
      await saveNow();
      await soundReady;   // chưa nạp xong tiếng thì phụ đề chưa đúng giờ
      if (!soundKey) throw new Error("chưa nạp được giọng đã thu nên phụ đề sẽ lệch. Thử xuất lại.");
      await picsReady;
      const silent = S.model.timing.scenes.filter((s) => !s.voice).length, lost = Assets.namesOf(S.parsed.scenes).filter((n) => !assets.images.has(n));
      const stale = S.model.timing.scenes.filter((s) => s.voice && s.voice.stale).length;
      const miss = (silent ? "Còn " + silent + " cảnh chưa thu giọng, video sẽ im lặng ở đó. " : "") +
        (stale ? "Có " + stale + " cảnh đã sửa lời sau khi thu, video sẽ phát giọng cũ. " : "") + (lost.length ? "Chưa có ảnh: " + lost.join(", ") + ". " : "");
      if (miss && !window.confirm(miss + "Vẫn xuất?")) return;
      S.exporting = true;
      from = review.now();
      job = { id: S.current.id, title: $("moTitle").value, model: S.model, parts: Align.audioParts(S.model.timing), srt: Subs.toSrt(cues), theme: $("moTheme").value, aspect: $("moAspect").value, ...from };
    });
    if (!job) return;
    player.pause();
    const video = await exportUi.run(job, () => (isDirty() ? " · còn thay đổi chưa lưu" : ""));
    if (video) review.offer({ id: job.id, name: video.name, ...from });
    if (video) luat.show(job.id, video.name);
    S.exporting = false;
    syncButtons();
  }

  // Cất ảnh lên máy chủ rồi chèn dòng [ảnh] vào chỗ con trỏ (kịch bản đang nhắc tới ảnh đó rồi thì chỉ nạp lại).
  function addPicture(file) {
    return exclusive(async () => {
      if (!S.current) await saveNow();
      setStatus("Đang gửi ảnh…");
      const { name } = await api("POST", "/" + S.current.id + "/asset?name=" + encodeURIComponent(file.name), null, file);
      const used = Assets.namesOf(Core.parseScript($("moScript").value).scenes).includes(name);
      assets.forget(name);
      if (!used) { Assets.insertInto($("moScript"), name); S.editNo++; }
      render();
      showCursorScene();
      setStatus("Đã thêm ảnh " + name + (used ? "" : ". Viết chú thích sau dấu |"));
    });
  }

  const scriptHooks = {
    locked: () => $("moScript").readOnly, theme: () => $("moTheme").value, insertBlock: Assets.insertBlock,
    voiced: () => S.model.timing.scenes.some((s) => s.voice),
    changed: (note, same) => { if (!same) touch(true); setStatus(note); }
  };
  window.MotionKho.create($, scriptHooks);
  window.MotionSplit.create($, scriptHooks);
  $("moTheme").append(...Object.entries(Draw.THEMES).map(([id, th]) => option(id, th.label)));
  $("moTheme").value = "sang";   // dự án mới; mở dự án cũ thì theo kiểu đã lưu
  $("moScript").addEventListener("input", () => touch(true));
  ["moTitle", "moAspect", "moTheme", "moSubs"].forEach((id) => $(id).addEventListener("input", () => touch(false)));
  $("moScript").addEventListener("click", showCursorScene);
  function replaceScript(text, ask) {
    const box = $("moScript");
    if (box.readOnly || (box.value.trim() && !window.confirm(ask))) return false;
    box.value = text;
    box.selectionStart = box.selectionEnd = 0;   // cho xem cảnh đầu
    touch(true); return true;
  }
  $("moSample").addEventListener("click", () => replaceScript(Core.SAMPLE_SCRIPT, "Thay kịch bản đang có bằng kịch bản mẫu?"));
  window.MotionAi.create($, (text, sum) => replaceScript(text, "Kịch bản của AI có " + sum + ". Thay kịch bản đang có?"));
  $("moUndo").addEventListener("click", () => { if (!S.busy && S.history.length) changeVoice(S.history.pop().segments); });
  $("moExport").addEventListener("click", exportVideo);
  $("moAddPic").addEventListener("click", () => $("moPic").click());
  $("moPic").addEventListener("change", () => {
    const file = $("moPic").files[0];
    $("moPic").value = "";
    if (file) addPicture(file);
  });
  window.addEventListener("beforeunload", (e) => { if (isDirty() || S.pending || S.recording || S.exporting || S.reading) e.preventDefault(); });

  // Font tới sau thì vẽ lại: chữ đo bằng font thay thế sẽ xuống dòng khác.
  Draw.loadFonts(document.fonts).then((ok) => {
    $("moCanvas").dataset.font = ok ? "ok" : "loi";
    player.draw();
  });

  render();
  project.openLast();
})();
