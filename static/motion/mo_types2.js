/* MotionTypes (phần 2) — cú pháp các mẫu cảnh của kho đồ họa: hình lớn, dòng thời gian, vòng lặp, kim tự tháp. Hàm vẽ cùng id ở mo_scenes3.js. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Lib = global.MotionLib;
  const RING = 6, LAYERS = 6;

  Core.addType({
    id: "pic", label: "Hình lớn", shape: "", colIcons: false, autoPics: false, textOnly: false, item: "", tagHead: "pic", demo: true, syntax: "[hình] tiền | Tiền không mua được giấc ngủ",
    rule: "'[hình] tên hình | chú thích ngắn': một hình lớn trong KHO ĐỒ HỌA; 2 hoặc 3 dòng [hình] liền nhau thì đứng cạnh nhau, hiện lần lượt.",
    tag: "hinh",
    match(line, rest) {
      const [raw, caption] = Core.splitPipe(rest), name = raw.replace(/[{}]/g, "").trim(), it = Lib.find(name);
      return name ? { beats: [{ kind: "pic", text: caption || name, pic: (it && it.pic) || "", name }] } : null;
    },
    check(sc) {
      return sc.beats.filter((b) => b.kind === "pic" && !b.pic)
        .map((b) => ({ line: b.line, msg: "Kho đồ họa chưa có hình «" + b.name + "». Mở «🎨 Kho đồ họa» để chọn." }));
    }
  });

  // "A -> B" trên cùng dòng, hoặc để trống rồi mỗi mục 1 dòng "- A" bên dưới (để viết lời đọc riêng cho từng mục).
  // Lời dẫn viết trước mục đầu tiên thì đọc chung với mục đó.
  function listType(o) {
    const beat = (s) => { const [head, note] = Core.splitPipe(s); return { kind: o.kind, text: s.trim(), head, note }; };
    Core.addType({
      id: o.id, label: o.label, syntax: o.syntax, rule: o.rule, tag: o.tag,
      shape: o.shape || "", colIcons: true, autoPics: true, textOnly: false, item: o.kind, tagHead: "rows", demo: true,
      match(line, rest) {
        return { newScene: true, beats: rest.split(/\s*(?:->|=>|→)\s*/).map((s) => s.trim()).filter(Boolean).map(beat) };
      },
      cont(line, sc) {
        const m = /^[-*•]\s+(.+)$/.exec(line), first = sc.beats.find((b) => b.kind === o.kind);
        if (first && !first.row) return null;   // các mục đã ghi ngay trên dòng ký hiệu: '- ' sau đó là gạch đầu dòng thường
        if (m) return { beats: [{ ...beat(m[1]), row: true, say: first ? "" : sc.lead || "", ...(!first && sc.lead ? { led: true } : {}) }] };
        if (first || /^([#>[]|\*\*|\{[^{}]+\}\s*\*\*)/.test(line)) return null;
        sc.lead = (sc.lead ? sc.lead + " " : "") + line;
        return { beats: [] };
      },
      check(sc) {
        const items = sc.beats.filter((b) => b.kind === o.kind), lead = sc.lead;
        delete sc.lead;
        if (lead && items.length && items[0].say === lead) items[0].say += " " + Lib.extract(items[0].text).text;
        if (!items.length) return [{ line: sc.line, msg: o.label + " chưa có mục nào: viết 'A -> B' hoặc các dòng '- mục' ngay dưới." }];
        return o.max && items.length > o.max ? [{ line: items[o.max].line, msg: o.label + " vẽ đẹp nhất với tối đa " + o.max + " mục; nhiều hơn sẽ sang trang." }] : [];
      }
    });
  }

  listType({
    id: "timeline", kind: "step", shape: "panel", label: "Dòng thời gian", syntax: "[dòng thời gian] 1945 | Độc lập -> 1975 | Thống nhất", tag: "dong thoi gian",
    rule: "'[dòng thời gian] mốc | việc -> mốc | việc': các mốc theo thứ tự, mỗi mốc hiện 1 nhịp. Hoặc để trống sau [dòng thời gian] rồi viết mỗi mốc một dòng '- mốc | việc', kèm lời đọc riêng."
  });
  listType({
    id: "cycle", kind: "ring", label: "Vòng lặp", syntax: "[vòng lặp] Học -> Tự kiểm tra -> Ôn lại", tag: "vong lap", max: RING,
    rule: "'[vòng lặp] A -> B -> C': quá trình lặp lại, 3 đến 6 bước xếp thành vòng tròn."
  });
  listType({
    id: "pyramid", kind: "layer", shape: "panel", label: "Kim tự tháp", syntax: "[kim tự tháp] Đáy -> Giữa -> Đỉnh", tag: "kim tu thap", max: LAYERS,
    rule: "'[kim tự tháp] tầng đáy -> tầng giữa -> đỉnh': thứ bậc từ nền tảng tới cao nhất, 3 đến 6 tầng, đọc từ đáy lên."
  });

  // Cảnh không có nhịp nào thì không có gì để đọc, thu giọng sẽ lệch: bỏ hẳn (đã nhắc ở check).
  Core.onParsed((doc) => { doc.scenes = doc.scenes.filter((s) => s.beats.length); });

  global.MotionTypes2 = { RING, LAYERS };
})(window);
