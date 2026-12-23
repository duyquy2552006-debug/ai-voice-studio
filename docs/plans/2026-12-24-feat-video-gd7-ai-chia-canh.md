# Video kiến thức GĐ7 — Nhờ AI chia cảnh (0đ)
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/video-gd7 · PR: #27 · Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: code + test xong; thêm: `/kiem-tra` chạy các file test song song · Bước tiếp: soát, merge
- 2026-12-24: bắt đầu · Bước tiếp: `mo_ai.js` + khung trong trang

## Bối cảnh
Spec đã duyệt: `docs/specs/video_kien_thuc.md` (mục GĐ7). Viết kịch bản đúng cú pháp là bước tốn công nhất. Gemini/Claude gói Pro làm được nếu được dặn đúng luật.

## Phạm vi
- Khung «✨ Nhờ AI viết kịch bản»: dán bài/ý thô → «📋 Chép prompt» (luật lấy thẳng từ `SCENE_TYPES`, kèm ví dụ mẫu) → bạn dán vào Gemini/Claude → dán câu trả lời lại → «Đưa vào kịch bản».
- Dọn câu trả lời: bỏ khối ``` bọc ngoài, lời chào trước dòng `# ` đầu tiên. Báo số cảnh và các dòng sai cú pháp trước khi thay; kịch bản cũ có chữ thì hỏi.
- KHÔNG làm: gọi API trả tiền; tự gửi gì ra mạng.

## Các bước
- [x] `mo_ai.js` (hàm thuần `buildPrompt`, `cleanAnswer` + nút) · test V8: đủ luật mọi loại cảnh, câu trả lời mẫu ra đúng cảnh
- [ ] PR, review, merge

## File ảnh hưởng
- `static/motion/mo_ai.js` (mới), `static/motion/mo_page.js`, `static/video.html`, `tests/test_motion_ai.py` (mới), `scripts/kiem_tra.py`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` · `/verify --edge` → `SMOKE_OK`
