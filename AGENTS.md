# AGENTS.md — AI Voice Studio (v3.0)

## Kiến trúc lõi
- `server.py` (~40 dòng): dựng app FastAPI, `include_router`, gắn `routes/guard.py` (chặn trang web lạ), mount `/media/uploads` + `/media/outputs` + `/` (static mount sau cùng). Endpoint nằm trong `routes/`, mỗi file dưới 300 dòng, decorator ghi đủ URL (grep `"/api/..."` sẽ ra đúng file): `system.py` (health, cleanup, auto-dsp, profiles, abbreviations, open-pro-window) · `synthesize.py` (`/api/synthesize`, `/api/gemini/design-voice`) · `polish.py` (upload, analyze, polish, polish-batch, master-samples, export-colab) · `chat.py` (`/api/chat/*`). Hàm dùng chung: `common.py` (đường dẫn, profiles, chat config, `_synth_payload`) · `voice_dna.py` (Voice DNA + lệnh chỉnh giọng, hàm thuần) · `abbr_store.py` (từ điển viết tắt riêng → `abbreviations` của `vi_text`) · `video_input.py` (upload video → wav, clip 30s gửi Gemini). Bảng route và tên chưa định nghĩa được `test_server_structure` kiểm.
- `dsp.py`: FFmpeg + `librubberband` (`transients=crisp`) + Two-Pass EBU R128 `loudnorm` (`-16.0` / `-14.0 LUFS`), phân tích F0/RMS, ghép WAV đa đoạn (`concat_wav_files`).
- `tts_engine.py`: Dual TTS engine (`edge-tts` 0đ + `gemini-3.8-flash-tts` qua REST `POST /v1beta/interactions`), Voice Design/Remix (`POST /v1beta/voices`).
- `vi_text.py`: Tách câu tiếng Việt thông minh (`split_vietnamese_chunks`), lọc thẻ cho `edge-tts` (`prepare_text_for_edge_tts`), chuẩn hóa chữ thường giữ dấu cho `F5-TTS ViVoice` (`prepare_chunks_for_f5_vivoice`).
- `colab_gen.py`: Tạo notebook Colab T4 (`hynt/F5-TTS-Vietnamese-ViVoice`) có tự tách câu chữ thường + ghép WAV mượt.
- **Phòng video** (`/video.html`, trang mở đầu của app) = `static/video.html` + `static/motion/`: `mo_core.js`, `mo_types.js`, `mo_types2.js` (đọc kịch bản, giờ ước tính) · `mo_assets.js` (ảnh) · `mo_ai.js` (prompt nhờ AI viết kịch bản) · `mo_draw.js`, `mo_scenes.js`, `mo_scenes2.js`, `mo_scenes3.js`, `mo_kinetic.js` (vẽ; xem trước và xuất dùng chung `renderFrame`) · `mo_record.js`, `mo_align.js`, `mo_voice.js` (thu, chia nhịp, phát) · `mo_timeline.js` (sóng âm, kéo mốc) · `mo_subs.js` (phụ đề) · `mo_export.js`, `mo_export_ui.js` (WebCodecs) · **kho đồ họa**: `mo_lib.js` (tên hình, từ khóa, thẻ `{tên}`), `mo_icons.js` (nét, do `scripts/them_hinh.py` sinh), `mo_pics.js` (vẽ hình + hiệu ứng), `mo_stage.js` (hiện đúng từ đang đọc), `mo_kho.js` (khung chọn) · `mo_split.js` (nút «✂ Tự chia cảnh» cho bài chữ thường) · `mo_project.js` (dự án, lưu), `mo_take.js` (thu giọng của trang), `mo_giong.js` (🔊 máy đọc bằng giọng của chính bạn: ô cài, giá, chia lô), `mo_page.js` (nối các phần, giữ trạng thái chung `S`). Máy chủ: `routes/motion*.py` (`motion_read.py` gọi Google trả phí, chỉ khi bấm 🔊; key trả phí tách khỏi key ⚙️); dữ liệu `workspace_data/motion/<id>/`.
- **Phòng giọng** (`/`) = `static/index.html`, `presets.js`, `app.js`, `styles.css`: 4 Tab + Khung Chat.
- `vscode-voice-studio/` & `scripts/build_vsix.py`: Extension VS Code (`ai-voice-studio-vscode.vsix`).

## Ranh giới bất biến (Invariants)
1. **Zero-Bloat / Đa Laptop:** Giữ `requirements.txt` gọn nhẹ (chỉ `fastapi`, `uvicorn`, `edge-tts`, `httpx`). Không cài thêm SDK/framework nặng nếu REST `httpx` xử lý được.
2. **Chuẩn âm thanh (`dsp.py`):** `rubberband` luôn bật `transients=crisp`. Two-Pass `loudnorm` bắt buộc chạy Pass 1 với `-loglevel info` (để lấy JSON từ `stderr`) và Pass 2 với `linear=true` (fallback single-pass cho clip cực ngắn).
3. **Thẻ cảm xúc & Kịch bản (`vi_text.py`):** Luôn lọc `<short pause>`, `<breath>`, `<sigh>`, `<laugh>` qua `prepare_text_for_edge_tts()` trước khi gửi `edge-tts`; giữ nguyên thẻ cho `gemini-3.8-flash-tts`; lowercase giữ dấu cho `F5-TTS ViVoice`.
4. **Bảo mật:** Tuyệt đối không commit `workspace_data/chat_config.json`, `workspace_data/uploads/*`, `workspace_data/outputs/*`, hay file nhị phân trong `bin/`. Không bao giờ chép API key vào code, tài liệu, file kế hoạch hay câu trả lời — kể cả key "thử". Key Gemini chỉ nằm trong `chat_config.json` (nhập qua ⚙️). `scripts/scan_secrets.py` phải in `SECRET_SCAN_OK` trước mọi commit; git hook `.githooks/pre-commit` tự chặn (bật bằng `git config core.hooksPath .githooks`, `chay_voice_studio.bat` tự làm). Không mount cả `workspace_data` ra web, không bật CORS `*`, không gỡ `LocalOnlyMiddleware` (`tests/test_guard.py` kiểm); dữ liệu đưa vào `innerHTML` phải qua `escapeHtml`/`numText`.

## Phân công Claude ↔ Gemini (Antigravity)
- **Claude sửa `tts_engine.py` + `vi_text.py`** (gọi Google, đọc chữ; từ 24/12/2026): đổi cách đọc chữ phải có test; đổi cách nghe thì người dùng nghe so bản cũ/bản mới rồi mới merge.
- **Lõi tiếng chỉ Gemini sửa:** `dsp.py`, test lõi `tests/test_loi_am_thanh.py` (helper `_make_synthetic_voice_wav`/`_drive_coro` có bản chép ở `tests/test_studio_e2e.py`: Gemini đổi bản lõi thì ghi vào mô tả PR để Claude đồng bộ). Claude được **đọc** `dsp.py` để tích hợp, không sửa bằng bất kỳ cách nào (deny `Edit` trong `.claude/settings.json` + không dùng shell). Gemini không sửa phần còn lại (xem `GEMINI.md`).
- **Gemini chỉ làm âm thanh:** sửa code + test lõi, commit/push code đó, ghi file kế hoạch của chính task lõi. **Mọi việc khác là của Claude**, kể cả trên nhánh của Gemini: cập nhật `docs/plans/README.md`/lộ trình, merge `main` vào nhánh, giải xung đột tài liệu, review, merge PR. Xung đột nằm *trong file lõi* → trả lại Gemini.
- **Giao việc qua cột "Người làm"** (Claude ghi): việc của Claude cần đổi lõi → dòng `Gemini`, kèm đầu vào/đầu ra mong muốn và các ca test cụ thể, rồi báo người dùng chuyển Antigravity. Gemini thêm tính năng lõi cần API/UI → Gemini chỉ ghi vào **mô tả PR**, Claude chép thành dòng `Claude`.
- **Review chéo:** PR lõi của Gemini → Claude chạy `/code-review` (chỉ báo lỗi, không sửa) và đăng kết quả lên PR bằng `gh pr comment` (Gemini không đọc được chat của Claude) → Gemini sửa → người dùng bảo "merge" → Claude merge.
- **Không chạy song song:** một thư mục, một tác tử tại một thời điểm. Trước khi chuyển tác tử, cây phải sạch (đã commit/PR).

## Kiểm chứng (bắt buộc sau mọi lần sửa code) — mỗi lớp 1 lệnh, chỉ đọc dòng kết quả
- **`/kiem-tra`** = `.venv\Scripts\python.exe scripts\kiem_tra.py` → `KIEM_TRA: DAT`. Script chạy mọi `tests/test_*.py` (mỗi file tự chạy được, in `ALL TESTS PASSED`; E2E in thêm `V8_SYNTAX_OK`), quét key và luôn build lại VSIX trước test.
- **CI** (`.github/workflows/kiem-tra.yml`): GitHub chạy đúng lệnh `/kiem-tra` trên Ubuntu, Python 3.10 + 3.14, cho mọi PR và mỗi lần `main` đổi. Trên CI thiếu V8 = `KHONG_DAT`. Xem kết quả: `gh pr checks <PR> --watch`.
- **`/verify`** (skill `run-studio`) = `.venv\Scripts\python.exe scripts\smoke_studio.py [--tts] [--edge] [--keep]` → `SMOKE_OK`. Chạy port 8799, không bao giờ đụng 8765.
- Đầu phiên, hook SessionStart (`scripts/session_brief.py`) in nhánh + kế hoạch đang làm + Nhật ký mới nhất. Dùng thông tin đó, đừng dò lại.

## Tiết kiệm token
- **Chi phí ≈ số lượt × độ dài ngữ cảnh** (mỗi lượt đọc lại cả ngữ cảnh; đo bằng `scripts/do_token.py`). Cắt phiên ở 2 mốc: (a) duyệt kế hoạch → chọn "clear context" trong hộp thoại; (b) `pr.py mo` báo ngữ cảnh ≥100k → dừng, đề xuất `/clear` rồi "review và merge PR #N". Gom các Edit cùng file, gửi song song lệnh độc lập.
- **Model:** Sonnet cho tài liệu/merge/hỏi nhanh; Opus cho DSP, bug khó, thiết kế.
- **Không gọi subagent** (Explore/Plan/general-purpose) cho task nhỏ/vừa, kể cả trong plan mode. Repo nhỏ, đọc thẳng là đủ. Chỉ gọi khi người dùng yêu cầu hoặc khi phải quét >15 file.
- **File >500 dòng** (`static/app.js`, `static/presets.js`, test): `Grep` tìm trước, `Read` theo `offset/limit`. Không đọc nguyên file.
- **Kế hoạch mới ≤ 60 dòng** (áp dụng từ 2026-11-26, file cũ giữ làm lịch sử), rà 2–3 vòng có kiểm chứng trước khi trình (đọc code thật, tìm lỗ hổng/chép lặp, cắt thừa; rẻ hơn bị trả lại). Không chép lại nội dung đã có trong file này.
- **`/verify` chỉ khi hành vi đổi** (API, DSP, logic JS). Sửa CSS/chữ/tài liệu → bỏ qua, ghi lý do trong báo cáo.
- **`/code-review low`** cho PR chỉ có tài liệu/cấu hình. PR đụng DSP/API dùng mức mặc định. Sửa xong lỗi review → chỉ review lại khi phần sửa có logic mới.
- Bước kiểm chứng lặp lại nhiều lần → thêm vào script, đừng gõ tay từng lệnh.

## Quy trình làm việc với Claude
- **Phân loại task:** nhỏ (1 file, yêu cầu rõ) → làm luôn · vừa/lớn (≥2 module, đổi API `server.py`/`routes/`, đụng DSP hoặc invariant) → tự lên kế hoạch theo skill `len-ke-hoach` (không chờ người dùng gõ lệnh), **duyệt đúng 1 lần** · mơ hồ → hỏi tối đa 3 câu rồi làm.
- **File kế hoạch (`docs/plans/`, mẫu `_MAU.md`):** trạng thái Nháp → Đang làm → Xong / Hoãn.
  - Khi được duyệt: lưu/chép vào `docs/plans/YYYY-MM-DD-<loai>-<mo-ta>.md` (kể cả khi plan mode đã ghi sang `~/.claude/plans/`), đặt `Đang làm`, thêm 1 dòng vào bảng `docs/plans/README.md`.
  - Khi làm: tick checklist; ghi 1 dòng **Nhật ký** (có "Bước tiếp: …") trước khi `/clear` hoặc dừng phiên.
  - PR merge xong → `Xong` + số PR. Người dùng nói "lưu làm sau" → `Hoãn`.
- **Nhánh:** đầu mỗi task sửa code, nếu đang ở `main` và cây sạch → tạo nhánh `feat|fix|refactor|docs|chore/<mo-ta-ngan>`; cây bẩn → hỏi trước.
- **Commit:** `type(scope): mô tả tiếng Việt` (Conventional Commits), scope ∈ `server, dsp, tts, vi_text, colab, ui, vscode, tests, scripts, docs, plans` (`plans` = commit tự động của `pr.py`).
- **Tự động khi kiểm chứng xanh** (người dùng cho phép lâu dài, 2026-11-27): Claude **tự** commit → `pr.py mo` → `/code-review` → sửa lỗi → `pr.py xong` (**tự merge**), không cần hỏi, khi đủ 4 điều kiện: `/kiem-tra` ra `KIEM_TRA: DAT`; `/verify` ra `SMOKE_OK` (nếu DoD yêu cầu); CI xanh (`pr.py xong` tự chờ); `/code-review` không còn lỗi "important" chưa xử lý. Thiếu 1 điều kiện → dừng, báo nguyên văn. Vẫn phải hỏi: đổi API key/bí mật, xóa nhánh chưa merge, mọi việc ngoài repo. PR lõi của Gemini: Claude merge khi review lại không còn lỗi quan trọng và CI xanh.
- **PR & merge = 2 lệnh** (`scripts/pr.py`, mỗi bước 1 dòng, không force/rebase):
  - `pr.py mo --title "<Conventional tiếng Việt, thành commit squash>" --body-file <file> --ke-hoach docs/plans/<file>.md`: title `feat` mà `docs/BUOI_THU.md` còn > 5 mục `- [ ]` → dừng ngay (người dùng đồng ý thì `--van-lam "lý do"`) → merge `origin/main` (xung đột để nguyên; file lõi → trả Gemini) → `/kiem-tra` → chạm `static/motion/`, `static/video.html`, `routes/motion*` thì `smoke_studio.py --edge` phải `SMOKE_OK`, không dòng `BLOCKED` → push → mở PR → ghi `PR: #N` vào kế hoạch + README (vẫn `Đang làm`).
  - `pr.py xong [N]`: PR phải đang mở → về nhánh PR, push bản sửa sau review → kế hoạch có `PR: #N` thì ghi `Xong #N` → chờ CI xanh → merge squash đúng HEAD, xóa nhánh → `main` + `pull --ff-only`. Dùng được cho PR của Gemini.
- **Deny rule** (`.claude/settings.json`): chặn các dạng thường gặp của `push --force`/`-f`, `reset --hard`, `git clean` (kể cả cờ đặt sau, `git -C`), và mọi lệnh shell/Read nhắc tới `chat_config.json`. Đây là lưới an toàn khớp theo mẫu, không phải rào tuyệt đối: dù rule không bắt được thì vẫn **không** làm các việc đó. Ngoài ra không `checkout -- <file>` hay xóa nhánh chưa merge khi chưa hỏi; không đọc/in API key bằng script.
- **Definition of Done:** `/kiem-tra` đạt; task đổi hành vi ở `server.py`/`routes/`/`dsp.py`/`tts_engine.py`/`static/` thêm `/verify`. Test đỏ → sửa, hoặc báo nguyên văn lỗi; không được báo "xong". Tính năng nhận chữ người dùng dán vào phải có test bằng bài thô (không ký hiệu, nhiều dòng, một dòng dài, CRLF…).
- **Phiên bản:** `3.0.0` hard-code ở `vscode-voice-studio/package.json` và assert trong `tests/test_studio_e2e.py`; `<title>` của `static/index.html` + `video.html`, `version` trong `server.py` và tiêu đề file này phải cùng bản (test tự kiểm).
- **Artifact không commit:** `*.vsix`, `vscode-voice-studio/studio_root.json` (do `build_vsix.py` sinh, chứa đường dẫn máy).
- **Báo cáo cuối task (tiếng Việt):** đã đổi gì (link file) · lệnh kiểm chứng đã chạy + output thật · việc còn lại/rủi ro.
- **Video kiến thức (v3.0):** spec dài ở `docs/specs/video_kien_thuc.md` (kế hoạch `docs/plans/` vẫn ≤ 60 dòng, trỏ tới spec).
- **Thước đo & lịch thử:** `docs/PRODUCT.md` (⭐ Hình/Giọng, phút/video, 0đ) · `docs/BUOI_THU.md` (quá 5 mục chưa thử → không làm tính năng mới) · `docs/DECISIONS.md` (quyết định đã chốt, không làm ngược khi chưa hỏi).
- **File code mới ≤ 400 dòng** (tách trước khi vượt). Lên kế hoạch theo skill `len-ke-hoach`; nhờ Gemini nghĩ hướng + phản biện kế hoạch (chỉ đọc) bằng `scripts/hoi_gemini.py`. **Không tự gọi `--review-diff`** (trùng `/code-review`), chỉ chạy khi người dùng yêu cầu.
- **Agent phụ:** `lam-gd` (code 1 GĐ trong worktree), `soat-loi` (soát diff rủi ro cao, chỉ đọc); cổng chung vẫn `/kiem-tra`.
- **Tài liệu liên quan:** `docs/LAM_VIEC_VOI_CLAUDE.md` (cheat sheet người dùng), `docs/SAN_XUAT_GIONG.md` (quy trình sản xuất giọng).
