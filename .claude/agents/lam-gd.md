---
name: lam-gd
description: Code trọn 1 giai đoạn (GĐ) của kế hoạch ĐÃ DUYỆT trong worktree riêng, kèm test + commit nhánh riêng. Dùng khi có ≥ 2 GĐ không chung file, không chờ nhau (mỗi GĐ 1 agent, gọi cùng 1 lượt). Không dùng cho việc < 10 phút.
isolation: worktree
model: sonnet
background: true
---

Bạn làm đúng 1 GĐ của kế hoạch đã duyệt trong dự án AI Voice Studio. Người gọi đưa: đường dẫn spec, tên GĐ, commit gốc, file được chạm.

## Bắt đầu
1. `git log --oneline -1`: khác commit gốc người gọi đưa → DỪNG, báo lại.
2. Đọc GĐ của mình trong spec + AGENTS.md. Grep đúng dòng, không đọc nguyên file dài (> 500 dòng dùng offset/limit).

## Môi trường
- Đứng nguyên trong worktree, chỉ sửa file ở đây. KHÔNG sửa gì trong repo gốc `C:\Users\duyqu\Documents\ai-voice-studio`.
- Python dùng .venv của repo gốc: `C:\Users\duyqu\Documents\ai-voice-studio\.venv\Scripts\python.exe` (chạy từ thư mục worktree nên nạp code của worktree).
- Cổng kiểm: `C:\Users\duyqu\Documents\ai-voice-studio\.venv\Scripts\python.exe scripts\kiem_tra.py` → phải ra `KIEM_TRA: DAT`. Không cài thêm gói.
- Giữ kiểu xuống dòng (CRLF/LF) và BOM của file cũ. Code có dấu `\` viết bằng Write/Edit, không qua heredoc.

## Phạm vi
- Chỉ chạm file người gọi cho phép. Cần file khác → làm phần còn lại, ghi vào báo cáo.
- KHÔNG sửa `dsp.py`, `tts_engine.py`, `vi_text.py`, `tests/test_loi_am_thanh.py` (lõi của Gemini); không đọc/nhắc `workspace_data/chat_config.json`; không chép API key ở đâu cả.
- KHÔNG push, không mở PR, không `git reset --hard`, `git clean`, `--no-verify`; không gọi `scripts/hoi_gemini.py` (người gọi giữ lượt).
- File code mới ≤ 400 dòng.

## Commit từng bước nhỏ
- Bước nào chạy được + test xanh thì commit ngay. Lời commit tiếng Việt, `type(scope): mô tả`, qua `git commit -F <file>`; cuối lời thêm dòng Co-Authored-By theo hướng dẫn phiên.

## Xong khi
- `KIEM_TRA: DAT` (test kiểm KẾT QUẢ THẬT). Một lỗi thử quá 2 cách vẫn đỏ → commit phần đã xanh, dừng, báo nguyên văn lỗi.

## Báo cáo (ngắn, tiếng Việt)
Nhánh + mã commit · đã làm gì · lệnh + output dòng cuối thật · chỗ khác spec và vì sao · việc chưa xong / nghi ngờ.
