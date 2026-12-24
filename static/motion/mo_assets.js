/* MotionAssets — ảnh của dự án: nạp sẵn vào bộ nhớ để khung xem trước và bản xuất vẽ được ngay. */
(function (global) {
  "use strict";

  const MAX_SIDE = 2560;   // ảnh to hơn khung video thì thu nhỏ 1 lần, khỏi thu lại ở từng khung hình

  // url(tên) → địa chỉ ảnh của dự án đang mở
  function create(url) {
    const images = new Map();   // tên → {img, w, h}: thứ MotionScenes cần
    const asked = new Map();    // tên → lời hứa đang/đã tải (kể cả ảnh không có)
    let turn = 0;               // đổi dự án thì ảnh đang tải dở của dự án cũ phải bỏ

    async function load(name, mine) {
      const res = await fetch(url(name)).catch(() => null);
      if (!res && mine === turn) asked.delete(name);   // mất kết nối: lần vẽ sau thử lại
      if (!res || !res.ok) return;
      try {
        let img = await createImageBitmap(await res.blob());
        const k = MAX_SIDE / Math.max(img.width, img.height), nho = (n) => Math.max(1, Math.round(n * k));
        if (k < 1) img = await createImageBitmap(img, { resizeWidth: nho(img.width), resizeHeight: nho(img.height), resizeQuality: "high" });
        if (mine === turn) images.set(name, { img, w: img.width, h: img.height });
      } catch (err) { /* ảnh hỏng: coi như chưa có, khung hình báo thiếu */ }
    }

    // Tải các ảnh chưa có. → {fresh: có ảnh mới phải chờ, ready: xong khi mọi ảnh tải xong hoặc báo không có}
    function sync(all) {
      const names = all.filter((n) => /\.(png|jpg|webp)$/.test(n));   // đang gõ dở tên thì chưa hỏi máy chủ
      const fresh = names.filter((n) => !asked.has(n));
      fresh.forEach((n) => asked.set(n, load(n, turn)));
      return { fresh: fresh.length > 0, ready: Promise.all(names.map((n) => asked.get(n))) };
    }

    function forget(name) { asked.delete(name); images.delete(name); }
    function clear() { turn++; asked.clear(); images.clear(); }

    return { images, sync, forget, clear };
  }

  // Tên các ảnh kịch bản đang dùng, không trùng.
  function namesOf(scenes) {
    return [...new Set(scenes.flatMap((s) => s.beats.filter((b) => b.kind === "image").map((b) => b.file)))];
  }

  // Dấu vân tay các nhịp, bỏ qua các dòng [từ, tới): để biết chèn thêm có làm đổi cảnh cũ không.
  function printOf(scenes, from, to) {
    return scenes.flatMap((s) => s.beats.filter((b) => b.line < from || b.line >= to)
      .map((b) => [b.kind === "title" || b.kind === "heading" ? "" : s.type, b.text, b.say].join("|"))).join("\n");
  }

  // Chèn 1 cảnh (1 hoặc nhiều dòng) sau cảnh con trỏ đang đứng; inside: chèn ngay dưới dòng con trỏ và lời đọc của nó. → {text, cursor}
  // Chèn xong đọc lại: cảnh cũ bị đổi (bảng so sánh "nuốt" các dòng '-' bên dưới…) hoặc cảnh mới sai loại thì lùi xuống sau cảnh kế.
  function insertBlock(text, cursor, block, inside) {
    const { parseScript, SCENE_TYPES } = global.MotionCore, lines = text.split("\n"), rows = block.split("\n").length;
    const { scenes } = parseScript(text), old = printOf(scenes, 0, 0), type = parseScript(block).scenes[0].type;
    let at = text.slice(0, cursor).split("\n").length;
    // Con trỏ ở giữa khối code: ra khỏi khối. Ở cảnh có các dòng '-' riêng (ảnh, bảng so sánh, dòng thời gian…): xuống dưới các dòng đó.
    let open = false;
    const flip = (s) => { if (open ? s.trim() === "```" : /^```[\w+#.-]*$/.test(s.trim())) open = !open; };
    lines.slice(0, at).forEach(flip);
    while (open && at < lines.length) flip(lines[at++]);
    const endOf = (no) => {   // dòng cuối có chữ của cảnh thứ no (đếm từ 1)
      let end = no < scenes.length ? scenes[no].line - 1 : lines.length;
      while (end > 1 && !lines[end - 1].trim()) end--;
      return end;
    };
    const no = scenes.filter((s) => s.line <= at).length;
    if (no && (!inside || SCENE_TYPES.find((t) => t.id === scenes[no - 1].type).cont)) at = Math.max(at, endOf(no));
    while (at < lines.length && lines[at - 1].trim() && /^[^\s#>`|[*•-]/.test(lines[at].trim())) at++;

    const put = (row, body) => {
      const out = lines.slice(), blank = !out[row - 1].trim(), n = body.split("\n").length, first = blank ? row : row + 1;
      out.splice(blank ? row - 1 : row, blank ? 1 : 0, body);
      const now = parseScript(out.join("\n")).scenes, mine = now.filter((s) => s.beats.some((b) => b.line >= first + n - rows && b.line < first + n));
      return {
        ok: printOf(now, first, first + n) === old && mine.length > 0 && mine.every((s) => s.type === type),
        text: out.join("\n"), cursor: out.join("\n").split("\n").slice(0, first + n - 1).join("\n").length
      };
    };
    const spots = [at];
    for (let k = Math.max(1, no); k <= scenes.length; k++) if (endOf(k) > at) spots.push(endOf(k));
    let got = null;
    for (const row of spots) { got = put(row, block); if (got.ok) break; }
    for (const row of got.ok ? [] : spots) { got = put(row, "## Phần mới\n" + block); if (got.ok) break; }
    return { text: got.text, cursor: got.cursor };
  }

  function insertLine(text, cursor, name) { return insertBlock(text, cursor, "[ảnh] " + name + " | ", true); }

  function insertInto(box, name) {
    const put = insertLine(box.value, box.selectionStart, name);
    box.value = put.text;
    box.selectionStart = box.selectionEnd = put.cursor;
  }

  global.MotionAssets = { create, namesOf, insertBlock, insertLine, insertInto };
})(window);
