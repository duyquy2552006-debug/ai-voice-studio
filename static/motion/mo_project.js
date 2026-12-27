/* MotionProject — dự án của trang video: danh sách, mở, lưu, tranh chấp 2 cửa sổ. Trạng thái dùng chung S do mo_page.js giữ. */
(function (global) {
  "use strict";

  const Scenes = global.MotionScenes;
  const { option } = global.MotionList;
  const api = global.MotionApi.call;

  // page: {$, S, player, assets, setStatus, isDirty, syncButtons, render}
  function create(page) {
    const { $, S, player, assets, setStatus, isDirty, syncButtons, render } = page;

    let shown = 0;       // tăng mỗi lần đổi sang dự án khác
    let waiting = null;  // Ctrl+S bấm lúc bận: thuộc dự án nào (số shown lúc bấm)

    async function refreshList() {
      const { projects, broken } = await api("GET", "");
      const opts = projects.map((p) => option(p.id, p.title || p.id));
      if (!S.current) opts.unshift(option("", "(dự án mới, chưa lưu)"));
      if (broken > 0) {   // chỉ để báo, không chọn được
        const note = option("broken", "⚠ " + broken + " dự án không đọc được");
        note.disabled = true;
        opts.push(note);
      }
      $("moProject").replaceChildren(...opts);
      $("moProject").value = S.current ? S.current.id : "";
      return projects;
    }

    function show(project) {
      shown++;
      S.current = project;
      S.segments = project ? project.segments : [];
      S.pending = null;
      S.history = [];
      assets.clear();
      $("moDone").hidden = true;
      $("moTitle").value = project ? project.title : "";
      $("moAspect").value = project ? project.aspect : "16:9";
      $("moTheme").value = project ? project.theme : "sang";
      $("moSubs").checked = !!project && !!project.subs;
      $("moScript").value = project ? project.script : "";
      clearTimeout(S.timer);
      S.savedNo = S.editNo;
      setStatus(project ? "Đã lưu" : "Chưa lưu");
      player.pause();
      render();
      player.still(Scenes.spotAtLine(S.model, 0));
      page.opened(project ? project.id : null);   // hiện lại video xuất gần nhất
    }

    // Mỗi lúc chỉ 1 thao tác với máy chủ: bấm Lưu 2 lần không tạo 2 dự án.
    async function exclusive(fn) {
      if (S.busy) return;
      S.busy = true;
      syncButtons();
      let failed = "";
      try {
        await fn();
      } catch (err) {
        failed = "Lỗi: " + err.message;
        setStatus(failed);
      } finally {
        S.busy = false;
        syncButtons();
        $("moProject").value = S.current ? S.current.id : "";
      }
      // Lưu bù lần Ctrl+S lúc bận. Đã đổi dự án thì bỏ: lần bấm đó không phải cho dự án này.
      const mine = waiting === shown;
      waiting = null;
      if (mine && isDirty()) save().then(() => { if (failed && !isDirty()) setStatus(failed); });   // "Đã lưu" không che lỗi của việc trước; lưu hỏng thì giữ lỗi lưu
    }

    // Gọi bên trong exclusive().
    async function saveNow() {
      clearTimeout(S.timer);
      render();
      const no = S.editNo;
      setStatus("Đang lưu…");
      const body = {
        title: Array.from($("moTitle").value.trim() || S.parsed.title || "Video mới").slice(0, 200).join(""),
        aspect: $("moAspect").value,
        theme: $("moTheme").value,
        subs: !!$("moSubs").checked,
        script: $("moScript").value,
        scenes: S.parsed.scenes,
        segments: S.segments,
        rev: S.current ? S.current.rev : null
      };
      const send = () => (S.current ? api("PUT", "/" + S.current.id, body) : api("POST", "", body));
      const { project } = await send().catch((err) => {
        if (err.status !== 409) throw err;
        if (!global.confirm(err.message + " Ghi đè bản đó bằng nội dung đang mở?")) {
          waiting = null;   // đã từ chối: lần Ctrl+S còn chờ không được hỏi lại
          throw err;
        }
        body.rev = null;
        return send();
      });
      S.current = project;
      S.savedNo = no;
      if (!$("moTitle").value.trim()) $("moTitle").value = project.title;
      setStatus(isDirty() ? "Có thay đổi chưa lưu" : "Đã lưu");
      await refreshList();
    }

    function save() { return exclusive(saveNow); }

    function okToLeave() {
      return (!isDirty() && !S.pending) || global.confirm(S.pending ? "Bỏ bản thu chưa gửi được?" : "Bỏ các thay đổi chưa lưu?");
    }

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
        const no = S.editNo;
        const { project } = await api("GET", "/" + id);
        if (S.editNo !== no) throw new Error("bạn vừa gõ tiếp nên chưa chuyển dự án. Hãy lưu rồi chọn lại.");
        show(project);
        await refreshList();
      });
    });
    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        if (e.repeat) return;   // giữ phím không phải bấm nhiều lần
        if (S.busy) waiting = shown;
        else save();
      }
    });

    // Mở trang: nạp dự án sửa gần nhất.
    function openLast() {
      return exclusive(async () => {
        const no = S.editNo;
        const projects = await refreshList();
        if (!projects.length) return;
        const { project } = await api("GET", "/" + projects[0].id);
        if (S.editNo !== no) return;   // người dùng đã gõ trong lúc chờ: không đè
        show(project);
        await refreshList();
      });
    }

    return { exclusive, saveNow, openLast };
  }

  global.MotionProject = { create };
})(window);
