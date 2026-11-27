(function (global) {
  "use strict";

  const VOICE_PRESETS = [
    {
      id: "ke-chuyen-dem",
      label: "Kể chuyện đêm khuya (Nam trầm)",
      state: {
        voiceName: "Nam Kể Chuyện Đêm Khuya",
        gender: "male",
        age: 35,
        region: "north",
        resonance: "deep_chest",
        texture: "slightly_raspy",
        micStyle: "close_podcast",
        pacing: "slow_reflective",
        emotion: "warm_calm",
        role: "late-night storyteller and psychology podcast host",
        extraNotes: "Giọng ngực dày, nhấn nhẹ cuối câu, có khoảng lặng tinh tế để người nghe thư giãn."
      }
    },
    {
      id: "review-phim",
      label: "Review Phim / Kịch tính (Nam trẻ)",
      state: {
        voiceName: "Nam Review Phim Cuốn Hút",
        gender: "male",
        age: 27,
        region: "north",
        resonance: "balanced_baritone",
        texture: "crisp_articulate",
        micStyle: "broadcast_studio",
        pacing: "medium_dynamic",
        emotion: "dramatic_engaging",
        role: "captivating movie narrator and storyteller",
        extraNotes: "Nhấn mạnh ở các nút thắt câu chuyện, dứt khoát, không kéo dài lê thê."
      }
    },
    {
      id: "tin-tuc-kien-thuc",
      label: "Kiến thức / Tin tức (Nữ BTV)",
      state: {
        voiceName: "Nữ Biên Tập Viên Chuẩn",
        gender: "female",
        age: 30,
        region: "standard",
        resonance: "bright_clear",
        texture: "clean_smooth",
        micStyle: "broadcast_studio",
        pacing: "medium_steady",
        emotion: "authoritative_trustworthy",
        role: "professional news anchor and documentary narrator",
        extraNotes: "Phát âm tròn vành rõ chữ, giữ cao độ ổn định, tạo cảm giác tin cậy chuyên nghiệp."
      }
    },
    {
      id: "tam-su-chua-lanh",
      label: "Tâm sự / Chữa lành (Nữ ấm)",
      state: {
        voiceName: "Nữ Tâm Sự Ấm Áp",
        gender: "female",
        age: 26,
        region: "south",
        resonance: "warm_mid",
        texture: "soft_breathy",
        micStyle: "close_podcast",
        pacing: "slow_reflective",
        emotion: "gentle_empathetic",
        role: "empathetic wellness guide and audio diary host",
        extraNotes: "Ngọt ngào tự nhiên, nghe rõ hơi thở nhẹ nhàng gần gũi như trò chuyện bên tai."
      }
    },
    {
      id: "ban-hang-nang-luong",
      label: "Review Công nghệ (Năng lượng)",
      state: {
        voiceName: "Host Công Nghệ Trẻ Trung",
        gender: "male",
        age: 24,
        region: "south",
        resonance: "bright_clear",
        texture: "crisp_articulate",
        micStyle: "modern_creator",
        pacing: "fast_punchy",
        emotion: "upbeat_energetic",
        role: "energetic tech reviewer and content creator",
        extraNotes: "Tốc độ nhanh gọn, bắt tai ngay 3 giây đầu, phát âm rõ tên tiếng Anh xen kẽ tiếng Việt."
      }
    },
    {
      id: "tai-lieu-lich-su",
      label: "Tài liệu / Lịch sử (Nam uy lực)",
      state: {
        voiceName: "Nam Tài Liệu Hào Hùng",
        gender: "male",
        age: 46,
        region: "north",
        resonance: "deep_chest",
        texture: "velvet_authoritative",
        micStyle: "cinema_narration",
        pacing: "slow_measured",
        emotion: "solemn_epic",
        role: "senior historical documentary narrator",
        extraNotes: "Hào sảng, chắc nịch, có độ vang trầm hùng ở những đoạn cao trào."
      }
    }
  ];

  const GEMINI_PREBUILT_VOICES = [
    { id: "Charon", label: "Charon (Nam trầm ấm — Mặc định)" },
    { id: "Sulafat", label: "Sulafat (Nữ ấm áp — Mặc định)" },
    { id: "Kore", label: "Kore (Nữ rõ nét BTV)" },
    { id: "Puck", label: "Puck (Nam trẻ năng lượng)" },
    { id: "Aoede", label: "Aoede (Nữ nhẹ nhàng)" },
    { id: "Gacrux", label: "Gacrux (Nam trưởng thành)" },
    { id: "Vindemiatrix", label: "Vindemiatrix (Nữ êm dịu)" },
    { id: "Zephyr", label: "Zephyr (Thanh sáng)" }
  ];

  const SAMPLE_SCRIPTS = {
    golden: {
      title: "Bài đọc chuẩn 6 thanh điệu (~45 giây)",
      text:
        "Chào bạn, hãy thử hít một hơi thật sâu và lắng nghe câu chuyện nhỏ này trong buổi tối yên tĩnh.\n" +
        "Giữa nhịp sống hối hả ngoài kia, đôi khi ta quên mất rằng sự bình yên thật sự lại nằm ở những điều giản dị nhất: một tách trà ấm, cơn gió mát đầu mùa, và ánh đèn vàng dịu nhẹ.\n" +
        "Bạn có bao giờ tự hỏi, điều gì khiến một giọng nói trở nên đáng nhớ không? Không phải vì nó quá hoàn hảo, mà bởi từng quãng nghỉ đúng lúc, độ trầm ấm tự nhiên và cảm xúc chân thành gửi gắm trong mỗi câu chữ."
    },
    story: {
      title: "Mẫu tâm sự ngắn (~15 giây)",
      text:
        "Có những ngày, cả thế giới như chững lại chỉ vì một câu nói vu vơ. Nhưng rồi bạn sẽ nhận ra, người trưởng thành không phải là người không biết buồn, mà là người biết tự vỗ về mình sau giông bão."
    },
    tech: {
      title: "Mẫu review công nghệ (~15 giây)",
      text:
        "Tin được không? Chỉ với một chiếc laptop mỏng nhẹ không card đồ họa rời, bạn vẫn có thể tự thiết kế được một chất giọng AI mang đậm dấu ấn cá nhân trong chưa đầy năm phút."
    }
  };

  const MAPS = {
    gender: { male: { en: "male", vi: "Nam" }, female: { en: "female", vi: "Nữ" } },
    region: {
      north: { en: "native Northern Vietnamese (Hanoi standard accent, crisp distinction of all 6 tones)", vi: "Miền Bắc (chuẩn Hà Nội)" },
      south: { en: "native Southern Vietnamese (Saigon melodic intonation)", vi: "Miền Nam (Sài Gòn ngọt ấm)" },
      central: { en: "native Central Vietnamese accent", vi: "Miền Trung" },
      standard: { en: "standard broadcast Vietnamese (neutral, crystal-clear pronunciation)", vi: "Chuẩn phát thanh viên" }
    },
    resonance: {
      deep_chest: { en: "deep, resonant chest voice with rich low-end warmth", vi: "Trầm dày giọng ngực" },
      balanced_baritone: { en: "balanced warm mid-low register", vi: "Trung trầm cân bằng" },
      warm_mid: { en: "warm, intimate mid-range timbre", vi: "Trung ấm dịu dàng" },
      bright_clear: { en: "bright, clear, forward-placed voice", vi: "Thanh sáng rõ nét" }
    },
    texture: {
      clean_smooth: { en: "clean, silky smooth vocal cords", vi: "Trong trẻo mượt mà" },
      slightly_raspy: { en: "subtle natural rasp and lived-in breathy texture", vi: "Khàn nhẹ từng trải" },
      soft_breathy: { en: "soft, airy breath transitions between phrases", vi: "Mềm mại có hơi thở tự nhiên" },
      crisp_articulate: { en: "crisp, articulate consonant delivery", vi: "Sắc nét, nhả chữ dứt khoát" },
      velvet_authoritative: { en: "velvety, commanding vocal weight", vi: "Dày dặn, uy lực" }
    },
    micStyle: {
      close_podcast: { en: "close-mic podcast studio recording, zero room echo, warm proximity effect", vi: "Thu sát mic Podcast ấm áp" },
      broadcast_studio: { en: "treated broadcast booth, crisp studio clarity", vi: "Phòng thu phát thanh chuẩn" },
      modern_creator: { en: "modern YouTube condenser mic, punchy and present", vi: "Mic Creator hiện đại" },
      cinema_narration: { en: "cinematic documentary voiceover room, full-range acoustics", vi: "Thu thuyết minh điện ảnh" }
    },
    pacing: {
      slow_reflective: { en: "slow, unhurried pacing (~120 WPM) with thoughtful pauses", vi: "Chậm rãi sâu lắng" },
      slow_measured: { en: "measured, dignified cadence (~130 WPM)", vi: "Chậm chắc, có khoảng lặng" },
      medium_steady: { en: "steady conversational-broadcast pace (~150 WPM)", vi: "Vừa phải ổn định" },
      medium_dynamic: { en: "engaging dynamic storytelling pace (~165 WPM)", vi: "Nhịp linh hoạt cuốn hút" },
      fast_punchy: { en: "brisk, energetic pace (~180 WPM)", vi: "Nhanh gọn giàu năng lượng" }
    },
    emotion: {
      warm_calm: { en: "calm, soothing, emotionally grounded", vi: "Điềm tĩnh ấm áp" },
      dramatic_engaging: { en: "expressive storytelling energy with dynamic pitch contour", vi: "Kịch tính cuốn hút" },
      authoritative_trustworthy: { en: "confident, objective, credible", vi: "Uy tín chuyên nghiệp" },
      gentle_empathetic: { en: "tender, empathetic, comforting", vi: "Dịu dàng đồng cảm" },
      upbeat_energetic: { en: "enthusiastic, bright smile in the voice", vi: "Vui tươi hào hứng" },
      solemn_epic: { en: "grave, dignified, inspiring gravitas", vi: "Trang trọng hào hùng" }
    }
  };

  function getLabel(group, key, lang) {
    const g = MAPS[group];
    if (!g || !g[key]) return key;
    return g[key][lang] || g[key].en;
  }

  function buildGeminiStudioPrompt(s) {
    const baseLines = [
      `Voice Persona: A ${s.age}-year-old ${getLabel("gender", s.gender, "en")} ${s.role || "narrator"}.`,
      `Language & Accent: Speak in ${getLabel("region", s.region, "en")}. Preserve all six Vietnamese lexical tones accurately with natural everyday prosody.`,
      `Vocal Timbre & Texture: ${getLabel("resonance", s.resonance, "en")}; ${getLabel("texture", s.texture, "en")}.`,
      `Delivery & Pacing: ${getLabel("pacing", s.pacing, "en")}. Emotional tone is ${getLabel("emotion", s.emotion, "en")}.`,
      `Recording Environment: ${getLabel("micStyle", s.micStyle, "en")}.`,
      s.customStylePrompt ? `Reference Speaker Nuance: ${s.customStylePrompt}` : "",
      s.extraNotes ? `Additional Direction: ${s.extraNotes}` : ""
    ];
    const stylePrompt = baseLines.filter(Boolean).join("\n");

    const formattedScript = (s.script || SAMPLE_SCRIPTS.golden.text).trim();
    return {
      stylePrompt,
      formattedScript,
      fullCombined:
        "=== 1. STYLE INSTRUCTIONS / SPEECH METADATA (GOOGLE AI STUDIO — GEMINI 3.8 TTS) ===\n" +
        stylePrompt +
        "\n(Lưu ý: Gemini 3.8 TTS đọc nguyên văn phần Text bên dưới. Chỉ đặt thẻ <short pause>, <breath>, <sigh>, <laugh> trong ngoặc nhọn nếu muốn ngắt nhịp/cảm xúc.)\n" +
        "\n=== 2. TEXT SCRIPT ===\n" +
        formattedScript
    };
  }

  function buildClaudeDirectorPrompt(s) {
    const summaryVi = [
      `- Tên hồ sơ: ${s.voiceName || "Giọng tùy chỉnh"}`,
      `- Giới tính & Tuổi: ${getLabel("gender", s.gender, "vi")}, ${s.age} tuổi`,
      `- Vùng miền: ${getLabel("region", s.region, "vi")}`,
      `- Chất giọng: ${getLabel("resonance", s.resonance, "vi")} + ${getLabel("texture", s.texture, "vi")}`,
      `- Không gian mic: ${getLabel("micStyle", s.micStyle, "vi")}`,
      `- Nhịp & Cảm xúc: ${getLabel("pacing", s.pacing, "vi")} | ${getLabel("emotion", s.emotion, "vi")}`,
      s.extraNotes ? `- Ghi chú: ${s.extraNotes}` : ""
    ].filter(Boolean).join("\n");

    return (
      "Hãy đóng vai Đạo diễn Âm thanh & Biên kịch Giọng đọc tiếng Việt (tương thích Gemini 3.8 TTS & F5-TTS).\n" +
      "Tôi đang thiết kế nhân vật giọng đọc với thông số sau:\n" +
      summaryVi +
      "\n\nYêu cầu bạn làm giúp 2 việc:\n" +
      "1. Viết lại đoạn văn bản bên dưới sao cho đúng văn phong nói tự nhiên, chia câu vừa hơi thở, đặt dấu phẩy/chấm hợp lý và chèn thẻ `<short pause>` hoặc `<breath>` đúng chỗ nghỉ sâu (TUYỆT ĐỐI không viết ghi chú trong ngoặc đơn kiểu `(nghỉ nhẹ)` để tránh AI đọc thành tiếng; hãy phiên âm từ tiếng Anh/con số khó đọc).\n" +
      "2. Tạo thêm 2 biến thể Style Instructions tiếng Anh ngắn gọn (tách riêng khỏi lời thoại) để dán vào Google AI Studio (Gemini 3.8 TTS).\n\n" +
      "--- KỊCH BẢN GỐC ---\n" +
      (s.script || SAMPLE_SCRIPTS.golden.text).trim()
    );
  }

  function buildNotebookLMPrompt(s) {
    return (
      "Hãy tạo bản Audio Overview bằng tiếng Việt tự nhiên theo phong cách:\n" +
      `- Giọng chính: ${getLabel("gender", s.gender, "vi")} ${s.age} tuổi, ngữ điệu ${getLabel("region", s.region, "vi")}.\n` +
      `- Sắc thái: ${getLabel("emotion", s.emotion, "vi")}, tốc độ ${getLabel("pacing", s.pacing, "vi")}.\n` +
      "- Tránh giọng dịch máy hay lặp từ sáo rỗng; trò chuyện mượt mà, nhấn nhá tự nhiên.\n" +
      (s.extraNotes ? `- Lưu ý thêm: ${s.extraNotes}` : "")
    );
  }

  function buildMultiSourceBlendPrompt(sources, goalNotes) {
    if (!sources || sources.length === 0) {
      return "Hãy kéo thả các file giọng mẫu ở khung bên trái để tạo công thức phối giọng.";
    }
    const totalWeight = sources.reduce((acc, item) => acc + (Number(item.weight) || 0), 0) || 100;
    const traitLabels = {
      timbre: "màu giọng & độ trầm/sáng (vocal timbre)",
      cadence: "nhịp điệu & ngắt nghỉ (rhythm & phrasing)",
      emotion: "sắc thái cảm xúc (emotional warmth)",
      clarity: "độ rõ chữ phòng thu (articulation & mic clarity)"
    };
    const lines = sources.map((item, idx) => {
      const pct = Math.round(((Number(item.weight) || 0) / totalWeight) * 100);
      return `Source #${idx + 1} ("${item.filename}"): ${pct}% — extract ${traitLabels[item.trait] || traitLabels.timbre}.`;
    });

    return [
      "Target Voice Synthesis Recipe (Multi-Source Inspiration):",
      ...lines,
      goalNotes ? `Desired Character: ${goalNotes}` : "",
      "Instruction for Claude Pro / Voice Remixing: Synthesize a cohesive natural Vietnamese speaker combining these weighted vocal traits."
    ].filter(Boolean).join("\n");
  }

  function buildGeminiSampleDnaPrompt(acoustic) {
    const hint =
      acoustic && acoustic.estimated_f0_hz
        ? `\nThông số đo âm học từ máy: F0 ~ ${acoustic.estimated_f0_hz} Hz, mức âm ${acoustic.rms_dbfs} dBFS (${acoustic.summary_vi || ""}).\n`
        : "\n";
    return (
      "Hãy nghe kỹ file giọng mẫu tôi đính kèm và phân tích DNA giọng nói thành DUY NHẤT 1 khối JSON hợp lệ (không viết thừa ngoài JSON) theo cấu trúc:\n" +
      hint +
      "```json\n" +
      "{\n" +
      '  "voiceName": "Tên ngắn gọn mô tả giọng mẫu",\n' +
      '  "ref_text": "Chép nguyên văn chính xác từng chữ tiếng Việt và dấu câu trong audio",\n' +
      '  "gender": "male hoặc female",\n' +
      '  "age": 32,\n' +
      '  "region": "north | south | central | standard",\n' +
      '  "resonance": "deep_chest | balanced_baritone | warm_mid | bright_clear",\n' +
      '  "texture": "slightly_raspy | clean_smooth | soft_breathy | crisp_articulate | velvet_authoritative",\n' +
      '  "micStyle": "close_podcast | broadcast_studio | modern_creator | cinema_narration",\n' +
      '  "pacing": "slow_reflective | slow_measured | medium_steady | medium_dynamic | fast_punchy",\n' +
      '  "emotion": "warm_calm | dramatic_engaging | authoritative_trustworthy | gentle_empathetic | upbeat_energetic | solemn_epic",\n' +
      '  "role": "short English persona description",\n' +
      '  "extraNotes": "Mô tả chi tiết cách nhả chữ, lấy hơi, nhấn cuối câu của người nói",\n' +
      '  "customStylePrompt": "Detailed English voice style prompt for Google AI Studio TTS",\n' +
      '  "dsp": {\n' +
      '    "formant_semitones": -0.6,\n' +
      '    "pitch_semitones": -0.5,\n' +
      '    "bass_db": 2.0,\n' +
      '    "presence_db": 1.5,\n' +
      '    "speed": 1.0\n' +
      "  }\n" +
      "}\n" +
      "```\n" +
      "Quy tắc: Giữ formant_semitones và pitch_semitones trong khoảng -1.8 đến +1.8 để giọng giữ độ tự nhiên cao nhất."
    );
  }

  function buildGeminiGemSetup() {
    return (
      "=== DÁN VÀO MỤC 'INSTRUCTIONS' KHI TẠO GEM MỚI TRÊN GEMINI PRO (Đặt tên: Quét DNA Giọng Mẫu) ===\n\n" +
      "Bạn là Chuyên gia Phân tích Âm học & Đạo diễn Giọng đọc tiếng Việt cho ứng dụng AI Voice Studio.\n" +
      "Mỗi khi người dùng thả một file âm thanh (.mp3, .wav, .m4a) hoặc video vào cuộc trò chuyện, nhiệm vụ duy nhất của bạn là nghe thật kỹ và trả về 1 khối mã JSON hợp lệ theo schema sau:\n" +
      "{\n" +
      '  "voiceName": "Tên gợi nhớ cho giọng mẫu",\n' +
      '  "ref_text": "Nguyên văn từng từ tiếng Việt được nói trong file (đầy đủ dấu phẩy, dấu chấm)",\n' +
      '  "gender": "male | female",\n' +
      '  "age": <số tuổi ước đoán 18-65>,\n' +
      '  "region": "north | south | central | standard",\n' +
      '  "resonance": "deep_chest | balanced_baritone | warm_mid | bright_clear",\n' +
      '  "texture": "slightly_raspy | clean_smooth | soft_breathy | crisp_articulate | velvet_authoritative",\n' +
      '  "micStyle": "close_podcast | broadcast_studio | modern_creator | cinema_narration",\n' +
      '  "pacing": "slow_reflective | slow_measured | medium_steady | medium_dynamic | fast_punchy",\n' +
      '  "emotion": "warm_calm | dramatic_engaging | authoritative_trustworthy | gentle_empathetic | upbeat_energetic | solemn_epic",\n' +
      '  "role": "English persona summary",\n' +
      '  "extraNotes": "Đặc trưng nhả chữ, độ khàn, nhịp thở",\n' +
      '  "customStylePrompt": "Concise English vocal direction to recreate this voice in Google AI Studio",\n' +
      '  "dsp": { "formant_semitones": <-1.8..1.8>, "pitch_semitones": <-1.8..1.8>, "bass_db": <-4..6>, "presence_db": <-4..6>, "speed": <0.85..1.18> }\n' +
      "}\n" +
      "Không viết giải thích dài dòng bên ngoài khối JSON để người dùng copy 1 chạm dán thẳng vào AI Voice Studio."
    );
  }

  function buildClaudeProjectSetup(s) {
    return (
      `=== DÁN VÀO 'PROJECT INSTRUCTIONS' TRÊN CLAUDE PRO (Kênh / Hồ sơ: ${s.voiceName || "Giọng Độc Bản"}) ===\n\n` +
      "Bạn là Biên kịch & Đạo diễn Nhịp thở tiếng Việt chuyên trách cho nhân vật giọng đọc sau:\n" +
      `- Nhân vật: ${s.voiceName || "Narrator"} (${getLabel("gender", s.gender, "vi")}, ${s.age} tuổi, ${getLabel("region", s.region, "vi")})\n` +
      `- Màu giọng: ${getLabel("resonance", s.resonance, "vi")}, ${getLabel("texture", s.texture, "vi")}\n` +
      `- Nhịp & Cảm xúc: ${getLabel("pacing", s.pacing, "vi")} — ${getLabel("emotion", s.emotion, "vi")}\n` +
      (s.extraNotes ? `- Lưu ý riêng: ${s.extraNotes}\n` : "") +
      "\nKhi tôi gửi bất kỳ nội dung hay ý tưởng thô nào, hãy trả về ngay:\n" +
      "1. [KỊCH BẢN ĐỌC]: Văn phong nói tiếng Việt tự nhiên, chia câu ngắn vừa một hơi thở, đặt dấu phẩy/chấm chính xác và dùng thẻ `<short pause>` hoặc `<breath>` cho Gemini 3.8 TTS (KHÔNG viết chỉ dẫn trong ngoặc đơn), viết con số/từ viết tắt ra chữ dễ đọc.\n" +
      "2. [GHI CHÚ NHẤN GIỌNG / STYLE]: 1-2 dòng Style Instructions tiếng Anh ngắn gọn tách riêng khỏi lời thoại."
    );
  }

  function clampNum(v, lo, hi, fallback) {
    const n = Number(v);
    if (Number.isNaN(n)) return fallback;
    return Math.max(lo, Math.min(hi, n));
  }

  function computeLocalAutoDsp(s) {
    const age = Number(s.age || 30);
    const resonance = s.resonance || "balanced_baritone";
    const texture = s.texture || "clean_smooth";
    const pacing = s.pacing || "medium_steady";
    let formant = 0;
    let pitch = 0;
    let bass = 0;
    let presence = 0;
    let speed = 1.0;

    if (age >= 42) { formant -= 0.7; pitch -= 0.8; }
    else if (age >= 33) { formant -= 0.3; pitch -= 0.3; }
    else if (age <= 24) { formant += 0.4; pitch += 0.4; }

    if (resonance === "deep_chest") { formant -= 0.8; pitch -= 0.7; bass += 3.0; }
    else if (resonance === "balanced_baritone") { formant -= 0.3; bass += 1.5; }
    else if (resonance === "warm_mid") { bass += 1.0; }
    else if (resonance === "bright_clear") { formant += 0.5; presence += 2.5; }

    if (texture === "slightly_raspy") { bass += 1.0; presence += 1.5; }
    else if (texture === "crisp_articulate") { presence += 2.5; }
    else if (texture === "velvet_authoritative") { bass += 2.5; presence += 1.0; }
    else if (texture === "soft_breathy") { presence -= 0.5; }

    if (pacing === "slow_reflective") speed = 0.93;
    else if (pacing === "slow_measured") speed = 0.96;
    else if (pacing === "medium_dynamic") speed = 1.04;
    else if (pacing === "fast_punchy") speed = 1.10;

    return {
      formant_semitones: Number(clampNum(formant, -3.5, 3.5, 0).toFixed(2)),
      pitch_semitones: Number(clampNum(pitch, -4.0, 4.0, 0).toFixed(2)),
      bass_db: Number(clampNum(bass, -6.0, 9.0, 0).toFixed(1)),
      presence_db: Number(clampNum(presence, -6.0, 8.0, 0).toFixed(1)),
      speed: Number(clampNum(speed, 0.8, 1.25, 1.0).toFixed(2)),
      low_cut: true,
      denoise: false,
      normalize_lufs: true,
      target_lufs: -16.0
    };
  }

  function parseVoiceDnaJson(rawText) {
    if (!rawText || typeof rawText !== "string") return null;
    const candidates = [];
    const fenceRe = /```(?:json)?\s*([\s\S]*?)```/gi;
    let m;
    while ((m = fenceRe.exec(rawText)) !== null) {
      candidates.push(m[1].trim());
    }
    const first = rawText.indexOf("{");
    const last = rawText.lastIndexOf("}");
    if (first !== -1 && last > first) {
      candidates.push(rawText.slice(first, last + 1));
    }

    for (const cand of candidates) {
      try {
        const obj = JSON.parse(cand);
        if (!obj || typeof obj !== "object") continue;
        const genderRaw = String(obj.gender || "male").toLowerCase();
        const gender = genderRaw.includes("female") || genderRaw.includes("nữ") || genderRaw.includes("nu") ? "female" : "male";
        const age = Math.round(clampNum(obj.age, 18, 65, 32));
        const region = MAPS.region[obj.region] ? obj.region : "north";
        const resonance = MAPS.resonance[obj.resonance] ? obj.resonance : "balanced_baritone";
        const texture = MAPS.texture[obj.texture] ? obj.texture : "clean_smooth";
        const micStyle = MAPS.micStyle[obj.micStyle] ? obj.micStyle : "close_podcast";
        const pacing = MAPS.pacing[obj.pacing] ? obj.pacing : "medium_steady";
        const emotion = MAPS.emotion[obj.emotion] ? obj.emotion : "warm_calm";
        const autoD = computeLocalAutoDsp({ age, resonance, texture, pacing });
        const rd = obj.dsp && typeof obj.dsp === "object" ? obj.dsp : {};

        return {
          voiceName: String(obj.voiceName || obj.voice_name || "Giọng Mẫu Phân Tích").trim().slice(0, 80),
          gender,
          age,
          region,
          resonance,
          texture,
          micStyle,
          pacing,
          emotion,
          role: String(obj.role || "natural Vietnamese narrator").trim(),
          extraNotes: String(obj.extraNotes || obj.extra_notes || "").trim(),
          ref_text: String(obj.ref_text || obj.transcript || "").trim(),
          customStylePrompt: String(obj.customStylePrompt || obj.stylePrompt || "").trim(),
          dsp: {
            formant_semitones: Number(clampNum(rd.formant_semitones, -3.5, 3.5, autoD.formant_semitones).toFixed(2)),
            pitch_semitones: Number(clampNum(rd.pitch_semitones, -4.0, 4.0, autoD.pitch_semitones).toFixed(2)),
            bass_db: Number(clampNum(rd.bass_db, -6.0, 9.0, autoD.bass_db).toFixed(1)),
            presence_db: Number(clampNum(rd.presence_db, -6.0, 8.0, autoD.presence_db).toFixed(1)),
            speed: Number(clampNum(rd.speed, 0.8, 1.25, autoD.speed).toFixed(2)),
            low_cut: true,
            denoise: Boolean(rd.denoise),
            deess: Boolean(rd.deess),
            normalize_lufs: true,
            target_lufs: Number(clampNum(rd.target_lufs, -23.0, -12.0, autoD.target_lufs).toFixed(1))
          }
        };
      } catch (e) {}
    }
    return null;
  }

  function buildColabNotebookClient(opts) {
    const voiceName = (opts && opts.voiceName) || "Giong_Doc_Ban";
    const script =
      ((opts && opts.script) || "").trim() ||
      "Chào bạn, đây là bản thử nghiệm nhân bản giọng nói tiếng Việt chạy trên card GPU miễn phí của Google Colab.";
    const blendNotes = ((opts && opts.blendNotes) || "").trim() || "Giữ nhịp thở tự nhiên, phát âm rõ 6 thanh điệu tiếng Việt.";
    const refText = ((opts && opts.refText) || "").trim();

    const nb = {
      nbformat: 4,
      nbformat_minor: 5,
      metadata: {
        kernelspec: { display_name: "Python 3", language: "python", name: "python3" },
        language_info: { name: "python" },
        accelerator: "GPU"
      },
      cells: [
        {
          cell_type: "markdown",
          metadata: {},
          source: [
            `# AI Voice Studio — Nhân Bản Giọng Tiếng Việt (${voiceName})\n\n`,
            `- **Mục tiêu:** ${blendNotes}\n`,
            "1. Chọn **Runtime → Change runtime type → T4 GPU**.\n",
            "2. Chạy lần lượt Ô 1 → Ô 2 → Ô 3."
          ]
        },
        { cell_type: "code", execution_count: null, metadata: {}, outputs: [], source: ["!nvidia-smi\n"] },
        {
          cell_type: "code",
          execution_count: null,
          metadata: {},
          outputs: [],
          source: [
            "import os, shutil\n",
            "from huggingface_hub import hf_hub_download\n",
            "if not os.path.exists('/content/F5-TTS-Vietnamese'):\n",
            "    !git clone https://github.com/nguyenthienhy/F5-TTS-Vietnamese.git /content/F5-TTS-Vietnamese\n",
            "!pip install -q -e /content/F5-TTS-Vietnamese huggingface_hub faster-whisper\n",
            "os.makedirs('/content/vi_ckpt', exist_ok=True)\n",
            "hf_hub_download(repo_id='hynt/F5-TTS-Vietnamese-ViVoice', filename='model_last.pt', local_dir='/content/vi_ckpt')\n",
            "cfg = hf_hub_download(repo_id='hynt/F5-TTS-Vietnamese-ViVoice', filename='config.json', local_dir='/content/vi_ckpt')\n",
            "shutil.copy2(cfg, '/content/vi_ckpt/vocab.txt')\n"
          ]
        },
        {
          cell_type: "code",
          execution_count: null,
          metadata: {},
          outputs: [],
          source: [
            "import array, re, subprocess, wave\nfrom pathlib import Path\nfrom google.colab import files\n",
            "uploaded = files.upload()\nref_file = next(iter(uploaded.keys()))\n",
            `ref_text = ${JSON.stringify(refText)}\n`,
            `gen_text = ${JSON.stringify(script)}\n`,
            "if not ref_text.strip():\n",
            "    from faster_whisper import WhisperModel\n",
            "    segs, _ = WhisperModel('small', device='cuda', compute_type='float16').transcribe(ref_file, language='vi')\n",
            "    ref_text = ' '.join(s.text.strip() for s in segs).strip()\n",
            "ref_text = re.sub(r'<[^>]+>', ' ', ref_text).strip().lower()\n",
            "def split_vi(t, m=200):\n",
            "    t = re.sub(r'<\\s*long pause\\s*>', '. ', t, flags=re.I)\n",
            "    t = re.sub(r'<\\s*(?:short pause|pause|breath)\\s*>', ', ', t, flags=re.I)\n",
            "    t = re.sub(r'<[^>]+>', ' ', t).lower()\n",
            "    res = []\n",
            "    for p in re.split(r'\\n+', t):\n",
            "        p = re.sub(r'\\s+', ' ', p).strip()\n",
            "        if not p: continue\n",
            "        if len(p) <= m: res.append(p); continue\n",
            "        b = ''\n",
            "        for s in re.split(r'(?<=[.!?;…])\\s+', p):\n",
            "            c = (b + ' ' + s).strip() if b else s\n",
            "            if len(c) <= m: b = c\n",
            "            else:\n",
            "                if b: res.append(b)\n",
            "                b = s\n",
            "        if b: res.append(b)\n",
            "    return [x for x in res if x]\n",
            "chunks = split_vi(gen_text, 200)\n",
            "out_dir = Path('/content/ket_qua_giong'); out_dir.mkdir(exist_ok=True)\n",
            "wavs = []\n",
            "for idx, seg in enumerate(chunks):\n",
            "    sd = out_dir / f'seg_{idx}'; sd.mkdir(exist_ok=True)\n",
            "    subprocess.run(['f5-tts_infer-cli','--model','F5TTS_Base','--ref_audio',ref_file,'--ref_text',ref_text,'--gen_text',seg,'--vocoder_name','vocos','--vocab_file','/content/vi_ckpt/vocab.txt','--ckpt_file','/content/vi_ckpt/model_last.pt','--output_dir',str(sd)], check=True)\n",
            "    f = sorted(sd.glob('*.wav'), key=lambda p: p.stat().st_mtime, reverse=True)\n",
            "    if f: wavs.append(f[0])\n",
            "if wavs:\n",
            "    final_wav = out_dir / 'ket_qua_hoan_chinh.wav'\n",
            "    if len(wavs) == 1: final_wav.write_bytes(wavs[0].read_bytes())\n",
            "    else:\n",
            "        with wave.open(str(wavs[0]), 'rb') as w0: nch, sw, fr = w0.getnchannels(), w0.getsampwidth(), w0.getframerate()\n",
            "        sil = b'\\x00\\x00' * int(fr * 0.25) * nch; fn_max = int(fr * 0.01)\n",
            "        with wave.open(str(final_wav), 'wb') as ow:\n",
            "            ow.setnchannels(nch); ow.setsampwidth(sw); ow.setframerate(fr)\n",
            "            for i, wp in enumerate(wavs):\n",
            "                with wave.open(str(wp), 'rb') as rw:\n",
            "                    pcm = array.array('h'); pcm.frombytes(rw.readframes(rw.getnframes()))\n",
            "                fn = min(fn_max, len(pcm) // 4)\n",
            "                for k in range(fn):\n",
            "                    fc = k / float(fn); pcm[k] = int(pcm[k]*fc); pcm[len(pcm)-1-k] = int(pcm[len(pcm)-1-k]*fc)\n",
            "                ow.writeframes(pcm.tobytes())\n",
            "                if i < len(wavs)-1: ow.writeframes(sil)\n",
            "    files.download(str(final_wav))\n"
          ]
        }
      ]
    };
    return JSON.stringify(nb, null, 2);
  }

  global.VoiceStudioPresets = {
    VOICE_PRESETS,
    GEMINI_PREBUILT_VOICES,
    SAMPLE_SCRIPTS,
    computeLocalAutoDsp,
    buildGeminiStudioPrompt,
    buildClaudeDirectorPrompt,
    buildNotebookLMPrompt,
    buildMultiSourceBlendPrompt,
    buildGeminiSampleDnaPrompt,
    buildGeminiGemSetup,
    buildClaudeProjectSetup,
    parseVoiceDnaJson,
    buildColabNotebookClient
  };
})(window);
