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
| [2026-11-26-fix-loc-the-edge-tts](2026-11-26-fix-loc-the-edge-tts.md) (C1) | Gemini | Xong | #2 |
| [2026-11-28-feat-noi-loi-ra-ui](2026-11-28-feat-noi-loi-ra-ui.md) (N1) | Claude | Xong | PR #6 |
| [2026-11-28-chore-ci-kiem-tra](2026-11-28-chore-ci-kiem-tra.md) (C4) | Claude | Xong | PR #7 |
| [2026-11-28-chore-toi-uu-token](2026-11-28-chore-toi-uu-token.md) | Claude | Đang làm | chore/toi-uu-token |

## Lộ trình (chưa làm)
Mỗi mục, khi bắt đầu, sẽ thành một file kế hoạch + một nhánh + một PR. Trạng thái kiểm kê theo code `main` ngày 2026-11-27.

| # | Ưu tiên | Người làm | Việc | Lý do / hiện trạng |
|---|---|---|---|---|
| C9 | P3 | Gemini | Lỗi nhỏ còn lại sau PR #2 (`vi_text.py` + `test_vi_text`): `<heavy  breath>`/`<long  pause>` nhiều khoảng trắng mất nhịp nghỉ (dùng `[ 	]+` trong `_PAUSE_*_RE`), mong đợi `edge("Xin chào <long  pause> bạn") == "Xin chào... bạn"`; `<long pause>` trước `;`/`:` bị hạ thành nghỉ ngắn, mong đợi `edge("Ngắt <long pause>; tiếp") == "Ngắt... tiếp"`; tùy chọn: lọc thẻ có dấu phẩy `<whispering, excited>` mà vẫn giữ `a<b, c>d` | Review lượt 3 PR #2 |
| C2 | P1 | Claude | Cải tiến prompt Claude Project (`buildClaudeProjectSetup` / `buildClaudeDirectorPrompt` trong `static/presets.js`): thẻ XML, 2 ví dụ trước/sau, 2 khối code để copy, ~45 thẻ chính thức của Gemini 3.8 (tiếng Anh), style ≤ 300 ký tự | Chất lượng kịch bản đầu vào; prompt hiện chỉ liệt kê 4 thẻ |
| C8 | P3 | Gemini | Lọc thẻ `[...]` kiểu Gemini 3.1 và backchannel `\|…\|` của 3.8 trước edge-tts/F5 | Phát hiện khi làm C1; chưa có bằng chứng người dùng gặp |
| G3 | P3 | Claude | Kiểm định QA (`dsp.inspect_audio_quality`) dạng checkbox tùy chọn trên UI | Lõi có sẵn (PR #4), mới dùng qua CLI `--qa`; tốn thêm 1 lượt ffmpeg |
| G4 | P3 | Claude | Từ điển viết tắt riêng: UI + lưu cấu hình → truyền `abbreviations` | `normalize_vietnamese_for_tts` đã nhận tham số này, server chưa truyền |
| C10 | P2 | Gemini | Chuyển `test_vi_text`, `test_dsp_pipeline`, `test_audio_core_*` từ `tests/test_studio_e2e.py` sang `tests/test_loi_am_thanh.py` (tự chạy được, `main()` in `ALL TESTS PASSED`), chép helper cần thiết; **giữ** `_make_synthetic_voice_wav` ở e2e (`scripts/smoke_studio.py` import). Đầu ra: `KIEM_TRA: DAT` (đã tự chạy mọi `tests/test_*.py`), tổng số ca không đổi. Sau đó Claude bỏ chú thích "sau C10" trong AGENTS/GEMINI | File test chung → Claude/Gemini dễ xung đột; mỗi bên đọc file nhỏ hơn |
| C6a | P2 | Claude | `server.py` (~1.2k dòng) → `APIRouter` theo nhóm endpoint (synthesize, polish, chat, gemini), giữ nguyên URL | Giảm ngữ cảnh mỗi task, giữ zero-bloat |
| C6b | P2 | Claude | `static/app.js` (~1.7k dòng) → ES module theo tab, không bundler; kiểm webview VSIX tải được module | Như trên |

Đã xong ngoài kế hoạch: C3 phía engine và C5 (model `gemini-3.8-flash-lite-tts`) trong PR #3.
