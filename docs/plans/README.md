# Kế hoạch & Lộ trình

Mẫu: [_MAU.md](_MAU.md). Quy ước vòng đời nằm trong [AGENTS.md](../../AGENTS.md), mục "File kế hoạch". Task nhỏ (1 file, rõ ràng) không cần file kế hoạch.
**Người làm:** `Gemini` = lõi âm thanh (`dsp.py`, `tts_engine.py`, `vi_text.py`, test lõi), làm trong Antigravity. `Claude` = phần còn lại. Quy tắc phối hợp: mục "Phân công Claude ↔ Gemini" trong [AGENTS.md](../../AGENTS.md).

## Đang có
| Kế hoạch | Người làm | Trạng thái | Nhánh / PR |
|---|---|---|---|
| [2026-11-26-chore-quy-trinh-v2](2026-11-26-chore-quy-trinh-v2.md) | Claude | Xong | PR #1 |
| [2026-11-27-feat-loi-am-thanh-tts](2026-11-27-feat-loi-am-thanh-tts.md) | Gemini | Xong | PR #3 |
| [2026-11-27-feat-nang-cap-loi-am-thanh](2026-11-27-feat-nang-cap-loi-am-thanh.md) | Gemini | Xong | PR #4 |
| [2026-11-27-chore-quy-trinh-2-tac-tu](2026-11-27-chore-quy-trinh-2-tac-tu.md) | Claude | Xong | PR #5 |
| [2026-11-26-fix-loc-the-edge-tts](2026-11-26-fix-loc-the-edge-tts.md) (C1) | Gemini | Đang làm | PR #2 |

## Lộ trình (chưa làm)
Mỗi mục, khi bắt đầu, sẽ thành một file kế hoạch + một nhánh + một PR. Trạng thái kiểm kê theo code `main` ngày 2026-11-27.

| # | Ưu tiên | Người làm | Việc | Lý do / hiện trạng |
|---|---|---|---|---|
| C1 | P1 | Gemini | **PR #2** (`fix/loc-the-edge-tts`): chỉ sửa `vi_text.py` + `test_vi_text` theo review của Claude: thẻ có khoảng trắng `< laugh >` phải bị lọc; `<long pause>` sau dấu phẩy không được mất; không còn dấu phẩy thừa khi có thẻ chen giữa (`<laugh> <breath> Xin chào`) hoặc thẻ đứng trước dấu câu (`Xin chào <breath>.`). Đã xong: gộp `_TAG_PROTECT_RE`, test nối tiếp normalize → edge (`48f86e2`). Phần merge `main`/xung đột README: Claude | Thẻ Gemini 3.8 ngoài 7 thẻ cũ bị edge-tts/F5 đọc thành tiếng. Kế hoạch: `2026-11-26-fix-loc-the-edge-tts.md` trên nhánh PR #2 |
| N1 | P1 | Claude | Nối lõi mới ra app: `/api/synthesize` trả `warnings`, `normalized_text`, `elapsed_sec`, `tts_model`; toast cảnh báo; khối "Văn bản máy đọc"; checkbox khử xì (`deess`) + sanitizer `server.py` cho đi qua; tiêu đề v2.1 (gộp C3, C7) | Engine trả các field này (`tts_engine.py` ~366-380) nhưng `server.py` bỏ đi; `dsp.py` có `deess`, UI chưa có nút |
| C4 | P1 | Claude | GitHub Actions gọi `scripts/kiem_tra.py` mỗi PR (ubuntu + `ffmpeg`, `rubberband-cli`); test V8 dùng `node` khi không có `Code.exe` | 2 tác tử sửa song song → cần một chỗ kiểm chứng chung. Chưa kiểm chứng test chạy trên Ubuntu |
| C2 | P1 | Claude | Cải tiến prompt Claude Project (`buildClaudeProjectSetup` / `buildClaudeDirectorPrompt` trong `static/presets.js`): thẻ XML, 2 ví dụ trước/sau, 2 khối code để copy, ~45 thẻ chính thức của Gemini 3.8 (tiếng Anh), style ≤ 300 ký tự | Chất lượng kịch bản đầu vào; prompt hiện chỉ liệt kê 4 thẻ |
| C8 | P3 | Gemini | Lọc thẻ `[...]` kiểu Gemini 3.1 và backchannel `\|…\|` của 3.8 trước edge-tts/F5 | Phát hiện khi làm C1; chưa có bằng chứng người dùng gặp |
| G3 | P3 | Claude | Kiểm định QA (`dsp.inspect_audio_quality`) dạng checkbox tùy chọn trên UI | Lõi có sẵn (PR #4), mới dùng qua CLI `--qa`; tốn thêm 1 lượt ffmpeg |
| G4 | P3 | Claude | Từ điển viết tắt riêng: UI + lưu cấu hình → truyền `abbreviations` | `normalize_vietnamese_for_tts` đã nhận tham số này, server chưa truyền |
| C6 | P3 | Claude | Tách dần `static/app.js` theo tab, `server.py` bằng `APIRouter`, chỉ khi đụng tới | Giảm ngữ cảnh mỗi task, giữ invariant zero-bloat |

Đã xong ngoài kế hoạch: C3 phía engine và C5 (model `gemini-3.8-flash-lite-tts`) trong PR #3.
