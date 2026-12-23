# Video kiến thức GĐ3 — Xuất MP4
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/video-gd3 · PR: #23 · Tạo: 2026-12-23 · Cập nhật: 2026-12-23

## Nhật ký
- 2026-12-23: viết xong; Edge thật xuất 10,5 giây ra MP4 đúng hình, màu, giờ, −14 LUFS · Bước tiếp: PR, /code-review, merge; rồi chờ người dùng thử (3 mục trong BUOI_THU) trước GĐ4

## Bối cảnh
Spec: `docs/specs/video_kien_thuc.md` (mục GĐ3). Trình duyệt vẽ từng khung bằng đúng hàm của khung xem trước, tự mã hóa (WebCodecs), gửi dần về máy chủ; máy chủ dựng đường tiếng và ghép bằng FFmpeg.

## Phạm vi
- Làm: `mo_export.js` (H.264, không được thì VP9; tiến độ, hủy) · `routes/motion_export.py` (nhận khúc đúng thứ tự, dựng tiếng theo cảnh, chuẩn −14 LUFS cả bài, ghép, phát file) · nút «Xuất MP4», «Xem video», «Tải về» · `mo_api.js` tách phần gọi máy chủ khỏi `mo_page.js`.
- KHÔNG làm: phụ đề, dòng thời gian (GĐ4), nhạc nền.
- Khác spec, do đo thật: (1) giờ khung hình phải tự đánh theo số thứ tự, để FFmpeg đoán thì hình đứng sau 1,7 giây; (2) Edge ra dải màu đầy đủ nên máy chủ đổi về dải chuẩn, thêm ~10 giây cho mỗi phút video; (3) đường tiếng ghép bằng Python (chép mẫu đúng chỗ) thay cho chuỗi lọc FFmpeg dài.

## Các bước
- [x] Xuất trong trình duyệt + API ghép, xem khung hình thật
- [x] Test: 3 kiểu hình (H.264 chuẩn, H.264 dải đầy đủ, VP9), tiếng đúng chỗ, khúc sai thứ tự, hủy, thiếu khung
- [x] `smoke_studio.py --edge`: thu → xuất → soi MP4
- [ ] PR, review, merge

## File ảnh hưởng
- `static/motion/mo_export.js`, `mo_api.js`, `mo_page.js`, `static/video.html`, `routes/motion_export.py`, `server.py`, `scripts/smoke_edge.py`, `tests/test_motion_export.py`, `tests/test_motion_page.py`, `tests/test_studio_e2e.py`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`
- `/verify --edge` → `SMOKE_OK` (dòng `edge-xuat`)
- Người dùng: mục 3 + mục A trong `docs/BUOI_THU.md`
