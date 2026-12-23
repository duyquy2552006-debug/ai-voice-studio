# Video kiến thức GĐ1a — Nền: dữ liệu dự án + đọc kịch bản
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/video-gd1a-nen · PR: <#> · Tạo: 2026-12-23 · Cập nhật: 2026-12-23

## Nhật ký
- 2026-12-23: bắt đầu (chạy song song GĐ0 ở worktree riêng) · Bước tiếp: viết mo_core.js + routes/motion*.py + test_motion.py
- 2026-12-23: viết xong, KIEM_TRA: DAT (39 ca V8), SMOKE_OK, mở thử trang bằng Edge ẩn: 7 cảnh đúng · Bước tiếp: mở PR, /code-review, merge; sau đó GĐ1b (cần GĐ0 merge trước)
- 2026-12-23: /code-review ra 6 lỗi, đã sửa hết + thêm test_motion_page.py (11 tình huống) · Bước tiếp: merge PR, rồi GĐ1b (bộ vẽ)

## Bối cảnh
Spec đầy đủ: `docs/specs/video_kien_thuc.md` (mục GĐ1a; file vào main qua PR GĐ0). Đây là nền cho bộ vẽ (GĐ1b), thu giọng (GĐ2), xuất MP4 (GĐ3): lưu dự án video + đọc kịch bản có ký hiệu thành cảnh/nhịp, chưa vẽ gì.

## Phạm vi
- Làm: `routes/motion_store.py` (model pydantic Project/Scene/Beat/Segment, đọc/ghi `workspace_data/motion/<id>/project.json`, id chỉ `[a-z0-9-]`) · `routes/motion.py` (`GET/POST /api/motion/projects`, `GET/PUT /api/motion/projects/{project_id}`) · `server.py` include_router · `static/motion/mo_core.js` (IIFE → `window.MotionCore`: `SCENE_TYPES` phần cú pháp, `parseScript`, `estimateTiming`, đếm âm tiết, easing, số ngẫu nhiên có hạt giống, kịch bản mẫu 7 cảnh (đủ 7 loại)) · `static/motion/mo_page.js` (khung trang: chọn/tạo/lưu dự án, gõ kịch bản → danh sách cảnh + giờ ước tính) · `static/video.html` · `.gitignore` thêm `workspace_data/motion/`.
- KHÔNG làm: vẽ canvas, thu âm, xuất video, sửa `static/app.js`, đụng lõi âm thanh.

## Các bước
- [x] mo_core.js: cú pháp `#`, `##`, `-`, `>`, `[số]`, `[so sánh]` + `- a | b`, `[sơ đồ] A -> B`, `**chữ chốt**`; dòng thường = lời đọc nhịp trên; ký hiệu lạ → cảnh báo, không vỡ
- [x] estimateTiming: âm tiết ÷ 4 âm tiết/s (tùy chỉnh), nhịp tối thiểu, nghỉ giữa nhịp/cảnh; không dùng `Math.random`/`Date.now`
- [x] routes/motion_store.py + routes/motion.py + server.py
- [x] video.html + mo_page.js
- [x] tests/test_motion.py (V8 + API), EXPECTED_ROUTES + symtable trong test_studio_e2e.py, smoke: `/video.html` + vòng tạo/lưu/đọc

## File ảnh hưởng
- static/video.html, static/motion/mo_core.js, static/motion/mo_page.js, routes/motion.py, routes/motion_store.py, server.py, .gitignore, routes/common.py, tests/test_motion.py, tests/test_motion_page.py, tests/test_studio_e2e.py, scripts/smoke_studio.py

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` (V8: kịch bản mẫu → đúng số cảnh/nhịp/loại, lời gắn đúng nhịp, dòng trống/ký hiệu lạ không vỡ, estimateTiming; API: lưu → đọc lại y nguyên, id `../x` → 400, id lạ → 404)
- `/verify` → `SMOKE_OK` (thêm luồng `motion`: GET /video.html 200 + tạo/lưu/đọc dự án, dọn sau khi chạy)
