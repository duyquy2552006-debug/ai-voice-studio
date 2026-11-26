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
4. **Bảo mật:** Tuyệt đối không commit `workspace_data/chat_config.json`, `workspace_data/uploads/*`, `workspace_data/outputs/*`, hay file nhị phân trong `bin/`. Không bao giờ chép API key vào code, tài liệu, file kế hoạch hay câu trả lời — kể cả key "thử". Key Gemini chỉ nằm trong `chat_config.json` (nhập qua ⚙️). `scripts/scan_secrets.py` phải in `SECRET_SCAN_OK` trước mọi commit.

## Lệnh kiểm thử & đóng gói chuẩn (Bắt buộc chạy sau mọi lần sửa code)
- **Kiểm thử E2E (Python + DSP + V8 JS syntax + DOM IDs + VSIX):**
  `.venv\Scripts\python.exe -u tests\test_studio_e2e.py`
  *(Bắt buộc phải in `V8_SYNTAX_OK` và `ALL TESTS PASSED`.)*
- **Đóng gói lại VS Code Extension (khi sửa `vscode-voice-studio/`):**
  `.venv\Scripts\python.exe scripts\build_vsix.py`
- **Quét key/secret:** `.venv\Scripts\python.exe scripts\scan_secrets.py` *(phải in `SECRET_SCAN_OK`)*.
- Gọi gộp cả ba bằng skill **`/kiem-tra`**. Kiểm chứng app chạy thật: `/verify` (dùng skill `run-studio`, port 8799 — không bao giờ đụng 8765).

## Quy trình làm việc với Claude
- **Phân loại task:** nhỏ (1 file, yêu cầu rõ) → làm luôn · vừa/lớn (≥2 module, đổi API `server.py`, đụng DSP hoặc invariant) → Plan mode, chờ duyệt · mơ hồ → hỏi tối đa 3 câu rồi làm.
- **File kế hoạch (`docs/plans/`, mẫu `_MAU.md`):** khi được duyệt → đổi tên `YYYY-MM-DD-<loai>-<mo-ta>.md`, đặt `Trạng thái: Đang làm`, thêm dòng vào `docs/plans/README.md`. Tick checklist khi làm; ghi 1 dòng **Nhật ký** trước khi `/clear` hoặc dừng phiên; PR merge xong → `Xong` + số PR. "Lưu làm sau" → `Hoãn`.
- **Nhánh:** đầu mỗi task sửa code, nếu đang ở `main` và cây sạch → tạo nhánh `feat|fix|refactor|docs|chore/<mo-ta-ngan>`; cây bẩn → hỏi trước.
- **Commit:** `type(scope): mô tả tiếng Việt` (Conventional Commits), scope ∈ `server, dsp, tts, vi_text, colab, ui, vscode, tests, scripts, docs`. Chỉ commit/push/merge khi người dùng bảo.
- **Merge (có remote `origin`):** rebase nhánh lên `main` mới nhất → chạy lại `/kiem-tra` → `gh pr create` (tiêu đề Conventional tiếng Việt, vì nó thành commit squash) → `/code-review` → người dùng bảo "merge" → `gh pr merge --squash --delete-branch` → `git switch main && git pull --ff-only`. Chưa có remote: `git merge --squash <nhánh>` rồi commit.
- **Chặn cứng bằng deny rule** (`.claude/settings.json`): `push --force`, `reset --hard`, `git clean`, đọc `workspace_data/chat_config.json`. Ngoài ra không `checkout -- <file>` hay xóa nhánh chưa merge khi chưa hỏi; không đọc/in API key bằng script.
- **Definition of Done:** `/kiem-tra` đạt; task đụng `server.py`/`dsp.py`/`tts_engine.py`/`static/` thêm `/verify`. Test đỏ → sửa, hoặc báo nguyên văn lỗi; không được báo "xong".
- **Phiên bản:** `2.1.0` hard-code ở `vscode-voice-studio/package.json` và assert trong `tests/test_studio_e2e.py` — bump phải sửa đồng bộ cả hai + tiêu đề file này.
- **Artifact không commit:** `*.vsix`, `vscode-voice-studio/studio_root.json` (do `build_vsix.py` sinh, chứa đường dẫn máy).
- **Báo cáo cuối task (tiếng Việt):** đã đổi gì (link file) · lệnh kiểm chứng đã chạy + output thật · việc còn lại/rủi ro.
- **Tài liệu liên quan:** `docs/LAM_VIEC_VOI_CLAUDE.md` (cheat sheet người dùng), `docs/SAN_XUAT_GIONG.md` (quy trình sản xuất giọng).
