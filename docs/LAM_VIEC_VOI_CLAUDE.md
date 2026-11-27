# Làm việc với Claude — Cheat sheet

## 1. Mẫu yêu cầu (copy rồi điền)
```
Mục tiêu:     <muốn đạt được gì, cho ai dùng>
Khu vực:      <file/tab/endpoint liên quan, nếu biết>
Xong khi:     <tiêu chí kiểm tra được>
Ràng buộc:    <vd: không thêm thư viện, giữ -16 LUFS>
```
Ví dụ:
```
Mục tiêu:  thêm nút "Tải tất cả" ở Tab Polish để tải mọi file đã xử lý thành 1 zip
Khu vực:   static/app.js, static/index.html, server.py (/api/polish-batch)
Xong khi:  bấm nút ra file .zip đủ file; /kiem-tra và /verify đạt
Ràng buộc: không thêm thư viện Python mới
```
Muốn làm một việc trong lộ trình: *"làm C1 trong docs/plans/README.md"*.

## 2. Vòng làm việc
```
Bạn yêu cầu ─► Claude phân loại
   ├─ Nhỏ (1 file, rõ ràng)        → làm luôn
   ├─ Vừa/lớn (nhiều module, API,  → Plan mode → file kế hoạch trong docs/plans/ → bạn duyệt
   │   DSP, invariant)
   └─ Mơ hồ                        → hỏi ≤3 câu
─► Claude tạo nhánh feat/… fix/… từ main
─► Sửa code ─► /kiem-tra (1 lệnh: test + quét key + VSIX)
           ─► /verify (1 lệnh: chạy app thật ở 8799, chỉ khi hành vi đổi)
─► Claude báo: đã đổi gì · lệnh + output thật · rủi ro
─► "push" + "mở PR" ─► /code-review ─► bạn xem ─► "merge"
```
Quy tắc chi tiết (kế hoạch, nhánh, commit, merge) nằm trong [AGENTS.md](../AGENTS.md). Claude đọc file đó mỗi phiên.

**Việc lõi âm thanh** (`dsp.py`, `tts_engine.py`, `vi_text.py`) → mở **Antigravity (Gemini)**, không giao Claude. Gemini *chỉ* sửa code âm thanh. Tài liệu, lộ trình, giải xung đột, review và merge đều do Claude làm. Xem việc của ai ở cột "Người làm" trong [docs/plans/README.md](plans/README.md). Gemini push xong → nói với Claude *"review PR #N"*. Không chạy hai bên cùng lúc.

**Tự động, bạn không cần nhớ:**
- **Đầu phiên:** Claude tự thấy nhánh hiện tại, kế hoạch đang làm và "Bước tiếp" (hook SessionStart).
- **Mỗi `git commit`** (kể cả bạn tự commit): git hook quét API key, có key thì chặn commit.

## 3. Câu lệnh ngắn bạn có thể nói
| Bạn nói | Claude làm |
|---|---|
| *(không cần nói)* | test + review xanh thì Claude **tự** commit, push, mở PR và merge; có lỗi thì dừng và báo |
| `commit` / `push` / `merge` | làm ngay bước đó (dùng khi muốn ép, ví dụ merge PR của Gemini) |
| `đừng merge` | Claude dừng ở PR, chờ bạn xem |
| `bỏ nhánh này` | hỏi xác nhận rồi quay về `main`, xóa nhánh |
| `lưu làm sau` | đặt file kế hoạch ở trạng thái **Hoãn** + ghi Nhật ký |
| `làm tiếp kế hoạch <tên file>` | đọc Nhật ký trong file rồi làm tiếp từ đó |
| `/kiem-tra` | test E2E + build VSIX nếu sửa extension |
| `/verify` | chạy app thật ở port 8799 và kiểm chứng thay đổi |
| `cho tôi xem UI` | chạy `smoke_studio.py --keep`, bạn mở `http://127.0.0.1:8799` để xem |
| `nhớ rằng …` | lưu vào memory cho các phiên sau |

## 4. Kế hoạch nằm ở đâu
Trong [docs/plans/](plans/), bảng tổng hợp ở [docs/plans/README.md](plans/README.md). Nhật ký nằm ngay đầu mỗi file, nên dừng giữa chừng hay đổi laptop vẫn làm tiếp được: chỉ cần nói *"làm tiếp"*.

## 5. Tiết kiệm token & giữ ngữ cảnh gọn
- **1 task = 1 nhánh = 1 phiên.** Merge xong thì `/clear` ngay.
- **Nêu tên file/hàm** nếu bạn biết. Claude đỡ phải tìm, mà tìm là việc tốn token nhất.
- **Chọn model theo việc:**
  - `/model sonnet`: tài liệu, sửa nhỏ, hỏi nhanh;
  - Opus + `/effort high`: DSP, bug khó, thiết kế.
- **Phiên dài mà chưa xong:** `/compact` (giữ ý chính, bỏ chi tiết cũ), hoặc ghi Nhật ký → `/clear` → "làm tiếp".
- **Sửa hướng 2 lần mà vẫn sai:** `/clear` rồi viết lại yêu cầu rõ hơn, thay vì sửa lần thứ 3.
- **Việc kéo dài nhiều ngày:** `/rename <tên>`, quay lại bằng `claude --resume <tên>`.
- **Dừng và quay lui:** `Esc` để dừng Claude đang làm; `Esc Esc` hoặc `/rewind` để quay lui. Checkpoint không hoàn tác lệnh shell, nên Git vẫn là chỗ dựa chính.
- **Kiểm tra ngữ cảnh:** `/context` để xem ngữ cảnh đang dùng bao nhiêu.

## 6. Bật Plan mode khi nào (Shift+Tab)
- Sửa từ 2 module trở lên, đổi API `server.py`, đụng chuỗi DSP (`rubberband`, `loudnorm`).
- Khi bạn chưa chắc cách làm và muốn xem phương án trước.
- Sửa nhỏ, rõ ràng → không cần.

## 7. Mẹo
- **Dán log lỗi đầy đủ** (cả traceback), đừng tóm tắt.
- **Nêu tên file** nếu bạn biết, Claude đỡ phải tìm.
- **Nói rõ "xong khi"**, Claude dựa vào đó để tự kiểm tra.
- Không ưng kết quả → nói cụ thể chỗ nào sai, thay vì "làm lại".
- Chạy `claude` ở terminal ngoài VS Code lần đầu: chấp nhận hộp thoại "trust", nếu không quyền tự cho phép trong `.claude/settings.json` sẽ bị bỏ qua.

## 8. Laptop mới
```
gh repo clone duyquy2552006-debug/ai-voice-studio
cd ai-voice-studio
chay_voice_studio.bat            (tự dựng .venv)
dong_goi_usb_ffmpeg.bat          (nếu máy chưa có FFmpeg)
```
Sau đó nhập lại API key Gemini trong ⚙️ Khung Chat. Key không đồng bộ qua Git, và đó là chủ ý.
