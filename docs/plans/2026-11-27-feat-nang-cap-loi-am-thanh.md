# Nâng cấp chất lượng & kiểm định tự động lõi âm thanh (DSP + TTS + Normalizer)
Trạng thái: Xong
Nhánh: feat/nang-cap-loi-am-thanh · PR: #4 · Tạo: 2026-11-27 · Cập nhật: 2026-11-27

## Nhật ký
- 2026-11-27: Tạo nhánh `feat/nang-cap-loi-am-thanh` từ `main`; lưu kế hoạch. · Bước tiếp: cập nhật `vi_text.py`, nâng cấp `dsp.py`, tích hợp `tts_engine.py`, thêm test và kiểm chứng.
- 2026-11-27: Hoàn thành nâng cấp `vi_text.py`, `dsp.py` (Hann fade + `trim_edge_silence`, `deess`, `alimiter`, `afftdn=nr=10:nf=-38`, Two-Pass `master_multi_samples`, `inspect_audio_quality`), `tts_engine.py` (`pack_paragraphs`, `--qa`) và test (`kiem_tra.py` DAT, `smoke_studio.py` SMOKE_OK). · Bước tiếp: chờ người dùng xem và bảo commit/PR.
- 2026-11-27: Đã mở và squash-merge PR #4 vào `main`. · Bước tiếp: dùng `tts_engine.py --qa` với kịch bản & `GEMINI_API_KEY` thật để kiểm duyệt.

## Bối cảnh
Lõi âm thanh còn 4 điểm yếu đo được: (1) kịch bản <800 ký tự có xuống dòng vẫn bị tách nhiều lượt gọi Gemini gây lệch tông và cộng dồn khoảng lặng khi ghép; (2) `dsp.py` dùng `afftdn=nf=-25` quá gắt, thiếu `deesser`, thiếu `alimiter` khi tắt LUFS, `master_multi_samples` dùng single-pass `loudnorm`; (3) chưa có kiểm định lỗi âm thanh tự động offline; (4) normalizer còn sót khoảng số thời gian (`3-5 giây`) và thập phân dấu phẩy (`4,5 sao`).

## Phạm vi
- Làm:
  1. `vi_text.py`: thêm `pack_paragraphs` vào `split_vietnamese_chunks()`, bổ sung khoảng số thời gian/đếm, thập phân dấu phẩy đứng riêng, và viết tắt mới (`ChatGPT`, `YouTube`, `TikTok`, `Wi-Fi`, `RAM`, `CPU`, `PDF`).
  2. `dsp.py`: dò capability `deesser`/`alimiter`, thêm `deess` (fallback EQ 6.8 kHz), đổi `afftdn=nr=10:nf=-38`, thêm `alimiter` khi tắt LUFS, tách `_apply_two_pass_loudnorm()` dùng chung cho `master_multi_samples()`, nâng cấp Hann fade 12ms + `trim_edge_silence` RMS 10ms/đệm 40ms, thêm `inspect_audio_quality()`.
  3. `tts_engine.py`: bật `pack_paragraphs=True`, `trim_edge_silence=True` khi ghép >1 chunk, thêm cờ `--qa` cho CLI.
  4. `tests/test_studio_e2e.py`: bổ sung `test_audio_core_quality_upgrades()`.
- KHÔNG làm: không đụng `server.py`, `static/`, `vscode-voice-studio/`, `colab_gen.py`, `requirements.txt`, `.claude/`, `.githooks/`.

## Các bước
- [x] Tạo nhánh `feat/nang-cap-loi-am-thanh` từ `main`, lưu kế hoạch và cập nhật `docs/plans/README.md`.
- [x] Cập nhật `vi_text.py` (`pack_paragraphs` + normalizer mở rộng).
- [x] Nâng cấp `dsp.py` (Hann fade + `trim_edge_silence`, `deess`, `alimiter`, `afftdn`, Two-Pass `master_multi_samples`, `inspect_audio_quality`).
- [x] Tích hợp `pack_paragraphs`, `trim_edge_silence` và `--qa` vào `tts_engine.py`.
- [x] Bổ sung test trong `tests/test_studio_e2e.py` và chạy `/kiem-tra`, `/verify`.

## File ảnh hưởng
- `dsp.py`, `vi_text.py`, `tts_engine.py`, `tests/test_studio_e2e.py`, `docs/plans/README.md`, `docs/plans/2026-11-27-feat-nang-cap-loi-am-thanh.md`.

## Kiểm tra
- `.venv\Scripts\python.exe scripts\kiem_tra.py` → `KIEM_TRA: DAT` (`SECRET_SCAN_OK`).
- `.venv\Scripts\python.exe scripts\smoke_studio.py` → `SMOKE_OK`.
