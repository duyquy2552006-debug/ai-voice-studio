(function () {
  "use strict";

  const Presets = window.VoiceStudioPresets;
  const params = new URLSearchParams(window.location.search);
  const IS_CHAT_ONLY = params.get("view") === "chat";
  const IS_VSCODE = params.get("vscode") === "1" || window.parent !== window;
  const LOCAL_PROFILES_KEY = "ai_voice_studio_profiles_v2";
  const LOCAL_STATE_KEY = "ai_voice_studio_live_state_v2";

  const syncChannel = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("ai_voice_studio_v2") : null;

  const state = {
    serverOnline: false,
    engineTouched: false, // user picked an engine by hand → never auto-switch it
    engineAuto: false, // Gemini was picked automatically because a key exists
    syncReady: false, // saved state restored → safe to broadcast snapshots
    dspMode: "rubberband",
    activePresetId: "ke-chuyen-dem",
    activeProfileId: null,
    customStylePrompt: "",
    lastSynthFilename: null,
    sources: [],
    polishFileId: null,
    polishFilename: "",
    polishQueue: [],
    profiles: [],
    chatAttachedFile: null,
    chatHasApiKey: false
  };

  function $(id) {
    return document.getElementById(id);
  }

  function postToVsCode(payload) {
    if (IS_VSCODE && window.parent && window.parent !== window) {
      window.parent.postMessage({ type: "ags-vscode", ...payload }, "*");
      return true;
    }
    return false;
  }

  function showToast(msg) {
    const el = $("toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(function () {
      el.classList.remove("show");
    }, 2500);
  }

  // fetch chỉ ném lỗi khi không tới được máy chủ; lỗi HTTP vẫn trả resp.
  function fetchServer(url, options) {
    return fetch(url, options).catch((err) => {
      if (err.name === "AbortError") throw err;
      throw new Error("Không nối được máy chủ. Mở lại chay_voice_studio.bat rồi thử lại.");
    });
  }

  async function apiJson(url, options) {
    const resp = await fetchServer(url, options);
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      throw new Error(data.detail || "Lỗi kết nối máy chủ (" + resp.status + ")");
    }
    return data;
  }

  async function copyText(text, label) {
    postToVsCode({ action: "copy", text: text });
    try {
      await navigator.clipboard.writeText(text);
    } catch (err) {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
    }
    showToast("Đã copy: " + label);
  }

  function triggerDownload(url, filename) {
    if (IS_VSCODE && postToVsCode({ action: "downloadUrl", url: new URL(url, window.location.href).href, filename })) {
      showToast("Đang lưu file trong VS Code: " + filename);
      return;
    }
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }

  function triggerBlobDownload(contentStr, filename, mimeType) {
    if (IS_VSCODE && postToVsCode({ action: "saveTextFile", content: contentStr, filename })) {
      showToast("Đang lưu file trong VS Code: " + filename);
      return;
    }
    const blob = new Blob([contentStr], { type: mimeType || "application/octet-stream" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // Số lấy từ hồ sơ (có thể nhập từ file lạ) đưa vào innerHTML: ép về số thật.
  function numText(v) {
    return String(Number(v) || 0);
  }

  function broadcastStateSnapshot() {
    const snap = readFormState();
    try {
      localStorage.setItem(LOCAL_STATE_KEY, JSON.stringify(snap));
    } catch (e) {}
    if (syncChannel) {
      syncChannel.postMessage({ type: "state_sync", state: snap });
    }
  }

  // --- NAVIGATION & TOPBAR ---
  function initNavigation() {
    if (IS_CHAT_ONLY) {
      document.body.classList.add("chat-only-mode");
      if (IS_VSCODE) {
        $("openFullStudioFromChatBtn").style.display = "inline-flex";
        $("openFullStudioFromChatBtn").addEventListener("click", function () {
          postToVsCode({ action: "openStudio" });
        });
      }
    }

    $("themeToggleBtn").addEventListener("click", function () {
      const isLight = document.body.classList.toggle("light-theme");
      this.textContent = isLight ? "🌙 Tối" : "☀️ Sáng";
    });

    $("toggleChatBtn").addEventListener("click", function () {
      $("chatDrawer").classList.toggle("open");
    });

    $("closeChatBtn").addEventListener("click", function () {
      $("chatDrawer").classList.remove("open");
    });

    $("cleanupTempBtn").addEventListener("click", async function () {
      if (!state.serverOnline) {
        showToast("Đang ở chế độ Trình duyệt Offline (không có file tạm server).");
        return;
      }
      try {
        const res = await apiJson("/api/cleanup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ max_age_sec: 0 })
        });
        showToast(`Đã dọn ${res.deleted_files} file tạm (${res.freed_mb} MB)!`);
        checkHealth();
      } catch (err) {
        showToast(err.message);
      }
    });

    document.querySelectorAll(".tab-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
        document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        $(btn.dataset.tab).classList.add("active");
      });
    });

    document.querySelectorAll(".sub-tab-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        document.querySelectorAll(".sub-tab-btn").forEach((b) => b.classList.remove("active"));
        document.querySelectorAll(".sub-pane").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        $(btn.dataset.subtab).classList.add("active");
      });
    });

    document.querySelectorAll(".pro-pop-btn").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        const target = btn.dataset.pro;
        const mapUrl = {
          claude: "https://claude.ai/",
          gemini: "https://gemini.google.com/",
          aistudio: "https://aistudio.google.com/",
          colab: "https://colab.research.google.com/"
        };
        if (state.serverOnline) {
          try {
            await apiJson("/api/open-pro-window", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ target })
            });
            return;
          } catch (e) {}
        }
        if (!postToVsCode({ action: "openExternal", url: mapUrl[target] })) {
          window.open(mapUrl[target], "_blank", "noopener");
        }
      });
    });

    document.querySelectorAll(".ext-link").forEach(function (link) {
      link.addEventListener("click", function (e) {
        if (IS_VSCODE) {
          e.preventDefault();
          postToVsCode({ action: "openExternal", url: link.href });
        }
      });
    });

    document.querySelectorAll(".download-Intercept").forEach(function (link) {
      link.addEventListener("click", function (e) {
        if (IS_VSCODE && link.href && !link.href.endsWith("#")) {
          e.preventDefault();
          triggerDownload(link.href, link.download || "audio.wav");
        }
      });
    });
  }

  async function checkHealth() {
    try {
      const info = await apiJson("/api/health");
      state.serverOnline = true;
      state.dspMode = info.dsp_mode;
      if (info.ffmpeg && info.rubberband) {
        $("serverStatusChip").textContent = `🟢 DSP Rubberband Sẵn Sàng (${info.temp_size_mb}MB tạm)`;
      } else if (info.ffmpeg) {
        $("serverStatusChip").textContent = "🟡 FFmpeg Chuẩn (Fallback DSP)";
      } else {
        $("serverStatusChip").textContent = "🟠 Thiếu FFmpeg (cài Gyan.FFmpeg hoặc bỏ vào ./bin)";
      }
      updateChatKeyStatus(info.gemini_api_configured);
    } catch (e) {
      state.serverOnline = false;
      $("serverStatusChip").textContent = "🟠 Chế độ Trình duyệt Offline (0 cài đặt)";
    }
  }

  // --- TAB 1: DESIGN + DNA IMPORT + DIRECT SYNTHESIS ---
  function readFormState() {
    return {
      id: state.activeProfileId || undefined,
      voiceName: $("voiceNameInput").value.trim(),
      gender: $("genderSelect").value,
      age: Number($("ageRange").value),
      region: $("regionSelect").value,
      resonance: $("resonanceSelect").value,
      texture: $("textureSelect").value,
      micStyle: $("micStyleSelect").value,
      pacing: $("pacingSelect").value,
      emotion: $("emotionSelect").value,
      role: $("roleInput").value.trim(),
      extraNotes: $("extraNotesInput").value.trim(),
      customStylePrompt: state.customStylePrompt || "",
      script: $("scriptInput").value,
      ref_text: $("refTextInput") ? $("refTextInput").value.trim() : "",
      engine: $("synthEngineSelect") ? $("synthEngineSelect").value : "edge",
      engineManual: state.engineTouched,
      voiceId: getSelectedGeminiVoiceId(),
      dsp: readDesignDsp()
    };
  }

  function getSelectedGeminiVoiceId() {
    const customId = $("geminiVoiceIdInput") ? $("geminiVoiceIdInput").value.trim() : "";
    if (customId) return customId;
    const sel = $("geminiVoiceSelect") ? $("geminiVoiceSelect").value.trim() : "";
    return sel || "";
  }

  function toggleGeminiEngineUi() {
    const isGemini = $("synthEngineSelect") && $("synthEngineSelect").value === "gemini";
    if ($("geminiVoiceWrap")) $("geminiVoiceWrap").style.display = isGemini ? "block" : "none";
    if ($("geminiVoiceDesignRow")) $("geminiVoiceDesignRow").style.display = isGemini ? "flex" : "none";
  }

  function insertAtCursor(textarea, snippet) {
    if (!textarea) return;
    const start = textarea.selectionStart ?? textarea.value.length;
    const end = textarea.selectionEnd ?? textarea.value.length;
    const before = textarea.value.slice(0, start);
    const after = textarea.value.slice(end);
    const padLeft = before && !before.endsWith(" ") && !before.endsWith("\n") ? " " : "";
    const padRight = after && !after.startsWith(" ") && !after.startsWith("\n") ? " " : "";
    textarea.value = before + padLeft + snippet + padRight + after;
    const nextPos = (before + padLeft + snippet + padRight).length;
    textarea.focus();
    textarea.setSelectionRange(nextPos, nextPos);
  }

  function readDesignDsp() {
    return {
      formant_semitones: Number($("dFormantRange").value),
      pitch_semitones: Number($("dPitchRange").value),
      bass_db: Number($("dBassRange").value),
      presence_db: Number($("dPresenceRange").value),
      speed: Number($("dSpeedRange").value),
      low_cut: true,
      denoise: false,
      deess: $("dDeessCheck").checked,
      normalize_lufs: true,
      target_lufs: Number($("dLufsSelect") ? $("dLufsSelect").value : -16)
    };
  }

  // Output-finishing choices that auto DSP (computed from the Form) must not overwrite.
  function readFinishingDsp() {
    const d = readDesignDsp();
    return { deess: d.deess, target_lufs: d.target_lufs };
  }

  function writeDesignDsp(d) {
    if (!d) return;
    $("dFormantRange").value = d.formant_semitones ?? 0;
    $("dPitchRange").value = d.pitch_semitones ?? 0;
    $("dBassRange").value = d.bass_db ?? 0;
    $("dPresenceRange").value = d.presence_db ?? 0;
    $("dSpeedRange").value = d.speed ?? 1;
    if ($("dLufsSelect")) {
      $("dLufsSelect").value = String(Math.round(Number(d.target_lufs ?? -16)) === -14 ? -14 : -16);
    }
    $("dDeessCheck").checked = Boolean(d.deess);
    updateDesignDspBadges();
  }

  function updateDesignDspBadges() {
    const f = Number($("dFormantRange").value);
    const p = Number($("dPitchRange").value);
    const b = Number($("dBassRange").value);
    const pr = Number($("dPresenceRange").value);
    const sp = Number($("dSpeedRange").value);
    $("dFormantVal").textContent = (f > 0 ? "+" : "") + f.toFixed(1) + " st";
    $("dPitchVal").textContent = (p > 0 ? "+" : "") + p.toFixed(1) + " st";
    $("dBassVal").textContent = (b > 0 ? "+" : "") + b.toFixed(1) + " dB";
    $("dPresenceVal").textContent = (pr > 0 ? "+" : "") + pr.toFixed(1) + " dB";
    $("dSpeedVal").textContent = sp.toFixed(2) + "x";
  }

  function setActiveProfileTrack(profId) {
    state.activeProfileId = profId || null;
    if (state.activeProfileId) {
      $("updateProfileBtn").style.display = "inline-flex";
      $("saveProfileBtn").textContent = "➕ Lưu bản mới";
      $("activeProfileIndicator").textContent = "Đang sửa hồ sơ đã lưu";
    } else {
      $("updateProfileBtn").style.display = "none";
      $("saveProfileBtn").textContent = "➕ Lưu vào Tủ";
      $("activeProfileIndicator").textContent = "";
    }
    renderProfiles();
  }

  async function syncAutoDspIfEnabled() {
    if (!$("autoDspCheck").checked) return;
    const form = readFormState();
    if (state.serverOnline) {
      try {
        const suggested = await apiJson("/api/auto-dsp", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ form })
        });
        writeDesignDsp(Object.assign({}, suggested, readFinishingDsp()));
        broadcastStateSnapshot();
        return;
      } catch (e) {}
    }
    writeDesignDsp(Object.assign({}, Presets.computeLocalAutoDsp(form), readFinishingDsp()));
    broadcastStateSnapshot();
  }

  function applyFormState(s, skipAutoDsp, keepProfileId) {
    if (!s) return;
    if (!keepProfileId) {
      setActiveProfileTrack(s.id || null);
    }
    if (s.voiceName !== undefined) $("voiceNameInput").value = s.voiceName || "";
    if (s.gender) $("genderSelect").value = s.gender;
    if (s.age) {
      $("ageRange").value = s.age;
      $("ageBadge").textContent = s.age + " tuổi";
    }
    if (s.region) $("regionSelect").value = s.region;
    if (s.resonance) $("resonanceSelect").value = s.resonance;
    if (s.texture) $("textureSelect").value = s.texture;
    if (s.micStyle) $("micStyleSelect").value = s.micStyle;
    if (s.pacing) $("pacingSelect").value = s.pacing;
    if (s.emotion) $("emotionSelect").value = s.emotion;
    if (s.role !== undefined) $("roleInput").value = s.role || "";
    if (s.extraNotes !== undefined) $("extraNotesInput").value = s.extraNotes || "";
    if (s.customStylePrompt !== undefined) state.customStylePrompt = s.customStylePrompt || "";
    if (typeof s.script === "string" && s.script.trim()) $("scriptInput").value = s.script;
    if (typeof s.ref_text === "string" && s.ref_text.trim() && $("refTextInput")) {
      $("refTextInput").value = s.ref_text;
    }
    if (s.engine && $("synthEngineSelect")) {
      // Saved state, profiles and other windows carry whether the engine was picked by hand.
      const r = Presets.restoreEngineFlags(s, state.engineTouched);
      $("synthEngineSelect").value = r.engine;
      state.engineTouched = r.manual;
      state.engineAuto = r.auto;
      toggleGeminiEngineUi();
    }
    if (s.voiceId !== undefined) {
      const vid = String(s.voiceId || "").trim();
      if (vid.startsWith("voice_") || vid.startsWith("voicekey_")) {
        if ($("geminiVoiceIdInput")) $("geminiVoiceIdInput").value = vid;
      } else if ($("geminiVoiceSelect")) {
        const hasOpt = Array.from($("geminiVoiceSelect").options).some((o) => o.value === vid);
        $("geminiVoiceSelect").value = hasOpt ? vid : "";
        if ($("geminiVoiceIdInput")) $("geminiVoiceIdInput").value = "";
      }
    }

    if (s.dsp) {
      $("autoDspCheck").checked = false;
      writeDesignDsp(s.dsp);
    } else if (!skipAutoDsp) {
      syncAutoDspIfEnabled();
    }
    refreshPrompts();
  }

  function refreshPrompts() {
    const s = readFormState();
    $("ageBadge").textContent = s.age + " tuổi";
    const g = Presets.buildGeminiStudioPrompt(s);
    $("geminiStyleOutput").textContent = g.stylePrompt;
    $("geminiScriptOutput").textContent = g.formattedScript;
    $("claudePromptOutput").textContent = Presets.buildClaudeDirectorPrompt(s);
    $("notebookPromptOutput").textContent = Presets.buildNotebookLMPrompt(s);
    $("gemSetupOutput").textContent = Presets.buildGeminiGemSetup();
    $("projectSetupOutput").textContent = Presets.buildClaudeProjectSetup(s);
  }

  function initDesignTab() {
    const geminiVoiceSel = $("geminiVoiceSelect");
    if (geminiVoiceSel && Array.isArray(Presets.GEMINI_PREBUILT_VOICES)) {
      Presets.GEMINI_PREBUILT_VOICES.forEach(function (v) {
        const opt = document.createElement("option");
        opt.value = v.id;
        opt.textContent = v.label;
        geminiVoiceSel.appendChild(opt);
      });
    }

    const presetRow = $("presetRow");
    Presets.VOICE_PRESETS.forEach(function (preset) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "preset-chip" + (preset.id === state.activePresetId ? " active" : "");
      chip.textContent = preset.label;
      chip.addEventListener("click", function () {
        state.activePresetId = preset.id;
        state.customStylePrompt = "";
        presetRow.querySelectorAll(".preset-chip").forEach((c) => c.classList.remove("active"));
        chip.classList.add("active");
        $("autoDspCheck").checked = true;
        setActiveProfileTrack(null);
        applyFormState(preset.state, false, true);
        broadcastStateSnapshot();
        showToast("Đã nạp mẫu: " + preset.label);
      });
      presetRow.appendChild(chip);
    });

    $("scriptInput").value = Presets.SAMPLE_SCRIPTS.golden.text;
    applyFormState(Presets.VOICE_PRESETS[0].state, false, true);

    $("toggleDnaBoxBtn").addEventListener("click", function () {
      const box = $("dnaImportBox");
      box.style.display = box.style.display === "none" ? "block" : "none";
    });
    $("closeDnaBoxBtn").addEventListener("click", () => ($("dnaImportBox").style.display = "none"));
    $("copyDnaScanPromptBtn").addEventListener("click", () =>
      copyText(Presets.buildGeminiSampleDnaPrompt(null), "Lệnh Quét DNA Giọng Mẫu")
    );
    $("openGeminiFromDnaBtn").addEventListener("click", () => {
      document.querySelector('.pro-pop-btn[data-pro="gemini"]').click();
    });
    $("applyDnaJsonBtn").addEventListener("click", function () {
      const raw = $("dnaJsonTextarea").value.trim();
      const parsed = Presets.parseVoiceDnaJson(raw);
      if (!parsed) {
        showToast("Không tìm thấy khối JSON hợp lệ. Hãy dán nguyên câu trả lời từ Gemini Pro!");
        return;
      }
      setActiveProfileTrack(null);
      applyFormState(parsed, true, true);
      applyPolishDspValues(parsed.dsp);
      $("dnaImportBox").style.display = "none";
      broadcastStateSnapshot();
      showToast("Đã nạp thành công DNA giọng mẫu: " + parsed.voiceName);
    });

    [
      "voiceNameInput",
      "genderSelect",
      "ageRange",
      "regionSelect",
      "resonanceSelect",
      "textureSelect",
      "micStyleSelect",
      "pacingSelect",
      "emotionSelect",
      "roleInput",
      "extraNotesInput",
      "scriptInput"
    ].forEach(function (id) {
      const handler = function () {
        refreshPrompts();
        if (["genderSelect", "ageRange", "resonanceSelect", "textureSelect", "pacingSelect"].includes(id)) {
          syncAutoDspIfEnabled();
        } else {
          broadcastStateSnapshot();
        }
      };
      $(id).addEventListener("input", handler);
      $(id).addEventListener("change", handler);
    });

    ["dFormantRange", "dPitchRange", "dBassRange", "dPresenceRange", "dSpeedRange"].forEach(function (id) {
      $(id).addEventListener("input", function () {
        $("autoDspCheck").checked = false;
        updateDesignDspBadges();
        broadcastStateSnapshot();
      });
    });

    // Finishing controls: no need to turn off auto DSP, which keeps them (readFinishingDsp).
    ["dLufsSelect", "dDeessCheck"].forEach(function (id) {
      $(id).addEventListener("change", broadcastStateSnapshot);
    });

    if ($("synthEngineSelect")) {
      $("synthEngineSelect").addEventListener("change", function (e) {
        if (e.isTrusted) {
          state.engineTouched = true;
          state.engineAuto = false;
        }
        toggleGeminiEngineUi();
        broadcastStateSnapshot();
      });
      toggleGeminiEngineUi();
    }

    if ($("geminiVoiceSelect")) {
      $("geminiVoiceSelect").addEventListener("change", broadcastStateSnapshot);
    }
    if ($("geminiVoiceIdInput")) {
      $("geminiVoiceIdInput").addEventListener("input", broadcastStateSnapshot);
    }

    if ($("insertShortPauseBtn")) {
      $("insertShortPauseBtn").addEventListener("click", () => {
        insertAtCursor($("scriptInput"), "<short pause>");
        refreshPrompts();
        broadcastStateSnapshot();
      });
    }
    if ($("insertBreathBtn")) {
      $("insertBreathBtn").addEventListener("click", () => {
        insertAtCursor($("scriptInput"), "<breath>");
        refreshPrompts();
        broadcastStateSnapshot();
      });
    }

    if ($("designGeminiVoiceBtn")) {
      $("designGeminiVoiceBtn").addEventListener("click", async function () {
        if (!state.serverOnline) {
          showToast("Tính năng tạo Voice ID cần bật server.py.");
          return;
        }
        const form = readFormState();
        const styleInfo = Presets.buildGeminiStudioPrompt(form);
        const baseVoice = $("geminiVoiceSelect") ? $("geminiVoiceSelect").value.trim() : "";
        const btn = this;
        btn.disabled = true;
        btn.textContent = "⏳ Đang tạo Voice ID...";
        try {
          const res = await apiJson("/api/gemini/design-voice", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              display_name: form.voiceName || "Custom Vietnamese Voice",
              gender: form.gender,
              prompt_input: styleInfo.stylePrompt,
              base_voice: baseVoice || null
            })
          });
          if ($("geminiVoiceIdInput")) $("geminiVoiceIdInput").value = res.voice_id;
          if (res.sample_audio_url) {
            const player = $("synthAudioPlayer");
            player.src = res.sample_audio_url + "?t=" + Date.now();
            $("synthMetaLabel").textContent = `Đã tạo ID giọng cố định: ${res.voice_id} (Nghe thử mẫu tạo ra)`;
            $("synthResultBox").style.display = "block";
            $("synthDownloadLink").href = res.sample_audio_url;
            $("synthDownloadLink").download = (res.filename || "designed_voice.wav");
            $("synthDownloadLink").style.display = "inline-flex";
            player.play().catch(() => {});
          }
          broadcastStateSnapshot();
          showToast("Đã tạo Voice ID: " + res.voice_id);
        } catch (err) {
          showToast(err.message);
        } finally {
          btn.disabled = false;
          btn.textContent = "✨ Tạo ID Giọng";
        }
      });
    }

    $("autoDspCheck").addEventListener("change", function () {
      if (this.checked) syncAutoDspIfEnabled();
    });

    $("insertGoldenBtn").addEventListener("click", () => {
      $("scriptInput").value = Presets.SAMPLE_SCRIPTS.golden.text;
      refreshPrompts();
      broadcastStateSnapshot();
    });
    $("insertStoryBtn").addEventListener("click", () => {
      $("scriptInput").value = Presets.SAMPLE_SCRIPTS.story.text;
      refreshPrompts();
      broadcastStateSnapshot();
    });
    $("insertTechBtn").addEventListener("click", () => {
      $("scriptInput").value = Presets.SAMPLE_SCRIPTS.tech.text;
      refreshPrompts();
      broadcastStateSnapshot();
    });

    $("synthNowBtn").addEventListener("click", async function () {
      if (!state.serverOnline) {
        showToast("Tính năng đọc thử trực tiếp cần chạy server.py (chay_voice_studio.bat).");
        return;
      }
      const btn = this;
      const form = readFormState();
      const styleInfo = Presets.buildGeminiStudioPrompt(form);
      btn.disabled = true;
      btn.textContent = "⏳ Đang tạo & uốn màu giọng DSP...";
      try {
        const res = await apiJson("/api/synthesize", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            text: form.script,
            gender: form.gender,
            voice_id: form.engine === "gemini" ? form.voiceId || null : null,
            engine: form.engine || "edge",
            region: form.region || "north",
            style_prompt: styleInfo.stylePrompt,
            dsp: form.dsp
          })
        });
        state.lastSynthFilename = res.filename;
        const player = $("synthAudioPlayer");
        player.src = res.audio_url + "?t=" + Date.now();
        const lufsText = res.target_lufs ? `${res.target_lufs} LUFS (${res.loudnorm_mode || "two-pass"})` : "Raw";
        const modelText = res.engine === "gemini" && res.tts_model ? ` • ${res.tts_model}` : "";
        const elapsedText = res.elapsed_sec != null ? ` • xử lý ${res.elapsed_sec}s` : "";
        $("synthMetaLabel").textContent =
          `Thành phẩm (${res.duration_sec}s • ${res.chunks_count || 1} đoạn) • Engine: ${res.engine || "edge"} (${res.base_voice})${modelText} • ${res.dsp_mode} • ${lufsText}${elapsedText}`;
        const warnings = res.warnings || [];
        $("synthWarnBox").textContent = warnings.length ? "⚠️ " + warnings.join(" · ") : "";
        $("synthWarnBox").style.display = warnings.length ? "block" : "none";
        $("synthNormalizedText").textContent = res.normalized_text || "";
        $("synthNormalizedBox").style.display = res.normalized_text ? "block" : "none";
        $("synthNormalizedBox").open = false;
        $("synthResultBox").style.display = "block";
        $("synthDownloadLink").href = res.audio_url;
        $("synthDownloadLink").download = (form.voiceName || "voice_preview").replace(/\s+/g, "_") + ".wav";
        $("synthDownloadLink").style.display = "inline-flex";
        player.play().catch(() => {});
        showToast(warnings.length ? "⚠️ " + warnings.join(" · ") : "Tạo giọng nghe thử thành công!");
      } catch (err) {
        showToast(err.message);
      } finally {
        btn.disabled = false;
        btn.textContent = "🎙️ Tạo & Nghe Thử Ngay";
      }
    });

    $("promoteToPolishBtn").addEventListener("click", async function () {
      if (!state.lastSynthFilename) return;
      try {
        const info = await apiJson("/api/promote-output", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ filename: state.lastSynthFilename })
        });
        loadPromotedIntoPolish(info);
        applyPolishDspValues(readDesignDsp());
        document.querySelector('.tab-btn[data-tab="tab-polish"]').click();
        showToast("Đã chuyển sang Phòng Hậu Kỳ (Tab 3)!");
      } catch (err) {
        showToast(err.message);
      }
    });

    $("promoteToBlendBtn").addEventListener("click", async function () {
      if (!state.lastSynthFilename) return;
      try {
        const info = await apiJson("/api/promote-output", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ filename: state.lastSynthFilename })
        });
        info.startSec = 0;
        info.endSec = info.duration_sec;
        info.weight = 100;
        info.trait = "timbre";
        state.sources.push(info);
        if (!$("refTextInput").value.trim()) {
          $("refTextInput").value = $("scriptInput").value.trim();
        }
        renderSources();
        document.querySelector('.tab-btn[data-tab="tab-blend"]').click();
        showToast("Đã đưa mẫu sang Xưởng Giọng Mẫu (Tab 2)!");
      } catch (err) {
        showToast(err.message);
      }
    });

    $("copyGemSetupBtn").addEventListener("click", () => copyText($("gemSetupOutput").textContent, "Gemini Gem Quét Mẫu"));
    $("copyProjectSetupBtn").addEventListener("click", () => copyText($("projectSetupOutput").textContent, "Claude Project Kênh"));
    $("copyGeminiStyleBtn").addEventListener("click", () => copyText($("geminiStyleOutput").textContent, "Style Instructions"));
    $("copyGeminiTextBtn").addEventListener("click", () => copyText($("geminiScriptOutput").textContent, "Kịch bản"));
    $("copyGeminiAllBtn").addEventListener("click", () =>
      copyText(Presets.buildGeminiStudioPrompt(readFormState()).fullCombined, "Trọn bộ Google AI Studio")
    );
    $("copyClaudeBtn").addEventListener("click", () => copyText($("claudePromptOutput").textContent, "Lệnh Claude Pro"));
    $("copyNotebookBtn").addEventListener("click", () => copyText($("notebookPromptOutput").textContent, "Lệnh NotebookLM"));
  }

  // --- TAB 2: MULTI-SOURCE WORKSHOP ---
  async function uploadAudioRaw(file) {
    const resp = await fetchServer("/api/upload", {
      method: "POST",
      headers: {
        "Content-Type": "application/octet-stream",
        "X-Filename": encodeURIComponent(file.name)
      },
      body: file // Blob: trình duyệt gửi theo luồng, không nạp cả video vào bộ nhớ
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) throw new Error(data.detail || "Không tải được file " + file.name);
    if (data.from_video) showToast("Đã tách tiếng từ video " + file.name + " (" + data.duration_sec + "s)");
    return data;
  }

  function renderSources() {
    const list = $("sourceList");
    list.innerHTML = "";

    let totalTrimmed = 0;
    state.sources.forEach(function (src, index) {
      totalTrimmed += Math.max(0, src.endSec - src.startSec);
      const acousticTag = src.estimated_f0_hz
        ? `<span class="tag info">${escapeHtml(src.summary_vi || ("~" + src.estimated_f0_hz + "Hz"))}</span>`
        : "";

      const card = document.createElement("div");
      card.className = "source-item";
      card.innerHTML =
        `<div class="source-head">` +
        `  <span class="source-title">Mẫu #${index + 1}: ${escapeHtml(src.filename)}</span>` +
        `  <div class="btn-row">` +
        `    <button class="btn btn-xs preview-cut-btn" type="button" title="Nghe đúng đoạn từ Từ giây đến Đến giây">▶️ Nghe đoạn cắt</button>` +
        `    <button class="btn btn-primary btn-xs scan-src-btn" type="button" title="Copy lệnh quét mẫu này cho Gemini Pro &amp; áp thông số đo âm học">🧬 Quét DNA</button>` +
        `    <button class="btn btn-danger btn-xs del-src-btn" type="button">Xóa</button>` +
        `  </div>` +
        `</div>` +
        `<div class="source-meta">` +
        `  <span class="tag ok">${src.duration_sec}s | ${src.sample_rate}Hz | ${src.channels}ch</span>` +
        `  ${acousticTag}` +
        `</div>` +
        `<audio controls src="${src.audio_url}" style="width:100%; margin-bottom:10px;"></audio>` +
        `<div class="source-controls">` +
        `  <div class="field" style="margin:0;"><label>Từ giây</label><input class="start-input" type="number" min="0" max="${src.duration_sec}" step="0.1" value="${src.startSec}" /></div>` +
        `  <div class="field" style="margin:0;"><label>Đến giây</label><input class="end-input" type="number" min="0" max="${src.duration_sec}" step="0.1" value="${src.endSec}" /></div>` +
        `  <div class="field" style="margin:0;"><label>Lấy yếu tố</label>` +
        `    <select class="trait-select">` +
        `      <option value="timbre">Màu giọng (trầm/sáng)</option>` +
        `      <option value="cadence">Nhịp nhấn nhá</option>` +
        `      <option value="emotion">Cảm xúc</option>` +
        `      <option value="clarity">Độ rõ phòng thu</option>` +
        `    </select>` +
        `  </div>` +
        `  <div class="field" style="margin:0;"><label>Tỷ trọng phối <span class="val-badge weight-badge">${src.weight}%</span></label><input class="weight-input" type="range" min="10" max="100" step="5" value="${src.weight}" /></div>` +
        `</div>`;

      const traitSel = card.querySelector(".trait-select");
      traitSel.value = src.trait;

      card.querySelector(".start-input").addEventListener("change", function () {
        src.startSec = Math.max(0, Math.min(src.endSec - 0.2, Number(this.value) || 0));
        this.value = src.startSec;
        updateBlendSummary();
      });
      card.querySelector(".end-input").addEventListener("change", function () {
        src.endSec = Math.min(src.duration_sec, Math.max(src.startSec + 0.2, Number(this.value) || src.duration_sec));
        this.value = src.endSec;
        updateBlendSummary();
      });
      traitSel.addEventListener("change", function () {
        src.trait = this.value;
        updateBlendPrompt();
      });
      card.querySelector(".weight-input").addEventListener("input", function () {
        src.weight = Number(this.value);
        card.querySelector(".weight-badge").textContent = src.weight + "%";
        updateBlendPrompt();
      });
      const srcAudioEl = card.querySelector("audio");
      card.querySelector(".preview-cut-btn").addEventListener("click", function () {
        if (!srcAudioEl) return;
        const startAt = Math.max(0, Number(src.startSec) || 0);
        const stopAt = Math.max(startAt + 0.1, Number(src.endSec) || src.duration_sec);
        if (srcAudioEl._cutStopHandler) {
          srcAudioEl.removeEventListener("timeupdate", srcAudioEl._cutStopHandler);
        }
        srcAudioEl._cutStopHandler = function () {
          if (srcAudioEl.currentTime >= stopAt) {
            srcAudioEl.pause();
            srcAudioEl.removeEventListener("timeupdate", srcAudioEl._cutStopHandler);
          }
        };
        srcAudioEl.addEventListener("timeupdate", srcAudioEl._cutStopHandler);
        srcAudioEl.currentTime = startAt;
        srcAudioEl.play().catch(() => {});
      });

      card.querySelector(".scan-src-btn").addEventListener("click", async function () {
        if (src.suggested_dsp) {
          applyFormState(
            {
              gender: src.inferred_gender,
              age: src.inferred_age,
              resonance: src.inferred_resonance,
              dsp: src.suggested_dsp
            },
            true,
            true
          );
        }
        await copyText(Presets.buildGeminiSampleDnaPrompt(src), "Lệnh Quét DNA (thả kèm mẫu vào Gemini Pro)");
      });
      card.querySelector(".del-src-btn").addEventListener("click", function () {
        state.sources = state.sources.filter((s) => s.file_id !== src.file_id);
        renderSources();
      });

      list.appendChild(card);
    });

    updateBlendSummary(totalTrimmed);
  }

  function updateBlendSummary(preTotal) {
    const total =
      preTotal !== undefined
        ? preTotal
        : state.sources.reduce((acc, s) => acc + Math.max(0, s.endSec - s.startSec), 0);
    $("totalDurationLabel").textContent = total.toFixed(1) + "s";
    $("durationMeterFill").style.width = Math.min(100, (total / 45) * 100) + "%";

    if (total === 0) $("readinessLabel").textContent = "Chưa có file mẫu (Khoảng vàng: 8s–15s)";
    else if (total < 6) $("readinessLabel").textContent = "Hơi ngắn — nên đạt 8s–15s giọng sạch";
    else if (total <= 18) $("readinessLabel").textContent = "✅ Khoảng vàng lý tưởng cho F5-TTS Zero-shot!";
    else if (total <= 45) $("readinessLabel").textContent = "Đủ đa mẫu (F5-TTS tốt nhất khi cắt gọn 10s–15s tinh túy)";
    else $("readinessLabel").textContent = "Rất dài (>45s) — phù hợp Fine-tune hơn Zero-shot";

    $("mergeExportBtn").disabled = state.sources.length === 0;
    updateBlendPrompt();
  }

  function updateBlendPrompt() {
    $("blendPromptOutput").textContent = Presets.buildMultiSourceBlendPrompt(
      state.sources,
      $("blendNotesInput").value.trim()
    );
  }

  async function handleBlendUpload(fileList) {
    if (!state.serverOnline) {
      showToast("Cần bật server.py để xử lý cắt/lọc FFmpeg. Bạn vẫn tạo được file Colab .ipynb ở cột phải!");
      return;
    }
    const files = Array.from(fileList || []);
    if (!files.length) return;
    let ok = 0;
    for (const f of files) {
      try {
        const info = await uploadAudioRaw(f);
        try {
          const ac = await apiJson("/api/analyze-sample", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ file_id: info.file_id })
          });
          Object.assign(info, ac);
        } catch (e) {}
        info.startSec = 0;
        info.endSec = Number(Math.min(info.duration_sec, 15).toFixed(1));
        info.weight = 50;
        info.trait = "timbre";
        state.sources.push(info);
        ok++;
      } catch (err) {
        showToast(err.message);
      }
    }
    if (ok > 0) {
      renderSources();
      showToast("Đã nạp & phân tích âm học " + ok + " file mẫu!");
    }
  }

  function initBlendTab() {
    const drop = $("blendDropzone");
    const input = $("blendFileInput");
    drop.addEventListener("click", () => input.click());
    input.addEventListener("change", function () {
      handleBlendUpload(this.files);
      this.value = "";
    });
    drop.addEventListener("dragover", function (e) {
      e.preventDefault();
      drop.classList.add("dragover");
    });
    drop.addEventListener("dragleave", () => drop.classList.remove("dragover"));
    drop.addEventListener("drop", function (e) {
      e.preventDefault();
      drop.classList.remove("dragover");
      handleBlendUpload(e.dataTransfer.files);
    });

    $("clearSourcesBtn").addEventListener("click", () => {
      state.sources = [];
      $("masterResultBox").style.display = "none";
      renderSources();
    });
    $("blendNotesInput").addEventListener("input", updateBlendPrompt);
    $("refTextInput").addEventListener("input", broadcastStateSnapshot);

    $("mergeExportBtn").addEventListener("click", async function () {
      if (!state.sources.length) return;
      const btn = this;
      btn.disabled = true;
      btn.textContent = "⏳ Đang lọc ồn, cắt chuẩn giây & tạo Colab tiếng Việt...";
      try {
        const form = readFormState();
        const res = await apiJson("/api/master-samples", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            items: state.sources.map((s) => ({
              file_id: s.file_id,
              start_sec: s.startSec,
              end_sec: s.endSec
            })),
            trim_silence: $("trimSilenceCheck").checked,
            denoise: $("blendDenoiseCheck").checked,
            normalize_lufs: $("blendLufsCheck").checked,
            voice_name: form.voiceName || "Giong_Doc_Ban",
            script: form.script,
            blend_notes: $("blendNotesInput").value.trim(),
            ref_text: $("refTextInput").value.trim()
          })
        });
        $("masterMetaLabel").textContent =
          `Đã chuẩn hóa ${res.segment_count} đoạn → ${res.duration_sec}s (24kHz Mono, -16 LUFS) + F5-TTS Tiếng Việt`;
        $("masterAudioPlayer").src = res.master_wav_url + "?t=" + Date.now();
        $("downloadMasterWavLink").href = res.master_wav_url;
        $("downloadColabLink").href = res.colab_url;
        $("masterResultBox").style.display = "block";
        showToast("Xuất Master WAV + Notebook F5-TTS Tiếng Việt thành công!");
      } catch (err) {
        showToast(err.message);
      } finally {
        btn.disabled = false;
        btn.textContent = "⚡ Xuất Master WAV + Notebook F5-TTS Tiếng Việt";
      }
    });

    $("quickColabBtn").addEventListener("click", async function () {
      const form = readFormState();
      const refText = $("refTextInput").value.trim();
      const blendNotes = $("blendNotesInput").value.trim();
      if (state.serverOnline) {
        try {
          const res = await apiJson("/api/export-colab", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              voice_name: form.voiceName || "Giong_Doc_Ban",
              script: form.script,
              blend_notes: blendNotes,
              ref_text: refText
            })
          });
          triggerDownload(res.colab_url, res.colab_filename);
          return;
        } catch (e) {}
      }
      const nbJson = Presets.buildColabNotebookClient({
        voiceName: form.voiceName,
        script: form.script,
        blendNotes,
        refText
      });
      triggerBlobDownload(nbJson, "AI_Voice_Clone_Colab_T4.ipynb", "application/json");
    });

    $("copyBlendPromptBtn").addEventListener("click", () =>
      copyText($("blendPromptOutput").textContent, "Lệnh Phối Giọng")
    );

    renderSources();
  }

  // --- TAB 3: OFFLINE DSP POLISHER (SINGLE + BATCH) ---
  function readPolishDsp() {
    return {
      formant_semitones: Number($("pFormantRange").value),
      pitch_semitones: Number($("pPitchRange").value),
      bass_db: Number($("pBassRange").value),
      presence_db: Number($("pPresenceRange").value),
      speed: Number($("pSpeedRange").value),
      low_cut: $("pLowCutCheck").checked,
      denoise: $("pDenoiseCheck").checked,
      deess: $("pDeessCheck").checked,
      normalize_lufs: $("pLufsCheck").checked,
      target_lufs: Number($("pLufsTargetSelect") ? $("pLufsTargetSelect").value : -16)
    };
  }

  function applyPolishDspValues(d) {
    if (!d) return;
    $("pFormantRange").value = d.formant_semitones ?? -0.8;
    $("pPitchRange").value = d.pitch_semitones ?? -0.6;
    $("pBassRange").value = d.bass_db ?? 2.5;
    $("pPresenceRange").value = d.presence_db ?? 1.5;
    $("pSpeedRange").value = d.speed ?? 1.0;
    if (d.low_cut !== undefined) $("pLowCutCheck").checked = Boolean(d.low_cut);
    if (d.denoise !== undefined) $("pDenoiseCheck").checked = Boolean(d.denoise);
    if (d.deess !== undefined) $("pDeessCheck").checked = Boolean(d.deess);
    if (d.normalize_lufs !== undefined) $("pLufsCheck").checked = Boolean(d.normalize_lufs);
    if ($("pLufsTargetSelect")) {
      $("pLufsTargetSelect").value = String(Math.round(Number(d.target_lufs ?? -16)) === -14 ? -14 : -16);
    }
    updatePolishBadges();
  }

  function updatePolishBadges() {
    const p = readPolishDsp();
    $("pFormantVal").textContent = (p.formant_semitones > 0 ? "+" : "") + p.formant_semitones.toFixed(1) + " st";
    $("pPitchVal").textContent = (p.pitch_semitones > 0 ? "+" : "") + p.pitch_semitones.toFixed(1) + " st";
    $("pBassVal").textContent = (p.bass_db > 0 ? "+" : "") + p.bass_db.toFixed(1) + " dB";
    $("pPresenceVal").textContent = (p.presence_db > 0 ? "+" : "") + p.presence_db.toFixed(1) + " dB";
    $("pSpeedVal").textContent = p.speed.toFixed(2) + "x";
  }

  function loadPromotedIntoPolish(info) {
    state.polishQueue = [];
    if ($("polishBatchBox")) $("polishBatchBox").style.display = "none";
    state.polishFileId = info.file_id;
    state.polishFilename = info.filename.replace(/\.[^.]+$/, "");
    $("polishFileInfo").textContent = `${info.filename} (${info.duration_sec}s | ${info.sample_rate}Hz)`;
    $("polishOriginalPlayer").src = info.audio_url;
    $("polishPlayersBox").style.display = "block";
    $("polishOutputBox").style.display = "none";
    $("runPolishBtn").disabled = false;
  }

  function renderPolishBatchQueue() {
    const box = $("polishBatchBox");
    const qEl = $("polishBatchQueue");
    if (!box || !qEl) return;
    qEl.innerHTML = "";
    if ($("polishBatchResults")) $("polishBatchResults").innerHTML = "";
    if ($("downloadBatchZipLink")) $("downloadBatchZipLink").style.display = "none";

    if (state.polishQueue.length < 2) {
      box.style.display = "none";
      return;
    }

    $("polishPlayersBox").style.display = "none";
    $("runPolishBtn").disabled = true;
    box.style.display = "block";
    $("polishBatchTitle").textContent = `📦 Hàng đợi xử lý hàng loạt (${state.polishQueue.length} file)`;
    $("polishFileInfo").textContent = `Đã nạp ${state.polishQueue.length} file để xử lý đồng loạt cùng 1 chữ ký DSP.`;

    state.polishQueue.forEach((item, idx) => {
      const row = document.createElement("div");
      row.className = "batch-item";
      row.innerHTML =
        `<span>#${idx + 1}. <strong>${escapeHtml(item.filename)}</strong> (${item.duration_sec}s | ${item.sample_rate}Hz)</span>` +
        `<button class="btn btn-danger btn-xs" type="button">Bỏ</button>`;
      row.querySelector("button").addEventListener("click", () => {
        state.polishQueue = state.polishQueue.filter((q) => q.file_id !== item.file_id);
        if (state.polishQueue.length === 1) {
          loadPromotedIntoPolish(state.polishQueue[0]);
        } else if (state.polishQueue.length === 0) {
          $("polishFileInfo").textContent = "Chưa nạp file nào — 1 file để nghe so sánh A/B, từ 2 file trở lên để xử lý hàng loạt (.ZIP).";
          renderPolishBatchQueue();
        } else {
          renderPolishBatchQueue();
        }
      });
      qEl.appendChild(row);
    });
  }

  async function handlePolishUpload(fileList) {
    const files = Array.from(fileList || []).filter(Boolean);
    if (!files.length) return;
    if (!state.serverOnline) {
      showToast("Cần bật server.py (chay_voice_studio.bat) để chạy hậu kỳ FFmpeg.");
      return;
    }
    try {
      if (files.length === 1 && state.polishQueue.length === 0) {
        const info = await uploadAudioRaw(files[0]);
        loadPromotedIntoPolish(info);
        showToast("Đã nạp file vào phòng hậu kỳ DSP");
        return;
      }

      if (state.polishFileId && state.polishQueue.length === 0) {
        state.polishQueue.push({
          file_id: state.polishFileId,
          filename: state.polishFilename + ".wav",
          duration_sec: "-",
          sample_rate: "-"
        });
      }
      for (const f of files) {
        const info = await uploadAudioRaw(f);
        state.polishQueue.push(info);
      }
      if (state.polishQueue.length === 1) {
        loadPromotedIntoPolish(state.polishQueue[0]);
      } else {
        renderPolishBatchQueue();
      }
      showToast(`Đã nạp ${files.length} file vào phòng hậu kỳ!`);
    } catch (err) {
      showToast(err.message);
    }
  }

  function initPolishTab() {
    const drop = $("polishDropzone");
    const input = $("polishFileInput");
    drop.addEventListener("click", () => input.click());
    input.addEventListener("change", function () {
      handlePolishUpload(this.files);
      this.value = "";
    });
    drop.addEventListener("dragover", function (e) {
      e.preventDefault();
      drop.classList.add("dragover");
    });
    drop.addEventListener("dragleave", () => drop.classList.remove("dragover"));
    drop.addEventListener("drop", function (e) {
      e.preventDefault();
      drop.classList.remove("dragover");
      handlePolishUpload(e.dataTransfer.files);
    });

    if ($("clearPolishBatchBtn")) {
      $("clearPolishBatchBtn").addEventListener("click", () => {
        state.polishQueue = [];
        state.polishFileId = null;
        $("polishFileInfo").textContent = "Chưa nạp file nào — 1 file để nghe so sánh A/B, từ 2 file trở lên để xử lý hàng loạt (.ZIP).";
        renderPolishBatchQueue();
      });
    }

    if ($("runBatchPolishBtn")) {
      $("runBatchPolishBtn").addEventListener("click", async function () {
        if (state.polishQueue.length < 2) return;
        const btn = this;
        btn.disabled = true;
        btn.textContent = "⏳ Đang xử lý hàng loạt Two-Pass DSP...";
        try {
          const res = await apiJson("/api/polish-batch", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              file_ids: state.polishQueue.map((q) => q.file_id),
              dsp: readPolishDsp()
            })
          });
          const resEl = $("polishBatchResults");
          resEl.innerHTML = "";
          (res.items || []).forEach((item) => {
            const row = document.createElement("div");
            row.className = "batch-item";
            row.innerHTML =
              `<span>✅ <strong>${escapeHtml(item.filename)}</strong> (${item.duration_sec}s • ${item.target_lufs || "Raw"} LUFS)</span>` +
              `<a class="btn btn-accent btn-xs download-Intercept" href="${item.audio_url}" download="${escapeHtml(item.filename)}">⬇️ Tải WAV</a>`;
            const dlLink = row.querySelector("a");
            dlLink.addEventListener("click", (e) => {
              if (IS_VSCODE) {
                e.preventDefault();
                triggerDownload(dlLink.href, item.filename);
              }
            });
            resEl.appendChild(row);
          });
          const zipBtn = $("downloadBatchZipLink");
          zipBtn.href = res.zip_url;
          zipBtn.download = res.zip_filename || "AI_Voice_Studio_Batch_DocBan.zip";
          zipBtn.style.display = "inline-flex";
          showToast(`Hoàn tất xử lý ${res.count} file & đóng gói .ZIP!`);
        } catch (err) {
          showToast(err.message);
        } finally {
          btn.disabled = false;
          btn.textContent = "⚡ Xử Lý Hàng Loạt & Tải Trọn Bộ (.ZIP)";
        }
      });
    }

    ["pFormantRange", "pPitchRange", "pBassRange", "pPresenceRange", "pSpeedRange"].forEach((id) => {
      $(id).addEventListener("input", updatePolishBadges);
    });

    $("syncDspFromDesignBtn").addEventListener("click", function () {
      applyPolishDspValues(readDesignDsp());
      showToast("Đã đồng bộ thông số DSP từ Tab 1 / Hồ sơ đang mở!");
    });

    $("resetPolishBtn").addEventListener("click", () => {
      applyPolishDspValues({
        formant_semitones: -0.8,
        pitch_semitones: -0.6,
        bass_db: 2.5,
        presence_db: 1.5,
        speed: 1.0,
        low_cut: true,
        denoise: false,
        deess: false,
        normalize_lufs: true
      });
    });

    $("runPolishBtn").addEventListener("click", async function () {
      if (!state.polishFileId) return;
      const btn = this;
      btn.disabled = true;
      btn.textContent = "⏳ Đang xử lý Formant + EQ + -16 LUFS...";
      try {
        const res = await apiJson("/api/polish", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            file_id: state.polishFileId,
            dsp: readPolishDsp()
          })
        });
        const lufsTag = res.target_lufs ? `${res.target_lufs} LUFS (${res.loudnorm_mode || "two-pass"})` : "Raw";
        $("polishOutputMeta").textContent = `Bản Độc Bản (${res.duration_sec}s • 24kHz WAV • ${res.dsp_mode} • ${lufsTag})`;
        $("polishFinalPlayer").src = res.audio_url + "?t=" + Date.now();
        $("downloadPolishLink").href = res.audio_url;
        $("downloadPolishLink").download = (state.polishFilename || "voice") + "_docban.wav";
        $("polishOutputBox").style.display = "block";
        $("polishFinalPlayer").play().catch(() => {});
        showToast("Đã hoàn tất biến hình giọng độc bản!");
      } catch (err) {
        showToast(err.message);
      } finally {
        btn.disabled = false;
        btn.textContent = "✨ Xử Lý DSP & Nghe So Sánh";
      }
    });

    updatePolishBadges();
  }

  // --- TAB 4: PROFILES BANK (SERVER + LOCALSTORAGE FALLBACK) ---
  function saveProfilesLocalBackup() {
    try {
      localStorage.setItem(LOCAL_PROFILES_KEY, JSON.stringify(state.profiles));
    } catch (e) {}
  }

  function loadProfilesLocalBackup() {
    try {
      const raw = localStorage.getItem(LOCAL_PROFILES_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch (e) {
      return [];
    }
  }

  function renderProfiles() {
    $("profileCountBadge").textContent = String(state.profiles.length);
    const grid = $("profilesGrid");
    if (!grid) return;
    grid.innerHTML = "";
    if (state.profiles.length === 0) {
      grid.innerHTML =
        `<div style="color:var(--text-muted); font-size:13px;">Chưa có hồ sơ nào. Hãy thiết kế ở Tab 1 (hoặc dán JSON giọng mẫu từ Gemini Pro) rồi bấm <strong>"➕ Lưu vào Tủ"</strong>.</div>`;
      return;
    }

    state.profiles.forEach(function (prof) {
      const isCurrent = state.activeProfileId && prof.id === state.activeProfileId;
      const card = document.createElement("div");
      card.className = "profile-card" + (isCurrent ? " active-prof" : "");
      const d = prof.dsp || {};
      card.innerHTML =
        `<div>` +
        `  <h4>${escapeHtml(prof.voiceName || "Giọng chưa đặt tên")} ${isCurrent ? '<span class="mini-pill">Đang mở</span>' : ""}</h4>` +
        `  <p>${prof.gender === "female" ? "Nữ" : "Nam"}, ${escapeHtml(prof.age)} tuổi • ${escapeHtml(prof.region)}</p>` +
        `  <p style="margin-top:4px;">Formant: ${numText(d.formant_semitones)}st | Pitch: ${numText(d.pitch_semitones)}st | Bass: ${numText(d.bass_db)}dB</p>` +
        `</div>` +
        `<div class="btn-row">` +
        `  <button class="btn btn-primary btn-sm load-prof-btn" type="button">Nạp Form</button>` +
        `  <button class="btn btn-sm apply-polish-prof-btn" type="button">🎛️ Sang Tab 3</button>` +
        `  <button class="btn btn-danger btn-sm del-prof-btn" type="button">Xóa</button>` +
        `</div>`;

      card.querySelector(".load-prof-btn").addEventListener("click", function () {
        applyFormState(prof, true, false);
        broadcastStateSnapshot();
        document.querySelector('.tab-btn[data-tab="tab-design"]').click();
        showToast("Đã nạp hồ sơ: " + prof.voiceName);
      });

      card.querySelector(".apply-polish-prof-btn").addEventListener("click", function () {
        applyPolishDspValues(prof.dsp);
        document.querySelector('.tab-btn[data-tab="tab-polish"]').click();
        showToast("Đã áp DSP của '" + prof.voiceName + "' sang Tab 3!");
      });

      card.querySelector(".del-prof-btn").addEventListener("click", async function () {
        if (state.activeProfileId === prof.id) setActiveProfileTrack(null);
        if (state.serverOnline) {
          try {
            const res = await apiJson("/api/profiles/" + encodeURIComponent(prof.id), { method: "DELETE" });
            state.profiles = res.profiles;
            saveProfilesLocalBackup();
            renderProfiles();
            return;
          } catch (err) {}
        }
        state.profiles = state.profiles.filter((p) => p.id !== prof.id);
        saveProfilesLocalBackup();
        renderProfiles();
      });

      grid.appendChild(card);
    });
  }

  async function persistProfile(asUpdate) {
    const payload = readFormState();
    if (!asUpdate) {
      delete payload.id;
    }
    if (!payload.voiceName) payload.voiceName = "Giọng thiết kế " + (state.profiles.length + 1);

    if (state.serverOnline) {
      try {
        const res = await apiJson("/api/profiles", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        state.profiles = res.profiles || [];
        saveProfilesLocalBackup();
        setActiveProfileTrack(res.profile.id);
        showToast((asUpdate ? "Đã cập nhật hồ sơ: " : "Đã lưu hồ sơ mới: ") + payload.voiceName);
        return;
      } catch (err) {
        showToast(err.message);
        return;
      }
    }

    payload.id = payload.id || "local_" + Date.now();
    state.profiles = [payload, ...state.profiles.filter((p) => p.id !== payload.id)];
    saveProfilesLocalBackup();
    setActiveProfileTrack(payload.id);
    showToast("Đã lưu hồ sơ vào bộ nhớ trình duyệt!");
  }

  async function loadProfiles() {
    if (state.serverOnline) {
      try {
        const res = await apiJson("/api/profiles");
        state.profiles = res.profiles || [];
        saveProfilesLocalBackup();
        renderProfiles();
        return;
      } catch (e) {}
    }
    state.profiles = loadProfilesLocalBackup();
    renderProfiles();
  }

  function initProfilesTab() {
    $("saveProfileBtn").addEventListener("click", () => persistProfile(false));
    $("updateProfileBtn").addEventListener("click", () => persistProfile(true));

    $("exportProfilesBtn").addEventListener("click", function () {
      triggerBlobDownload(JSON.stringify(state.profiles, null, 2), "ai-voice-profiles-backup.json", "application/json");
    });

    $("importProfilesInput").addEventListener("change", async function () {
      const file = this.files[0];
      if (!file) return;
      try {
        const parsed = JSON.parse(await file.text());
        if (!Array.isArray(parsed)) throw new Error("File JSON phải là mảng hồ sơ.");
        if (state.serverOnline) {
          const res = await apiJson("/api/profiles/import", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(parsed)
          });
          state.profiles = res.profiles || [];
          saveProfilesLocalBackup();
          renderProfiles();
          showToast("Đã nhập " + res.added + " hồ sơ!");
        } else {
          state.profiles = [...parsed, ...state.profiles];
          saveProfilesLocalBackup();
          renderProfiles();
          showToast("Đã nhập " + parsed.length + " hồ sơ (Offline)!");
        }
      } catch (err) {
        showToast(err.message || "File JSON không hợp lệ");
      }
      this.value = "";
    });
  }

  // --- BUILT-IN STUDIO & VS CODE SIDEBAR CHAT ASSISTANT ---
  function updateChatKeyStatus(hasKey, masked) {
    state.chatHasApiKey = Boolean(hasKey);
    $("chatModeBadge").textContent = hasKey ? "⚡ Gemini Direct" : "0đ Pro Bridge";
    $("apiKeyStatusLabel").textContent = hasKey ? `Đã cài (${masked || "Active"})` : "Chưa cài (đang dùng 0đ Pro)";
    // Gemini TTS is the most natural engine: use it by default once a key exists, unless the user chose by hand.
    const sel = $("synthEngineSelect");
    if (!sel) return;
    const d = Presets.decideEngine({
      engine: sel.value, hasKey: Boolean(hasKey), manual: state.engineTouched, auto: state.engineAuto
    });
    if (!d.changed) return;
    sel.value = d.engine;
    state.engineAuto = d.auto;
    toggleGeminiEngineUi();
    // Before the saved state is restored at boot, broadcasting would overwrite it with the default form.
    if (state.syncReady) {
      broadcastStateSnapshot();
      if (hasKey) showToast("Đã tự chuyển engine sang Gemini TTS vì đã có API key. Muốn dùng Edge-TTS 0đ thì chọn lại ở ô Engine.");
    }
  }

  function appendChatBubble(role, htmlContent, opts) {
    const box = $("chatMessages");
    const div = document.createElement("div");
    div.className = "chat-bubble " + role;
    div.innerHTML = htmlContent;

    if (opts && opts.audio && opts.audio.audio_url) {
      const player = document.createElement("audio");
      player.controls = true;
      player.src = opts.audio.audio_url + "?t=" + Date.now();
      div.appendChild(player);
      player.play().catch(() => {});
    }

    if (opts && opts.copyPrompt) {
      const card = document.createElement("div");
      card.className = "chat-copy-card";
      const pre = document.createElement("pre");
      pre.textContent = opts.copyPrompt;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-primary btn-xs";
      btn.textContent = "📋 Copy " + (opts.copyLabel || "Lệnh");
      btn.addEventListener("click", () => copyText(opts.copyPrompt, opts.copyLabel || "Lệnh"));
      card.appendChild(pre);
      card.appendChild(btn);
      div.appendChild(card);
    }

    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }

  function formatSimpleMarkdown(text) {
    return escapeHtml(text)
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\n/g, "<br/>");
  }

  async function sendChatMessage(overrideText, autoPreview) {
    const input = $("chatInput");
    const msg = overrideText !== undefined ? overrideText : input.value.trim();
    const attached = state.chatAttachedFile;

    if (!msg && !attached) return;

    const userLabel = (attached ? `📎 [${attached.name}] ` : "") + msg;
    appendChatBubble("user", escapeHtml(userLabel));
    if (overrideText === undefined) input.value = "";

    state.chatAttachedFile = null;
    $("chatAttachBar").style.display = "none";

    if (!state.serverOnline) {
      const dna = Presets.parseVoiceDnaJson(msg);
      if (dna) {
        applyFormState(dna, true, true);
        applyPolishDspValues(dna.dsp);
        broadcastStateSnapshot();
        appendChatBubble("bot", formatSimpleMarkdown(`Đã nhận diện & áp DNA giọng mẫu **${dna.voiceName}** (Offline)!`));
        return;
      }
      appendChatBubble(
        "bot",
        "Máy chủ DSP chưa bật. Mình vẫn tạo sẵn lệnh cho **Claude Pro** bên dưới (hoặc bạn có thể dán JSON từ Gemini Pro vào đây):",
        {
          copyLabel: "Lệnh Claude Pro",
          copyPrompt: Presets.buildClaudeDirectorPrompt(readFormState())
        }
      );
      return;
    }

    $("chatSendBtn").disabled = true;
    try {
      let uploadedFileId = null;
      if (attached) {
        const up = await uploadAudioRaw(attached);
        uploadedFileId = up.file_id;
      }

      const res = await apiJson("/api/chat/message", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: msg,
          state: readFormState(),
          file_id: uploadedFileId,
          auto_preview: Boolean(autoPreview)
        })
      });

      if (res.action) {
        if (res.action.type === "apply_dna" && res.action.data) {
          setActiveProfileTrack(null);
          applyFormState(res.action.data, true, true);
          applyPolishDspValues(res.action.data.dsp);
          broadcastStateSnapshot();
        } else if (res.action.type === "update_state" && res.action.data) {
          applyFormState(res.action.data, true, true);
          broadcastStateSnapshot();
        }
      }

      appendChatBubble("bot", formatSimpleMarkdown(res.reply || "Đã xử lý."), {
        audio: res.audio,
        copyLabel: res.copy_label,
        copyPrompt: res.copy_prompt
      });
    } catch (err) {
      appendChatBubble("bot", "⚠️ " + escapeHtml(err.message));
    } finally {
      $("chatSendBtn").disabled = false;
    }
  }

  async function initChatDrawer() {
    appendChatBubble(
      "bot",
      formatSimpleMarkdown(
        "Chào bạn! Đây là **Khung Chat Đạo Diễn Giọng** (chạy ngay trong VS Code & Trình duyệt):\n" +
          "• 📎 Bấm **Quét file mẫu** để đo tần số giọng (Hz) & lấy lệnh Gemini Pro.\n" +
          "• 📥 Dán thẳng **JSON từ Gemini Pro** vào đây để tự chỉnh toàn bộ Form + DSP.\n" +
          "• 🎛️ Gõ tự nhiên: `trầm ấm hơn`, `nhanh hơn`, hoặc `đọc thử: Xin chào...`"
      )
    );

    if (state.serverOnline) {
      try {
        const cfg = await apiJson("/api/chat/config");
        updateChatKeyStatus(cfg.has_api_key, cfg.masked_key);
        if ($("chatModelSelect") && cfg.model) $("chatModelSelect").value = cfg.model;
        if ($("chatTtsModelSelect") && cfg.tts_model) $("chatTtsModelSelect").value = cfg.tts_model;
      } catch (e) {}
    }

    $("chatSettingsToggleBtn").addEventListener("click", function () {
      const p = $("chatSettingsPanel");
      p.style.display = p.style.display === "none" ? "block" : "none";
    });

    const saveChatModels = async () => {
      if (!state.serverOnline) return;
      try {
        await apiJson("/api/chat/config", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            model: $("chatModelSelect") ? $("chatModelSelect").value : undefined,
            tts_model: $("chatTtsModelSelect") ? $("chatTtsModelSelect").value : undefined
          })
        });
        showToast("Đã cập nhật model Gemini!");
      } catch (e) {}
    };
    if ($("chatModelSelect")) $("chatModelSelect").addEventListener("change", saveChatModels);
    if ($("chatTtsModelSelect")) $("chatTtsModelSelect").addEventListener("change", saveChatModels);

    $("saveApiKeyBtn").addEventListener("click", async function () {
      const key = $("chatApiKeyInput").value.trim();
      if (!state.serverOnline) {
        showToast("Cần bật server.py để lưu cấu hình API Key.");
        return;
      }
      try {
        const cfg = await apiJson("/api/chat/config", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            gemini_api_key: key,
            model: $("chatModelSelect") ? $("chatModelSelect").value : undefined,
            tts_model: $("chatTtsModelSelect") ? $("chatTtsModelSelect").value : undefined
          })
        });
        $("chatApiKeyInput").value = "";
        updateChatKeyStatus(cfg.has_api_key, cfg.masked_key);
        showToast(cfg.has_api_key ? "Đã lưu Gemini API Key!" : "Đã chuyển về chế độ 0đ Pro Bridge");
      } catch (err) {
        showToast(err.message);
      }
    });

    $("clearApiKeyBtn").addEventListener("click", async function () {
      if (!state.serverOnline) return;
      const cfg = await apiJson("/api/chat/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ gemini_api_key: "" })
      });
      updateChatKeyStatus(cfg.has_api_key, cfg.masked_key);
      showToast("Đã xóa API Key — dùng 100% gói Chat Pro 0đ.");
    });

    $("chatCopyGemBtn").addEventListener("click", () =>
      copyText(Presets.buildGeminiGemSetup(), "Gemini Gem Quét Mẫu")
    );
    $("chatCopyProjectBtn").addEventListener("click", () =>
      copyText(Presets.buildClaudeProjectSetup(readFormState()), "Claude Project Kênh")
    );

    $("chatAttachBtn").addEventListener("click", () => $("chatFileInput").click());
    $("chipScanSample").addEventListener("click", () => $("chatFileInput").click());

    $("chatFileInput").addEventListener("change", function () {
      const f = this.files[0];
      if (!f) return;
      state.chatAttachedFile = f;
      $("chatAttachName").textContent = "📎 " + f.name;
      $("chatAttachBar").style.display = "flex";
      this.value = "";
      sendChatMessage("Phân tích file giọng mẫu này", false);
    });

    $("chatRemoveAttachBtn").addEventListener("click", function () {
      state.chatAttachedFile = null;
      $("chatAttachBar").style.display = "none";
    });

    $("chipCopyDnaPrompt").addEventListener("click", () => {
      const prompt = Presets.buildGeminiSampleDnaPrompt(null);
      copyText(prompt, "Lệnh Quét DNA (Gemini Pro)");
      appendChatBubble(
        "bot",
        "Đã copy **Lệnh Quét DNA Giọng Mẫu**! Hãy thả file mẫu + dán lệnh này vào **Gemini Pro**, sau đó dán kết quả JSON ngược vào ô chat này.",
        { copyLabel: "Lệnh Quét DNA", copyPrompt: prompt }
      );
    });

    $("chipClaudeScript").addEventListener("click", () => {
      const prompt = Presets.buildClaudeDirectorPrompt(readFormState());
      copyText(prompt, "Lệnh Biên Tập (Claude Pro)");
      appendChatBubble("bot", "Đã copy **Lệnh Biên Tập Nhịp Thở** cho kịch bản hiện tại:", {
        copyLabel: "Lệnh Claude Pro",
        copyPrompt: prompt
      });
    });

    $("chipPreviewNow").addEventListener("click", () => {
      sendChatMessage("Đọc thử kịch bản hiện tại", true);
    });

    $("chatSendBtn").addEventListener("click", () => sendChatMessage());
    $("chatInput").addEventListener("keydown", function (e) {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendChatMessage();
      }
    });

    const drawer = $("chatDrawer");
    drawer.addEventListener("dragover", (e) => e.preventDefault());
    drawer.addEventListener("drop", function (e) {
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        const file = e.dataTransfer.files[0];
        // Video: chỉ 6 đuôi server xử lý (routes/video_input.VIDEO_EXTS), không nhận mọi video/* (.ts, .flv… đi nhầm đường tiếng).
        if (/^audio\//.test(file.type) || /\.(wav|mp3|m4a|ogg|flac|mp4|mov|webm|mkv|m4v|avi)$/i.test(file.name)) {
          e.preventDefault();
          state.chatAttachedFile = file;
          sendChatMessage("Phân tích file giọng mẫu này", false);
        }
      }
    });
  }

  function initCrossViewSync() {
    try {
      const saved = localStorage.getItem(LOCAL_STATE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed && parsed.voiceName) {
          applyFormState(parsed, true, false);
        }
      }
    } catch (e) {}
    state.syncReady = true;

    if (syncChannel) {
      syncChannel.addEventListener("message", function (ev) {
        if (ev.data && ev.data.type === "state_sync" && ev.data.state) {
          applyFormState(ev.data.state, true, false);
          if (ev.data.state.dsp) applyPolishDspValues(ev.data.state.dsp);
        }
      });
    }
  }

  async function initAbbrDictionary() {
    $("abbrSaveBtn").addEventListener("click", async function () {
      const parsed = Presets.parseAbbrText($("abbrInput").value);
      if (parsed.errors.length) {
        showToast("Dòng " + parsed.errors.join(", ") + " sai cú pháp (cần: VIẾT TẮT = cách đọc). Chưa lưu.");
        return;
      }
      try {
        const res = await apiJson("/api/abbreviations", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ abbreviations: parsed.map })
        });
        $("abbrInput").value = Presets.formatAbbrText(res.abbreviations);
        const withDigits = Object.keys(res.abbreviations).filter((k) => /[0-9]/.test(k));
        showToast(
          "Đã lưu " + Object.keys(res.abbreviations).length + " viết tắt riêng — áp dụng từ lần đọc tiếp theo." +
            (withDigits.length ? " Lưu ý: " + withDigits.join(", ") + " có chữ số nên số sẽ được đọc trước, mục này chưa có hiệu lực." : "")
        );
      } catch (err) {
        showToast(err.message);
      }
    });
    try {
      const res = await apiJson("/api/abbreviations");
      $("abbrInput").value = Presets.formatAbbrText(res.abbreviations);
      $("abbrInput").disabled = false;
      $("abbrSaveBtn").disabled = false;
      $("abbrHint").textContent =
        `Mỗi dòng: GPU = gi pi iu. Đã có sẵn ${Object.keys(res.defaults || {}).length} viết tắt mặc định (TP.HCM, UBND…); phân biệt hoa thường, mục trùng sẽ thay cách đọc mặc định.`;
    } catch (err) {
      $("abbrHint").textContent = "⚠️ Không tải được từ điển (" + err.message + "). Tải lại trang để sửa, tránh lưu đè.";
    }
  }

  document.addEventListener("DOMContentLoaded", async function () {
    initNavigation();
    await checkHealth();
    initDesignTab();
    initAbbrDictionary();
    initBlendTab();
    initPolishTab();
    initProfilesTab();
    await loadProfiles();
    initCrossViewSync();
    await initChatDrawer();
  });
})();
