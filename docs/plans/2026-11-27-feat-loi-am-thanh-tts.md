# Nâng cấp lõi âm thanh: Normalizer tiếng Việt + Gemini 3.8 TTS (Flash/Lite)
Trạng thái: Xong
Nhánh: feat/loi-am-thanh-tts · PR: #3 · Tạo: 2026-11-27 · Cập nhật: 2026-11-27

## Nhật ký
- 2026-11-27: Tạo nhánh `feat/loi-am-thanh-tts` từ `main`; lưu kế hoạch. · Bước tiếp: bổ sung `vi_text.py`, nâng cấp `tts_engine.py`, thêm test và kiểm chứng.
- 2026-11-27: Hoàn thành normalizer tiếng Việt (`vi_text.py`), nâng cấp `tts_engine.py` (Flash/Lite, cảnh báo style >380, `store=False`, retry 429/5xx, verify RIFF/WAVE, `apply_dsp=False`, `elapsed_sec`, CLI `--dry-run`) và test (`kiem_tra.py` DAT, `smoke_studio.py` SMOKE_OK). · Bước tiếp: chờ người dùng xác nhận commit/PR hoặc chạy CLI với `GEMINI_API_KEY` để kiểm duyệt WAV thô.
- 2026-11-27: Đã mở và squash-merge PR #3 vào `main`. · Bước tiếp: dùng `tts_engine.py` sinh `tts_raw.wav` kiểm duyệt Audio QA khi có `GEMINI_API_KEY`.

## Bối cảnh
Lõi đọc cần chuẩn hóa ký hiệu/số/ngày/viết tắt tiếng Việt trước TTS, hỗ trợ `gemini-3.8-flash-lite-tts` (C5), cảnh báo `style` > 380 ký tự (C3), retry backoff + kiểm tra header WAV + đo thời gian xử lý + chế độ xuất WAV thô phục vụ kiểm duyệt âm thanh.

## Phạm vi
- Làm:
  1. `vi_text.py`: thêm `normalize_vietnamese_for_tts(text, abbreviations=None)` (NFC, khóa thẻ `<...>`, ngày/giờ, số/tiền/đơn vị, viết tắt case-sensitive, chuẩn hóa dấu câu).
  2. `tts_engine.py`: hỗ trợ `gemini-3.8-flash-tts` & `gemini-3.8-flash-lite-tts`, cảnh báo style > 380 ký tự, `store=False`, retry backoff 429/5xx, kiểm tra `RIFF/WAVE`, `max_chars=800`, `apply_dsp=False`, `elapsed_sec`, CLI `--dry-run` / xuất WAV thô.
  3. `tests/test_studio_e2e.py`: thêm unit test normalizer (≥ 20 ca) + test mock `tts_engine` & CLI `--dry-run`.
- KHÔNG làm: không sửa `dsp.py`, `server.py`, `static/`, `vscode-voice-studio/`, `requirements.txt`, `scripts/`, `.gitignore`, `.claude/`, `.githooks/`.

## Các bước
- [x] Tạo nhánh `feat/loi-am-thanh-tts` từ `main`, lưu kế hoạch và cập nhật `docs/plans/README.md`.
- [x] Bổ sung `normalize_vietnamese_for_tts` trong `vi_text.py`.
- [x] Nâng cấp `tts_engine.py` (Flash/Lite, cảnh báo style, retry, verify WAV, `apply_dsp=False`, `elapsed_sec`, CLI).
- [x] Bổ sung test trong `tests/test_studio_e2e.py`.
- [x] Chạy `scripts/kiem_tra.py` và `scripts/smoke_studio.py`.

## File ảnh hưởng
- `vi_text.py`, `tts_engine.py`, `tests/test_studio_e2e.py`, `docs/plans/README.md`, `docs/plans/2026-11-27-feat-loi-am-thanh-tts.md`.

## Kiểm tra
- `.venv\Scripts\python.exe scripts\kiem_tra.py` → `KIEM_TRA: DAT` (`SECRET_SCAN_OK`).
- `.venv\Scripts\python.exe scripts\smoke_studio.py` → `SMOKE_OK`.
