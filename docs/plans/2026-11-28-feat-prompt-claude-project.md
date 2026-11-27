# C2 — Cải tiến prompt Claude Project (thẻ XML, ví dụ, 2 khối copy)
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/prompt-claude-project · PR: #9 · Tạo: 2026-11-28 · Cập nhật: 2026-11-28

## Nhật ký
- 2026-11-28: lập kế hoạch (đọc presets.js, vi_text.GEMINI_VOCAL_TAGS, tts_engine, app.js) · Bước tiếp: duyệt → lưu thành `docs/plans/2026-11-28-feat-prompt-claude-project.md`, tạo nhánh.
- 2026-11-28: xong bước 1–6. `/kiem-tra` → `DAT` (3 file test), `/verify` → `SMOKE_OK`. · Bước tiếp: `pr.py mo` → `/code-review` → `pr.py xong`.
- 2026-11-28: `pr.py mo` mở PR #9 (kiem_tra DAT), ngữ cảnh 174k → dừng. · Bước tiếp: phiên mới `/code-review 9` → sửa → `pr.py xong 9`.

## Bối cảnh
`buildClaudeProjectSetup` và `buildClaudeDirectorPrompt` ([static/presets.js:215](static/presets.js#L215), [:333](static/presets.js#L333)) là văn bản thuần, mỗi hàm chỉ gợi ý 2 thẻ, không có ví dụ, không quy định định dạng đầu ra. Vì vậy kịch bản Claude trả về khó copy và hay lệch văn phong. Lõi đã lọc đủ 43 thẻ (`vi_text.GEMINI_VOCAL_TAGS`, PR #2) và cắt style ở 380 ký tự (`tts_engine.GEMINI_STYLE_MAX_CHARS`). Prompt chưa phản ánh cả hai điều này.
Kết quả mong muốn: hai prompt dùng chung một bộ quy tắc dạng thẻ XML, có 2 ví dụ trước/sau, và bắt Claude trả đúng 2 khối code (kịch bản; style tiếng Anh ≤ 300 ký tự).

## Phạm vi
- Làm: `static/presets.js` (2 hàm + helper chung + hằng thẻ), dòng ghi chú thẻ trong `buildGeminiStudioPrompt` ([:209](static/presets.js#L209)), test mới, cập nhật `docs/SAN_XUAT_GIONG.md` (mục "Quy tắc thẻ": dòng ⚠️ Edge-TTS đã lỗi thời sau C1).
- KHÔNG làm: lõi (`vi_text.py`, `tts_engine.py`), UI `app.js` (chỉ hiển thị/copy chuỗi, không parse), prompt Gemini Gem/NotebookLM.

## Các bước
- [x] 1. `presets.js`: thêm `GEMINI_TAGS` (43 thẻ, **đúng thứ tự** `vi_text.GEMINI_VOCAL_TAGS`) và `RECOMMENDED_TAGS` (8 thẻ trong SAN_XUAT_GIONG: short pause, long pause, breath, heavy breath, sigh, laugh, cough, gasp). Export cả hai trong `VoiceStudioPresets`.
- [x] 2. Helper `buildClaudeRulesXml()` trả về các khối:
  - `<quy_tac>`: câu ngắn vừa một hơi thở; số, viết tắt, từ tiếng Anh viết ra chữ; cấm chỉ dẫn trong ngoặc đơn; chỉ dùng ngoặc nhọn; thẻ cho khoảnh khắc, style cho tông chung; tối đa khoảng 1 thẻ cho mỗi 2–3 câu.
  - `<the_hop_le>`: ưu tiên 8 thẻ; danh sách đầy đủ chỉ dùng khi cảnh thật sự cần; không tự chế thẻ.
  - `<vi_du>`: 2 cặp `<truoc>`/`<sau>`. (a) Đoạn tin tức có số, % và từ tiếng Anh → đã viết ra chữ, có `<short pause>`. (b) Đoạn kể chuyện cảm xúc → có `<breath>`, `<sigh>`, câu ngắn. Mỗi ví dụ kèm 1 style mẫu < 300 ký tự.
  - `<dinh_dang>`: trả **đúng 2 khối code** ```` ```text ````: khối 1 là kịch bản, khối 2 là 1 dòng style tiếng Anh ≤ 300 ký tự (app cắt ở 380). Không viết gì thêm.
- [x] 3. `buildClaudeProjectSetup(s)` = tiêu đề "DÁN VÀO PROJECT INSTRUCTIONS" + `<nhan_vat>` (thông số hiện có, kể cả `extraNotes`) + helper.
  `buildClaudeDirectorPrompt(s)` = `<nhan_vat>` + helper + `<kich_ban_goc>` (script hoặc mẫu).
  Thay đổi hành vi: Director bỏ "2 biến thể style" để đầu ra đúng 2 khối như Project.
- [x] 4. Dòng ghi chú ở `buildGeminiStudioPrompt` liệt kê `RECOMMENDED_TAGS` thay vì 4 thẻ cố định.
- [x] 5. `tests/test_prompt_claude.py` (tự chạy, in `ALL TESTS PASSED`):
  - Tĩnh: regex lấy mảng `GEMINI_TAGS` từ presets.js, phải `== vi_text.GEMINI_VOCAL_TAGS` (chống lệch); `RECOMMENDED_TAGS` ⊂ `GEMINI_TAGS`.
  - Chạy V8 (dùng lại `_find_js_runtime` từ `tests/test_studio_e2e.py`): nạp presets.js với `window={}`, gọi 2 hàm với state mẫu. Kiểm: có đủ 5 thẻ XML, 2 cặp `<truoc>`/`<sau>`, đủ 43 thẻ, chữ "300", có `extraNotes`/tên giọng, có script ở Director. Style mẫu trong ví dụ < 300 ký tự.
- [x] 6. `docs/SAN_XUAT_GIONG.md`: dòng 36 → Edge đã lọc đủ thẻ chính thức (C1); mục C2 ở dòng 55 → đã có trong app.
- [ ] 7. `/kiem-tra` → `/verify` → `pr.py mo --ke-hoach …` → `/code-review` → `pr.py xong`.

## File ảnh hưởng
- Sửa: `static/presets.js`, `docs/SAN_XUAT_GIONG.md`, `docs/plans/README.md` (dòng mới, bỏ C2 khỏi lộ trình)
- Tạo: `tests/test_prompt_claude.py`, file kế hoạch này

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` (tự nhận file test mới; V8 có ở máy và CI)
- `/verify` → `SMOKE_OK` (static/ đổi logic JS; app vẫn tải được presets.js)
- Thủ công: mở Tab 1, copy "Claude Project Kênh", dán vào Claude, gửi 1 đoạn thô → nhận đúng 2 khối code.
