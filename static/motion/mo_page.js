/* Trang video kiến thức: chọn/tạo/lưu dự án, gõ kịch bản → danh sách cảnh + giờ ước tính. */
(function () {
  "use strict";

  const Core = window.MotionCore;
  const API = "/api/motion/projects";
  const $ = (id) => document.getElementById(id);

  let current = null;      // dự án đang mở (bản server trả về), null = chưa lưu lần nào
  let parsed = { title: "", scenes: [], warnings: [] };
  let editNo = 0;          // tăng mỗi lần sửa; so trước/sau khi lưu để không báo "Đã lưu" nhầm
  let savedNo = 0;
  let busy = false;
  let timer = 0;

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

  async function api(method, path, body) {
    const res = await fetch(API + path, {
      method,
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined
    });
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

  function render() {
    parsed = Core.parseScript($("moScript").value);
    const timing = Core.estimateTiming(parsed.scenes);
    $("moTotal").textContent = parsed.scenes.length
      ? parsed.scenes.length + " cảnh · ước tính " + mmss(timing.total) : "";
    $("moWarnings").replaceChildren(...parsed.warnings.map((w) => el("div", "mo-warn", "Dòng " + w.line + ": " + w.msg)));

    const list = parsed.scenes.map((sc, i) => {
      const t = timing.scenes[i];
      const label = Core.SCENE_TYPES.find((x) => x.id === sc.type).label;
      const box = el("div", "mo-scene");
      const head = el("div", "mo-scene-head");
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
      return box;
    });
    if (!list.length) list.push(el("p", "mo-say", "Chưa có cảnh nào. Gõ kịch bản ở bên trái, hoặc bấm “Dùng kịch bản mẫu”."));
    $("moScenes").replaceChildren(...list);
  }

  function touch() {
    editNo++;
    setStatus("Có thay đổi chưa lưu");
    clearTimeout(timer);
    timer = setTimeout(render, 200);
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
    $("moTitle").value = project ? project.title : "";
    $("moAspect").value = project ? project.aspect : "16:9";
    $("moScript").value = project ? project.script : "";
    clearTimeout(timer);
    savedNo = editNo;
    setStatus(project ? "Đã lưu" : "Chưa lưu");
    render();
  }

  // Mỗi lúc chỉ 1 thao tác với máy chủ: bấm Lưu 2 lần không tạo 2 dự án.
  async function exclusive(fn) {
    if (busy) return;
    busy = true;
    const controls = ["moSave", "moNew", "moProject"].map($);
    controls.forEach((c) => { c.disabled = true; });
    try {
      await fn();
    } catch (err) {
      setStatus("Lỗi: " + err.message);
    } finally {
      busy = false;
      controls.forEach((c) => { c.disabled = false; });
      $("moProject").value = current ? current.id : "";
    }
  }

  function save() {
    return exclusive(async () => {
      clearTimeout(timer);
      render();
      const no = editNo;
      setStatus("Đang lưu…");
      const body = {
        title: Array.from($("moTitle").value.trim() || parsed.title || "Video mới").slice(0, 200).join(""),
        aspect: $("moAspect").value,
        script: $("moScript").value,
        scenes: parsed.scenes,
        segments: current ? current.segments : [],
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
    });
  }

  function okToLeave() {
    return !isDirty() || window.confirm("Bỏ các thay đổi chưa lưu?");
  }

  $("moSyntax").append(...Core.SCENE_TYPES.map((t) => {
    const li = el("li", "", t.label + ": ");
    li.append(el("code", "", t.syntax));
    return li;
  }));
  ["moScript", "moTitle", "moAspect"].forEach((id) => $(id).addEventListener("input", touch));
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
    touch();
  });
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
      e.preventDefault();
      save();
    }
  });
  window.addEventListener("beforeunload", (e) => { if (isDirty()) e.preventDefault(); });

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
