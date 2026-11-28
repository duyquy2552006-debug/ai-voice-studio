# Tách test lõi âm thanh sang tests/test_loi_am_thanh.py (C10)
Trạng thái: Xong #10 · Người làm: Gemini
Nhánh: refactor/tach-test-loi · PR: #10 · Tạo: 2026-11-28 · Cập nhật: 2026-11-28

## Nhật ký
- 2026-11-28: Tách 4 test lõi sang `tests/test_loi_am_thanh.py`, kiểm chứng `kiem_tra.py` → `KIEM_TRA: DAT` (12 ca test không đổi). · Bước tiếp: Claude /code-review và merge PR, sau đó cập nhật README và bỏ chú thích C10.
- 2026-11-28 (Claude): `/code-review` PR #10 không có lỗi important (kết quả đăng trên PR). Đã thêm dòng README, bỏ chú thích C10 ở AGENTS/GEMINI/`pr.py`, deny Edit/Write `tests/test_loi_am_thanh.py`. · Bước tiếp: `pr.py xong 10`.

## Bối cảnh
`tests/test_studio_e2e.py` đang chứa chung test lõi âm thanh và test E2E server/UI/VSIX nên dễ xung đột giữa Gemini và Claude. Mục tiêu: tách 4 hàm test lõi sang `tests/test_loi_am_thanh.py` độc lập, giữ nguyên tổng số ca test và các helper dùng chung.

## Phạm vi
- Làm: Tạo `tests/test_loi_am_thanh.py` (tự chạy được, `main()` in `ALL TESTS PASSED`), chuyển `test_vi_text`, `test_dsp_pipeline`, `test_audio_core_normalizer_and_tts`, `test_audio_core_quality_upgrades` kèm helper `_drive_coro` và `_make_synthetic_voice_wav`; giữ nguyên `_make_synthetic_voice_wav` và `_find_js_runtime` trong `tests/test_studio_e2e.py`.
- KHÔNG làm: sửa `docs/plans/README.md`, `AGENTS.md`, `GEMINI.md`, `scripts/`, `dsp.py`, `tts_engine.py`, `vi_text.py`, `server.py`, `static/`, `vscode-voice-studio/`.

## Các bước
- [x] Tạo nhánh `refactor/tach-test-loi` từ `main`.
- [x] Chuyển 4 hàm test lõi và helper sang `tests/test_loi_am_thanh.py`.
- [x] Gỡ 4 hàm test lõi và import thừa khỏi `tests/test_studio_e2e.py`, giữ nguyên helper dùng chung.
- [x] Chạy `.venv\Scripts\python.exe scripts\kiem_tra.py` → `KIEM_TRA: DAT`, đối chiếu số ca test không đổi.
- [x] Commit, push nhánh, mở PR kèm số ca test trước/sau, theo dõi CI xanh.

## File ảnh hưởng
- `docs/plans/2026-11-28-refactor-tach-test-loi.md`
- `tests/test_loi_am_thanh.py`
- `tests/test_studio_e2e.py`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`
- Bỏ qua `/verify`: chỉ tái cấu trúc file test, không đổi hành vi `server.py`, `dsp.py`, `tts_engine.py` hay `static/`.
