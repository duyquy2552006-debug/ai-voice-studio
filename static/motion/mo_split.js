/* MotionSplit — nút «✂ Tự chia cảnh»: bài chữ thường dán vào → viết ký hiệu cảnh vào chính ô kịch bản, lời đọc giữ nguyên từng chữ.
   Chỉ đụng đoạn lời làm hình đứng yên quá SLOW giây. Hàm thuần: spots, split. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Subs = global.MotionSubs;
  const SLOW = 15;    // giây hình được đứng yên
  const MAX = 80;     // chữ cái tối đa của 1 ý (không tính thẻ {tên})
  const GROUP = 4;    // số ý tối đa của 1 nhóm: 1 chữ chốt + các gạch đầu dòng
  const TAGS = /\{[^{}]*\}\s*/g;
  const STOP = /[.!?…]["”’')\]]*$/;
  const SHORT = /^(TP|Tp|ThS|TS|PGS|GS|BS|KS|ST|Q|P|Mr|Mrs|Dr|vs)\.$/;   // viết tắt, chưa hết câu
  const LINK = new Set("và nhưng vì nên để nếu thì mà dù khi khiến hoặc hay rồi bởi do nhờ với cho".split(" "));
  const BIG = /^\s*(?:\{[^{}]+\}\s*)*\*\*[^*]+\*\*(?:\s*\{[^{}]+\})*\s*$/;   // cả dòng là chữ chốt

  function secs(s) { return Core.countSyllables(s.replace(TAGS, "")) / Core.TIMING_DEFAULTS.rate; }

  // Đoạn đứng yên dài nhất: mỗi thẻ {tên} làm hiện thêm hình nên tính lại từ đó.
  function still(s) { return Math.max(...s.split(/\{[^{}]*\}/).map(secs)); }

  // Thẻ {tên} dính liền với từ ngay sau nó, không bao giờ bị xé đôi.
  function wordsOf(s) { return s.match(/(?:\{[^{}]*\}\s*)+[^\s{]*|[^\s{]+|\{/g) || []; }

  // 1 câu (danh sách từ) → các ý ≤ MAX chữ cái, ưu tiên cắt ở dấu phẩy rồi tới từ nối gần đó.
  function pieces(ws) {
    const cuts = Subs.splitLines(ws.map((w) => w.replace(TAGS, "") || "x"), MAX).map((x) => x[1]);
    for (let i = 0; i < cuts.length - 1; i++) {
      const c = cuts[i], low = i ? cuts[i - 1] : 0;
      if (/[.,;:!?…]$/.test(ws[c - 1])) continue;
      const d = [0, -1, 1, -2, 2, -3, 3, -4, 4].find((k) => LINK.has(ws[c + k]) && c + k > low + 1 && c + k < cuts[i + 1] - 1);
      if (d !== undefined) cuts[i] = c + d;
    }
    return cuts.map((c, i) => ws.slice(i ? cuts[i - 1] : 0, c).join(" "));
  }

  // 1 dòng → các câu, mỗi câu là danh sách ý.
  function sentences(line) {
    const out = [];
    let cur = [];
    for (const w of wordsOf(line)) {
      cur.push(w);
      const order = cur.length === 1 && /^\d+\.$/.test(w);   // «1. Hãy ghi lại»: số thứ tự; «năm 2024.» thì hết câu
      if (STOP.test(w) && !SHORT.test(w) && !order) { out.push(cur); cur = []; }
    }
    if (cur.length) out.push(cur);
    return out.map(pieces);
  }

  // Chỗ hình đứng yên quá lâu: {line, sec, can, bare, from, to}. Lời nằm ở lines[from..to); can = chia được mà không vỡ cảnh.
  function spots(doc, lines) {
    const all = doc.scenes.flatMap((sc) => sc.beats.map((b, j) => ({ b, type: sc.type, last: j === sc.beats.length - 1 })));
    const found = [];
    all.forEach(({ b, type, last }, i) => {
      const next = all[i + 1];
      if (next && next.b.line === b.line) return;   // nhiều nhịp chung 1 dòng: lời ghi dưới thuộc nhịp cuối
      const to = next ? next.b.line - 1 : lines.length, own = lines[b.line - 1] || "";
      const bare = i === 0 && b.kind === "kinetic" && !BIG.test(own);   // bài mở đầu bằng chữ thường
      let from = bare ? b.line - 1 : b.line;
      if (b.kind === "code") { while (from < to && lines[from].trim() !== "```") from++; from++; }
      const said = lines.slice(from, to), voice = said.join(" ").trim();
      const sec = still(voice || (b.kind === "code" ? "" : own));
      if (sec <= SLOW) return;
      const table = Core.SCENE_TYPES.find((t) => t.id === type).cont && !last;   // chèn vào giữa bảng/ảnh là vỡ bảng
      found.push({ line: b.line, sec, bare, from, to, can: !!voice && !table && !said.some((s) => /^\s*```/.test(s)) });
    });
    return found;
  }

  // Các ý của 1 nhóm → ý đầu là chữ chốt, còn lại gạch đầu dòng. Còn dấu * trong ý thì không bọc ** được.
  function block(ideas) {
    return ["", ideas[0].includes("*") ? "- " + ideas[0] : "**" + ideas[0] + "**", ...ideas.slice(1).map((s) => "- " + s)];
  }

  function rewrite(lines, { from, to, bare }) {
    const paras = [[]], body = [];
    let first = !bare;   // câu đầu ở lại làm lời của dòng phía trên
    for (const raw of lines.slice(from, to)) {
      const line = raw.replace(/\*\*/g, "").replace(/\s*\|\s*/g, ", ").trim();
      if (!line) { paras.push([]); continue; }
      const list = sentences(line);
      if (first) {
        const top = list.shift();
        if (secs(top.join(" ")) <= SLOW) body.push(top.join(" "));
        else { body.push(top.shift()); list.unshift(top); }
        first = false;
      }
      paras[paras.length - 1].push(...list);
    }
    for (const para of paras) {
      let group = [];
      const flush = () => { for (let k = 0; k < group.length; k += GROUP) body.push(...block(group.slice(k, k + GROUP))); group = []; };
      for (const ideas of para) {   // nhóm mới luôn mở ở đầu câu, trừ câu dài hơn cả 1 nhóm
        if (group.length + ideas.length > GROUP) flush();
        group.push(...ideas);
      }
      flush();
    }
    if (body[0] === "") body.shift();
    if (to < lines.length) body.push("");
    return body;
  }

  // Kịch bản → {text, made: số chỗ đã chia, left: số chỗ máy không dám chia}. Không có gì để chia thì text giữ nguyên.
  function split(script) {
    const lines = String(script || "").replace(/\r\n?/g, "\n").split("\n");
    const slow = spots(Core.parseScript(script), lines), todo = slow.filter((s) => s.can);
    for (const s of todo.slice().reverse()) lines.splice(s.from, s.to - s.from, ...rewrite(lines, s));   // từ dưới lên: số dòng phía trên không lệch
    return { text: todo.length ? lines.join("\n") : script, made: todo.length, left: slow.length - todo.length };
  }

  Core.onParsed((doc, lines) => {
    for (const s of spots(doc, lines)) {
      doc.warnings.push({ line: s.line, msg: "Hình đứng yên khoảng " + Math.round(s.sec) + " giây. " +
        (s.can ? "Bấm «✂ Tự chia cảnh», hoặc nhờ AI viết kịch bản." : "Chỗ này máy không tự chia được, hãy viết ngắn lại.") });
    }
  });

  // hooks: {locked() → đang thu giọng, voiced() → có cảnh đang dùng giọng đã thu, changed(thông báo, không đổi gì)}
  function create($, hooks) {
    $("moSplit").addEventListener("click", () => {
      if (hooks.locked()) return;
      const box = $("moScript"), { text, made, left } = split(box.value);
      if (!made) {
        hooks.changed(left ? "Máy không tự chia được chỗ này. Xem dòng cảnh báo ở phần Cảnh." : "Không có đoạn nào cần chia: hình không đứng yên quá " + SLOW + " giây.", true);
        return;
      }
      if (hooks.voiced() && !global.confirm("Chia cảnh xong thì các cảnh bị chia phải thu giọng lại. Vẫn chia?")) return;
      global.MotionKho.write(box, text, 0);
      hooks.changed("Đã chia thành " + Core.parseScript(text).scenes.length + " cảnh. Bấm tiếp «✨ Tự ghép hình». Không ưng thì bấm Ctrl+Z trong ô kịch bản.");
    });
  }

  global.MotionSplit = { SLOW, still, sentences, spots, split, create };
})(window);
