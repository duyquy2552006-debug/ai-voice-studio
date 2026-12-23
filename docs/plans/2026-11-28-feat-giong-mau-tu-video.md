# Giọng mẫu từ file video
Trạng thái: Xong #16 · Người làm: Claude
Nhánh: feat/giong-mau-tu-video · PR: #16 · Tạo: 2026-11-28 · Cập nhật: 2026-12-23

## Nhật ký
- 2026-11-28: kế hoạch đã duyệt, giữ `Nháp` đến khi bắt đầu (chờ xong `fix-test-chon-engine`) · Bước tiếp: tạo nhánh, đặt `Đang làm`, làm B1.
- 2026-11-28: xong B1–B6 · `/kiem-tra` DAT, `/verify` SMOKE_OK (có bước video) · Bước tiếp: `pr.py mo` → `/code-review` → `pr.py xong`.

## Bối cảnh
Người dùng có video (TikTok/YouTube tải về) muốn đọc kịch bản mới bằng giọng người nói trong đó. Luồng giọng mẫu đã có:
Khung Chat đính kèm → `/api/upload` → `dsp.analyze_voice_sample` + Gemini nghe file → Voice DNA + `ref_text`; Tab gộp
mẫu (cắt từ/đến giây) → master wav + notebook Colab F5. Đang chặn: input chỉ nhận `audio/*`; `.mp4` gửi Gemini bị gán
mime `audio/mp3` (`routes/chat.py` `_call_gemini_api`) và gửi nguyên file inline (file > ~20 MB bị từ chối — cả audio dài).
**Tái dùng lõi, không sửa lõi:** `dsp.master_multi_samples` nhận mọi file ffmpeg đọc được, cắt `start/end`, tùy chọn
khử ồn/cắt lặng, xuất wav mono 24 kHz → đủ cho cả tách tiếng lẫn cắt clip.

## Phạm vi
- Làm: tải file video (`.mp4 .mov .webm .mkv .m4v .avi`), lấy giọng người nói.
- KHÔNG làm: dán link (cần yt-dlp, trái Zero-Bloat), tách nhạc nền, chọn đoạn trong Khung Chat (dùng Tab gộp mẫu).

## Các bước
- [x] B1. Module mới `routes/video_input.py` (routes/ đều sát 300 dòng), hàm gọi `dsp.master_multi_samples`:
  - `VIDEO_EXTS`; `video_to_wav(src, dest)`: 10 phút đầu, không khử ồn/cắt lặng/loudnorm (chỉ còn highpass 75 Hz của
    hàm); lỗi ffmpeg (vd. video không tiếng) → `ValueError` tiếng Việt.
  - `gemini_clip(src, tmp_dir)`: file > 30 s → clip 30 s đầu, khử ồn + cắt lặng; ngắn hơn → trả `src`.
- [x] B2. `routes/polish.py` `/api/upload`: đuôi video → `Content-Length` > 500 MB thì 413 trước khi đọc body; ghi tạm,
  `run_in_threadpool(video_to_wav)` → `<id>_<stem>.wav`, luôn xóa file gốc; `ValueError` → 400; trả `from_video: true`.
- [x] B3. `routes/chat.py` Case B: gửi `gemini_clip(src)` cho `_call_gemini_api`, dọn clip sau khi gọi.
- [x] B4. `static/`: `chatFileInput` + `blendFileInput` `accept="audio/*,video/*"`; kéo-thả Khung Chat nhận `video/*` +
  đuôi trên; chữ dropzone Tab gộp mẫu thêm "hoặc video .mp4/.mov"; toast khi `from_video`.
- [x] B5. Test (`tests/test_routes_logic.py`, video tổng hợp ffmpeg `lavfi` color+sine; thiếu ffmpeg → `[BO QUA]`):
  mp4 3 s có tiếng → 200, `from_video`, `.wav` mono 24 kHz ≈3 s, mp4 gốc đã xóa · mp4 không tiếng → 400, không rác ·
  header 600 MB → 413 · chat wav 40 s → `_call_gemini_api` (giả lập) nhận clip ≤ 30 s, clip bị dọn · wav 5 s → nguyên
  file. `scripts/smoke_studio.py`: thêm bước upload mp4.
- [x] B6. `docs/SAN_XUAT_GIONG.md` bước 1 "hoặc video" + mẹo cắt đoạn ở Tab gộp mẫu cho Colab F5; `AGENTS.md` Kiến trúc:
  thêm `video_input.py`.

## File ảnh hưởng
- `routes/video_input.py` (mới), `routes/polish.py`, `routes/chat.py`, `static/index.html`, `static/app.js`,
  `tests/test_routes_logic.py`, `scripts/smoke_studio.py`, `docs/SAN_XUAT_GIONG.md`, `AGENTS.md`.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`
- `/verify` → `SMOKE_OK` (có bước video)
- Thử tay: mp4 thật trong Khung Chat → DNA + `ref_text`, đọc thử Gemini TTS; cùng mp4 ở Tab gộp mẫu → master + notebook.
