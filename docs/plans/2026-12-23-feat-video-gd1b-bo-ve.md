# Video kiến thức GĐ1b — Bộ vẽ: 7 loại cảnh, chữ động, xem trước
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/video-gd1b · PR: #21 · Tạo: 2026-12-23 · Cập nhật: 2026-12-23

## Nhật ký
- 2026-12-23: viết xong bộ vẽ + xem trước, 800 khung hình không tràn, SMOKE_OK có `--edge` · Bước tiếp: PR, /code-review, merge; rồi GĐ2 (thu giọng)

## Bối cảnh
Spec: `docs/specs/video_kien_thuc.md` (mục GĐ1b). GĐ1a đã đọc được kịch bản thành cảnh/nhịp; GĐ này vẽ các cảnh đó. Bản xuất MP4 (GĐ3) dùng lại đúng hàm vẽ này, nên cùng một giây phải luôn ra cùng một hình.

## Phạm vi
- Làm: `mo_draw.js` (khung 16:9/9:16 + vùng an toàn, 2 kiểu hình «Bảng phấn»/«Vở ô ly», xếp chữ tự thu nhỏ) · `mo_scenes.js` (6 loại cảnh + `renderFrame`) · `mo_kinetic.js` (chữ chốt 5 kiểu: nảy, bay, lật, gõ, xuyên) · `mo_player.js` (▶, kéo thời gian) · nối vào `video.html`/`mo_page.js` (gõ là thấy cảnh ở dòng con trỏ, bấm cảnh để phát) · font Be Vietnam Pro (OFL) · lưu `theme` trong dự án.
- KHÔNG làm: thu giọng, xuất file, nhạc nền.

## Các bước
- [x] Font + 3 file vẽ, xem bảng ảnh cả 2 khung × 2 kiểu hình
- [x] Khung xem trước trong trang, lưu kiểu hình
- [x] Test V8 với canvas giả; test thao tác trang; `smoke_studio.py --edge`
- [ ] PR, review, merge

## File ảnh hưởng
- `static/motion/*`, `static/fonts/*`, `static/video.html`, `routes/motion_store.py`, `scripts/smoke_studio.py`, `tests/test_motion_draw.py`, `tests/test_motion_page.py`, `tests/fake_canvas.js`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` (test vẽ: chữ không tràn, đủ chữ khi đọc xong nhịp, vẽ lại trùng khớp, cấm ngẫu nhiên/giờ máy)
- `/verify --edge` → `SMOKE_OK` (font nạp được, khung xem trước có nền, chữ, màu nhấn)
- Người dùng: mục 1 trong `docs/BUOI_THU.md`
