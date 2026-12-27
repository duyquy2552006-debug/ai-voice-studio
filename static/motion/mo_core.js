/* MotionCore — hàm thuần của trang video kiến thức (static/video.html). Spec: docs/specs/video_kien_thuc.md.
   Không đụng DOM, cấm Math.random/Date.now: cùng đầu vào → cùng kết quả, để bản xuất trùng bản xem trước. */
(function (global) {
  "use strict";

  // ---------- chữ ----------
  function stripMarks(s) {
    return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
  }

  const tagKey = (raw) => stripMarks(raw).replace(/\s+/g, " ").trim();

  function splitPipe(s) {
    const i = s.indexOf("|");
    return i < 0 ? [s.trim(), ""] : [s.slice(0, i).trim(), s.slice(i + 1).trim()];
  }

  // Lời sẽ đọc của 1 nhịp: lời ghi riêng, không có thì đọc chính chữ hiện.
  function spokenText(beat) {
    const s = (beat && (beat.say || beat.text)) || "";
    return s.replace(/\*\*/g, "").replace(/\s*\|\s*/g, ", ").trim();
  }

  // Khối ``` code ```: mở bằng ``` + tên ngôn ngữ, chỉ đóng bằng ``` trần. fenceStep(đang trong khối, dòng) → sau dòng này còn trong khối không.
  const isFence = (s) => /^```[\w+#.-]*$/.test(s.trim());
  const fenceStep = (open, s) => (open ? s.trim() !== "```" : isFence(s));

  // ---------- số (kiểu Việt: 1.200 = nghìn, 3,5 = thập phân) ----------
  function parseStatValue(raw) {
    const v = String(raw || "").trim();
    const m = /^(.*?)(-?\d+(?:[.,]\d+)*)(.*)$/.exec(v);
    if (!m) return { num: null, decimals: 0, prefix: "", suffix: "" };
    const s = m[2];
    let norm;
    // Nhóm nghìn không bắt đầu bằng 0 (0.125 là thập phân); 1 dấu phẩy là thập phân kiểu Việt (3,142).
    if (/^-?[1-9]\d{0,2}(\.\d{3})+(,\d+)?$/.test(s)) norm = s.replace(/\./g, "").replace(",", ".");
    else if (/^-?[1-9]\d{0,2}(?:(?:,\d{3}){2,}(?:\.\d+)?|,\d{3}\.\d+)$/.test(s)) norm = s.replace(/,/g, "");
    else norm = s.replace(",", ".");
    const num = Number(norm);
    if (!isFinite(num)) return { num: null, decimals: 0, prefix: "", suffix: "" };
    const dot = norm.indexOf(".");
    return { num, decimals: dot < 0 ? 0 : norm.length - dot - 1, prefix: m[1], suffix: m[3] };
  }

  // Viết số n theo đúng kiểu người dùng gõ (beat.value): "2024" không chấm nghìn, "1.200" có, "3.5" giữ dấu chấm.
  function formatLike(n, beat) {
    const v = String(beat.value), d = beat.decimals || 0;
    const typed = v.slice((beat.prefix || "").length, v.length - (beat.suffix || "").length);
    const int = d ? typed.slice(0, -d - 1) : typed;
    const sep = d ? typed.charAt(typed.length - d - 1) : "";
    const group = (/[.,]/.exec(int) || [""])[0];
    const [i, f] = Math.abs(n).toFixed(d).split(".");
    const neg = n < 0 && /[1-9]/.test(i + (f || ""));
    return (beat.prefix || "") + (neg ? "-" : "") + i.replace(/\B(?=(\d{3})+(?!\d))/g, group) + (f ? sep + f : "") + (beat.suffix || "");
  }

  // ---------- bảng loại cảnh ----------
  // Mỗi loại cảnh = 1 mục: cú pháp (match → nhịp), chữ hướng dẫn, luật cho prompt AI (GĐ7).
  // Cờ (loại nào cũng phải khai, test_motion_co kiểm): shape = dáng ở kiểu hình mới (intro tiêu đề, punch chữ chốt, split 2 nửa, panel đặt trên thẻ lớn);
  // colIcons: cột màu hiện hình từng mục; autoPics: được tự ghép hình; textOnly: chỉ có chữ; item: nhịp nhận {hình}; tagHead: sau [ký hiệu] là pic|file|rows; demo: có mẫu ở MotionKho.
  // Hàm vẽ cùng id ở mo_scenes.js. Loại có tài liệu kèm (ảnh, biểu đồ, code) ở mo_types.js + mo_scenes2.js.
  // match(line) trả {beats, newScene?, heading?} hoặc null. cont(line): dòng nối tiếp riêng của loại này.
  const SCENE_TYPES = [
    {
      id: "title", label: "Tiêu đề", shape: "intro", colIcons: true, autoPics: true, textOnly: false, item: "", tagHead: "", demo: false, syntax: "# Tên video · ## Tên phần",
      rule: "Dòng '# ' là tên video (cảnh mở đầu). Dòng '## ' mở một phần mới; nội dung ngay sau nó thuộc phần đó.",
      match(line) {
        const m = /^(#{1,2})\s+(.+)$/.exec(line);
        if (!m) return null;
        const level = m[1].length;
        return { newScene: true, heading: level === 2, beats: [{ kind: "title", text: m[2].trim(), level }] };
      }
    },
    {
      id: "bullets", label: "Gạch đầu dòng", shape: "", colIcons: true, autoPics: true, textOnly: true, item: "bullet", tagHead: "", demo: true, syntax: "- ý (mỗi dòng 1 nhịp)",
      rule: "Mỗi dòng '- ' là một ý ngắn (dưới 8 chữ), hiện lần lượt.",
      match(line) {
        const m = /^[-*•]\s+(.+)$/.exec(line);
        return m ? { beats: [{ kind: "bullet", text: m[1].trim() }] } : null;
      }
    },
    {
      id: "quote", label: "Trích dẫn", shape: "panel", colIcons: true, autoPics: true, textOnly: true, item: "", tagHead: "", demo: true, syntax: "> câu trích",
      rule: "Dòng '> ' là câu trích dẫn hoặc câu nói đáng nhớ.",
      match(line) {
        const m = /^>\s*(.+)$/.exec(line);
        return m ? { beats: [{ kind: "quote", text: m[1].trim() }] } : null;
      }
    },
    {
      id: "stat", label: "Số chạy", shape: "", colIcons: true, autoPics: true, textOnly: false, item: "", tagHead: "", demo: true, syntax: "[số] 75% | người dùng điện thoại",
      rule: "'[số] giá trị | ý nghĩa': con số chạy từ 0 tới giá trị.",
      tag: "so",
      match(line, rest) {
        const [value, label] = splitPipe(rest);
        if (!value) return null;
        return { beats: [Object.assign({ kind: "stat", text: label ? value + " | " + label : value, value, label },
          parseStatValue(value))] };
      }
    },
    {
      id: "compare", label: "So sánh", shape: "split", colIcons: true, autoPics: true, textOnly: true, item: "", tagHead: "", demo: true, syntax: "[so sánh] Trước | Sau, rồi các dòng - a | b",
      rule: "'[so sánh] Cột trái | Cột phải', sau đó mỗi dòng '- trái | phải' là một hàng (mọi dòng '- ' sau đó vẫn thuộc bảng tới khi gặp ký hiệu khác).",
      tag: "so sanh",
      match(line, rest) {
        const [left, right] = splitPipe(rest);
        return { newScene: true, beats: [{ kind: "head", text: rest.trim(), left, right }] };
      },
      cont(line) {
        const m = /^[-*•]\s+(.+)$/.exec(line);
        if (!m) return null;
        const [left, right] = splitPipe(m[1]);
        return { beats: [{ kind: "row", text: m[1].trim(), left, right }] };
      }
    },
    {
      id: "diagram", label: "Sơ đồ", shape: "", colIcons: true, autoPics: true, textOnly: false, item: "node", tagHead: "", demo: true, syntax: "[sơ đồ] A -> B -> C",
      rule: "'[sơ đồ] A -> B -> C': các hộp nối bằng mũi tên, mỗi hộp hiện 1 nhịp.",
      tag: "so do",
      match(line, rest) {
        const nodes = rest.split(/\s*(?:->|=>|→)\s*/).map((s) => s.trim()).filter(Boolean);
        if (!nodes.length) return null;
        return { newScene: true, beats: nodes.map((text) => ({ kind: "node", text })) };
      }
    },
    {
      id: "kinetic", label: "Chữ chốt", shape: "punch", colIcons: true, autoPics: true, textOnly: true, item: "", tagHead: "", demo: true, syntax: "**chữ chốt**",
      rule: "Dòng chỉ gồm '**chữ**' là câu chốt ngắn, chữ chuyển động to giữa màn hình.",
      match(line) {
        const m = /^((?:\{[^{}]+\}\s*)*)\*\*([^*]+)\*\*((?:\s*\{[^{}]+\})*)$/.exec(line);   // {tên}: thẻ của kho đồ họa
        return m ? { newScene: true, beats: [{ kind: "kinetic", text: (m[1] + m[2].trim() + m[3]).trim() }] } : null;
      }
    }
  ];

  // Trùng giới hạn của server (routes/motion_store.py): vượt thì không lưu được.
  const LIMITS = { scenes: 300, beats: 200 };

  const TYPE_BY_ID = Object.fromEntries(SCENE_TYPES.map((t) => [t.id, t]));
  const typeOf = (id) => TYPE_BY_ID[id] || {};

  // Thêm loại cảnh từ file khác (mo_types.js). check(cảnh) → [{line, msg}]: nhắc riêng của loại đó.
  function addType(t) { SCENE_TYPES.push(t); TYPE_BY_ID[t.id] = t; }
  const finishers = [];   // việc làm sau khi đọc xong kịch bản (mo_lib.js bóc thẻ hình): fn({title, scenes, warnings}, các dòng gốc)

  function matchLine(line) {
    const tagM = /^\[([^\]]+)\]\s*(.*)$/.exec(line);
    for (const t of SCENE_TYPES) {
      let r = null;
      if (t.tag) {
        if (tagM && tagKey(tagM[1]) === t.tag) r = t.match(line, tagM[2]);
      } else {
        r = t.match(line);
      }
      if (r) return Object.assign({ type: t.id }, r);
    }
    return null;
  }

  // ---------- đọc kịch bản ----------
  // Trả {title, scenes:[{type, title, line, beats:[{kind, text, say, line, ...}]}], warnings:[{line, msg}]}.
  function parseScript(src) {
    const lines = String(src || "").replace(/\r\n?/g, "\n").split("\n");
    const scenes = [];
    const warnings = [];
    let title = "";
    let section = "";   // tên phần ('## ') đang mở, gắn cho các cảnh sau nó
    let scene = null, lastBeat = null, bare = null;   // bare: nhịp tạm của dòng đầu không có ký hiệu
    let fence = null;   // đang ở giữa khối ``` code ```: {line, rows}

    function openScene(type, lineNo) {
      scene = { type, title: section, line: lineNo, beats: [] };
      scenes.push(scene);
      return scene;
    }

    function addBeats(beats, lineNo) {
      for (const b of beats) {
        const beat = Object.assign({ say: "", line: lineNo }, b);
        scene.beats.push(beat);
        lastBeat = beat;
      }
    }

    // '## Phần' chưa có nội dung → đổi thành loại của nội dung đầu tiên, tên phần thành nhịp 'heading'.
    function addContent(m, lineNo) {
      const bareHeading = scene && scene.type === "title" && scene.beats.length === 1 && scene.beats[0].level === 2;
      if (bareHeading) {
        scene.type = m.type;
        scene.title = scene.beats[0].text;
        scene.beats[0].kind = "heading";
        delete scene.beats[0].level;
      } else if (!scene || m.newScene || scene.type !== m.type) {
        openScene(m.type, lineNo);
      }
      addBeats(m.beats, lineNo);
    }

    function closeFence() {
      const { line, rows } = fence, code = rows.join("\n").replace(/^\n+|\n+$/g, "");
      fence = null;
      if (code) addContent({ type: "code", newScene: true, beats: [{ kind: "code", text: "Cùng xem đoạn code này.", code }] }, line);
    }

    lines.forEach((raw, idx) => {
      const lineNo = idx + 1;
      const line = raw.trim();
      if (fence) {
        if (!fenceStep(true, line)) closeFence();
        else fence.rows.push(raw.trimEnd());
        return;
      }
      if (isFence(line)) { fence = { line: lineNo, rows: [] }; return; }
      if (!line) return;

      const cont = scene && TYPE_BY_ID[scene.type] && TYPE_BY_ID[scene.type].cont ? TYPE_BY_ID[scene.type].cont(line, scene) : null;
      if (cont) return addBeats(cont.beats, lineNo);

      const m = matchLine(line);
      if (!m) {
        if (/^\[[^\]]+\]/.test(line)) warnings.push({ line: lineNo, msg: "Ký hiệu lạ, coi là lời đọc: " + line.slice(0, 40) });
        if (!lastBeat) {
          warnings.push({ line: lineNo, msg: "Lời đọc chưa có nhịp phía trên → tạm hiện thành chữ chốt." });
          openScene("kinetic", lineNo);
          addBeats([{ kind: "kinetic", text: line }], lineNo); bare = lastBeat;
          return;
        }
        if (lastBeat === bare && !bare.say) { bare.say = bare.text; bare.text = [bare.text, line].map((s) => s.replace(/\{[^{}]*\}\s*/g, "").trim()).find(Boolean) || bare.text; }   // dòng đầu cũng là lời đọc
        lastBeat.say = lastBeat.say ? lastBeat.say + " " + line : line;
        return;
      }

      if (m.type === "title") {
        const b = m.beats[0];
        if (b.level === 1 && !title) title = b.text;
        section = b.level === 1 ? "" : b.text;
        openScene("title", lineNo);
        addBeats(m.beats, lineNo);
        return;
      }

      addContent(m, lineNo);
    });
    if (fence) {
      warnings.push({ line: fence.line, msg: "Khối code chưa có dòng ``` để đóng." });
      closeFence();
    }

    if (scenes.length > LIMITS.scenes) {
      warnings.push({ line: scenes[LIMITS.scenes].line, msg: "Quá " + LIMITS.scenes + " cảnh, chưa lưu được: hãy chia thành nhiều video." });
    }
    scenes.forEach((s) => {
      if (TYPE_BY_ID[s.type] && TYPE_BY_ID[s.type].check) warnings.push(...TYPE_BY_ID[s.type].check(s));
      if (s.beats.length > LIMITS.beats) {
        warnings.push({ line: s.beats[LIMITS.beats].line, msg: "Cảnh quá " + LIMITS.beats + " nhịp, chưa lưu được: thêm dòng '## Tên phần' để tách cảnh." });
      }
    });
    const doc = { title, scenes, warnings };
    finishers.forEach((fn) => fn(doc, lines));
    return doc;
  }

  // ---------- âm tiết & giờ ước tính ----------
  // Tiếng Việt: 1 chữ = 1 âm tiết. Số đọc thành nhiều âm tiết (75 = "bảy mươi lăm"); chữ viết tắt đọc từng chữ cái.
  function countSyllables(text) {
    const toks = String(text || "").replace(/\*\*/g, "").match(/\d+(?:[.,]\d+)*|%|[\p{L}\p{M}]+/gu) || [];
    let n = 0;
    for (const t of toks) {
      if (t === "%") n += 2;
      else if (/^\d/.test(t)) {
        const d = t.replace(/\D/g, "").length;
        n += d <= 1 ? 1 : Math.round(d * 1.6);
      } else if (/^[A-Z]{2,5}$/.test(t)) n += t.length;
      else n += 1;
    }
    return n;
  }

  const TIMING_DEFAULTS = { rate: 4, minBeat: 1.0, beatGap: 0.25, sceneGap: 0.5 };

  function r3(x) { return Math.round(x * 1000) / 1000; }

  // Giờ ước tính khi chưa thu: âm tiết ÷ tốc độ đọc (âm tiết/giây). Không sửa scenes đầu vào.
  function estimateTiming(scenes, opts) {
    const o = Object.assign({}, TIMING_DEFAULTS, opts || {});
    const rate = Number(o.rate);
    o.rate = isFinite(rate) && rate > 0 ? Math.min(10, Math.max(1, rate)) : TIMING_DEFAULTS.rate;
    let t = 0;
    let end = 0;
    const out = (scenes || []).map((sc, i) => {
      if (i > 0) t = end + o.sceneGap;
      const start = t;
      const beats = (sc.beats || []).map((b) => {
        const syllables = countSyllables(spokenText(b));
        const dur = Math.max(o.minBeat, syllables / o.rate) + o.beatGap;
        const beat = { start: r3(t), dur: r3(dur), syllables };
        t += dur;
        return beat;
      });
      if (!beats.length) t += o.minBeat;
      end = t;
      return { start: r3(start), dur: r3(t - start), beats };
    });
    return { rate: o.rate, total: r3(end), scenes: out };
  }

  // ---------- chuyển động ----------
  function clamp01(t) { return t < 0 ? 0 : t > 1 ? 1 : t; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function progress(t, start, dur) { return dur > 0 ? clamp01((t - start) / dur) : (t >= start ? 1 : 0); }

  const EASE = {
    linear: (t) => t,
    outCubic: (t) => 1 - Math.pow(1 - t, 3),
    inOutCubic: (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
    outBack: (t) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); },
    outElastic: (t) => (t === 0 || t === 1 ? t : Math.pow(2, -10 * t) * Math.sin((t * 10 - 0.75) * (2 * Math.PI / 3)) + 1)
  };

  function ease(name, t) {
    const k = clamp01(t);
    // Hai đầu phải đúng 0 và 1: outBack(0) tính ra 2e-16, đủ để nét chưa tới lượt hiện thành 1 chấm.
    return k === 0 || k === 1 ? k : (EASE[name] || EASE.linear)(k);
  }

  // Số ngẫu nhiên có hạt giống (FNV-1a → mulberry32): cùng hạt giống → cùng dãy số.
  function hashSeed(seed) {
    if (typeof seed === "number" && isFinite(seed)) return seed >>> 0;
    let h = 0x811c9dc5;
    const s = String(seed);
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 0x01000193);
    }
    return h >>> 0;
  }

  function makeRng(seed) {
    let a = hashSeed(seed);
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const SAMPLE_SCRIPT = [
    "# 3 mẹo học nhanh gấp đôi",
    "Chào bạn, hôm nay mình chia sẻ ba {bóng đèn} mẹo học nhanh mà ai cũng làm được.",
    "",
    "## Vì sao học mãi không nhớ?",
    "- {sách} Chỉ đọc đi đọc lại",
    "Phần lớn chúng ta chỉ đọc đi đọc lại, và đó là cách kém hiệu quả nhất.",
    "- {câu hỏi} Không tự kiểm tra",
    "- {đồng hồ} Học dồn một lúc",
    "",
    "[số] 70% | quên sau 24 giờ nếu không ôn",
    "Theo đường cong quên lãng, sau một ngày {não} bạn quên khoảng {khoanh tròn} bảy mươi phần trăm.",
    "",
    "[so sánh] Học dồn | Học giãn cách",
    "- 1 buổi 5 giờ | 5 buổi, mỗi buổi 1 giờ",
    "- Nhớ 2 ngày | Nhớ nhiều tuần",
    "",
    "[vòng lặp] Học -> Tự kiểm tra -> Ôn lại",
    "Vòng lặp đơn giản: học, tự kiểm tra, rồi ôn lại đúng lúc sắp quên.",
    "",
    "> Lặp lại là mẹ của kỹ năng.",
    "",
    "**Bắt đầu ngay hôm nay**"
  ].join("\n");

  global.MotionCore = {
    SCENE_TYPES,
    addType,
    typeOf,
    isFence,
    fenceStep,
    onParsed: (fn) => finishers.push(fn),
    SAMPLE_SCRIPT,
    LIMITS,
    TIMING_DEFAULTS,
    parseScript,
    splitPipe,
    spokenText,
    parseStatValue,
    formatLike,
    countSyllables,
    estimateTiming,
    clamp01,
    lerp,
    progress,
    ease,
    EASE_NAMES: Object.keys(EASE),
    makeRng,
    stripMarks
  };
})(window);
