# Tự chia cảnh: mỗi câu trọn một cảnh
Trạng thái: Đang làm · Người làm: Claude
Nhánh: fix/chia-canh-tron-cau · PR: #34· Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: sửa xong 3 lỗi, test chia cảnh cập nhật · Bước tiếp: mở PR, review, làm lại video mẫu để so.

## Bối cảnh
Làm thử video 56 giây từ bài thô (24/12) thấy 3 lỗi hình, người dùng duyệt sửa:
1. Câu bị cắt đôi sang 2 cảnh; có cảnh chỉ còn 1 gạch đầu dòng.
2. «Trước hết / Thứ hai / Thứ ba» bị tách ra nhiều cảnh.
3. Cảnh chữ chốt không bao giờ được «Tự ghép hình».

## Phạm vi
- Làm: cách gom câu trong `mo_split.js`; ghép hình cho chữ chốt trong `mo_lib.js`.
- KHÔNG làm: kiểu cảnh mới, sửa lõi âm thanh (edge-tts hay hỏng → việc C16 của Gemini).

## Các bước
- [x] Gom câu bằng quy hoạch động (thử mọi cách gom, chọn cách ít điểm phạt nhất): câu trọn 1 cảnh, không cảnh 1 gạch, không 2 danh sách liền nhau.
- [x] Chuỗi liệt kê ở chung 1 cảnh; câu hỏi mở chuỗi đứng riêng làm chữ chốt.
- [x] Chữ chốt không có lời riêng cũng được ghép hình.
- [x] Ca test mới + cập nhật mẫu.
- [x] Sửa theo review: không nhập nhầm gạch có sẵn, không trộn hai chuỗi bước, các bước mỗi bước 1 đoạn vẫn chung cảnh.
- [x] Làm lại video mẫu: 9 cảnh (trước 12), 8 hình (trước 6), lời giống từng chữ.
- Để nguyên: bước đầu đọc ngay trên cảnh tựa thì không có trong danh sách; nhiều câu liền nhau có dấu `*` chung 1 cảnh trích dẫn.

## File ảnh hưởng
- `static/motion/mo_split.js`, `static/motion/mo_lib.js`, `tests/test_motion_split.py`, `docs/plans/README.md`, `docs/specs/lo_trinh_ben_vung.md`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` · `smoke_studio.py --edge` → `SMOKE_OK` (`pr.py mo` tự chạy)
- Lời đọc sau khi chia giống bài gốc từng chữ.
