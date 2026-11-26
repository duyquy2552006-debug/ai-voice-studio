# Kế hoạch & Lộ trình

Plan mode ghi thẳng vào thư mục này (`plansDirectory` trong `.claude/settings.json`). Task nhỏ (1 file, rõ ràng) không cần file kế hoạch.

**Quy ước:**
- Đặt tên `YYYY-MM-DD-<loai>-<mo-ta>.md`, theo mẫu [_MAU.md](_MAU.md).
- Vòng đời: Nháp → Đã duyệt → Đang làm → Xong (hoặc Hoãn).
- Khi được duyệt, Claude đổi tên file theo quy ước và thêm một dòng vào bảng dưới.
- Trước khi `/clear` hoặc dừng phiên, Claude ghi một dòng vào mục **Nhật ký** của file kế hoạch.
- Tiếp tục việc dở: nói *"làm tiếp kế hoạch `<tên file>`"*.

## Đang có
| Kế hoạch | Trạng thái | Nhánh / PR |
|---|---|---|
| [2026-11-26-chore-quy-trinh-v2](2026-11-26-chore-quy-trinh-v2.md) | Đang làm | `chore/quy-trinh-v2` |

## Lộ trình (chưa làm)
Mỗi mục, khi bắt đầu, sẽ thành một file kế hoạch + một nhánh + một PR.

| # | Ưu tiên | Việc | Lý do (đã kiểm chứng) |
|---|---|---|---|
| C1 | P1 | `vi_text.py`: lọc thêm `<heavy breath>`, `<gasp>`, `<sighs>`, `<laughter>` + fallback xóa mọi thẻ `<…>` lạ trước khi gửi edge-tts; thêm ca test | `INLINE_TAG_PATTERN` chưa có các thẻ mới của Gemini 3.8 → edge-tts có thể đọc thành tiếng |
| C2 | P1 | Cải tiến prompt Claude Project (`buildClaudeProjectSetup` / `buildClaudeDirectorPrompt` trong `static/presets.js`): thẻ XML, 2 ví dụ trước/sau, 2 khối code để copy, danh sách thẻ đầy đủ, style ≤ 300 ký tự | Chất lượng kịch bản đầu vào; docs Anthropic khuyến nghị XML + ví dụ |
| C3 | P1 | Style quá 380 ký tự → trả cảnh báo về UI thay vì cắt ngầm | `_build_gemini_tts_style` trong `tts_engine.py` cắt ở 380 |
| C4 | P2 | GitHub Actions chạy test E2E mỗi PR (ubuntu + `ffmpeg`, `rubberband-cli`; test V8 tự bỏ qua) | PR có kiểm chứng tự động, không thêm dependency vào app |
| C5 | P2 | Thêm lựa chọn `gemini-3.8-flash-lite-tts` | Docs Gemini: bản Lite thay `3.1-flash-tts-preview`, rẻ/nhanh hơn |
| C6 | P3 | Tách dần `static/app.js` (1593 dòng) theo tab, `server.py` (1021 dòng) bằng `APIRouter`, chỉ khi đụng tới | Giảm ngữ cảnh mỗi task, giữ invariant zero-bloat |
| C7 | P3 | Tiêu đề trang (`static/index.html`) ghi "v2", README/AGENTS ghi "v2.1" → đồng bộ | Quan sát được khi chạy `run-studio` |
