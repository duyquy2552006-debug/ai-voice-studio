/* MotionTypes — cú pháp 3 loại cảnh có tài liệu kèm: ảnh, biểu đồ cột, khối code. Hàm vẽ cùng id ở mo_scenes2.js. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const COLS = { trai: 0, giua: 1, phai: 2 }, ROWS = { tren: 0, giua: 1, duoi: 2 };
  const CODE_ROWS = 18;
  // Thẻ {tên} của kho đồ họa (mo_lib.js) có thể nằm sát số liệu, tên ảnh: đọc số liệu thì bỏ qua, chữ của nhịp vẫn giữ để bóc sau.
  const TAG = /\{[^{}]*\}/g;
  const untag = (s) => s.replace(TAG, " ").trim(), tagsOf = (s) => (s.match(TAG) || []).map((x) => x + " ").join("");

  // Tên file ảnh gọn: "Ảnh chụp 1.PNG" → "anh-chup-1.png". Phải trùng asset_name ở routes/motion_assets.py.
  function assetName(raw) {
    const m = /^(.*?)(?:\.(png|jpe?g|webp))?$/i.exec(String(raw || "").trim());
    const slug = Core.stripMarks(m[1]).replace(/[^a-z0-9]+/g, "-").replace(/^-+/, "").slice(0, 50).replace(/-+$/, "") || "anh";
    return m[2] ? slug + "." + m[2].toLowerCase().replace("jpeg", "jpg") : slug;
  }

  // "phải trên" → ô 1/3 khung; "trái" → cả dải trái; "60 10 30 20" → % trái, trên, rộng, cao. Không hiểu thì null.
  function zoneOf(raw) {
    const s = Core.stripMarks(raw).trim();
    const n = s.split(/[\s,]+/).map((x) => (/^\d+(\.\d+)?%?$/.test(x) ? parseFloat(x) / 100 : NaN));
    if (n.length === 4 && n.every((v) => v <= 1) && n[0] < 1 && n[1] < 1 && n[2] > 0 && n[3] > 0) {
      return { x: n[0], y: n[1], w: Math.min(n[2], 1 - n[0]), h: Math.min(n[3], 1 - n[1]) };
    }
    const words = s.split(/\s+/);
    if (words.length > 2 || !words.every((w) => w in COLS || w in ROWS)) return null;
    if (words.every((w) => w === "giua")) return { x: 1 / 3, y: 1 / 3, w: 1 / 3, h: 1 / 3 };
    const side = words.find((w) => w === "trai" || w === "phai"), level = words.find((w) => w === "tren" || w === "duoi");
    if (words.length === 2 && !words.includes("giua") && !(side && level)) return null;   // "trái phải"
    const col = side ? COLS[side] : words.length === 2 ? 1 : null, row = level ? ROWS[level] : words.length === 2 ? 1 : null;
    return { x: col === null ? 0 : col / 3, w: col === null ? 1 : 1 / 3, y: row === null ? 0 : row / 3, h: row === null ? 1 : 1 / 3 };
  }

  Core.addType({
    id: "image", label: "Ảnh", shape: "", colIcons: true, autoPics: false, textOnly: false, item: "", tagHead: "file", demo: false, syntax: "[ảnh] ten-anh.png | chú thích, rồi các dòng - phải trên | Bấm nút này",
    rule: "'[ảnh] ten-anh.png | chú thích': chỉ dùng khi người viết đã nói có ảnh đó. Dòng '- vùng | ghi chú' ngay dưới tô sáng một vùng của ảnh; vùng là trái/giữa/phải ghép với trên/giữa/dưới.",
    tag: "anh",
    match(line, rest) {
      const [raw, caption] = Core.splitPipe(rest), file = untag(raw);
      return file ? { newScene: true, beats: [{ kind: "image", text: tagsOf(raw) + (caption || "Xem hình này"), file: assetName(file), caption }] } : null;
    },
    cont(line) {
      const m = /^[-*•]\s+(.+)$/.exec(line);
      if (!m) return null;
      const [where, note] = Core.splitPipe(m[1]), zone = zoneOf(untag(where));
      return zone ? { beats: [{ kind: "focus", text: tagsOf(where) + (note || "Nhìn vào đây"), note, zone }] } : null;
    },
    check(sc) {
      const b = sc.beats.find((x) => x.kind === "image"), out = [];
      if (!b) return out;
      if (!/\.(png|jpg|webp)$/.test(b.file)) out.push({ line: b.line, msg: "Tên ảnh cần đuôi .png, .jpg hoặc .webp: " + b.file });
      if (!b.caption && !b.say) out.push({ line: b.line, msg: "Ảnh chưa có lời đọc: thêm chú thích sau dấu | hoặc viết 1 dòng ngay dưới." });
      return out;
    }
  });

  Core.addType({
    id: "chart", label: "Biểu đồ cột", shape: "", colIcons: true, autoPics: true, textOnly: false, item: "", tagHead: "", demo: true, syntax: "[biểu đồ] Sách 30% | Video 70%",
    rule: "'[biểu đồ] tên số | tên số': mỗi cột một nhịp, 2 đến 6 cột, cùng một đơn vị. Chỉ dùng số liệu có trong bài.",
    tag: "bieu do",
    match(line, rest) {
      const bars = rest.split("|").map((s) => s.trim()).filter(Boolean).map((s) => {
        const m = /^(?:(.*\S)\s+)?([-+]?\d\S*(?:\s+\D+)?)$/.exec(untag(s));
        if (!m) return null;
        const v = Core.parseStatValue(m[2]);
        return v.num === null ? null : Object.assign({ kind: "bar", text: s, label: m[1] || "", value: m[2] }, v);
      });
      return bars.length && bars.every(Boolean) ? { newScene: true, beats: bars } : null;
    },
    check(sc) {
      const b = sc.beats.find((x) => x.num < 0);
      return b ? [{ line: b.line, msg: "Biểu đồ cột chưa vẽ được số âm: " + b.text }] : [];
    }
  });

  // Khối ``` … ``` nhiều dòng do Core.parseScript gom lại (dòng trống và thụt đầu dòng phải giữ nguyên).
  Core.addType({
    id: "code", label: "Khối code", shape: "", colIcons: true, autoPics: false, textOnly: true, item: "", tagHead: "", demo: false, syntax: "``` rồi các dòng code, rồi ```",
    rule: "Đoạn code đặt giữa hai dòng ```, tối đa 15 dòng ngắn. Dòng ngay dưới khối là lời đọc giải thích nó.",
    match() { return null; },
    check(sc) {
      const b = sc.beats.find((x) => x.kind === "code"), out = [];
      if (b && !b.say) out.push({ line: b.line, msg: "Khối code chưa có lời đọc: viết 1 dòng ngay dưới khối." });
      if (b && b.code.split("\n").length > CODE_ROWS) out.push({ line: b.line, msg: "Khối code dài: video chỉ hiện " + CODE_ROWS + " dòng đầu." });
      return out;
    }
  });

  global.MotionTypes = { assetName, zoneOf, CODE_ROWS };
})(window);
