/* Trang video kiến thức: chọn/tạo/lưu dự án, gõ kịch bản → danh sách cảnh + xem trước; thu giọng cho cả video hoặc từng cảnh. */
(function () {
  "use strict";

  const Core = window.MotionCore;
  const Draw = window.MotionDraw;
  const Scenes = window.MotionScenes;
  const Align = window.MotionAlign;
  const Api = window.MotionApi;
  const api = Api.call;
  const $ = (id) => document.getElementById(id);

  let current = null;      // dự án đang mở (bản server trả về), null = chưa lưu lần nào
  let parsed = { title: "", scenes: [], warnings: [] };
  let model = null;        // bản dựng hình của parsed (MotionScenes.buildModel)
  let editNo = 0;          // tăng mỗi lần sửa; so trước/sau khi lưu để không báo "Đã lưu" nhầm
  let savedNo = 0;
  let busy = false;
  let recording = false;
  let timer = 0;
  let segments = [];       // giọng đã thu của từng cảnh (MotionAlign)
  let soundKey = "[]";     // các đoạn tiếng đã đưa cho voice, để không nạp lại khi chỉ sửa chữ
  let exporting = null;    // {cancelled} khi đang xuất video
  let pending = null;      // bản thu chưa xử lý xong {body, ext, from, scenes}: giữ lại để gửi lại được
  const voice = window.MotionVoice.create((take) => Api.BASE + "/" + current.id + "/takes/" + take);
  const player = window.MotionPlayer.create({ canvas: $("moCanvas"), play: $("moPlay"), seek: $("moSeek"), clock: $("moClock") }, voice);
  const recorder = window.MotionRecord.create({
    box: $("moRec"), count: $("moRecCount"), prev: $("moRecPrev"), now: $("moRecNow"), next: $("moRecNext"),
    level: $("moRecLevel"), note: $("moRecNote"), stop: $("moRecStop"), cancel: $("moRecCancel")
  }, player);

  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function mmss(sec) {
    const s = Math.round(sec);
    return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
  }

  function setStatus(text) { $("moStatus").textContent = text; }
  function isDirty() { return editNo !== savedNo; }

  // Đang xuất vẫn viết tiếp và lưu được; chỉ khóa việc đổi dự án và thu giọng.
  function syncButtons() {
    const locked = busy || !!exporting;
    $("moSave").disabled = busy;
    ["moNew", "moProject", "moRetry"].forEach((id) => { $(id).disabled = locked; });
    ["moRecord", "moImport", "moExport"].forEach((id) => { $(id).disabled = locked || !parsed.scenes.length; });
    $("moRetry").hidden = !pending;
  }

  function render() {
    parsed = Core.parseScript($("moScript").value);
    const timing = Align.voiceTiming(parsed.scenes, segments, { rate: Api.readingRate() });
    model = Scenes.buildModel(parsed.scenes, { aspect: $("moAspect").value, theme: $("moTheme").value, timing });
    const voiced = timing.scenes.filter((s) => s.voice).length, n = parsed.scenes.length;
    $("moTotal").textContent = !n ? "" : n + " cảnh · " + (voiced === n ? "" : "ước tính ") + mmss(timing.total) + (voiced ? " · đã thu " + voiced + "/" + n : "");
    syncButtons();
    $("moWarnings").replaceChildren(...parsed.warnings.map((w) => el("div", "mo-warn", "Dòng " + w.line + ": " + w.msg)));

    const list = parsed.scenes.map((sc, i) => {
      const t = timing.scenes[i];
      const label = Core.SCENE_TYPES.find((x) => x.id === sc.type).label;
      const box = el("div", "mo-scene");
      const head = el("button", "mo-scene-head");
      head.type = "button";
      head.title = "Phát từ cảnh này";
      head.addEventListener("click", () => { if (busy) return; player.seek(t.start); player.play(); });
      head.append(el("span", "", (i + 1) + ". " + label + (sc.title ? " · " + sc.title : "")),
        el("span", "mo-time", mmss(t.start) + "–" + mmss(t.start + t.dur)));
      box.append(head);
      sc.beats.forEach((b, j) => {
        const row = el("div", "mo-beat");
        const left = el("div", "", b.text);
        if (b.say) left.append(el("div", "mo-say", "Đọc: " + b.say));
        row.append(left, el("span", "mo-time", t.beats[j].dur.toFixed(1) + " giây"));
        box.append(row);
      });
      box.append(voiceRow(t.voice, i));
      return box;
    });
    if (!list.length) list.push(el("p", "mo-say", "Chưa có cảnh nào. Gõ kịch bản ở bên trái, hoặc bấm “Dùng kịch bản mẫu”."));
    $("moScenes").replaceChildren(...list);
    player.setModel(model);
    loadSound(Align.audioParts(timing));
  }

  function voiceRow(v, i) {
    const weak = v ? v.weak.map((k) => k + 1).join(", ") : "";
    const text = !v ? "Chưa thu giọng" : v.stale ? "⚠ Lời đã sửa sau khi thu" : weak ? "⚠ Nghe lại nhịp " + weak + ": máy chia chưa chắc" : "✓ Đã thu";
    const row = el("div", "mo-scene-voice" + (v && (v.stale || weak) ? " warn" : ""));
    const btn = el("button", "btn btn-sm", v ? "Thu lại" : "🎙 Thu cảnh này");
    btn.type = "button";
    btn.addEventListener("click", () => record(i, 1));
    row.append(el("span", "", text), btn);
    return row;
  }

  function loadSound(parts) {
    const key = JSON.stringify(parts);
    if (key === soundKey) return;
    soundKey = key;
    player.lock(true);
    voice.setParts(parts).catch((err) => {
      if (soundKey !== key) return;
      soundKey = "";   // lần vẽ sau thử nạp lại
      setStatus("Lỗi: " + err.message);
    }).then(() => { if (soundKey === key || !soundKey) player.lock(recording); });
  }

  // Đang dừng thì cho xem đúng cảnh của dòng con trỏ đang đứng, lúc chữ đã hiện xong.
  function showCursorScene() {
    if (player.isPlaying() || recording) return;
    const box = $("moScript");
    const line = box.value.slice(0, box.selectionStart).split("\n").length;
    player.still(Scenes.spotAtLine(model, line));
  }

  function touch(toCursor) {
    editNo++;
    setStatus("Có thay đổi chưa lưu");
    clearTimeout(timer);
    timer = setTimeout(() => { if (recording) return; render(); if (toCursor) showCursorScene(); }, 200);
  }

  async function refreshList() {
    const { projects } = await api("GET", "");
    const opts = projects.map((p) => {
      const o = el("option", "", p.title || p.id);
      o.value = p.id;
      return o;
    });
    if (!current) {
      const o = el("option", "", "(dự án mới, chưa lưu)");
      o.value = "";
      opts.unshift(o);
    }
    $("moProject").replaceChildren(...opts);
    $("moProject").value = current ? current.id : "";
    return projects;
  }

  function show(project) {
    current = project;
    segments = project ? project.segments : [];
    pending = null;
    $("moDone").hidden = true;
    $("moTitle").value = project ? project.title : "";
    $("moAspect").value = project ? project.aspect : "16:9";
    $("moTheme").value = project ? project.theme : "bang";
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
      $("moVoiceBar").hidden = true;
      try {
        player.pause();
        player.lock(true);
        player.setModel(Scenes.buildModel(scenes, { aspect: $("moAspect").value, theme: $("moTheme").value, timing }));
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
    const sound = await voice.load(take);
    pending = null;
    render();
    const cut = Align.splitTake(sound.getChannelData(0), sound.sampleRate, scenes, take);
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
      const silent = model.timing.scenes.filter((s) => !s.voice).length;
      if (silent && !window.confirm("Còn " + silent + " cảnh chưa thu giọng, video sẽ im lặng ở đó. Vẫn xuất?")) return;
      exporting = { cancelled: false };
      job = { id: current.id, title: $("moTitle").value, model, parts: Align.audioParts(model.timing), signal: exporting };
    });
    if (!job) return;
    const began = performance.now();
    player.pause();
    $("moDone").hidden = true;
    $("moExporting").hidden = false;
    try {
      const got = await window.MotionExport.run({
        ...job,
        onProgress: (p, text) => {
          $("moProgress").value = p;
          $("moExportNote").textContent = text + " " + Math.round(p * 100) + "%";
          $("moExportCancel").disabled = p > 0.9;   // máy chủ đang ghép: không dừng được nữa
        }
      });
      $("moLink").href = $("moDownload").href = got.url;
      $("moDownload").download = got.name;
      $("moPath").textContent = got.path;
      $("moDone").hidden = false;
      setStatus("Đã xuất video " + mmss(got.duration_sec) + " (mất " + mmss((performance.now() - began) / 1000) + ")" + (isDirty() ? " · còn thay đổi chưa lưu" : ""));
    } catch (err) {
      setStatus("Lỗi: " + err.message);
    } finally {
      exporting = null;
      $("moExporting").hidden = true;
      syncButtons();
    }
  }

  function okToLeave() {
    return (!isDirty() && !pending) || window.confirm(pending ? "Bỏ bản thu chưa gửi được?" : "Bỏ các thay đổi chưa lưu?");
  }

  $("moSyntax").append(...Core.SCENE_TYPES.map((t) => {
    const li = el("li", "", t.label + ": ");
    li.append(el("code", "", t.syntax));
    return li;
  }));
  $("moTheme").append(...Object.entries(Draw.THEMES).map(([id, th]) => {
    const o = el("option", "", th.label);
    o.value = id;
    return o;
  }));
  $("moTheme").value = "bang";
  $("moScript").addEventListener("input", () => touch(true));
  ["moTitle", "moAspect", "moTheme"].forEach((id) => $(id).addEventListener("input", () => touch(false)));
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
  $("moSample").addEventListener("click", () => {
    if ($("moScript").value.trim() && !window.confirm("Thay kịch bản đang có bằng kịch bản mẫu?")) return;
    $("moScript").value = Core.SAMPLE_SCRIPT;
    $("moScript").selectionStart = $("moScript").selectionEnd = 0;   // cho xem cảnh đầu
    touch(true);
  });
  $("moRecord").addEventListener("click", () => record(0, parsed.scenes.length));
  $("moExport").addEventListener("click", exportVideo);
  $("moExportCancel").addEventListener("click", () => { if (exporting) exporting.cancelled = true; });
  $("moRetry").addEventListener("click", () => exclusive(sendTake));
  $("moImport").addEventListener("click", () => $("moFile").click());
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
