# Tách mo_page.js và test canh cấu trúc
Trạng thái: Đang làm · Người làm: Claude
Nhánh: refactor/tach-mo-page · PR: #30· Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: tách xong bằng script chuyển code, không sửa ca test cũ nào · Bước tiếp: PR, rồi đợt 2 (cổng trong `pr.py`)

## Bối cảnh
Đợt 1 của `docs/specs/lo_trinh_ben_vung.md`. `mo_page.js` bị sửa trong 9 lần gộp gần nhất và đúng trần 400 dòng: thêm gì vào cũng vượt. Trần 400 dòng chưa có máy canh.
Thước đo: số phút/video (ít lỗi do sửa chỗ này hỏng chỗ kia), cả 16:9 và 9:16.

## Phạm vi
- Làm: nhóm dự án/lưu → `mo_project.js`, nhóm thu giọng → `mo_take.js`, trạng thái chung gom vào `S`; `tests/test_cau_truc.py`.
- KHÔNG làm: đổi hành vi, đổi sang ES module, tách `mo_core.js` (chưa có việc nào cần thêm vào đó), tách `app.js`.

## Các bước
- [x] Tách file, nối vào `video.html`
- [x] Test canh: trần số dòng, script đủ + đúng thứ tự, id có thật, dự án bản 3.0 luôn mở được
- [ ] PR, review, merge

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`, `test_motion_page.py` không đổi dòng nào
- `/verify` với `--edge` → `SMOKE_OK`, không có `BLOCKED`
- Cố tình phá (quên nạp file, sai thứ tự, mất id, quá trần, thêm trường bắt buộc) → test phải đỏ
