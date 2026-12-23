# Chặn trang web lạ đọc dữ liệu và gửi lệnh vào app
Trạng thái: Đang làm · Người làm: Claude
Nhánh: fix/chan-trang-la · PR: #20 · Tạo: 2026-12-23 · Cập nhật: 2026-12-23

## Nhật ký
- 2026-12-23: thử trên app thật, có 4 đường hở; bản thử cách chặn bịt được cả 4 · duyệt cùng ngày, thêm lỗ hồ sơ giọng · Bước tiếp: PR, review, merge; người dùng thử khung VS Code

## Bối cảnh
Review PR #18 phát hiện `/media` phục vụ cả `workspace_data/`, nơi có file cấu hình chứa API key Gemini. Thử ngày 23/12 (lệnh vô hại, không đụng file có key):
| Đường vào từ trang lạ, khi app đang chạy | Hiện tại | Sau khi chặn (bản thử) |
|---|---|---|
| Đọc file bất kỳ trong `workspace_data/` qua `/media/…` | 200, cho mọi nguồn | 403 (tự mở trên máy: 404) |
| Xin phép gọi API (preflight) để đổi cấu hình chat, xóa file tạm… | 200, cho mọi nguồn | 403 |
| Gửi lệnh ngầm không cần xin phép (`/api/profiles/import`, `/api/upload` không đòi kiểu JSON) | tới được code | 403 |
| Tên miền lạ trỏ về 127.0.0.1 (DNS rebinding) rồi đọc như chính app | 200 | 403 |
Bỏ CORS một mình chỉ bịt được 2 dòng đầu.

Vì sao bỏ CORS được: mọi `fetch` trong `static/` dùng đường dẫn tương đối; extension VS Code mở app bằng iframe `http://127.0.0.1:8765` nên cùng nguồn (extension.js:10, 226, 274); phần còn lại của extension dùng `http` của Node, không có Origin.

## Phạm vi
- Làm:
  - `routes/guard.py` (mới, ~40 dòng): middleware ASGI thuần, không đọc thân request nên không ảnh hưởng tải video lớn. Trả 403 khi không có đúng 1 `Host` khớp `^(127\.0\.0\.1|localhost)(:\d{1,5})?$` (không phân biệt hoa thường), hoặc có `Origin` khác `http://<Host>`. Không có `Origin` (mở trang, thẻ audio, Node, script) → cho qua. `lifespan` đi thẳng.
  - Guard gắn thêm header `Content-Security-Policy: frame-ancestors 'self' vscode-webview: vscode-file:` vào phản hồi (trừ trang lỗi 500 của khung web, chỉ là chữ thuần): trang lạ không nhúng được app vào khung để lừa bấm; VS Code vẫn nhúng được. Riêng `/media/*` thêm `sandbox`: file âm thanh đội tên `.html` không chạy được mã.
  - `server.py`: bỏ `CORSMiddleware`, gắn guard; thay mount `/media` bằng `/media/uploads` + `/media/outputs`.
  - `AGENTS.md`: sửa dòng kiến trúc `server.py` + thêm 1 câu vào mục Bảo mật («không mount cả `workspace_data`, không bật lại CORS `*`»). `docs/DECISIONS.md` 1 dòng. Spec video: mọi file của dự án (bản thu, MP4, `.srt`, ảnh) ở `workspace_data/motion/` phát qua endpoint riêng theo id, không mount tĩnh.
  - `static/app.js`: thẻ hồ sơ giọng đưa tuổi + 3 chỉ số DSP thẳng vào `innerHTML`, file hồ sơ lạ chèn được mã → lọc qua `escapeHtml`/`numText`.
- KHÔNG làm: mật khẩu/đăng nhập (app chỉ nghe ở 127.0.0.1), mã hóa file key, dời chỗ lưu key, sửa extension hay file lõi âm thanh.

## Các bước
- [x] `tests/test_guard.py` viết trước, đỏ trên code cũ
- [x] `routes/guard.py` + `server.py`, lọc thẻ hồ sơ trong `static/app.js`
- [x] Luồng `chan-la` trong `scripts/smoke_studio.py`
- [x] AGENTS.md, DECISIONS.md, spec video

## File ảnh hưởng
- server.py, routes/guard.py, static/app.js, tests/test_guard.py, tests/test_studio_e2e.py (danh sách module), scripts/smoke_studio.py, AGENTS.md, docs/DECISIONS.md, docs/specs/video_kien_thuc.md

## Kiểm tra
- `tests/test_guard.py` (gọi thẳng ASGI, không thêm thư viện): 4 đường trên → 403; `Origin: null`, Origin `https://`, Origin sai cổng, thiếu/lặp `Host`, cổng rác, `Host` kiểu `127.0.0.1.trang-la.example` → 403; Origin của chính app, không Origin, `Localhost:8765` → qua; `/media/profiles.json` không Origin → 404; `/media/uploads/<file>` và `/media/outputs/<file>` (file tạm, tự xóa) → 200; `/media/outputs/../profiles.json` → 404; không response nào có `access-control-allow-origin`.
- `/kiem-tra` → `KIEM_TRA: DAT` · `/verify` → `SMOKE_OK` (upload, đánh bóng, tải file gốc + file ra vẫn chạy); luồng `chan-la` gửi thật qua `http.client`: Host lạ, Origin lạ, `..%2F`, `%2e%2e`.
- Bạn thử sau khi merge: tắt cửa sổ app cũ rồi chạy lại `chay_voice_studio.bat` (extension dùng lại server đang chạy, không tắt là thử nhầm bản cũ); `http://127.0.0.1:8765/media/profiles.json` phải báo Not Found; rồi mở lại khung Studio trong VS Code, đọc thử 1 câu. Khung trắng → bỏ riêng header `frame-ancestors` (chưa tự kiểm được bằng máy).
- Hoàn tác: revert 1 PR, không đổi dữ liệu đã lưu.

Qua các lượt soát: (1) thử thật → bỏ CORS một mình không đủ, thêm kiểm `Host` + `Origin`. (2) extension nhúng cùng nguồn → bỏ hẳn CORS, không cần danh sách cho phép.
Gemini phản biện (23/12): nhận 5 ý sau khi kiểm code. Ý nhúng khung: thêm `vscode-file:` vì trình duyệt xét mọi khung cha, không chỉ khung gần nhất. Bác phần websocket: app không có.
