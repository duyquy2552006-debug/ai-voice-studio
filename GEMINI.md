# GEMINI.md — Quy tắc làm việc cho Gemini / Antigravity

## 1. Phạm vi tuyệt đối — CHỈ làm lõi âm thanh
- **Chỉ được sửa/bổ sung:** `dsp.py`, `tts_engine.py`, `vi_text.py`, các ca test liên quan lõi âm thanh trong `tests/test_studio_e2e.py`, và file kế hoạch thuộc lõi âm thanh trong `docs/plans/` (khi đã được người dùng duyệt).
- **Tuyệt đối KHÔNG sửa, tạo hoặc đụng tới:** `server.py`, `static/`, `vscode-voice-studio/`, `colab_gen.py`, `requirements.txt` (giữ Zero-Bloat), `.claude/`, `.githooks/`, hay bất kỳ thành phần nào ngoài lõi âm thanh.
- Nếu yêu cầu vượt ngoài lõi âm thanh → **dừng lại**, báo rõ giới hạn phạm vi để người dùng hoặc Claude xử lý, tuyệt đối không tự ý làm.
- **Phối hợp với Claude** (chi tiết: mục "Phân công Claude ↔ Gemini" trong `AGENTS.md`):
  - **Chỉ làm âm thanh:** sửa code + test lõi, commit/push code đó, ghi file kế hoạch của chính task lõi. **Không** sửa `docs/plans/README.md`/lộ trình, không merge `main` vào nhánh, không giải xung đột tài liệu, không merge PR. Những việc đó Claude làm. Gặp xung đột ngoài file lõi → dừng, báo người dùng chuyển Claude.
  - Tính năng lõi mới cần nối ra API/UI (field trả về mới, tham số DSP mới) → ghi rõ field/tham số trong **mô tả PR**. Claude sẽ chép vào lộ trình.
  - Mở PR xong → **chờ Claude `/code-review`**, sửa lỗi được báo, push lại. Không tự merge.
  - Sau mỗi lần push, kiểm CI bằng `gh pr checks <PR> --watch`: đỏ do file lõi → tự sửa rồi push; đỏ ở chỗ khác → dừng, báo người dùng chuyển Claude.
  - Không làm việc cùng lúc với Claude trong thư mục này; kết thúc phiên với cây sạch (đã commit/push).
  - Việc dành cho Gemini: các dòng **Người làm = Gemini** trong lộ trình `docs/plans/README.md` (chỉ đọc).

## 2. Đối chiếu bộ quy tắc & kế hoạch của Claude trước mỗi lần làm việc
- **Đầu phiên:** chạy `.venv\Scripts\python.exe scripts\session_brief.py` để nắm nhánh hiện tại, kế hoạch đang làm và Nhật ký mới nhất.
- **Tuân thủ `AGENTS.md`:** giữ vững 4 Invariant (Zero-Bloat, chuẩn âm thanh `dsp.py`, lọc thẻ `vi_text.py`, bảo mật), tiết kiệm token, quy trình nhánh/commit/PR và Definition of Done.
- **Tuân thủ các `deny` rule trong `.claude/settings.json`:** cấm tuyệt đối `push --force`/`-f`, `reset --hard`, `git clean`, và mọi lệnh shell/đọc file nhắc tới `workspace_data/chat_config.json`; không bao giờ đọc hoặc in API key.
- **Đọc ngữ cảnh kế hoạch:** đối chiếu `docs/plans/README.md`, `docs/plans/_MAU.md`, các kế hoạch đang `Đang làm`, và `docs/SAN_XUAT_GIONG.md` trước khi lập kế hoạch hay sửa code.

## 3. Chuẩn lập kế hoạch & kiểm chứng
- **Kế hoạch mới:** bắt buộc theo đúng mẫu `docs/plans/_MAU.md`, độ dài **≤ 60 dòng**, tự phản biện 1 vòng có kiểm chứng (đọc code thật, kiểm tra quy ước) trước khi trình duyệt.
- **Git an toàn:** không rẽ nhánh từ nhánh đang dở của task khác; không tự ý `commit`, `push`, hay `merge` khi người dùng chưa yêu cầu.
- **Kiểm chứng sau mọi lần sửa code:**
  - Chạy `.venv\Scripts\python.exe scripts\kiem_tra.py` → phải đạt `KIEM_TRA: DAT` (`SECRET_SCAN_OK`).
  - Chạy thêm `.venv\Scripts\python.exe scripts\smoke_studio.py` → `SMOKE_OK` khi thay đổi hành vi ở `dsp.py` hoặc `tts_engine.py`.
