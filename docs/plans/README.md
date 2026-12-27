# Kế hoạch & Lộ trình

Mẫu: [_MAU.md](_MAU.md). Quy ước vòng đời nằm trong [AGENTS.md](../../AGENTS.md), mục "File kế hoạch". Task nhỏ (1 file, rõ ràng) không cần file kế hoạch.
**Người làm:** `Gemini` = lõi âm thanh (`dsp.py`, `tests/test_dsp.py`), làm trong Antigravity. `Claude` = phần còn lại. Quy tắc phối hợp: mục "Phân công Claude ↔ Gemini" trong [AGENTS.md](../../AGENTS.md).

## Đang có
| Kế hoạch | Người làm | Trạng thái | Nhánh / PR |
|---|---|---|---|
| [2026-12-27-fix-ten-bai-tieng-viet](2026-12-27-fix-ten-bai-tieng-viet.md) | Gemini | Đang làm | chờ Gemini mở PR |
| [2026-12-27-fix-toan-app](2026-12-27-fix-toan-app.md) | Claude + Gemini | Đang làm | 25 lỗi, 7 giai đoạn |
| [2026-12-27-chore-giu-chan-nguoi-xem](2026-12-27-chore-giu-chan-nguoi-xem.md) | Claude | Đang làm | cổng cốt truyện + phim thử «Trộm phong bì» |
| [2026-12-26-fix-giong-khong-voi](2026-12-26-fix-giong-khong-voi.md) | Claude | Xong | PR #55 |
| [2026-12-26-feat-kho-3d](2026-12-26-feat-kho-3d.md) | Claude | Xong | PR #57 |
| [2026-12-26-chore-nen-mong-kenh](2026-12-26-chore-nen-mong-kenh.md) | Claude + người dùng | Hoãn | hướng, nhân vật đã xong; sổ gu chưa làm |
| [2026-12-26-chore-tap-tin-nhan](2026-12-26-chore-tap-tin-nhan.md) | Claude | Hoãn | bỏ chuyện này, kho 3D dùng lại cho «Trộm phong bì» |
| [2026-12-26-chore-cham-dang-tin](2026-12-26-chore-cham-dang-tin.md) | Claude | Hoãn | đã gộp vào tập «Tin nhắn», giữ số đo |
| [2026-12-25-chore-kenh-cam-xuc](2026-12-25-chore-kenh-cam-xuc.md) | Claude | Đang làm | bộ chấm #49, tập đầu đang làm |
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
| [2026-12-24-refactor-mot-giong-doc](2026-12-24-refactor-mot-giong-doc.md) | Claude | Xong | PR #40 |
| [2026-12-25-feat-ai-cham-video](2026-12-25-feat-ai-cham-video.md) | Claude | Xong | PR #41 |
| [2026-12-25-feat-an-toan-kiem-tien](2026-12-25-feat-an-toan-kiem-tien.md) | Claude | Xong | PR #45 |
| [2026-12-25-feat-ba-kieu-hinh](2026-12-25-feat-ba-kieu-hinh.md) | Claude | Xong | PR #47 |
| [2026-12-24-chore-bot-gemini-soat-code](2026-12-24-chore-bot-gemini-soat-code.md) | Claude | Xong | PR #35 |
| [2026-12-25-chore-cong-4-sao](2026-12-25-chore-cong-4-sao.md) | Claude | Xong | PR #48 |
| [2026-12-26-feat-bo-lam-tap](2026-12-26-feat-bo-lam-tap.md) | Claude | Xong | PR #52 |

## Lộ trình (chưa làm)
Mỗi mục, khi bắt đầu, sẽ thành một file kế hoạch + một nhánh + một PR. Trạng thái kiểm kê theo code `main` ngày 2026-11-27.

| # | Ưu tiên | Người làm | Việc | Lý do / hiện trạng |
|---|---|---|---|---|
| G3 | P3 | Claude | Kiểm định QA (`dsp.inspect_audio_quality`) dạng checkbox tùy chọn trên UI | Lõi có sẵn (PR #4), chưa nơi nào gọi; tốn thêm 1 lượt ffmpeg |
| C12 | P3 | Claude | 3 lỗi nhỏ còn lại sau review PR #12: `polish-batch` với id `""`/`..` → 500 thay vì 404 (dùng `is_file()`); kiểm lại file trong vòng lặp batch (dọn file tạm chạy giữa chừng); `test_polish_batch_loi_khong_de_rac` ghi vào `workspace_data` thật | Chỉ độ bền ở ca hiếm |
| C14 | P2 | Gemini | `dsp.py` đọc chữ FFmpeg/FFprobe theo bảng mã máy: `_run_subprocess`, dòng `text=True` ở dò khả năng và pass 1 loudnorm. Mong đợi: thêm `encoding="utf-8", errors="replace"`. Test: file m4a có `title=Lời đường ờ ở đời Ấ` dài 2 giây → `probe_audio_info(...)["duration_sec"] == 2.0`; file không phải âm thanh, tên có dấu → `RuntimeError`, không phải `AttributeError` | Tái hiện 24/12 trên máy cp1258: độ dài ra 0.0 |

Đã xong ngoài kế hoạch: C3 phía engine và C5 (model `gemini-3.8-flash-lite-tts`) trong PR #3.
