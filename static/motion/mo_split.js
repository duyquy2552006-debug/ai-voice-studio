/* MotionSplit — nút «✂ Tự chia cảnh»: bài chữ thường dán vào → viết ký hiệu cảnh vào chính ô kịch bản, lời đọc giữ nguyên từng chữ.
   Chỉ đụng đoạn lời làm hình đứng yên quá SLOW giây. Hàm thuần: spots, split. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const Subs = global.MotionSubs;
  const SLOW = 15;    // giây hình được đứng yên
  const MAX = 80;     // chữ cái tối đa của 1 ý (không tính thẻ {tên})
  const GROUP = 4;    // số gạch đầu dòng tối đa của 1 cảnh
  const LONG = 110;   // câu tới chừng này chữ cái vẫn để nguyên làm 1 chữ chốt được
  const ITEM = 130;   // 1 mục của chuỗi liệt kê
  const STEP = /^(?:trước hết|trước tiên|đầu tiên|thứ (?:nhất|hai|ba|tư|năm|sáu|bảy)|(?:một|hai|ba|bốn|năm) là|tiếp theo|cuối cùng|\d+[.)])(?=[\s,:]|$)/i;
  const HEAD = /^(?:trước hết|trước tiên|đầu tiên|thứ nhất|một là|1[.)])(?=[\s,:]|$)/i;   // mở một chuỗi mới
  const TAGS = /\{[^{}]*\}\s*/g;
  const STOP = /[.!?…]["”’')\]]*$/;
  const SHORT = /^[("“‘'[]*(?:(?:TP|Tp|ThS|Th|S|TS|PGS|GS|BS|KS|ST|Q|P|Mr|Mrs|Dr|vs)\.)+$/;   // viết tắt (cả PGS.TS.), chưa hết câu
  const WORD = /[\p{L}\p{N}]/u;
  const LINK = new Set("và nhưng vì nên để nếu thì mà dù khi khiến hoặc hay rồi bởi do nhờ với cho".split(" "));
  const BIG = /^\s*(?:\{[^{}]+\}\s*)*\*\*[^*]+\*\*(?:\s*\{[^{}]+\})*\s*$/;   // cả dòng là chữ chốt

  function bareText(s) { return s.replace(TAGS, "").trim(); }
  function secs(s) { return Core.countSyllables(bareText(s)) / Core.TIMING_DEFAULTS.rate; }

  // Đoạn đứng yên dài nhất: mỗi thẻ {tên} làm hiện thêm hình nên tính lại từ đó.
  function still(s) { return Math.max(...s.split(/\{[^{}]*\}/).map(secs)); }

  // Mẩu không có chữ nào (thẻ hình, dấu gạch, emoji) dính vào mẩu đứng trước; mẩu trước đã hết câu thì dính vào mẩu sau:
  // để riêng thì thành 1 nhịp không lời, máy sẽ đọc tên hình.
  function glue(list, join) {
    const out = [];
    let head = "";
    for (const s of list) {
      if (WORD.test(bareText(s))) { out.push(head + s); head = ""; }
      else if (out.length && !head && !STOP.test(bareText(out[out.length - 1]))) out[out.length - 1] += join + s;
      else head += s + join;
    }
    if (head && out.length) out[out.length - 1] += join + head.trim();
    else if (head) out.push(head.trim());
    return out;
  }

  // Thẻ {tên} dính liền với từ ngay sau nó, không bao giờ bị xé đôi.
  function wordsOf(s) { return glue(s.match(/(?:\{[^{}]*\}\s*)+[^\s{]*|[^\s{]+|\{/g) || [], " "); }

  // 1 câu (danh sách từ) → các ý ≤ MAX chữ cái, ưu tiên cắt ở dấu phẩy rồi tới từ nối gần đó.
  function pieces(ws) {
    const cuts = Subs.splitLines(ws.map((w) => bareText(w) || "x"), MAX).map((x) => x[1]);
    for (let i = 0; i < cuts.length - 1; i++) {
      const c = cuts[i], low = i ? cuts[i - 1] : 0;
      if (/[.,;:!?…]$/.test(bareText(ws[c - 1]))) continue;
      const d = [0, -1, 1, -2, 2, -3, 3, -4, 4].find((k) => LINK.has(ws[c + k]) && c + k > low + 1 && c + k < cuts[i + 1] - 1);
      if (d !== undefined) cuts[i] = c + d;
    }
    return cuts.map((c, i) => ws.slice(i ? cuts[i - 1] : 0, c).join(" "));
  }

  // 1 dòng → các câu, mỗi câu là danh sách ý.
  function sentences(line) {
    const out = [];
    let cur = [];
    wordsOf(line).forEach((raw, i, all) => {
      const w = bareText(raw);
      cur.push(raw);
      const order = cur.length === 1 && /^\d+\.$/.test(w);   // «1. Hãy ghi lại»: số thứ tự; «năm 2024.» thì hết câu
      const etc = w === "v.v." && /^\p{Ll}/u.test(bareText(all[i + 1] || ""));   // «sách, vở, v.v. đều cần»
      if (STOP.test(w) && !SHORT.test(w) && !order && !etc) { out.push(cur); cur = []; }
    });
    if (cur.length) out.push(cur);
    return out.map(pieces);
  }

  // Dòng [tên] mở cảnh thật, kể cả cảnh chưa có nhịp nào (bảng để trống rồi mỗi mục 1 dòng). «[số]» thiếu giá trị thì vẫn là lời đọc.
  function opens(raw) {
    const line = raw.trim(), m = /^\[([^\]]+)\]\s*(.*)$/.exec(line), key = m && Core.stripMarks(m[1]).replace(/\s+/g, " ").trim();
    return !!m && Core.SCENE_TYPES.some((t) => t.tag === key && t.match(line, m[2]));
  }

  // Chỗ hình đứng yên quá lâu: {line, sec, can, bare, type, from, to}. Lời nằm ở lines[from..to); can = chia được mà không vỡ cảnh.
  function spots(doc, lines) {
    const all = doc.scenes.flatMap((sc) => sc.beats.map((b, j) => ({ b, type: sc.type, last: j === sc.beats.length - 1 })));
    const found = [];
    all.forEach(({ b, type, last }, i) => {
      const next = all[i + 1], prev = all[i - 1], own = lines[b.line - 1] || "";
      if (next && next.b.line === b.line) return;   // nhiều nhịp chung 1 dòng: lời ghi dưới thuộc nhịp cuối
      let to = next ? next.b.line - 1 : lines.length;
      const bare = i === 0 && b.kind === "kinetic" && !BIG.test(own);   // bài mở đầu bằng chữ thường
      let from = bare ? b.line - 1 : b.line;
      if (b.kind === "code") { while (from < to && lines[from].trim() !== "```") from++; from++; }
      const stop = lines.slice(from, to).findIndex(opens);
      if (stop >= 0) to = from + stop;
      const said = lines.slice(from, to), voice = said.join(" ").trim();
      const sec = still(voice || (b.kind === "code" ? "" : prev && prev.b.line === b.line ? Core.spokenText(b) : own));
      if (sec <= SLOW) return;
      const table = !!Core.SCENE_TYPES.find((t) => t.id === type).cont;   // chèn vào giữa bảng/ảnh là vỡ bảng
      found.push({ line: b.line, sec, bare, from, to, type, can: !!voice && !(table && !last) && !said.some((s) => /^\s*```/.test(s)) });
    });
    return found;
  }

  // Các đoạn → các ý nối nhau. run: thuộc chuỗi liệt kê (từ 2 câu «Trước hết… Thứ hai…» liền nhau, kể cả mỗi câu 1 đoạn), giữ nguyên câu cho thấy đủ các bước.
  function units(paras) {
    const sents = paras.flatMap((p, para) => p.map((ideas) => ({ ideas, para, text: ideas.join(" ") })));
    const step = sents.map((x) => STEP.test(bareText(x.text)));
    const next = sents.map((x, i) => step[i] && !!step[i - 1] && !HEAD.test(bareText(x.text)));   // nối tiếp bước ngay trước
    return sents.flatMap(({ ideas, para, text }, i) => {
      const run = next[i] || !!next[i + 1], all = run && bareText(text).length <= ITEM && still(text) <= SLOW ? [text] : ideas;
      return all.map((idea, k) => ({ idea, para, run, more: next[i] && !k, anew: run && !next[i] && !k && !!step[i - 1], mid: k > 0, end: k === all.length - 1,   // more: nối tiếp bước trước; anew: mở chuỗi mới ngay sau chuỗi khác; mid: đang giữa câu; end: hết câu
        whole: !k && all.length > 1 ? { text, n: all.length } : null, ask: k === all.length - 1 && /\?["”’')\]]*$/.test(bareText(text)) }));
    });
  }

  /* Chọn cách gom rẻ nhất: ít cảnh, cảnh mới mở ở đầu câu, không xé chuỗi liệt kê, không có cảnh chỉ 1 gạch, hạn chế 2 chữ chốt liền nhau.
     2 danh sách gạch không đứng liền nhau được (sẽ nhập làm một). paras: các đoạn, mỗi đoạn là các câu; open: đứng đầu được bằng gạch; shut: ngay sau đó là gạch có sẵn nên phải kết bằng chữ chốt.
     → [{big: chữ chốt} | {list: các gạch}]. */
  function arrange(paras, open, shut) {
    const all = units(paras), best = [{ [open ? "big" : "list"]: { cost: 0, out: [] } }];
    const add = (i, kind, cost, out) => { const at = best[i] = best[i] || {}; if (!at[kind] || cost < at[kind].cost) at[kind] = { cost, out }; };
    all.forEach((u, i) => {
      for (const [last, had] of Object.entries(best[i] || {})) {
        const from = had.cost + (i && u.mid ? 4 : 0) + (i && u.more ? 3 : 0), out = had.out;
        const big = from + (last === "big" ? 0.6 : 0) + (u.run ? 1.5 : 0);
        add(i + 1, "big", big + 1 + (u.mid ? 1.2 : 0), [...out, { big: u.idea }]);
        if (u.whole && still(u.whole.text) <= SLOW && (u.whole.n === 2 || bareText(u.whole.text).length <= LONG)) {
          add(i + u.whole.n, "big", big + (bareText(u.whole.text).length <= LONG ? 1.6 : 3), [...out, { big: u.whole.text }]);
        }
        if (last === "list") continue;
        for (let n = 1, asks = 0; n <= GROUP + 1 && i + n <= all.length; n++) {
          const list = all.slice(i, i + n), end = list[n - 1], steps = list.filter((x) => x.run).length;
          if ((n > 1 && end.anew) || (n > 1 && end.para !== list[n - 2].para && !end.more) || (n > GROUP && steps < n)) break;   // không gom qua đoạn khác, trừ các bước; chuỗi mới thì cảnh mới
          if (end.ask) asks++;   // câu hỏi hợp làm chữ chốt hơn
          if (list.some((x, k) => k && !x.mid) && (u.mid || !end.end)) continue;   // khúc của câu bị cắt không nằm chung với câu khác
          if (n > 1) add(i + n, "list", from + 1 + (steps && steps < n ? 1.5 : 0) + 2 * asks, [...out, { list: list.map((x) => x.idea) }]);
        }
      }
    });
    const end = best[all.length];
    return (shut && end.big ? [end.big] : Object.values(end)).sort((x, y) => x.cost - y.cost)[0].out;
  }

  // Còn dấu * trong ý thì không bọc ** được: viết thành «> » (đứng ngay sau bảng cũng không bị coi là hàng của bảng).
  function write({ big, list }) {
    return ["", ...(list ? list.map((x) => "- " + x) : [big.includes("*") ? "> " + big : "**" + big + "**"])];
  }

  function rewrite(lines, { from, to, bare, type }) {
    const paras = [[]], body = [];
    let first = !bare;   // first: câu đầu ở lại làm lời của dòng phía trên
    const clean = lines.slice(from, to).map((s) => s.replace(/\*\*/g, "").replace(/\s*\|\s*/g, ", ").trim());
    for (const line of clean.join("\n").split(/\n{2,}/).flatMap((p, i) => [...(i ? [""] : []), ...glue(p.split("\n"), " ")])) {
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
    body.push(...arrange(paras, !bare && (["intro", "punch"].includes(Core.typeOf(type).shape)), /^\s*[-*•]\s/.test(lines[to] || "")).flatMap(write));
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
