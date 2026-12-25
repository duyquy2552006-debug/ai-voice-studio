/* MotionAi — nhờ Gemini/Claude gói Pro viết kịch bản đúng cú pháp (0đ): chép prompt, dán câu trả lời, máy dọn và kiểm.
   Trang không tự gửi gì ra mạng: bạn là người dán. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const TITLE = /^\s*\\?#\s+\S/, SYMBOL = /^\s*(#{2,3}\s|[-•]\s|\* |>|\\?\[[^\]]+\]|\*\*|```)/, FENCE = /^\s*```[\w+#.-]*\s*$/;

  function buildPrompt(idea) {
    return [
      "Bạn là biên kịch video kiến thức tiếng Việt. Hãy viết NỘI DUNG ở cuối thành kịch bản đúng cú pháp dưới đây; phần mềm sẽ đọc từng dòng để tự vẽ hình.",
      "",
      "CÚ PHÁP (mỗi dòng một lệnh):",
      ...Core.SCENE_TYPES.map((t) => "- " + t.label + ": " + t.rule),
      "- Lời đọc: dòng không có ký hiệu ở đầu là lời người dẫn đọc cho dòng ngay phía trên. Dòng nào không có lời đọc thì người dẫn đọc chính chữ trên hình.",
      "- Với [sơ đồ], [biểu đồ] và bảng so sánh, người dẫn đọc lần lượt từng mục trên hình; lời đọc viết ngay dưới sẽ thay cho mục cuối cùng nên phải nhắc tới mục đó.",
      "",
      ...global.MotionLib.promptRules(),
      "",
      "YÊU CẦU:",
      "- Dòng đầu tiên là '# ' và tên video. Mở đầu bằng một câu gây tò mò, kết bằng một chữ chốt.",
      "- Chữ trên hình thật ngắn; lời đọc tự nhiên như đang nói chuyện, mỗi câu dưới 20 chữ.",
      "- Mỗi phần 2 đến 5 dòng, đổi loại cảnh cho đỡ chán.",
      "- Không bịa số liệu, câu trích dẫn hay tên ảnh. Nội dung không có thì không dùng loại cảnh đó.",
      // Luật kiếm tiền (docs/KIEM_TIEN.md): kênh bị tắt vì giọng chuyên gia ở chủ đề nhạy cảm, và vì đọc lại bài người khác.
      "- Sức khỏe, pháp luật, tiền bạc, chính trị: chỉ kể chuyện hoặc giải thích, nói rõ nguồn nếu NỘI DUNG có ghi. Không khuyên như chuyên gia, không bảo người xem phải làm gì, không hứa kết quả.",
      "- Không tự nghĩ ra nguồn. Ý quan trọng chưa có nguồn thì nói là theo người viết.",
      "- Giữ trải nghiệm, ý kiến và cách nói của người viết NỘI DUNG; không bịa thêm trải nghiệm.",
      "- Kể lại bằng lời mới, không chép nguyên câu của bài nguồn, trừ câu trích ngắn có ghi tên người nói.",
      "- Chỉ trả về kịch bản, không lời chào, không giải thích. Đặt cả kịch bản trong một khối mã mở và đóng bằng 4 dấu ````.",
      "",
      "VÍ DỤ:",
      "````",
      Core.SAMPLE_SCRIPT,
      "````",
      "",
      "NỘI DUNG:",
      String(idea || "").trim()
    ].join("\n");
  }

  // Khối mã bọc cả kịch bản: {from: dòng đầu bên trong, mark: dấu mở}, không có thì null.
  // Khác với khối ``` code ``` nằm trong kịch bản: khối đó đứng sau các dòng kịch bản và bên trong không có ký hiệu cảnh.
  function wrapOf(lines) {
    for (let j = 0; j < lines.length; j++) {
      const m = /^\s*(`{3,})([^`]*)$/.exec(lines[j]);
      if (!m) continue;
      let i = j + 1;
      while (i < lines.length && !lines[i].trim()) i++;
      if (i >= lines.length) return null;
      if (m[1].length > 3) return { from: i, mark: m[1] };
      const named = TITLE.test(lines[i]);
      if (!/^(|markdown|md|text|txt|plaintext)$/i.test(m[2].trim()) || !(named || SYMBOL.test(lines[i]))) continue;
      const next = lines.findIndex((s, k) => k > i && FENCE.test(s));
      // Dấu ``` kế tiếp có tên ngôn ngữ = đang mở 1 khối code bên trong, vậy khối này là khối bọc.
      const inside = lines.slice(i, next < 0 ? undefined : next).some((s) => SYMBOL.test(s)) || (next > 0 && /`\w/.test(lines[next]));
      if (!lines.slice(0, j).some((s) => SYMBOL.test(s)) || (named && inside)) return { from: i, mark: m[1] };
    }
    return null;
  }

  // Câu trả lời của AI → kịch bản: bỏ lời chào phía trước, khối mã bọc ngoài và phần sau nó, đường kẻ ---. Không thấy kịch bản → "".
  function cleanAnswer(raw) {
    const lines = String(raw || "").replace(/\r\n?/g, "\n").split("\n"), wrap = wrapOf(lines);
    let from = wrap ? wrap.from : -1, to = lines.length;
    if (wrap) {
      const ends = [];
      for (let i = from; i < lines.length; i++) if (lines[i].trim() === wrap.mark) ends.push(i);
      const opens = lines.slice(from).filter((s) => /^\s*```[\w+#.-]+\s*$/.test(s)).length;
      // Bọc bằng 3 dấu trùng với khối code bên trong: các dấu đi theo cặp, dấu lẻ ra ở cuối mới là dấu đóng.
      if (wrap.mark.length > 3) to = ends.length ? ends[0] : to;
      else if ((ends.length + opens) % 2) to = ends[ends.length - 1];
    } else {
      let inCode = false;   // '# ' trong khối code là chú thích, không phải tên video
      from = lines.findIndex((s) => { if (FENCE.test(s)) inCode = !inCode; return !inCode && TITLE.test(s); });
      if (from < 0) from = lines.findIndex((s) => SYMBOL.test(s));
      if (from < 0) return "";
    }
    let code = false;
    const out = [];
    for (const s of lines.slice(from, to)) {
      if (code ? s.trim() === "```" : FENCE.test(s)) code = !code;
      else if (!code && /^\s*([-*_])(\s*\1){2,}\s*$/.test(s)) continue;
      out.push(code ? s : s.replace(/\\([[\]{}#*>|_-])/g, "$1").replace(/^\s*###+\s/, "## "));
    }
    return out.join("\n").trim();
  }

  async function copy(box, text) {
    try {
      await navigator.clipboard.writeText(text);
    } catch (err) {   // trình duyệt không cho: chép qua ô chữ
      const keep = box.value;
      let ok = false;
      try {
        box.value = text;
        box.select();
        ok = document.execCommand("copy");
      } finally { box.value = keep; }
      if (!ok) throw new Error("trình duyệt không cho chép");
    }
  }

  // $: lấy phần tử theo id · apply(kịch bản, tóm tắt) → true nếu người dùng đồng ý thay
  function create($, apply) {
    const say = (s) => { $("moAiNote").textContent = s; };
    $("moAiCopy").addEventListener("click", async () => {
      if (!$("moAiIdea").value.trim()) { say("Dán bài viết hoặc vài ý chính vào ô trên trước đã."); return; }
      try {
        await copy($("moAiIdea"), buildPrompt($("moAiIdea").value));
        say("Đã chép prompt. Dán vào Gemini hoặc Claude, rồi dán câu trả lời vào ô dưới.");
      } catch (err) { say("Lỗi: " + err.message); }
    });
    $("moAiUse").addEventListener("click", () => {
      const text = cleanAnswer($("moAiAnswer").value), { scenes, warnings } = Core.parseScript(text);
      if (!scenes.length) { say("Chưa thấy kịch bản trong câu trả lời. Chép lại cả khối mã của AI rồi dán vào ô trên."); return; }
      if ($("moScript").readOnly) { say("Đang thu giọng, thu xong rồi đưa vào."); return; }
      if (text.length > 100000) { say("Kịch bản quá dài (trên 100.000 ký tự), hãy chia thành nhiều video."); return; }
      const sum = scenes.length + " cảnh" + (warnings.length ? ", " + warnings.length + " chỗ cần xem lại" : "");
      if (!apply(text, sum)) return;
      $("moAiAnswer").value = "";
      say("Đã đưa vào kịch bản: " + sum + (warnings.length ? " (ghi ở phần cảnh báo)." : "."));
    });
  }

  global.MotionAi = { buildPrompt, cleanAnswer, create };
})(window);
