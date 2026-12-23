# Video kiến thức GĐ2 — Thu giọng tự đọc, máy tự chia nhịp
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/video-gd2 · PR: #22 · Tạo: 2026-12-23 · Cập nhật: 2026-12-23

## Nhật ký
- 2026-12-23: viết xong; Edge thật + micro giả: 4 nhịp lệch 0,00 s, phát lại đúng · Bước tiếp: PR, /code-review, merge; rồi GĐ3 (xuất MP4)

## Bối cảnh
Spec: `docs/specs/video_kien_thuc.md` (mục GĐ2). Bạn đọc một mạch theo video nháp, không bấm phím (DECISIONS 15/12); máy tìm chỗ lặng để biết mỗi nhịp bắt đầu lúc nào, hình chạy theo giọng thật.

## Phạm vi
- Làm: `mo_align.js` (tìm chỗ lặng, chia nhịp bằng quy hoạch động trên thời gian có tiếng, bù to/nhỏ, ghép giọng ↔ cảnh, giờ thật, ghi WAV) · `mo_record.js` + `mo_rec_worklet.js` (micro 48 kHz, đếm 3-2-1, chữ nhắc lời) · `mo_voice.js` (phát giọng, hình chạy theo tiếng) · `routes/motion_voice.py` (nhận bản thu, làm sạch bằng `dsp.apply_vocal_dsp`, giữ bản gốc + 5 lượt thừa) · trang: thu cả video, thu từng cảnh, nạp file thu ngoài, gửi lại khi hỏng.
- KHÔNG làm: xuất MP4 (GĐ3), kéo sửa mốc + bỏ lượt vừa thu (GĐ4), sửa `dsp.py`.
- Khác spec (kỹ thuật): giọng lưu theo **từng cảnh**, khớp bằng lời đọc, thay cho 1 dải chung + `replaceRange` → đổi chỗ/chèn/sửa cảnh không làm lệch cảnh khác. Tốc độ đọc lưu trong trình duyệt (`localStorage`), không thêm `settings.json`.

## Các bước
- [x] Chia nhịp + ghép giọng, test V8 (nhanh/chậm 30%, mất chỗ lặng, bài 60 nhịp, tiếng nền)
- [x] API nhận bản thu + dọn lượt thừa
- [x] Thu, phát, nối vào trang; test thao tác trang
- [x] `scripts/edge_cdp.py` + `smoke_edge.py`: Edge thật, micro giả
- [ ] PR, review, merge

## File ảnh hưởng
- `static/motion/*`, `static/video.html`, `routes/motion_voice.py`, `routes/motion_store.py`, `server.py`, `scripts/smoke_*.py`, `scripts/edge_cdp.py`, `tests/test_motion*.py`, `tests/test_studio_e2e.py`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`
- `/verify --edge` → `SMOKE_OK` (dòng `edge-thu`: thu → làm sạch → chia nhịp → lưu → phát lại)
- Người dùng: mục 2 trong `docs/BUOI_THU.md`
