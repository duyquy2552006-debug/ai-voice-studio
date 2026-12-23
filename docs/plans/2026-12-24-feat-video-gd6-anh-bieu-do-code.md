# Video kiến thức GĐ6 — Cảnh ảnh, biểu đồ cột, khối code
Trạng thái: Xong #26 · Người làm: Claude
Nhánh: feat/video-gd6 · PR: #26 · Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: code + test + smoke xong (ảnh thật ra đúng màu trong MP4) · Bước tiếp: Gemini + /code-review soát, merge, rồi GĐ7
- 2026-12-24: bắt đầu · Bước tiếp: cú pháp ở `mo_types.js`, rồi vẽ, rồi API ảnh

## Bối cảnh
Spec đã duyệt: `docs/specs/video_kien_thuc.md` (mục GĐ6). 6 loại cảnh hiện có chưa cho dùng ảnh chụp màn hình, số liệu nhiều cột, hay đoạn code.

## Phạm vi
- `[ảnh] tên.png | chú thích`: ảnh phóng rất chậm (Ken Burns). Dòng `- phải trên | Bấm nút này` ngay dưới = 1 nhịp có khung tô sáng (9 vùng: trái/giữa/phải × trên/giữa/dưới, hoặc `- 60 10 30 20 | …` = % trái, trên, rộng, cao).
- `[biểu đồ] A 30 | B 70`: mỗi cột 1 nhịp, cột mọc lên, số chạy; số viết kiểu Việt như `[số]`.
- Khối code giữa 2 dòng ```` ``` ````: hiện dần từng dòng, tô màu đơn giản; dòng ngay dưới khối là lời đọc.
- API: `POST /api/motion/projects/{id}/asset?name=` (png/jpg/webp ≤ 20 MB, kiểm byte đầu file) + `GET …/assets/{name}`; nút «🖼 Thêm ảnh» tải lên rồi chèn dòng `[ảnh]` vào chỗ con trỏ.
- Thiếu ảnh: khung ghi «Chưa có ảnh: tên», không vỡ; ảnh/code chưa có lời đọc thì nhắc ở phần cảnh báo.
- KHÔNG làm: tải ảnh từ mạng, biểu đồ đường/tròn, tô màu code theo từng ngôn ngữ.
- Chọn: cú pháp mới ở `mo_types.js`, hàm vẽ ở `mo_scenes2.js`, phần xuất tách sang `mo_export_ui.js` (mọi file ≤ 400 dòng).

## Các bước
- [x] Cú pháp + test · vẽ + test không tràn khung ngang/dọc
- [x] API ảnh + nút + nạp ảnh trước khi xuất
- [ ] Test, smoke `--edge` có ảnh thật · PR, review, merge

## File ảnh hưởng
- mới: `static/motion/mo_types.js`, `mo_scenes2.js`, `mo_assets.js`, `mo_export_ui.js`, `routes/motion_assets.py`, `tests/test_motion_assets.py`
- sửa: `mo_core.js`, `mo_scenes.js`, `mo_page.js`, `static/video.html`, `server.py`, `tests/test_motion*.py`, `tests/test_studio_e2e.py`, `scripts/smoke_edge.py`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` · `/verify --edge` → `SMOKE_OK`
