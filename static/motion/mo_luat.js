/* MotionLuat — bảng «📋 Trước khi đăng», cảnh báo chủ đề nhạy cảm lúc viết, dòng nhắc luật quá hạn. Chỉ nhắc, không chặn; không gửi gì ra mạng.
   Nội dung luật lấy từ docs/KIEM_TIEN.md: sửa ở đó thì sửa cả NGAY_TRA và LUAT ở đây (test_motion_luat.py canh ngày và link). */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const { el } = global.MotionList;
  const NGAY_TRA = "25/12/2026";
  const HAN = 30;   // ngày

  const YT_KIEM_TIEN = "https://support.google.com/youtube/answer/1311392?hl=en";
  const YT_KHAI_AI = "https://support.google.com/youtube/answer/14328491?hl=en";
  const FB_KHAI_AI = "https://transparency.meta.com/enforcement/taking-action/transparency-for-ai-generated-media/";
  const FB_GOC = "https://www.facebook.com/business/help/169845596919485?locale=en_US";
  const FB_TINH = "https://www.facebook.com/business/help/1348682518563619?locale=en_US";
  const TT_NHAN_AI = "https://www.tiktok.com/support/faq_detail?id=7636670084747893268";
  const TT_QUY = "https://www.tiktok.com/creator-academy/article/creator-rewards-program/?lang=en";
  const VN_NHAN_AI = "https://lsvn.vn/thong-bao-va-gan-nhan-nhan-biet-noi-dung-do-ai-tao-ra-the-nao-a172678.html";

  // khi: tên điều kiện trong soat(). phai: việc bắt buộc (tô màu). nhom: chỉ tính các nhóm chủ đề này. Việc bắt buộc luôn hiện; dòng nhắc thường chỉ hiện khi nơi đó chưa đủ 3 dòng.
  const LUAT = [
    { noi: "YouTube", khi: "nhay_cam", phai: true, link: YT_KIEM_TIEN,
      chu: "Có nhắc tới {nhom}. Hãy kể trải nghiệm hoặc giải thích có nguồn, đừng khuyên như chuyên gia. Nên tự thu giọng, không dùng nhân vật dẫn chuyện." },
    { noi: "YouTube", khi: "giong_nhau", phai: true, link: YT_KIEM_TIEN,
      chu: "{giong_nhau}. Nhiều video theo cùng một khuôn sẽ không kiếm được tiền: hãy đổi lời kể và cách trình bày." },
    { noi: "YouTube", khi: "may", link: YT_KHAI_AI, chu: "Giọng máy đọc không phải khai báo AI, vì là giọng của chính bạn." },
    { noi: "YouTube", khi: "luon", link: YT_KIEM_TIEN, chu: "Phải có ý của riêng bạn. Chỉ đọc lại bài của người khác thì không kiếm được tiền." },
    { noi: "Facebook", khi: "may", phai: true, link: FB_KHAI_AI,
      chu: "Phải khai báo nội dung AI khi đăng, vì giọng máy đọc nghe như thật. Không khai thì video có thể không được đề xuất." },
    { noi: "Facebook", khi: "nhay_cam", nhom: ["sức khỏe", "chính trị"], phai: true, link: FB_TINH,
      chu: "Có nhắc tới {nhom}. Chuyện bệnh tật, chết chóc, và vấn đề xã hội, chính trị gây tranh cãi có thể bị giảm hoặc hạn chế tiền." },
    { noi: "Facebook", khi: "giong_nhau", phai: true, link: FB_GOC,
      chu: "Video này giống các video trước. Đăng nhiều video theo một khuôn mà không có ý riêng thì mất quyền kiếm tiền." },
    { noi: "Facebook", khi: "toan_chu", phai: true, link: FB_TINH,
      chu: "{toan_chu} cảnh chỉ có chữ. Video chủ yếu là chữ thì không được trả tiền: hãy bấm «✨ Tự ghép hình», thêm ảnh hoặc biểu đồ." },
    { noi: "Facebook", khi: "du_hinh", link: FB_TINH,
      chu: "Không trả tiền cho video chủ yếu là hình có chữ đè lên, hoặc trình chiếu ảnh tĩnh. Hãy để hình, biểu đồ và lời giảng là chính, chữ là phụ." },
    { noi: "Facebook", khi: "luon", link: FB_GOC, chu: "Phải là nội dung gốc, không đăng hàng loạt nội dung lặp lại." },
    { noi: "TikTok", khi: "may", phai: true, link: TT_NHAN_AI,
      chu: "Phải bật nhãn AI khi đăng, vì giọng máy đọc nghe như thật. TikTok nói nhãn không làm giảm lượt phát." },
    { noi: "TikTok", khi: "doc_ngan", link: TT_QUY,
      chu: "Video dọc này chưa dài hơn 1 phút nên không vào được quỹ thưởng. Quỹ này hiện cũng chưa mở cho Việt Nam." },
    { noi: "TikTok", khi: "luon", link: TT_QUY, chu: "Video kiểu trình chiếu bị coi là chất lượng thấp: hình cần chuyển động theo lời." },
    { noi: "Việt Nam", khi: "may", phai: true, link: VN_NHAN_AI,
      chu: "Đăng để kiếm tiền thì phải ghi rõ giọng do AI tạo. Ghi ở mô tả là được: bấm «Chép mô tả» bên dưới." },
    { noi: "Giọng không rõ nguồn", khi: "khong_ro", phai: true, link: VN_NHAN_AI,
      chu: "Có đoạn không rõ là giọng thật hay giọng AI (nạp từ file, hoặc thu bằng bản app cũ). Nếu là giọng AI thì bật nhãn ở Facebook, TikTok và ghi vào mô tả. Bạn tự thu thì không cần." },
    { noi: "Giọng tự thu", khi: "chi_mic", link: VN_NHAN_AI, chu: "Không cần nhãn AI cho phần giọng. Video không dùng AI thì đừng bật nhãn AI trên TikTok: gắn sai cũng là vi phạm." },
    { noi: "Ảnh", khi: "anh", link: YT_KHAI_AI, chu: "Có phải ảnh của bạn hoặc ảnh được phép dùng không? Nhớ ghi nguồn. Ảnh AI trông như thật thì phải khai báo khi đăng." }
  ];

  /* Từ của 4 nhóm chủ đề nhạy cảm. «~»: từ yếu, phải gặp 3 lần hoặc 2 từ yếu khác nhau mới tính.
     «^»: bỏ dấu thì trùng từ khác (tiền/tiến/tiện), nên bài gõ không dấu thì không dò từ này. */
  const NHOM = {
    "sức khỏe": "tốt cho sức khỏe, có lợi cho sức khỏe, hại sức khỏe, hại cho sức khỏe, cải thiện sức khỏe, sức khỏe tinh thần, sức khỏe tâm thần, ~sức khỏe, " +
      "chữa bệnh, trị bệnh, khám bệnh, phòng bệnh, mắc bệnh, ~bệnh, ~căn bệnh, ~bệnh viện, ~bệnh nhân, ~bác sĩ, điều trị, ~triệu chứng, ~chẩn đoán, " +
      "uống thuốc, đơn thuốc, kê đơn, thuốc ngủ, thuốc giảm đau, kháng sinh, ~thuốc^, thực phẩm chức năng, tác dụng phụ, vắc xin, vacxin, vaccine, tiêm chủng, " +
      "ung thư, tiểu đường, đái tháo đường, huyết áp, tim mạch, đột quỵ, nhồi máu, mỡ máu, cholesterol, gan nhiễm mỡ, dạ dày^, xương khớp, rối loạn tiền đình, " +
      "tiền mãn kinh, trầm cảm, rối loạn lo âu, mất ngủ, béo phì, giảm cân, giảm mỡ, ăn kiêng, nhịn ăn gián đoạn, mang thai, thai kỳ, ~bà bầu, " +
      "~dinh dưỡng, ~vitamin, ~calo, ~miễn dịch, ~đề kháng, ~đau đầu",
    "pháp luật": "pháp luật, luật pháp, luật sư, bộ luật, điều luật, dự luật, luật hình sự, luật dân sự, luật lao động, luật đất đai, luật nhà ở, luật hôn nhân, " +
      "luật doanh nghiệp, luật thuế, luật an ninh mạng, luật sở hữu trí tuệ, ~luật giao thông, ~luật mới, ~theo luật, tòa án, kiện tụng, khởi kiện, " +
      "trách nhiệm hình sự, tội hình sự, vụ án hình sự, phạt tù^, nghị định, di chúc^, ~ly hôn, ~hợp đồng, ~xử phạt, ~mức phạt, ~phạt tiền, ~tranh chấp, " +
      "~thừa kế, ~bồi thường^, ~khiếu nại, ~tố cáo, ~sổ đỏ",
    "tiền bạc": "tiền bạc, kiếm tiền, tiết kiệm tiền, gửi tiết kiệm, gửi tiền, tiêu tiền, quản lý tiền, vay tiền^, cho vay^, vay nợ^, khoản vay, ~trả nợ^, nợ xấu^, " +
      "lãi suất, lãi kép, tiền lãi^, tiền tệ, tiền ảo, tiền điện tử, tiền số^, dòng tiền^, tiền lương^, ~tiền^, bitcoin, crypto, forex, " +
      "đầu tư^, nhà đầu tư, quỹ đầu tư, đầu tư vào, chứng khoán, cổ phiếu, trái phiếu, bất động sản, giá vàng^, mua vàng, " +
      "tài chính^, tài chính cá nhân, quản lý tài chính, tự do tài chính, thu nhập thụ động, tăng thu nhập, ~thu nhập, chi tiêu^, quản lý chi tiêu, làm giàu, " +
      "thẻ tín dụng, tín dụng^, ~ngân hàng, ~bảo hiểm, lương hưu, nộp thuế, đóng thuế^, thuế thu nhập, ~thuế^, lạm phát, ~lợi nhuận, ~doanh thu, ~ngân sách",
    "chính trị": "chính trị, bầu cử, đảng cộng sản, đảng phái^, tổng bí thư, biểu tình, nhân quyền, biển đông, hoàng sa, trường sa, " +
      "~chính phủ, ~chính quyền, ~tổng thống, ~thủ tướng, ~chủ tịch nước, ~quốc hội, ~nghị sĩ, ~cử tri, ~dân chủ^, ~chủ quyền, ~đảo chính^"
  };

  // Cụm trông giống nhưng không phải chủ đề đó: gạch ra khỏi câu trước khi dò.
  const BO = {
    "sức khỏe": "liệt kê, thống kê, chúc sức khỏe, nhiều sức khỏe, dồi dào sức khỏe, bệnh lười, bệnh thành tích, bệnh sĩ, bệnh hình thức, bệnh ngôi sao, " +
      "thuốc nổ, thuốc súng, thuốc nhuộm, thuốc màu, thuốc thử, thuốc trừ sâu, liều thuốc tinh thần",
    "pháp luật": "kỷ luật, quy luật, định luật, luật chơi, luật bóng đá, luật thi đấu, luật cờ vua, luật hấp dẫn, luật nhân quả, luật bất thành văn, " +
      "phối hợp, kết hợp, tổ hợp, tập hợp, tích hợp, phù hợp, thích hợp, đề nghị, hội nghị, kiến nghị, kế thừa, tính thừa kế, lớp thừa kế",
    "tiền bạc": "tiền sử, tiền đề, tiền thân, tiền tố, tiền bối, tiền nhân, tiền nhiệm, tiền lệ, tiền tuyến, tiền tiêu, tiền đạo, tiền vệ, tiền phong, tiền đồ, tiền kiếp, " +
      "tiền sảnh, tiền trạm, tiền án, tiền sự, tiền tiến, tiền định, tiền đình, tiền mãn kinh, tiền tiểu đường, tiền ung thư, tiền sản, tiền xử lý, tiền kỳ, tiền giang, " +
      "tiền khởi nghĩa, tiền lâm sàng, tiền duyên, bắt đầu, ban đầu, đầu tư duy, đầu tư thời gian, đầu tư công sức, đầu tư tâm huyết, đầu tư cho bản thân, đầu tư vào bản thân, " +
      "đầu tư vấn, đề tài, trọng tài, nhân tài, thiên tài, làm giàu vốn từ, làm giàu kiến thức, làm giàu tâm hồn, làm giàu trí tuệ, " +
      "mũ bảo hiểm, nón bảo hiểm, ngân hàng đề, ngân hàng câu hỏi, ngân hàng máu, ngân hàng gen",
    "chính trị": "nhà trường, môi trường, cá nhân, hòn đảo, quần đảo, biển đông người, biển đông đúc, biển đông khách, biển đông vui, biển đông nghịt, trường sa mạc"
  };

  // «Khỏe» và «khoẻ» là một: dời dấu thanh về cuối chữ. Dấu câu thành «|» để cụm từ không nối qua 2 câu.
  function khoa(text) {
    const s = String(text || "").toLowerCase().normalize("NFD").replace(/[\p{L}\p{M}]+/gu, (w) => {
      let thanh = "";
      return w.replace(/[\u0300\u0301\u0303\u0309\u0323]/g, (c) => { thanh += c; return ""; }) + thanh;
    });
    return " " + s.replace(/[.,;:!?|()\n]+/g, " | ").replace(/[^\p{L}\p{M}\p{N}|]+/gu, " ").trim() + " ";
  }

  // 1 biểu thức cho cả danh sách, cụm dài đứng trước. Khoảng trắng 2 đầu = ranh giới từ (\b không hiểu chữ có dấu).
  function mau(list, doi) {
    const cum = [...new Set(list.map(doi))].sort((a, b) => b.length - a.length);
    return new RegExp(" (" + cum.join("|") + ")(?= )", "g");
  }

  const BANG = Object.entries(NHOM).map(([nhom, chu]) => {
    const tu = chu.split(", ").map((t) => ({ yeu: t[0] === "~", canDau: t.endsWith("^"), chu: t.replace(/[~^]/g, "") })), bo = BO[nhom].split(", ");
    const lam = (list, doi) => ({ bo: mau(bo, doi), manh: mau(list.filter((t) => !t.yeu).map((t) => t.chu), doi), yeu: mau(list.filter((t) => t.yeu).map((t) => t.chu), doi) });
    return { nhom, coDau: lam(tu, (t) => khoa(t).trim()), khongDau: lam(tu.filter((t) => !t.canDau), Core.stripMarks) };
  });

  // Dòng gõ không dấu: gần như không chữ nào có dấu (chừa vài chữ lẻ trong 1 dòng dài).
  function thieuDau(line) {
    const tu = line.split(/\s+/).filter(Boolean);
    return tu.filter((w) => /đ|[\u0300-\u036f]/.test(w.toLowerCase().normalize("NFD"))).length < tu.length * 0.1;
  }

  // → [{nhom, dong: [số dòng, đếm từ 1]}], rỗng = không thấy chủ đề nhạy cảm.
  function chuDe(script) {
    const gap = BANG.map((b) => ({ nhom: b.nhom, manh: 0, yeu: 0, tuYeu: new Set(), dong: [] }));
    String(script || "").replace(/\r\n?/g, "\n").split("\n").forEach((raw, i) => {
      const line = raw.replace(/\{[^{}]*\}/g, " ").replace(/\S+\.(?:png|jpe?g|webp)\b/gi, " ");   // thẻ hình của kho và tên file ảnh không phải lời
      if (!line.trim()) return;
      const kieu = thieuDau(line) ? "khongDau" : "coDau", cau = khoa(kieu === "coDau" ? line : Core.stripMarks(line));
      BANG.forEach((b, k) => {
        const g = gap[k], { bo, manh, yeu } = b[kieu], chu = cau.replace(bo, " |");
        const m = [...chu.matchAll(manh)].length, y = [...chu.replace(manh, " |").matchAll(yeu)].map((x) => x[1]);   // từ mạnh trước: «trả nợ xấu» phải ra «nợ xấu»
        g.manh += m;
        g.yeu += y.length;
        y.forEach((tu) => g.tuYeu.add(tu));
        if (m || y.length) g.dong.push(i + 1);
      });
    });
    return gap.filter((g) => g.manh || g.yeu >= 3 || g.tuYeu.size >= 2).map((g) => ({ nhom: g.nhom, dong: g.dong }));
  }

  // ---------- giống các video trước ----------
  function cum3(scenes) {
    const tu = scenes.flatMap((s) => s.beats.flatMap((b) => [b.text, b.say])).map((t) => khoa(String(t || "").replace(/\{[^{}]*\}/g, " "))).join(" ").split(/[\s|]+/).filter(Boolean);
    return new Set(tu.slice(2).map((t, i) => tu[i] + " " + tu[i + 1] + " " + t));
  }

  // Phần loại cảnh giống nhau theo đúng thứ tự (0..1): dãy con chung dài nhất / dãy dài hơn.
  function giongThuTu(a, b) {
    let truoc = new Array(b.length + 1).fill(0);
    for (const x of a) {
      const nay = [0];
      b.forEach((y, j) => { nay.push(x === y ? truoc[j] + 1 : Math.max(truoc[j + 1], nay[j])); });
      truoc = nay;
    }
    return truoc[b.length] / Math.max(a.length, b.length, 1);
  }

  /* v, từng video trước: {script, theme}. → {loi: [{title, phan}] trùng từ nửa số cụm 3 chữ, hinh: [title] cùng kiểu hình và cùng thứ tự cảnh}.
     Ngưỡng là mức khởi đầu, chỉnh lại khi có từ 10 video thật. */
  function giong(v, truoc) {
    const nay = Core.parseScript(v.script).scenes, cum = cum3(nay), loai = nay.map((s) => s.type), loi = [], hinh = [];
    for (const t of truoc || []) {
      const canh = Core.parseScript(t.script).scenes, cu = cum3(canh);
      const phan = cum.size >= 8 ? [...cum].filter((c) => cu.has(c)).length / cum.size : 0;
      if (phan >= 0.5) loi.push({ title: t.title, phan });
      if (v.theme && v.theme === t.theme && Math.min(loai.length, canh.length) >= 5 && giongThuTu(loai, canh.map((s) => s.type)) >= 0.8) hinh.push(t.title);
    }
    return { loi: loi.sort((a, b) => b.phan - a.phan), hinh: hinh.length >= 3 ? hinh : [] };
  }

  // Quá nửa số cảnh (không tính cảnh tiêu đề) chỉ có chữ, không hình, ảnh, biểu đồ, số → "3/4", không thì "".
  const LOAI_CHU = ["bullets", "quote", "kinetic", "compare", "code"];
  function toanChu(scenes) {
    const canh = scenes.filter((s) => s.type !== "title");
    const chu = canh.filter((s) => LOAI_CHU.includes(s.type) && !s.beats.some((b) => b.pic || (b.cues || []).some((c) => c.pic)));
    return chu.length * 2 > canh.length ? chu.length + "/" + canh.length : "";
  }

  // ---------- gộp thành việc phải làm ----------
  const dongChu = (d) => "dòng " + d.slice(0, 5).join(", ") + (d.length > 5 ? "…" : "");
  const keNhom = (nhom) => nhom.map((n) => n.nhom + " (" + dongChu(n.dong) + ")").join(", ");

  // v: {script, theme, aspect, giay, giong: {may, mic, khong_ro} giây} → [{noi, chu, link, phai}]
  function soat(v, truoc) {
    const g = v.giong || {}, co = (k) => g[k] > 0.05, nhom = chuDe(v.script), trung = giong(v, truoc), ke = [], canh = Core.parseScript(v.script).scenes, chu = toanChu(canh);
    if (trung.loi.length) ke.push("Lời trùng " + Math.round(trung.loi[0].phan * 100) + "% với video «" + trung.loi[0].title + "»");
    if (trung.hinh.length) ke.push((ke.length ? "kiểu hình và thứ tự cảnh" : "Kiểu hình và thứ tự cảnh") + " giống " + trung.hinh.length + " video trước");
    const dung = {
      luon: true, may: co("may"), khong_ro: co("khong_ro"), chi_mic: co("mic") && !co("may") && !co("khong_ro"),
      nhay_cam: nhom.length > 0, giong_nhau: ke.length > 0, doc_ngan: v.aspect === "9:16" && v.giay > 0 && v.giay <= 60,
      toan_chu: !!chu, du_hinh: !chu,
      anh: canh.some((s) => s.beats.some((b) => b.kind === "image"))
    };
    const dem = {};
    const cua = (l) => nhom.filter((n) => !l.nhom || l.nhom.includes(n.nhom));
    const hop = LUAT.filter((l) => dung[l.khi] && (l.khi !== "nhay_cam" || cua(l).length));
    hop.forEach((l) => { if (l.phai) dem[l.noi] = (dem[l.noi] || 0) + 1; });
    return hop.filter((l) => l.phai || (dem[l.noi] = (dem[l.noi] || 0) + 1) <= 3)
      .map((l) => ({ noi: l.noi, link: l.link, phai: !!l.phai, chu: l.chu.replace("{nhom}", () => keNhom(cua(l))).replace("{giong_nhau}", () => ke.join(", ")).replace("{toan_chu}", chu) }));
  }

  const CAU_AI = "Giọng đọc trong video được tạo bằng AI từ giọng của chính tôi.";
  function moTa(title, v) {
    const anh = Core.parseScript(v.script).scenes.some((s) => s.beats.some((b) => b.kind === "image"));
    return [String(title || "").trim() || "Tên video", v.giong && v.giong.may > 0.05 ? CAU_AI : "",
      "Nguồn tham khảo:\n- ", anh ? "Nguồn ảnh:\n- " : ""].filter(Boolean).join("\n\n");
  }

  // Xuất lại: giữ nguyên chữ bạn đã sửa, chỉ thêm/bỏ câu khai báo giọng AI cho khớp video mới.
  function giuMoTa(cu, v) {
    const may = !!v.giong && v.giong.may > 0.05, co = cu.includes(CAU_AI);
    if (may === co) return cu;
    if (!may) return cu.replace(CAU_AI, "").replace(/\n{3,}/g, "\n\n").trim();
    const [dau, ...sau] = cu.split("\n");
    return [dau, "", CAU_AI, ...(sau.length && sau[0].trim() ? [""] : []), ...sau].join("\n");
  }

  // today: Date. "" = luật còn mới; quá 30 ngày thì trả câu nhắc.
  function hanLuat(today) {
    const [d, m, y] = NGAY_TRA.split("/").map(Number);
    const tuoi = Math.round((Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()) - Date.UTC(y, m - 1, d)) / 864e5);
    return tuoi > HAN ? "Luật tra lần cuối ngày " + NGAY_TRA + ", đã quá 1 tháng, mở Claude gõ /cap-nhat-luat" : "";
  }

  // ---------- phần hiện ----------
  function xemLuat(link) {
    const a = el("a", "", "Xem luật");
    a.href = link;
    a.target = "_blank";
    a.rel = "noopener";
    return a;
  }

  function keGiong(v) {
    const ten = { may: "máy đọc", mic: "tự thu", khong_ro: "không rõ nguồn" };
    const ke = Object.keys(ten).filter((k) => v.giong[k] > 0.05).map((k) => ten[k] + (v.uoc && k === "khong_ro" ? "" : " " + Math.max(1, Math.round(v.giong[k])) + " giây"));
    return "Giọng trong video: " + (ke.join(" · ") || "không có") + (v.uoc ? " (ước tính, vì video xuất bằng bản cũ)" : "") + ".";
  }

  // hooks: isOpen(id dự án) · title() · total() số giây của bản đang mở, cho video cũ chưa ghi độ dài
  function create($, hooks) {
    const box = $("moLuatOut");
    let luot = 0, daSoat = null, dangMo = "";

    // Mô tả bạn đã sửa của từng dự án, giữ trong trình duyệt. Xóa trắng ô = lần sau lấy lại mẫu.
    const khoaMoTa = (id) => "avs-mo-ta-" + id;
    function nho(id) { try { return (localStorage.getItem(khoaMoTa(id)) || "").trim(); } catch (err) { return ""; } }
    $("moMoTa").addEventListener("input", () => {
      if (dangMo) try { localStorage.setItem(khoaMoTa(dangMo), $("moMoTa").value); } catch (err) { /* trình duyệt cấm lưu: vẫn chép được */ }
    });

    const han = hanLuat(new Date());
    $("moLuatHan").textContent = han;
    $("moLuatHan").hidden = !han;

    // Lúc viết: chỉ hiện khi kịch bản chạm chủ đề nhạy cảm.
    function viet(script) {
      if (script === daSoat) return;
      daSoat = script;
      const nhom = chuDe(script), l = LUAT.find((x) => x.khi === "nhay_cam");
      $("moChuDe").hidden = !nhom.length;
      $("moChuDe").replaceChildren(...(nhom.length ? ["⚠ " + l.chu.replace("{nhom}", () => keNhom(nhom)) + " ", xemLuat(l.link)] : []));
    }

    // Sau khi xuất, hoặc mở lại dự án đã có video: soát đúng video đó.
    async function show(id, name) {
      const no = ++luot;
      $("moLuat").hidden = true;
      let got = null, loi = "";
      try { got = await global.MotionApi.call("GET", "/" + id + "/luat?name=" + encodeURIComponent(name)); } catch (err) { loi = err.message; }
      if (no !== luot || !hooks.isOpen(id)) return;
      const v = got && got.video;
      $("moLuat").hidden = false;
      $("moMoTa").hidden = $("moMoTaChep").hidden = !v;
      $("moMoTaNote").textContent = "";
      if (!v) { box.replaceChildren(el("p", "mo-say", "Chưa soát được video này" + (loi ? ": " + loi : "."))); return; }
      box.replaceChildren(el("p", "mo-say", keGiong(v)), ...soat({ ...v, giay: v.giay || hooks.total() }, got.truoc).map((l) => {
        const p = el("p", "mo-rv" + (l.phai ? " mo-warn" : ""));
        p.append(el("strong", "", l.noi + ": "), l.chu + " ", xemLuat(l.link));
        return p;
      }), el("p", "mo-say", "Luật tra ngày " + NGAY_TRA + ". Bảng này chỉ để nhắc, không chắc chắn đủ mọi luật."));
      const cu = nho(id);
      $("moMoTa").value = cu ? giuMoTa(cu, v) : moTa(hooks.title(), v);
      dangMo = id;
    }

    $("moMoTaChep").addEventListener("click", async () => {
      const o = $("moMoTa");
      let ok = true;
      try { await navigator.clipboard.writeText(o.value); } catch (err) {   // trình duyệt không cho: chép qua ô chữ
        o.select();
        ok = document.execCommand("copy");
      }
      $("moMoTaNote").textContent = ok ? "Đã chép. Nhớ điền nguồn." : "Trình duyệt không cho chép. Bôi đen ô chữ rồi bấm Ctrl+C.";
    });
    return { viet, show };
  }

  global.MotionLuat = { NGAY_TRA, LUAT, chuDe, giong, soat, moTa, giuMoTa, hanLuat, create };
})(window);
