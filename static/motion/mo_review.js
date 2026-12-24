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
    return out;
  }

  // hooks: seek(giây, id dự án), changed(kịch bản lúc xuất) → đã sửa sau khi xuất?
  function create($, hooks) {
    let video = null;   // {id, name, script}: video đang mời chấm
    const button = $("moReview"), box = $("moReviewOut");

    function offer(v) {
      video = v;
      button.disabled = false;
      box.replaceChildren();
    }

    button.addEventListener("click", async () => {
      const v = video;
      if (!v) return;
      const say = (s) => box.replaceChildren(el("p", "mo-say", s));
      button.disabled = true;
      say("AI đang nghe và xem video, chừng nửa phút tới 2 phút. Bạn cứ làm việc khác.");
      try {
        const got = await global.MotionApi.call("POST", "/" + v.id + "/review", { name: v.name, script: v.script, rules: rules() });
        if (video !== v) return;   // đã xuất video khác trong lúc chờ
        const list = show(got, (sec) => hooks.seek(sec, v.id));
        if (hooks.changed(v.script)) list.unshift(el("p", "mo-warn", "Kịch bản đã sửa sau khi xuất: số giây có thể lệch."));
        box.replaceChildren(...list);
      } catch (err) {
        if (video === v) say("Lỗi: " + err.message);
      } finally {
        if (video === v) button.disabled = false;
      }
    });
    return { offer };
  }

  global.MotionReview = { create, show, rules };
})(window);
