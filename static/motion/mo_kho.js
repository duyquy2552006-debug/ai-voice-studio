/* MotionKho — khung «🎨 Kho đồ họa»: xem hình, hiệu ứng, mẫu cảnh chạy thử rồi bấm để chèn vào kịch bản; và nút tự ghép hình. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Draw = global.MotionDraw;
  const Lib = global.MotionLib;
  const Pics = global.MotionPics;
  const { el } = global.MotionList;
  const SIZE = 84, WIDE = 256, TALL = 144;   // ô hình / ô mẫu cảnh (điểm ảnh)

  // Kịch bản nhỏ để chạy thử và để chèn cho từng loại cảnh. Loại không có ở đây thì chỉ xem cách gõ trong phần hướng dẫn.
  const SCENES = {
    pic: "[hình] bóng đèn | Ý chính của bạn",
    timeline: "[dòng thời gian] {nhà máy} 1760 | Máy hơi nước -> {tia sét} 1870 | Điện -> {rô bốt} 2010 | AI",
    cycle: "[vòng lặp] {sách} Học -> {câu hỏi} Tự kiểm tra -> {lặp lại} Ôn lại",
    pyramid: "[kim tự tháp] {giường} Ngủ đủ -> {bữa ăn} Ăn đúng -> {tập luyện} Tập đều",
    diagram: "[sơ đồ] {sách} Học -> {não} Nhớ -> {cúp} Làm được",
    stat: "[số] 75% | người dùng điện thoại mỗi ngày",
    compare: "[so sánh] Cách cũ | Cách mới\n- Đọc lại | Tự kiểm tra",
    chart: "[biểu đồ] Đọc 10% | Nghe 20% | Dạy lại 90%",
    bullets: "- {đồng hồ} Ý thứ nhất\n- {mục tiêu} Ý thứ hai",
    quote: "> Câu nói đáng nhớ",
    kinetic: "**Câu chốt ngắn**"
  };
  const FX_DEMO = "- Nội dung\nĐọc {fx} tới đây thì hiện.";

  // ---------- sửa kịch bản (hàm thuần) ----------
  // Chèn thẻ {tên} trước từ con trỏ đang đứng, tránh các chỗ làm hỏng cảnh: giữa từ, giữa thẻ khác, trước ký hiệu đầu dòng,
  // tên của [hình]/[ảnh], dòng [dòng thời gian] để trống. → {text, cursor}; trong khối code thì null.
  function insertTag(text, cursor, name) {
    let at = Math.min(cursor, text.length);
    if (text.slice(0, at).split("\n").reduce((open, s, k, all) => (k < all.length - 1 && Core.isFence(s) ? !open : open), false)) return null;
    let from = at ? text.lastIndexOf("\n", at - 1) + 1 : 0, line = text.slice(from).split("\n")[0];
    if (/^\s*```/.test(line)) return null;
    const own = /^\s*\[([^\]]+)\]([^|]*)(\|?)/.exec(line), key = own ? Core.stripMarks(own[1]).replace(/\s+/g, " ").trim() : "";
    const head = (Core.SCENE_TYPES.find((t) => t.tag === key) || {}).tagHead;
    let mark = /^\s*(?:#{1,2}\s+|[-*•]\s+|>\s*|\[[^\]]+\]\s*|\*\*)?/.exec(line)[0].length;
    if (head === "pic" || head === "file") {   // trước dấu | là tên hình: chỉ được chèn vào chú thích
      if (!own[3]) { text = text.slice(0, from + line.length) + " | " + (head === "pic" ? own[2].trim() : "") + text.slice(from + line.length); at = from + line.length + 3; }
      mark = own[0].length + (own[3] ? 0 : 3);
      if (own[3] && line[mark] === " ") mark++;
    } else if (head === "rows" && !own[2].trim() && !own[3]) {
      // Các mục viết ở dòng dưới: hình đi vào mục đầu tiên.
      const row = /^[^\n]*\n(?:\s*\n)*(\s*[-*•]\s+)/.exec(text.slice(from));
      if (!row) return null;
      from = at = from + row[0].length;
      line = text.slice(from).split("\n")[0];
      mark = 0;
    }
    const low = from + mark;
    for (at = Math.max(at, low); at > low;) {
      const open = text.lastIndexOf("{", at - 1), close = text.indexOf("}", open);
      if (open >= low && close >= at - 1) { at = open; continue; }   // đứng trong hoặc sát sau 1 thẻ: ra trước cả thẻ
      if (/\S/.test(text[at - 1]) && /\S/.test(text[at] || " ")) at--; else break;
    }
    const lead = at > low && /\S/.test(text[at - 1]) ? " " : "", tail = /^\s*$/.test(text.slice(at).split("\n")[0]) ? "" : " ";
    const put = lead + "{" + name + "}" + tail;
    return { text: text.slice(0, at) + put + text.slice(at).replace(/^ (?=\S)/, tail ? "" : " "), cursor: at + put.length };
  }

  // Ghi chữ mới vào ô kịch bản, chỉ thay đoạn khác nhau và qua lệnh gõ của trình duyệt, để Ctrl+Z vẫn hoàn tác được.
  function write(box, text, cursor) {
    const old = box.value;
    if (old !== text) {
      let a = 0, b = 0;
      const most = Math.min(old.length, text.length);
      while (a < most && old[a] === text[a]) a++;
      while (b < most - a && old[old.length - 1 - b] === text[text.length - 1 - b]) b++;
      const part = text.slice(a, text.length - b);
      let ok = false;
      if (box.setSelectionRange && global.document.execCommand) {
        box.focus({ preventScroll: true });
        box.setSelectionRange(a, old.length - b);
        ok = part ? global.document.execCommand("insertText", false, part) : global.document.execCommand("delete");
      }
      if (!ok || box.value !== text) box.value = text;
    }
    if (cursor !== undefined) box.selectionStart = box.selectionEnd = cursor;
  }

  // ---------- khung kho ----------
  /* hooks: {locked() → đang thu giọng, theme() → tên nền, insertBlock(text, cursor, block), changed(thông báo)} */
  function create($, hooks) {
    const box = $("moScript"), dlg = $("moKho");
    let tiles = [], raf = 0, opened = 0;

    function put(next, note) {
      dlg.close();
      if (hooks.locked()) return;
      if (!next) { hooks.changed("Chưa chèn được ở đây (khối code hoặc danh sách trống). Đặt con trỏ vào một dòng chữ rồi chọn lại.", true); return; }
      write(box, next.text, next.cursor);
      hooks.changed(note);
    }
    const addTag = (name) => put(insertTag(box.value, box.selectionStart, name), "Đã chèn {" + name + "}. Hình hiện khi đọc tới từ ngay sau nó.");
    const addScene = (block, label) => put(hooks.insertBlock(box.value, box.selectionStart, block), "Đã chèn mẫu " + label + ". Sửa chữ thành nội dung của bạn.");

    function tile(label, w, h, words, paint, still, onPick) {
      const b = el("button", "mo-kho-o"), c = el("canvas"), dpr = Math.min(2, global.devicePixelRatio || 1);
      b.type = "button";
      c.width = w * dpr;
      c.height = h * dpr;
      c.style.width = w + "px";
      c.style.height = h + "px";
      b.append(c, el("span", "", label));
      b.addEventListener("click", onPick);
      const it = { b, words: Core.stripMarks([label, ...words].join(" ")), still, since: null, done: false };
      it.draw = (t) => {
        const ctx = c.getContext("2d");
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, w, h);
        ctx.save();
        paint(ctx, t);
        ctx.restore();
      };
      const play = () => { it.since = performance.now(); it.done = false; };
      ["pointerenter", "focus"].forEach((n) => b.addEventListener(n, play));
      ["pointerleave", "blur"].forEach((n) => b.addEventListener(n, () => { it.since = null; }));
      tiles.push(it);
      return b;
    }

    function sceneTile(label, src, words, onPick) {
      const model = global.MotionScenes.buildModel(Core.parseScript(src).scenes, { theme: hooks.theme() }), long = model.timing.total;
      const fx = model.stage[0] && model.stage[0].fx[0], still = fx ? fx.start + (fx.fx === "tia" ? 0.3 : 0.9) : long - 0.05;   // đứng yên ở lúc thấy rõ hiệu ứng
      return tile(label, WIDE, TALL, words, (ctx, t) => {
        ctx.scale(WIDE / model.frame.W, TALL / model.frame.H);
        ctx.beginPath();
        ctx.rect(0, 0, model.frame.W, model.frame.H);
        ctx.clip();
        global.MotionScenes.renderFrame(ctx, model, t % (long + 0.8));
      }, still, onPick);
    }

    function build() {
      const th = Draw.themeOf(hooks.theme()), parts = [];
      const group = (label, note, kids) => { const s = el("section", "mo-kho-nhom"), g = el("div", "mo-kho-luoi"); g.append(...kids); s.append(el("h3", "", label), ...(note ? [el("p", "mo-say", note)] : []), g); parts.push(s); };
      tiles = [];
      group("Hiệu ứng nhấn", "Chèn trước từ nào thì hiệu ứng chạy khi đọc tới từ đó.", Lib.EFFECTS.map((e) =>
        sceneTile(e.name, FX_DEMO.replace("fx", e.name), [e.note, ...e.also], () => addTag(e.name))));
      Lib.GROUPS.forEach((g) => group(g.label, "", g.pics.map((p) =>
        tile(p.name, SIZE, SIZE, p.words, (ctx, t) => {
          ctx.fillStyle = th.bg;
          ctx.fillRect(0, 0, SIZE, SIZE);
          Pics.draw(ctx, p.icon, SIZE / 2, SIZE / 2, SIZE, t, th);
        }, Pics.DRAWN + 0.4, () => addTag(p.name)))));
      group("Mẫu cảnh", "Bấm để chèn cả cảnh vào dưới dòng đang gõ.", Object.entries(SCENES).map(([id, src]) => {
        const type = Core.SCENE_TYPES.find((t) => t.id === id);
        return sceneTile(type.label, src, [type.syntax], () => addScene(src, "«" + type.label + "»"));
      }));
      $("moKhoList").replaceChildren(...parts);
    }

    // Mỗi ô tự vẽ 1 lần khi hiện ra rồi đứng yên; rê chuột vào thì chạy lặp lại. Chỉ vẽ ô đang nhìn thấy.
    function loop(now) {
      if (!dlg.open) { raf = 0; return; }
      raf = global.requestAnimationFrame(loop);
      const view = $("moKhoList").getBoundingClientRect();
      for (const it of tiles) {
        if (it.done && it.since === null) continue;
        const r = it.b.getBoundingClientRect();
        if (!r.height || r.bottom < view.top || r.top > view.bottom) continue;
        if (it.since !== null) { it.draw((now - it.since) / 1000); it.done = false; continue; }
        if (it.first === undefined) it.first = now;
        const t = Math.min(it.still, (now - it.first) / 1000 * Math.max(1, it.still / 1.6));   // cảnh dài thì chiếu nhanh
        it.draw(t);
        it.done = t >= it.still;
      }
    }

    function filter() {
      const q = Core.stripMarks($("moKhoFind").value).trim();
      let n = 0;
      tiles.forEach((it) => { const ok = it.words.includes(q); it.b.hidden = !ok; if (ok) n++; });
      for (const s of $("moKhoList").children) s.hidden = !s.querySelector(".mo-kho-o:not([hidden])");
      $("moKhoNote").textContent = n ? "" : "Chưa có hình nào khớp. Thử từ khác, ví dụ: học, tiền, ngủ.";
    }

    $("moKhoOpen").addEventListener("click", () => {
      if (hooks.locked()) return;
      if (opened !== hooks.theme()) { build(); opened = hooks.theme(); }   // đổi nền thì dựng lại cho đúng màu
      $("moKhoFind").value = "";
      filter();
      dlg.showModal();
      if (!raf) raf = global.requestAnimationFrame(loop);
    });
    $("moKhoFind").addEventListener("input", filter);
    $("moKhoClose").addEventListener("click", () => dlg.close());
    dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });   // bấm ra ngoài khung

    $("moAuto").addEventListener("click", () => {
      if (hooks.locked()) return;
      const { text, added } = Lib.autoPlace(box.value);
      if (added) write(box, text, Math.min(box.selectionStart, text.length));
      hooks.changed(added ? "Đã tự ghép " + added + " hình. Không ưng thì bấm Ctrl+Z trong ô kịch bản." : "Chưa thấy từ nào khớp với kho, hoặc cảnh nào cũng đã có hình.", !added);
    });

    $("moSyntax").append(...Core.SCENE_TYPES.map((t) => {
      const li = el("li", "", t.label + ": ");
      li.append(el("code", "", t.syntax));
      return li;
    }));
  }

  global.MotionKho = { SCENES, insertTag, write, create };
})(window);
