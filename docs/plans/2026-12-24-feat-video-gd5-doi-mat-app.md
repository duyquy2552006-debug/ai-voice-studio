# Video kiến thức GĐ5 — Đổi mặt app v3.0
Trạng thái: Xong #25 · Người làm: Claude
Nhánh: feat/video-gd5 · PR: #25 · Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: viết xong; tìm ra vì sao smoke Edge hỏng chập chờn (tab lạ đè lên trang thử) và đã sửa · Bước tiếp: PR, review, merge, rồi GĐ6

## Bối cảnh
Spec đã duyệt: `docs/specs/video_kien_thuc.md` (mục GĐ5). App giờ là app làm video, nhưng mở lên vẫn thấy phòng giọng AI cũ.

## Phạm vi
- Làm: `chay_voice_studio.bat/.sh` mở thẳng `/video.html` · nút «🎬 Phòng video» ở phòng giọng · đích `video` cho `/api/open-pro-window` (cửa sổ Edge riêng, đúng cổng đang chạy; VS Code chặn micro nên phải mở ngoài) · lệnh + nút trong extension VS Code · bản 3.0.0 đồng bộ mọi chỗ · README, AGENTS, LAM_VIEC.
- KHÔNG làm: xóa tab giọng AI (hỏi sau 1–2 tuần dùng); sửa `app.js`.

## Các bước
- [x] File khởi động + nút qua lại + đích `video`
- [x] Extension + bản 3.0.0 + tài liệu
- [x] Test (đích `video` không mở cửa sổ thật), smoke
- [ ] PR, review, merge

## File ảnh hưởng
- `chay_voice_studio.bat`, `chay_voice_studio.sh`, `routes/system.py`, `static/index.html`, `static/video.html`, `server.py`, `vscode-voice-studio/package.json`, `extension.js`, `tests/test_studio_e2e.py`, `tests/test_routes_logic.py`, `README.md`, `AGENTS.md`, `docs/LAM_VIEC_VOI_CLAUDE.md`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` (bản 3.0.0, build VSIX) · `/verify` → `SMOKE_OK`
