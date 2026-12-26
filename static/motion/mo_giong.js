/* MotionGiong — máy đọc bằng giọng của chính bạn (Google tính tiền thật, chỉ chạy khi bấm 🔊): ô cài key + mã giọng,
   ước giá, chia lô, đọc từng lô. Trạng thái dùng chung S do mo_page.js giữ; nạp tiếng/chia nhịp/lưu: mo_take.js. */
(function (global) {
  "use strict";

  const { MotionCore: Core, MotionAlign: Align, MotionApi: Api } = global;
  const CONFIG = "/api/motion/voice-config";
  // Giá đọc (đồng cho 1 phút tiếng), dòng mới nhất đứng đầu. Ngày đổi giá tính theo giờ máy.
  const GIA = [{ tu: new Date(2027, 0, 1), dong: 470 }, { tu: new Date(0), dong: 230 }];
  // LOT ký tự, LOT_CANH cảnh: trần của 1 lượt gộp. Lượt ngắn thì giọng ít đờ (nghe mù, 3 câu/lượt thắng).
  // Ký tự. LOT: lời của 1 lần gọi gộp nhiều cảnh. MAX: máy chủ nhận nhiều nhất, tính cả PAUSE cho thẻ nghỉ giữa 2 nhịp.
  // SAFE: lô gộp chừa chỗ cho số và chữ viết tắt đọc ra dài hơn; vẫn quá thì máy chủ báo 413 (chưa mua) và lô được chẻ đôi.
  const LOT = 200, LOT_CANH = 3, MAX = 750, PAUSE = 15, SAFE = 600;

  const words = (sc) => sc.beats.map((b) => Core.spokenText(b));
  const spoken = (sc) => words(sc).filter(Align.speaks);
  const length = (sc) => spoken(sc).join("").length;   // 0 = cảnh không có gì để đọc
  const sent = (sc) => length(sc) + PAUSE * (spoken(sc).length - 1);
  const vnd = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ".") + "đ";

  // Giá ước tính (làm tròn lên hàng chục đồng), theo tốc độ đọc mặc định: tốc độ của bạn không phải của máy.
  function cost(scenes, now) {
    if (!scenes.length) return 0;
    const when = now || new Date();
    const dong = Core.estimateTiming(scenes).total / 60 * GIA.find((g) => when >= g.tu).dong;
    return Math.ceil(dong / 10 - 1e-9) * 10;
  }

  // Cảnh liền nhau (số thứ tự trong at) gộp thành lô tối đa LOT ký tự và LOT_CANH cảnh → [{from, count, len, sent}].
  // Cảnh dài hơn đứng riêng. nhom (MotionGiong.lo, mỗi cảnh 1 {lo, kieu}): gộp theo số lượt `lo` thay cho 2 trần đó,
  // vẫn giữ SAFE; lô mang thêm lo, kieu.
  function batches(scenes, at, nhom) {
    const out = [];
    at.forEach((i) => {
      const len = length(scenes[i]), all = sent(scenes[i]) + PAUSE, last = out[out.length - 1];
      const vua = last && (nhom ? last.lo === nhom[i].lo : last.len + len <= LOT && last.count < LOT_CANH);
      if (vua && last.from + last.count === i && last.sent + all <= SAFE) { last.count++; last.len += len; last.sent += all; }
      else out.push({ from: i, count: 1, len, sent: all, ...(nhom && { lo: nhom[i].lo, kieu: nhom[i].kieu }) });
    });
    return out;
  }

  async function config(body) {
    const res = await global.fetch(CONFIG, body
      ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
      : { method: "GET" }).catch(Api.offline);
    const data = await res.json().catch(() => ({}));
    if (res.status === 404) throw new Error("máy chủ đang chạy bản cũ. Tắt đi rồi mở lại chay_voice_studio.bat.");
    // detail dạng danh sách (422) chép lại cả dữ liệu gửi đi: không hiện ra.
    if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "máy chủ báo lỗi " + res.status);
    return data;
  }

  // page: của mo_page.js; project: MotionProject; take: MotionTake
  function create(page, project, take) {
    const { $, S, setStatus, syncButtons, render } = page;
    const { exclusive, saveNow } = project;
    const dlg = $("moGiong"), key = $("moGiongKey"), voiceId = $("moGiongMa");
    const dict = global.MotionDict.create($);
    let buttons = [];   // nút thu và đọc của danh sách cảnh đang hiện

    // Cảnh chưa có giọng hoặc lời đã sửa. Cảnh trùng lời chỉ mua 1 lần: các cảnh sau dùng chung.
    function need() {
      const scenes = S.parsed.scenes, match = Align.matchSegments(scenes, S.segments), seen = new Set();
      return scenes.map((sc, i) => i).filter((i) => {
        const m = match[i], k = Align.sceneKey(scenes[i]);
        if (!length(scenes[i]) || (m && !m.stale) || seen.has(k)) return false;
        seen.add(k);
        return true;
      });
    }

    function sync() {
      const at = need(), label = "🔊 Đọc bằng giọng của tôi";
      $("moDocHet").textContent = at.length ? label + " (≈ " + vnd(cost(at.map((i) => S.parsed.scenes[i]))) + ")" : label;
      $("moDocHet").disabled = S.busy || S.exporting || !at.length;
      $("moGiongOpen").disabled = S.reading;
      buttons.forEach((b) => { b.disabled = S.reading || (S.exporting && b.className.includes("mo-doc")); });
    }

    // Phần MotionList.rows cần cho 1 lần vẽ lại danh sách cảnh.
    function listHooks() {
      buttons = [];
      return { read, price: (sc) => vnd(cost([sc])), keep: (b) => { buttons.push(b); return b; } };
    }

    // ---------- ô cài ----------
    function wipe() { key.value = voiceId.value = ""; }

    function show(cfg) {
      const has = (x) => (x ? "đã có" : "chưa có");
      $("moGiongNote").textContent = "Key trả phí: " + has(cfg.has_paid_key) + " · Mã giọng: " + has(cfg.has_my_voice);
    }

    function openBox(cfg) {
      wipe();
      show(cfg);
      dlg.showModal();
      dict.open();
    }

    let saving = false;
    async function save() {
      const body = {};
      if (key.value.trim()) body.gemini_paid_key = key.value.trim();
      if (voiceId.value.trim()) body.my_voice_id = voiceId.value.trim();
      if (saving) return;
      if (!Object.keys(body).length) { $("moGiongNote").textContent = "Chưa nhập gì. Ô để trống thì giữ nguyên cái đã lưu."; return; }
      saving = true;
      try {
        const cfg = await config(body);
        wipe();
        show(cfg);
        setStatus("Đã lưu cài giọng.");
      } catch (err) {
        $("moGiongNote").textContent = "Lỗi: " + err.message;
      } finally {
        saving = false;
      }
    }

    // ---------- đọc ----------
    // one: số thứ tự cảnh cần đọc (lại); không đưa thì đọc mọi cảnh đang thiếu.
    function read(one) {
      if (S.exporting) { setStatus("Đang xuất video, đợi xong rồi đọc."); return null; }
      return exclusive(async () => {
        S.reading = true;
        $("moScript").readOnly = true;   // lời gửi đi và lời để chia nhịp phải là một
        syncButtons();
        try {
          await run(one);
        } finally {
          S.reading = false;
          $("moScript").readOnly = false;
          syncButtons();
        }
      });
    }

    async function run(one) {
      const nhom = global.MotionGiong.lo;   // chụp ngay lúc bấm
      const cfg = await config();
      if (!cfg.has_paid_key || !cfg.has_my_voice) {
        openBox(cfg);
        setStatus("Cài key trả phí và mã giọng trước đã.");
        return;
      }
      render();   // chữ vừa gõ chưa kịp vẽ lại
      const scenes = S.parsed.scenes, at = one === undefined ? need() : [one].filter((i) => scenes[i] && length(scenes[i]));
      if (nhom && nhom.length !== scenes.length) throw new Error("bảng lượt đọc có " + nhom.length + " dòng, kịch bản có " + scenes.length + " cảnh.");
      if (!at.length) return;
      // Kiểm hết trước khi mua lô đầu.
      const long = at.find((i) => sent(scenes[i]) > MAX);
      if (long !== undefined) throw new Error("cảnh " + (long + 1) + " dài quá " + MAX + " ký tự (tính cả chỗ nghỉ). Bấm «✂ Tự chia cảnh» hoặc tách cảnh đó thành 2 rồi đọc lại.");
      if (!take.okToReplace()) return;
      await saveNow();   // cần mã dự án

      const list = batches(scenes, at, nhom);
      let done = 0, warn = "";
      for (let k = 0; k < list.length; k++) {
        const lot = list[k], part = scenes.slice(lot.from, lot.from + lot.count);
        let bought = false;
        try {
          setStatus("Đang đọc lô " + (k + 1) + "/" + list.length + "…");
          const got = await Api.call("POST", "/" + S.current.id + "/read",
            { scenes: part.map(words), ...(lot.kieu && lot.kieu !== "nen" && { kieu: lot.kieu }) });
          bought = true;
          S.history = [];   // máy chủ vừa dọn lượt thừa, như khi gửi bản thu
          S.pending = { take: got.take, from: lot.from, scenes: part };
          warn = (await take.useTake(S.pending)) || warn;
        } catch (err) {
          if (err.status === 413 && lot.count > 1) {   // máy chủ chặn trước khi mua: chẻ đôi, gửi lại
            const half = Math.ceil(lot.count / 2);
            list.splice(k--, 1, { ...lot, count: half }, { ...lot, from: lot.from + half, count: lot.count - half });
            continue;
          }
          throw new Error((err.status === 413 ? "cảnh " + (lot.from + 1) + ": " : "") + err.message
            + (done ? " · Đã đọc và lưu được " + done + "/" + at.length + " cảnh." : "")
            + (bought ? " · Tiếng đã mua vẫn còn: bấm «Thử lại, không tốn tiền»." : ""));
        }
        done += lot.count;
      }
      setStatus(warn ? "⚠ " + warn : "Đã đọc " + done + " cảnh. Bấm Phát để nghe.");
    }

    $("moDocHet").addEventListener("click", () => read());
    $("moGiongOpen").addEventListener("click", () => {
      if (S.reading) return null;
      return config().then(openBox, (err) => setStatus("Lỗi: " + err.message));
    });
    $("moGiongSave").addEventListener("click", save);
    $("moGiongClose").addEventListener("click", () => { wipe(); dlg.close(); });
    dlg.addEventListener("close", wipe);   // đóng bằng phím Esc cũng không để key nằm lại

    return { sync, listHooks };
  }

  // lo: lệnh làm tập đặt bảng lượt đọc vào đây; null = tự chia theo LOT, LOT_CANH.
  global.MotionGiong = { create, cost, batches, lo: null };
})(window);
