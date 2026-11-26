# AGENTS.md — AI Voice Studio (v2.1)

## Kiến trúc lõi
- `server.py`: FastAPI backend, REST endpoints (`/api/health`, `/api/synthesize`, `/api/polish`, `/api/polish-batch`, `/api/master-samples`, `/api/chat/message`, `/api/gemini/design-voice`), starter profiles.
- `dsp.py`: FFmpeg + `librubberband` (`transients=crisp`) + Two-Pass EBU R128 `loudnorm` (`-16.0` / `-14.0 LUFS`), phân tích F0/RMS, ghép WAV đa đoạn (`concat_wav_files`).
- `tts_engine.py`: Dual TTS engine (`edge-tts` 0đ + `gemini-3.8-flash-tts` qua REST `POST /v1beta/interactions`), Voice Design/Remix (`POST /v1beta/voices`).
- `vi_text.py`: Tách câu tiếng Việt thông minh (`split_vietnamese_chunks`), lọc thẻ cho `edge-tts` (`prepare_text_for_edge_tts`), chuẩn hóa chữ thường giữ dấu cho `F5-TTS ViVoice` (`prepare_chunks_for_f5_vivoice`).
- `colab_gen.py`: Tạo notebook Colab T4 (`hynt/F5-TTS-Vietnamese-ViVoice`) có tự tách câu chữ thường + ghép WAV mượt.
- `static/`: Giao diện Web 4 Tab + Khung Chat (`index.html`, `presets.js`, `app.js`, `styles.css`).
- `vscode-voice-studio/` & `scripts/build_vsix.py`: Extension VS Code (`ai-voice-studio-vscode.vsix`).

## Ranh giới bất biến (Invariants)
1. **Zero-Bloat / Đa Laptop:** Giữ `requirements.txt` gọn nhẹ (chỉ `fastapi`, `uvicorn`, `edge-tts`, `httpx`). Không cài thêm SDK/framework nặng nếu REST `httpx` xử lý được.
2. **Chuẩn âm thanh (`dsp.py`):** `rubberband` luôn bật `transients=crisp`. Two-Pass `loudnorm` bắt buộc chạy Pass 1 với `-loglevel info` (để lấy JSON từ `stderr`) và Pass 2 với `linear=true` (fallback single-pass cho clip cực ngắn).
3. **Thẻ cảm xúc & Kịch bản (`vi_text.py`):** Luôn lọc `<short pause>`, `<breath>`, `<sigh>`, `<laugh>` qua `prepare_text_for_edge_tts()` trước khi gửi `edge-tts`; giữ nguyên thẻ cho `gemini-3.8-flash-tts`; lowercase giữ dấu cho `F5-TTS ViVoice`.
4. **Bảo mật:** Tuyệt đối không commit `workspace_data/chat_config.json`, `workspace_data/uploads/*`, `workspace_data/outputs/*`, hay file nhị phân trong `bin/`.

## Lệnh kiểm thử & đóng gói chuẩn (Bắt buộc chạy sau mọi lần sửa code)
- **Kiểm thử E2E (Python + DSP + V8 JS syntax + DOM IDs + VSIX):**
  `.venv\Scripts\python.exe -u tests\test_studio_e2e.py`
  *(Bắt buộc phải in `V8_SYNTAX_OK` và `ALL TESTS PASSED`.)*
- **Đóng gói lại VS Code Extension (khi sửa `vscode-voice-studio/`):**
  `.venv\Scripts\python.exe scripts\build_vsix.py`
