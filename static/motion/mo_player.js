/* MotionPlayer — khung xem trước: phát, dừng, kéo thời gian. Vẽ bằng đúng MotionScenes.renderFrame mà bản xuất dùng. */
(function (global) {
  "use strict";

  const Scenes = global.MotionScenes;

  // dom: {canvas, play (nút), seek (thanh kéo), clock (chữ giờ), onTime(giây, đang phát) gọi mỗi khung hình, onStuck() khi tiếng không chạy}; voice (nếu có): MotionVoice, có tiếng thì hình chạy theo tiếng.
  function create(dom, voice) {
    const ctx = dom.canvas.getContext("2d");
    let model = null;
    let t = 0;
    let from = null;   // đang xem ảnh tĩnh của 1 nhịp: bấm phát thì chạy từ đầu nhịp đó
    let playing = false;
    let locked = false;   // khóa nút khi đang thu hoặc đang nạp tiếng
    let sound = null;   // đồng hồ của tiếng đang phát
    let still0 = null;   // {t, now}: từ lúc nào tiếng đứng yên một chỗ
    let last = null;   // mốc giờ của khung hình trước (do requestAnimationFrame đưa)

    function total() { return model ? model.timing.total : 0; }

    function clock(sec) {
      const s = Math.floor(sec + 1e-6);
      return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
    }

    function draw() {
      if (!model) return;
      const { W, H } = model.frame;
      if (dom.canvas.width !== W || dom.canvas.height !== H) {
        dom.canvas.width = W;
        dom.canvas.height = H;
      }
      Scenes.renderFrame(ctx, model, t);
      dom.seek.value = String(t);
      const end = Math.round(total());   // làm tròn như dòng "ước tính" ở danh sách cảnh
      dom.clock.textContent = clock(t >= total() ? end : t) + " / " + clock(end);
      if (dom.onTime) dom.onTime(t, playing);
    }

    function setPlaying(on) {
      playing = on;
      last = still0 = null;
      dom.play.textContent = on ? "⏸ Dừng" : "▶ Phát";
      if (!on && sound) { sound = null; voice.stop(); }
    }

    function lock(on) {
      locked = on;
      dom.play.disabled = dom.seek.disabled = locked || !total();
    }

    function tick(now) {
      if (!playing) return;
      if (sound) {
        t = sound();
        if (!still0 || still0.t !== t) still0 = { t, now };
        else if (now - still0.now > 2000) {   // loa của máy không chạy: đừng để hình đứng im mà không báo
          setPlaying(false);
          voice.reset();
          if (dom.onStuck) dom.onStuck();
          return;
        }
      }
      else if (last !== null) t += (now - last) / 1000;
      last = now;
      if (t >= total()) {
        t = total();
        setPlaying(false);
      }
      draw();
      if (playing) global.requestAnimationFrame(tick);
    }

    // silent: chỉ chạy hình (video nháp lúc thu), chạy được cả khi nút đang khóa.
    function play(silent) {
      if (playing || !total() || (locked && !silent)) return;
      if (from !== null) t = Math.min(from, total());
      else if (t >= total() - 0.05) t = 0;
      from = null;
      setPlaying(true);
      sound = voice && !silent ? voice.start(t) : null;
      global.requestAnimationFrame(tick);
    }

    function pause() { if (playing) setPlaying(false); }

    // Ảnh tĩnh ở giây at, chỉ dùng khi đang dừng.
    function still(spot) {
      seek(spot.at);
      from = spot.from;
    }

    function seek(sec) {
      pause();   // tiếng phải bắt đầu lại từ chỗ mới
      from = null;
      t = Math.min(total(), Math.max(0, Number(sec) || 0));
      last = null;
      draw();
    }

    function setModel(m) {
      model = m;
      dom.seek.max = String(total());
      if (sound || !total()) pause();   // tiếng đang phát theo bản cũ
      lock(locked);
      t = Math.min(t, total());
      draw();
    }

    dom.play.addEventListener("click", () => { if (playing) pause(); else play(); });
    dom.seek.addEventListener("input", () => seek(dom.seek.value));

    return { setModel, seek, still, play, pause, draw, lock, isPlaying: () => playing, time: () => t };
  }

  global.MotionPlayer = { create };
})(window);
