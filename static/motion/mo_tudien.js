/* MotionDict — ô từ điển viết tắt trong «⚙ Cài giọng»: mỗi dòng "GPU = gi pi iu", dùng cho lần máy đọc sau. */
(function (global) {
  "use strict";

  const URL = "/api/abbreviations";

  // Chữ trong ô → {map, errors: số dòng sai}. Dòng trống và dòng bắt đầu bằng # thì bỏ qua.
  function parse(text) {
    const map = Object.create(null), errors = [];   // "__proto__ = …" cũng là 1 mục bình thường
    String(text || "").split(/\r?\n/).forEach((line, i) => {
      const t = line.trim(), eq = t.indexOf("=");
      if (!t || t[0] === "#") return;
      const key = eq > 0 ? t.slice(0, eq).trim() : "", val = eq > 0 ? t.slice(eq + 1).trim() : "";
      if (key && val) map[key] = val; else errors.push(i + 1);
    });
    return { map, errors };
  }

  function format(map) { return Object.keys(map || {}).map((k) => k + " = " + map[k]).join("\n"); }

  // Ghi phần vừa sửa (từ base thành mine) lên bản đang có trên máy chủ: từ thêm ở phòng giọng hay cửa sổ khác không mất.
  function merge(base, mine, server) {
    const out = Object.assign(Object.create(null), server);
    Object.keys(base).forEach((k) => { if (!(k in mine)) delete out[k]; });
    Object.keys(mine).forEach((k) => { if (mine[k] !== base[k]) out[k] = mine[k]; });
    return out;
  }

  async function call(body) {
    const res = await global.fetch(URL, body
      ? { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
      : { method: "GET" }).catch(global.MotionApi.offline);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "máy chủ báo lỗi " + res.status);
    return data.abbreviations;
  }

  function create($) {
    const box = $("moDict"), btn = $("moDictSave"), note = $("moDictNote");
    let saved = null, busy = false;   // saved: chữ đang có trên máy chủ, null = chưa tải được (không cho lưu đè)

    function lock() { box.disabled = saved === null; btn.disabled = saved === null || busy; }

    // Gọi mỗi lần mở ô cài. Đang sửa dở chưa lưu thì giữ nguyên chữ đang gõ.
    async function open() {
      if (saved !== null && box.value !== saved) return;
      saved = null;
      lock();
      note.textContent = "";
      try {
        saved = box.value = format(await call());
      } catch (err) {
        note.textContent = "Chưa tải được từ điển: " + err.message + " Đóng ô này rồi mở lại.";
      }
      lock();
    }

    async function save() {
      if (saved === null || busy) return;
      const text = box.value, { map, errors } = parse(text);
      if (errors.length) { note.textContent = "Chưa lưu. Dòng " + errors.join(", ") + " sai, cần viết: từ = cách đọc"; return; }
      busy = true;
      lock();
      try {
        const got = await call({ abbreviations: merge(parse(saved).map, map, await call()) });
        saved = format(got);
        if (box.value === text) box.value = saved;   // gõ tiếp trong lúc chờ thì không đè
        note.textContent = "Đã lưu " + Object.keys(got).length + " từ. Cảnh đã đọc rồi thì bấm 🔊 để đọc lại.";
      } catch (err) {
        note.textContent = "Lỗi: " + err.message;
      } finally {
        busy = false;
        lock();
      }
    }

    lock();
    btn.addEventListener("click", save);
    return { open };
  }

  global.MotionDict = { create, parse, format };
})(window);
