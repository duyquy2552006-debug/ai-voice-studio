/* MotionReview — «🔎 AI chấm» video vừa xuất: chữ nghi đọc sai, điểm hình, chỗ nên sửa. Bấm số giây là nhảy tới chỗ đó.
   Chữ của AI chỉ đi qua textContent. Chỉ gửi video đi khi bạn bấm. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;
  const { el, mmss } = global.MotionList;
  const SCORES = { minh_hoa: "Minh họa", bo_cuc: "Bố cục", de_doc: "Dễ đọc", nhip: "Nhịp đổi cảnh", khop_tieng: "Khớp tiếng" };

  function rules() {
    return Core.SCENE_TYPES.map((t) => "- " + t.label + ": " + t.rule).join("\n");
  }

  // 2 điều dễ mất kiếm tiền mà AI nhìn/nghe được. Bản chấm cũ chưa có mục này, hoặc AI bỏ câu nào thì không hiện câu đó.
  function rulesPart(luat, row) {
    const out = [], { advice, still } = luat || {};
    if (Array.isArray(advice)) {
      for (const a of advice) out.push(row(a.sec, el("strong", "", "Nghe như chuyên gia khuyên: "), "«" + a.what + "» → kể trải nghiệm của bạn hoặc giải thích có nguồn."));
      if (!advice.length) out.push(el("p", "mo-say", "AI không nghe thấy câu nào khuyên như chuyên gia."));
    }
    if (Array.isArray(still)) {
      for (const s of still) out.push(row(s.from, el("strong", "", "Hình đứng im "), Math.round(s.to - s.from) + " giây → thêm hình hoặc chia cảnh."));
      if (!still.length) out.push(el("p", "mo-say", "AI không thấy đoạn nào hình đứng im lâu."));
    }
    return out.length ? [el("h4", "", "Luật kiếm tiền"), ...out, el("p", "mo-say", "AI có thể sót, bạn vẫn nên tự xem lại trước khi đăng.")] : [];
  }

  // got: câu trả lời của máy chủ · jump(giây) → danh sách phần tử để hiện
  function show(got, jump) {
    const row = (sec, ...parts) => {
      const line = el("p", "mo-rv");
      if (sec !== null) {
        const b = el("button", "btn btn-sm", mmss(sec));
        b.type = "button";
        b.title = "Xem lại chỗ này";
        b.addEventListener("click", () => jump(sec));
        line.append(b, " ");
      }
      line.append(...parts);
      return line;
    };
    const out = [], errors = got.errors || {};
    out.push(el("h4", "", "Nghi đọc sai"));
    if (!got.voice) out.push(el("p", "mo-say", "Chưa so được lời: " + errors.voice + "."));
    else if (!got.voice.diffs.length) out.push(el("p", "mo-say", "Không thấy chỗ nào. Giọng hay hay dở thì bạn vẫn phải tự nghe."));
    else {
      out.push(el("p", "mo-say", "Bấm số giây để nghe lại. Từ tiếng Anh, tên riêng có thể bị báo nhầm."));
      for (const d of got.voice.diffs) {
        const near = d.before ? "sau «" + d.before + "»: " : "";
        out.push(row(d.sec, near + (!d.got ? "không nghe thấy «" + d.want + "»" : !d.want ? "thừa «" + d.got + "»" : "phải là «" + d.want + "», nghe thành «" + d.got + "»")));
      }
    }
    out.push(el("h4", "", "Hình"));
    if (!got.view) { out.push(el("p", "mo-say", "Chưa chấm được hình: " + errors.view + ".")); return out; }
    const marks = Object.keys(SCORES).filter((k) => got.view.scores[k]).map((k) => SCORES[k] + " " + got.view.scores[k] + "/5");
    if (marks.length) out.push(el("p", "", marks.join(" · ")), el("p", "mo-say", "AI chấm khó và có thể lệch 1 điểm mỗi lần, chỉ để tham khảo."));
    for (const i of got.view.issues) out.push(row(i.sec, el("strong", "", (i.heavy ? "Nặng: " : "Nhẹ: ")), i.what + (i.fix ? " → " + i.fix : "")));
    return out.concat(rulesPart(got.view.luat, row));
  }

  // hooks: seek(giây) · mark() dấu của lời + giọng đang mở · script() · isOpen(id dự án) · done(video) hiện khung «đã xuất» · setStatus(chữ)
  function create($, hooks) {
    let video = null;     // video đang mời chấm {id, name, script, mark, old}
    let running = null;   // video đang được chấm
    const button = $("moReview"), box = $("moReviewOut");
    const same = (a, b) => !!a && !!b && a.id === b.id && a.name === b.name;
    const say = (s) => box.replaceChildren(el("p", "mo-say", s));
    const changed = (v) => v.old || hooks.mark() !== v.mark;
    const WAIT = "AI đang nghe và xem video, chừng 1 phút (video dài thì lâu hơn). Bạn cứ làm việc khác.";

    const now = () => ({ script: hooks.script(), mark: hooks.mark() });

    function paint(v, got) {
      const list = show(got, (sec) => {
        hooks.seek(sec);
        if (changed(v)) hooks.setStatus("Lời hoặc giọng đã đổi sau khi xuất nên chỗ này có thể lệch. Xem đúng thì bấm «▶ Xem video».");
      });
      if (changed(v)) list.unshift(el("p", "mo-warn", "Dự án đã sửa sau khi xuất: số giây có thể lệch."));
      box.replaceChildren(...list);
    }

    function offer(v, got) {
      video = v;
      button.disabled = same(running, v);
      if (button.disabled) say(WAIT);
      else if (got) paint(v, got);
      else box.replaceChildren();
    }

    // Mở dự án: hiện lại video xuất gần nhất và lần chấm của nó. Hỏng thì thôi, không chặn việc mở dự án.
    async function reopen(id) {
      video = null;
      if (!id) return;
      const got = await global.MotionApi.call("GET", "/" + id + "/review").catch(() => null);
      if (!got || !got.video || video || !hooks.isOpen(id)) return;   // vừa xuất xong bản mới hoặc đã sang dự án khác
      hooks.done(got.video);
      offer({ id, name: got.video.name, ...(got.source || now()), old: got.changed }, got.review);
    }

    button.addEventListener("click", async () => {
      const v = video;
      if (!v || running) { if (running) say("Đang chấm một video khác. Đợi lượt đó xong."); return; }
      running = v;
      button.disabled = true;
      say(WAIT);
      let got = null, fail = "";
      try {
        got = await global.MotionApi.call("POST", "/" + v.id + "/review", { name: v.name, script: v.script, rules: rules() });
      } catch (err) { fail = "Lỗi: " + err.message; }
      running = null;
      if (got && video && video.id === v.id && !same(video, v)) {   // vừa xuất thêm bản mới của chính dự án này
        paint(v, got);
        box.prepend(el("p", "mo-warn", "Kết quả này là của bản xuất trước. Bấm chấm lại để chấm bản mới."));
        return;
      }
      if (!same(video, v)) {   // đang mở dự án khác: máy chủ đã cất kết quả
        hooks.setStatus(got ? "AI đã chấm xong video trước. Mở lại dự án đó để xem." : "AI chưa chấm được video trước. " + fail);
        return;
      }
      button.disabled = false;
      if (got) { paint(video, got); hooks.setStatus("AI đã chấm xong, xem dưới nút «🔎 AI chấm»."); } else say(fail);
    });
    return { offer, reopen, now };
  }

  global.MotionReview = { create, show, rules };
})(window);
