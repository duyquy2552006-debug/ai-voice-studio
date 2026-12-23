/* MotionAi — nhờ Gemini/Claude gói Pro viết kịch bản đúng cú pháp (0đ): chép prompt, dán câu trả lời, máy dọn và kiểm.
   Trang không tự gửi gì ra mạng: bạn là người dán. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const TITLE = /^\s*\\?#\s+\S/, SYMBOL = /^\s*(#{2,3}\s|[-•]\s|\* |>|\\?\[[^\]]+\]|\*\*|```)/;

  function buildPrompt(idea) {
    return [
      "Bạn là biên kịch video kiến thức tiếng Việt. Hãy viết NỘI DUNG ở cuối thành kịch bản đúng cú pháp dưới đây; phần mềm sẽ đọc từng dòng để tự vẽ hình.",
      "",
      "CÚ PHÁP (mỗi dòng một lệnh):",
      ...Core.SCENE_TYPES.map((t) => "- " + t.label + ": " + t.rule),
      "- Lời đọc: dòng không có ký hiệu ở đầu là lời người dẫn đọc cho dòng ngay phía trên. Dòng nào không có lời đọc thì người dẫn đọc chính chữ trên hình.",
      "",
      "YÊU CẦU:",
      "- Dòng đầu tiên là '# ' và tên video. Mở đầu bằng một câu gây tò mò, kết bằng một chữ chốt.",
      "- Chữ trên hình thật ngắn; lời đọc tự nhiên như đang nói chuyện, mỗi câu dưới 20 chữ.",
      "- Mỗi phần 2 đến 5 dòng, đổi loại cảnh cho đỡ chán.",
      "- Không bịa số liệu, câu trích dẫn hay tên ảnh. Nội dung không có thì không dùng loại cảnh đó.",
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

  // Câu trả lời của AI → kịch bản: bỏ lời chào phía trước, khối mã bọc ngoài và phần sau nó, đường kẻ ---. Không thấy kịch bản → "".
  function cleanAnswer(raw) {
    const lines = String(raw || "").replace(/\r\n?/g, "\n").split("\n");
    let from = lines.findIndex((s) => TITLE.test(s));
    // Không có dòng tên video: '# ' tìm được có thể chỉ là chú thích trong khối code ở dưới.
    const first = lines.findIndex((s) => /^\s*\\?(##\s|\[[^\]]+\]\s)/.test(s));
    if (from < 0 || (first >= 0 && first < from)) from = first;
    if (from < 0) from = lines.findIndex((s) => SYMBOL.test(s));
    if (from < 0) return "";
    let to = lines.length, before = from - 1;
    while (before >= 0 && !lines[before].trim()) before--;
    const wrap = before >= 0 && /^\s*(`{3,})[\w-]*\s*$/.exec(lines[before]);
    if (wrap) {
      const ends = [];
      for (let i = from; i < lines.length; i++) if (lines[i].trim() === wrap[1]) ends.push(i);
      const opens = lines.slice(from).filter((s) => /^\s*```[\w+#.-]+\s*$/.test(s)).length;
      // Bọc bằng 3 dấu trùng với khối code bên trong: các dấu đi theo cặp, dấu lẻ ra ở cuối mới là dấu đóng.
      if (wrap[1].length > 3) to = ends.length ? ends[0] : to;
      else if ((ends.length + opens) % 2) to = ends[ends.length - 1];
    }
    let code = false;
    const out = [];
    for (const s of lines.slice(from, to)) {
      if (code ? s.trim() === "```" : /^\s*```[\w+#.-]*\s*$/.test(s)) code = !code;
      else if (!code && /^\s*([-*_])(\s*\1){2,}\s*$/.test(s)) continue;
      out.push(code ? s : s.replace(/\\([[\]#*>|_-])/g, "$1").replace(/^\s*###+\s/, "## "));
    }
    return out.join("\n").trim();
  }

  async function copy(box, text) {
    try {
      await navigator.clipboard.writeText(text);
    } catch (err) {   // trình duyệt không cho: chép qua ô chữ
      const keep = box.value;
      box.value = text;
      box.select();
      const ok = document.execCommand("copy");
      box.value = keep;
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
      const sum = scenes.length + " cảnh" + (warnings.length ? ", " + warnings.length + " chỗ cần xem lại" : "");
      if (!apply(text, sum)) return;
      $("moAiAnswer").value = "";
      say("Đã đưa vào kịch bản: " + sum + (warnings.length ? " (ghi ở phần cảnh báo)." : "."));
    });
  }

  global.MotionAi = { buildPrompt, cleanAnswer, create };
})(window);
