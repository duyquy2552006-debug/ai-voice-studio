# Video kiến thức GĐ4 — Dòng thời gian, sửa mốc, phụ đề
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/video-gd4 · PR: #24 · Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: viết xong; Edge thật kéo vạch bằng chuột, hoàn tác, xuất MP4 có phụ đề + `.srt` đều đúng · Bước tiếp: PR, /code-review, merge; rồi chờ người dùng thử 4 mục trong BUOI_THU trước GĐ5

## Bối cảnh
Spec đã duyệt: `docs/specs/video_kien_thuc.md` (mục GĐ4). Máy tự chia nhịp có lúc sai chỗ; hiện chỉ có cách thu lại. GĐ này cho nhìn sóng âm, kéo mốc, và thêm phụ đề.

## Phạm vi
- Làm: `mo_timeline.js` (sóng âm, kéo mốc nhịp/cảnh hút vào chỗ lặng, phóng to/thu nhỏ, bấm để tua) · «Thu lại từ đây» · «↩ Bỏ lượt vừa thu / lần kéo» · ⚠ cảnh đọc nhanh/chậm khác hẳn các cảnh kia · `mo_subs.js` (giờ từng từ, chia dòng, `.srt`) · phụ đề trên hình bật/tắt, lưu theo dự án · `.srt` cạnh MP4.
- KHÔNG làm: tự nghe ra chữ; kéo mốc giữa 2 cảnh thuộc 2 lượt thu khác nhau (thu lại là xong); phụ đề tô từng từ.
- Chọn: phụ đề mặc định tắt (chữ trên hình đã gần giống lời) · bấm vào mốc vàng = xác nhận đúng · danh sách cảnh tách sang `mo_list.js` để `mo_page.js` dưới 400 dòng.

## Các bước
- [x] `mo_subs.js` + vẽ phụ đề + `.srt` ở `routes/motion_export.py`
- [x] `mo_timeline.js` + bỏ lượt thu + thu lại từ đây + ⚠ tốc độ
- [x] Test V8, Python, `smoke_studio.py --edge` (kéo mốc thật, xuất có `.srt`)
- [ ] PR, review, merge

## File ảnh hưởng
- `static/motion/mo_subs.js`, `mo_timeline.js`, `mo_list.js` (mới), `mo_align.js`, `mo_voice.js`, `mo_player.js`, `mo_scenes.js`, `mo_export.js`, `mo_page.js`, `static/video.html`
- `routes/motion_export.py`, `routes/motion_store.py`, `scripts/smoke_edge.py`, `tests/test_motion_timeline.py` (mới), các `tests/test_motion*.py`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`
- `/verify --edge` → `SMOKE_OK` (dòng `edge-moc`, `edge-xuat`)
- Người dùng: mục 4 trong `docs/BUOI_THU.md`
