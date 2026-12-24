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
| [2026-11-28-chore-toi-uu-token](2026-11-28-chore-toi-uu-token.md) | Claude | Xong | PR #8 |
| [2026-11-28-feat-prompt-claude-project](2026-11-28-feat-prompt-claude-project.md) (C2) | Claude | Xong | PR #9 |
| [2026-11-28-refactor-tach-test-loi](2026-11-28-refactor-tach-test-loi.md) (C10) | Gemini | Xong | PR #10 |
| [2026-11-28-refactor-server-api-router](2026-11-28-refactor-server-api-router.md) (C6a) | Claude | Xong | PR #11 |
| [2026-11-28-fix-routes-loi-cu](2026-11-28-fix-routes-loi-cu.md) | Claude | Xong | PR #12 |
| [2026-11-28-feat-tu-dien-viet-tat](2026-11-28-feat-tu-dien-viet-tat.md) (G4) | Claude | Xong | PR #13 |
| [2026-11-28-fix-test-chon-engine](2026-11-28-fix-test-chon-engine.md) | Claude | Xong | PR #15 |
| [2026-11-28-feat-giong-mau-tu-video](2026-11-28-feat-giong-mau-tu-video.md) | Claude | Xong | PR #16 |
| [2026-12-24-refactor-tach-mo-page](2026-12-24-refactor-tach-mo-page.md) | Claude | Xong | PR #30 |
| [2026-12-24-feat-kho-do-hoa](2026-12-24-feat-kho-do-hoa.md) | Claude | Xong | PR #29 |
| [2026-12-24-feat-video-gd7-ai-chia-canh](2026-12-24-feat-video-gd7-ai-chia-canh.md) | Claude | Xong | PR #27 |
| [2026-12-24-feat-video-gd6-anh-bieu-do-code](2026-12-24-feat-video-gd6-anh-bieu-do-code.md) | Claude | Xong | PR #26 |
| [2026-12-24-feat-video-gd5-doi-mat-app](2026-12-24-feat-video-gd5-doi-mat-app.md) | Claude | Xong | PR #25 |
| [2026-12-24-feat-video-gd4-dong-thoi-gian](2026-12-24-feat-video-gd4-dong-thoi-gian.md) | Claude | Xong | PR #24 |
| [2026-12-23-feat-video-gd3-xuat-mp4](2026-12-23-feat-video-gd3-xuat-mp4.md) | Claude | Xong | PR #23 |
| [2026-12-23-feat-video-gd2-thu-giong](2026-12-23-feat-video-gd2-thu-giong.md) | Claude | Xong | PR #22 |
| [2026-12-23-feat-video-gd1b-bo-ve](2026-12-23-feat-video-gd1b-bo-ve.md) | Claude | Xong | PR #21 |
| [2026-12-23-fix-chan-trang-la](2026-12-23-fix-chan-trang-la.md) | Claude | Xong | PR #20 |
| [2026-12-23-feat-video-gd1a-nen](2026-12-23-feat-video-gd1a-nen.md) | Claude | Xong | PR #18 |
| [2026-12-23-chore-video-gd0-quy-trinh](2026-12-23-chore-video-gd0-quy-trinh.md) | Claude | Xong | PR #17 |
| [2026-12-24-feat-tu-chia-canh](2026-12-24-feat-tu-chia-canh.md) | Claude | Xong | PR #31 |
| [2026-12-24-fix-lo-hong-c15](2026-12-24-fix-lo-hong-c15.md) | Claude | Xong | PR #32 |
| [2026-12-24-chore-cong-pr-tu-canh](2026-12-24-chore-cong-pr-tu-canh.md) | Claude | Xong | PR #33 |
| [2026-12-24-fix-chia-canh-tron-cau](2026-12-24-fix-chia-canh-tron-cau.md) | Claude | Xong | PR #34 |
| [2026-12-24-feat-doc-bang-giong-cua-toi](2026-12-24-feat-doc-bang-giong-cua-toi.md) | Claude | Xong | PR #37 |
| [2026-12-24-refactor-mot-giong-doc](2026-12-24-refactor-mot-giong-doc.md) | Claude | Đang làm | mỗi bước 1 nhánh |
| [2026-12-24-chore-bot-gemini-soat-code](2026-12-24-chore-bot-gemini-soat-code.md) | Claude | Xong | PR #35 |

## Lộ trình (chưa làm)
Mỗi mục, khi bắt đầu, sẽ thành một file kế hoạch + một nhánh + một PR. Trạng thái kiểm kê theo code `main` ngày 2026-11-27.

| # | Ưu tiên | Người làm | Việc | Lý do / hiện trạng |
|---|---|---|---|---|
| C9 | P3 | – | (đóng khi gỡ edge-tts) Lỗi nhỏ còn lại sau PR #2 (`vi_text.py` + `test_vi_text`): `<heavy  breath>`/`<long  pause>` nhiều khoảng trắng mất nhịp nghỉ (dùng `[ 	]+` trong `_PAUSE_*_RE`), mong đợi `edge("Xin chào <long  pause> bạn") == "Xin chào... bạn"`; `<long pause>` trước `;`/`:` bị hạ thành nghỉ ngắn, mong đợi `edge("Ngắt <long pause>; tiếp") == "Ngắt... tiếp"`; tùy chọn: lọc thẻ có dấu phẩy `<whispering, excited>` mà vẫn giữ `a<b, c>d` | Review lượt 3 PR #2 |
| C8 | P3 | – | (đóng khi gỡ edge-tts) Lọc thẻ `[...]` kiểu Gemini 3.1 và backchannel `\|…\|` của 3.8 trước edge-tts/F5 | Phát hiện khi làm C1; chưa có bằng chứng người dùng gặp |
| G3 | P3 | Claude | Kiểm định QA (`dsp.inspect_audio_quality`) dạng checkbox tùy chọn trên UI | Lõi có sẵn (PR #4), mới dùng qua CLI `--qa`; tốn thêm 1 lượt ffmpeg |
| C11 | P3 | – | (đóng khi gỡ edge-tts) `tts_engine.synthesize_with_dsp` gọi `dsp.apply_vocal_dsp` đồng bộ trong hàm async → chặn event loop mỗi lần đọc thử/tổng hợp. Mong đợi: bọc bằng `await asyncio.to_thread(dsp.apply_vocal_dsp, …)`, trả về giữ nguyên; test: kết quả `synthesize_with_dsp` không đổi với edge-tts giả lập | Phát hiện khi làm `fix/routes-loi-cu` (routes/ đã dùng `run_in_threadpool`) |
| C6b | P2 | Claude | `static/app.js` (~1.7k dòng) → ES module theo tab, không bundler; kiểm webview VSIX tải được module | Giảm ngữ cảnh mỗi task, giữ zero-bloat (như C6a, PR tách `routes/`) |
| C12 | P3 | Claude | 5 lỗi nhỏ còn lại sau review PR #12: `polish-batch` với id `""`/`..` → 500 thay vì 404 (dùng `is_file()`); kiểm lại file trong vòng lặp batch (cleanup chạy giữa chừng); `_as_bool` chưa nhận `khong`/`tat`/`co`/`bat`; `test_polish_batch_loi_khong_de_rac`/`test_chat_bao_loi_gemini` ghi vào `workspace_data` thật; lost-update khi 2 request cùng đọc-sửa-ghi profiles | Không ảnh hưởng chất lượng giọng, chỉ độ bền ở ca hiếm |
| C13 | P2 | Claude | `vi_text.normalize_vietnamese_for_tts`: áp `abbreviations` **của người dùng** trước bước đọc số/đơn vị/giờ (mặc định `DEFAULT_VI_ABBREVIATIONS` giữ vị trí cũ), khóa dài nhất trước, vẫn khóa thẻ cảm xúc. Mong đợi: `norm("Màn hình 4K", abbreviations={"4K": "bốn ca"}) == "Màn hình bốn ca"`; `norm("Mạng 5G nhanh", abbreviations={"5G": "năm gờ"}) == "Mạng năm gờ nhanh"`; `norm("Mở cửa 24/7", abbreviations={"24/7": "hai bốn trên bảy"}) == "Mở cửa hai bốn trên bảy"`; không có `abbreviations` thì kết quả giữ nguyên (test lõi hiện có vẫn xanh) | G4 (PR #13): từ điển riêng đã chạy, nhưng khóa có chữ số bị bước đọc số xử lý trước nên không có hiệu lực; UI tạm cảnh báo |
| C14 | P2 | Gemini | `dsp.py` đọc chữ FFmpeg/FFprobe theo bảng mã máy: `_run_subprocess`, dòng `text=True` ở dò khả năng và pass 1 loudnorm. Mong đợi: thêm `encoding="utf-8", errors="replace"`. Test: file m4a có `title=Lời đường ờ ở đời Ấ` dài 2 giây → `probe_audio_info(...)["duration_sec"] == 2.0`; file không phải âm thanh, tên có dấu → `RuntimeError`, không phải `AttributeError` | Tái hiện 24/12 trên máy cp1258: độ dài ra 0.0 |
| C16 | P2 | – | (đóng khi gỡ edge-tts) `tts_engine.py`, `_synthesize_edge_chunks`: edge-tts của Microsoft hay hỏng ngẫu nhiên (`NoAudioReceived`), hỏng 1 đoạn là bỏ cả bài. Mong đợi: mỗi đoạn tự thử lại tối đa 4 lần, nghỉ tăng dần, mỗi lần tạo `Communicate` mới. Test: đoạn hỏng 2 lần rồi được → vẫn ra tiếng, đúng thứ tự; hỏng hết → `RuntimeError` tiếng Việt như cũ; đoạn đã được thì không đọc lại | Làm thử video 24/12: 17 lần hỏng khi đọc 13 câu, gọi lại thì được |

Đã xong ngoài kế hoạch: C3 phía engine và C5 (model `gemini-3.8-flash-lite-tts`) trong PR #3.
