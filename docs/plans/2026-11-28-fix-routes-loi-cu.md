# Sửa 7 lỗi cũ trong routes/ do review PR #11 phát hiện
Trạng thái: Xong #12 · Người làm: Claude
Nhánh: fix/routes-loi-cu · PR: #12 · Tạo: 2026-11-28 · Cập nhật: 2026-11-28

## Nhật ký
- 2026-11-28: lập kế hoạch, đã duyệt.
- 2026-11-28: sửa xong 7 lỗi + `tests/test_routes_logic.py` (6 test); `/kiem-tra` DAT (5 file), `/verify` SMOKE_OK; `voice_dna.py` 298 dòng (sát 300)
- 2026-11-28: đã mở PR #12 (ngữ cảnh ~123k → dừng phiên) · Bước tiếp: `/code-review` PR #12 → sửa lỗi important (nếu có) → `pr.py xong 12`
- 2026-11-28: review PR #12 ra 4 important (profiles: đọc lỗi OSError bị coi là hỏng, tmp trùng tên/khóa Windows, race khi sao lưu; lệnh sau dấu `:` bị bỏ) → đã sửa + 2 nit; review lại low sạch; `/kiem-tra` DAT, `/verify` SMOKE_OK · Bước tiếp: `pr.py xong 12`

## Bối cảnh
`/code-review` PR #11 ra 7 lỗi `pre_existing` (code chuyển nguyên từ `server.py`). Ưu tiên theo mức người dùng bị ảnh hưởng: lệnh chat hiểu sai (1, 2), mất profile (3), báo lỗi im lặng (4, 5), treo/rác (6, 7). Tất cả nằm ngoài lõi âm thanh, không đổi URL hay schema API.

## Phạm vi
- Làm: 7 lỗi dưới đây + test cho từng lỗi + 1 dòng `.gitignore`.
- KHÔNG làm: `tts_engine.synthesize_with_dsp` cũng gọi `dsp.apply_vocal_dsp` đồng bộ trong hàm async (chặn event loop mỗi lần đọc thử). Đây là lõi → chỉ ghi gợi ý dòng `Gemini` vào README khi xong, không sửa.

## Các bước
- [x] **1+2 `routes/voice_dna.py` `_parse_tuning_intent`:**
  - Thêm `_has_kw(text, keys)`: khớp nguyên cụm bằng `re.search(rf"(?<!\w){re.escape(k)}(?!\w)", text)` (`\w` Unicode nên đúng với chữ có dấu). Thay mọi `any(k in lower for k in …)` bằng hàm này → "tram hon"/"cham hon" không còn khớp "am hon".
  - Đưa khối nhận diện đọc thử lên đầu hàm: có từ khóa đọc thử + dấu `:` + chữ phía sau → `preview_text` = phần sau `:`, còn `lower` (dùng dò lệnh chỉnh) = chỉ phần trước `:`. Logic chọn văn bản mặc định giữ nguyên.
- [x] **5 `voice_dna.py`:** thêm `_as_bool(val, default)` (bool giữ nguyên; số ≠0 → True; chuỗi `true/1/yes/on/có/bật` → True, `false/0/no/off/không/tắt/""` → False; còn lại → default). Dùng thay `bool(...)` ở dòng 91. Giữ file ≤300 dòng (`wc -l`).
- [x] **3 `routes/common.py`:**
  - `_save_profiles`: ghi atomic (ghi vào `profiles.json.tmp` rồi `Path.replace`, atomic cả trên Windows, không cần import thêm).
  - `_load_profiles`: JSON hỏng hoặc không phải list → đổi tên file thành `profiles.corrupt-<unix_ts>.json` rồi trả `_ensure_starter_profiles()`. Không còn trả `[]` để lần lưu sau ghi đè mất dữ liệu.
  - `.gitignore` thêm `workspace_data/profiles.corrupt-*.json`.
- [x] **4 `routes/chat.py` (nhánh có file đính kèm):** giữ `exc`, thêm vào đầu reply fallback `⚠️ Không dùng được Gemini ({exc}) → dùng phân tích local.`. Gemini trả lời nhưng không có JSON DNA → `⚠️ Gemini không trả JSON DNA hợp lệ → …`. Key nằm ở header `x-goog-api-key`, thông điệp lỗi không chứa key.
- [x] **6 `chat.py` + `routes/polish.py`:** `from fastapi.concurrency import run_in_threadpool`; `acoustic = await run_in_threadpool(dsp.analyze_voice_sample, src)` và `info = await run_in_threadpool(dsp.probe_audio_info, dest)`.
- [x] **7 `polish.py` `polish_batch`:** kiểm mọi file tồn tại *trước* khi tạo zip (404 sớm, không sinh file nào). Bọc khối `with ZipFile` trong `try/except`: ghi `out_path` vào danh sách *trước* khi gọi DSP. Lỗi → sau khi zip đã đóng (Windows không xóa được file đang mở) xóa zip + các `batch_*.wav` đã tạo rồi `raise` lại.
- [x] **Test:**
  - `tests/test_studio_e2e.py`: thêm `_inline_threadpool()` patch `polish.run_in_threadpool`/`chat.run_in_threadpool` bằng `async def` gọi thẳng hàm (không suspend). Bọc `test_server_routes_e2e` trong patch này, vì `_drive_coro` báo lỗi nếu coroutine suspend.
  - File mới `tests/test_routes_logic.py`, tự chạy được, in `ALL TESTS PASSED`. Import helper từ `test_studio_e2e`. Gồm:
    - (a) "cham hon" bass 1.0 → bass 1.0, speed 0.94; "tram hon" → bass 2.5; "am hon" → +1.5.
    - (b) "đọc thử: Hôm nay ở Hà Nội trời chậm lại" → `changes==[]`, không có `region`, speed giữ nguyên, preview đúng; "chậm lại, đọc thử: Xin chào" → speed giảm, preview "Xin chào".
    - (c) `PROFILES_FILE` patch sang thư mục tạm chứa JSON hỏng → `delete_profile` → có file `corrupt-*` giữ nội dung cũ, `profiles.json` hợp lệ, không còn `.tmp`.
    - (d) patch `_load_chat_config` (key giả, không giống key thật) + `_call_gemini_api` raise `RuntimeError("…403…")` → reply chứa "403".
    - (e) `dsp` `{"denoise":"false","deess":"true","low_cut":0,"normalize_lufs":"abc"}` → F/T/F/True(default).
    - (f) polish_batch `[fid, "khong_co.wav"]` → 404, không thêm `Batch_DocBan_*`/`batch_*`; patch `dsp.apply_vocal_dsp` raise ở lần 2 → 500, outputs/ không thêm file nào.

## File ảnh hưởng
- `routes/voice_dna.py`, `routes/common.py`, `routes/chat.py`, `routes/polish.py`, `.gitignore`
- `tests/test_studio_e2e.py`, `tests/test_routes_logic.py` (mới), `docs/plans/README.md`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` (5 file test)
- `/verify` → `SMOKE_OK`. `f_polish` gọi `/api/upload` qua HTTP thật, nên đi đúng đường `run_in_threadpool` mà test đơn vị phải patch.
- Sau đó tự commit `fix(server): …` → `pr.py mo` → `/code-review` → `pr.py xong`.
