# Kế hoạch & Lộ trình

Mẫu: [_MAU.md](_MAU.md). Quy ước vòng đời nằm trong [AGENTS.md](../../AGENTS.md), mục "File kế hoạch". Task nhỏ (1 file, rõ ràng) không cần file kế hoạch.

## Đang có
| Kế hoạch | Trạng thái | Nhánh / PR |
|---|---|---|
| [2026-11-26-chore-quy-trinh-v2](2026-11-26-chore-quy-trinh-v2.md) | Xong | PR #1 |
| [2026-11-27-feat-loi-am-thanh-tts](2026-11-27-feat-loi-am-thanh-tts.md) | Xong | PR #3 |
| [2026-11-27-feat-nang-cap-loi-am-thanh](2026-11-27-feat-nang-cap-loi-am-thanh.md) | Xong | PR #4 |
| [2026-11-26-fix-loc-the-edge-tts](2026-11-26-fix-loc-the-edge-tts.md) (C1) | Đang làm | `fix/loc-the-edge-tts` |

## Lộ trình (chưa làm)
Mỗi mục, khi bắt đầu, sẽ thành một file kế hoạch + một nhánh + một PR.

| # | Ưu tiên | Việc | Lý do (đã kiểm chứng) |
|---|---|---|---|
| C1 | P1 | `vi_text.py`: xóa mọi thẻ `<…>` (Gemini 3.8 có ~45 thẻ) trước edge-tts/F5; `heavy breath`/`exhales` → dấu phẩy | Đang làm: [kế hoạch](2026-11-26-fix-loc-the-edge-tts.md) |
| C2 | P1 | Cải tiến prompt Claude Project (`buildClaudeProjectSetup` / `buildClaudeDirectorPrompt` trong `static/presets.js`): thẻ XML, 2 ví dụ trước/sau, 2 khối code để copy, danh sách thẻ đầy đủ (~45 thẻ trong docs Gemini 3.8, viết bằng tiếng Anh), style ≤ 300 ký tự | Chất lượng kịch bản đầu vào; docs Anthropic khuyến nghị XML + ví dụ |
| C3 | P1 | Style quá 380 ký tự → trả cảnh báo về UI thay vì cắt ngầm | `_build_gemini_tts_style` trong `tts_engine.py` cắt ở 380 |
| C4 | P1 | GitHub Actions gọi `scripts/kiem_tra.py` mỗi PR (ubuntu + `ffmpeg`, `rubberband-cli`; test V8 tự bỏ qua). Làm ngay sau khi merge v2 | PR được kiểm chứng tự động, Claude không tốn token. Chưa kiểm chứng test chạy trên Ubuntu |
| C5 | P2 | Thêm lựa chọn `gemini-3.8-flash-lite-tts` | Docs Gemini (đã xác nhận 2026-11-26): `gemini-3.8-flash-lite-tts` dùng chung schema, bản Lite thay `3.1-flash-tts-preview`, rẻ/nhanh hơn |
| C6 | P3 | Tách dần `static/app.js` (1593 dòng) theo tab, `server.py` (1021 dòng) bằng `APIRouter`, chỉ khi đụng tới | Giảm ngữ cảnh mỗi task, giữ invariant zero-bloat |
| C7 | P3 | Tiêu đề trang (`static/index.html`) ghi "v2", README/AGENTS ghi "v2.1" → đồng bộ | Quan sát được khi chạy `run-studio` |
| C8 | P3 | Lọc thẻ `[...]` kiểu Gemini 3.1 và backchannel `\|…\|` của 3.8 trước edge-tts/F5 | Phát hiện khi làm C1; chưa có bằng chứng người dùng gặp |
