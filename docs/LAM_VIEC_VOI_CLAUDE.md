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
Mục tiêu:  thêm nút "Tải tất cả" ở trang Làm đẹp giọng để tải mọi file đã xử lý thành 1 zip
Khu vực:   static/app.js, static/index.html, routes/polish.py (/api/polish-batch)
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
─► pr.py mo (merge main, kiểm tra, push, mở PR) ─► /code-review ─► pr.py xong (chờ CI, merge)
```
Ngữ cảnh đã lớn thì Claude sẽ dừng ở 2 mốc và đề xuất `/clear` (xem mục 5).
Quy tắc chi tiết (kế hoạch, nhánh, commit, merge) nằm trong [AGENTS.md](../AGENTS.md). Claude đọc file đó mỗi phiên.

**Việc lọc ồn, độ to** (`dsp.py`) → mở **Antigravity (Gemini)**, không giao Claude. Đọc sai chữ, lỗi gọi Google (`vi_text.py`, `tts_engine.py`) → giao Claude. Gemini *chỉ* sửa `dsp.py` và test của nó. Tài liệu, lộ trình, giải xung đột, review và merge đều do Claude làm. Xem việc của ai ở cột "Người làm" trong [docs/plans/README.md](plans/README.md). Gemini push xong → nói với Claude *"review PR #N"*. Không chạy hai bên cùng lúc.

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
| `/cap-nhat-luat` | đọc lại 8 trang luật kiếm tiền + luật nội dung AI, tra luật mới, sửa `docs/KIEM_TIEN.md` và bảng «Trước khi đăng». Mỗi 30 ngày tự nhắc |
| `/kiem-tra` | mọi `tests/test_*.py` + quét key + build lại VSIX |
| `review và merge PR #N` | (phiên mới sau `/clear`) `/code-review` → sửa → `pr.py xong` |
| `/verify` | chạy app thật ở port 8799 và kiểm chứng thay đổi |
| `cho tôi xem UI` | chạy `smoke_studio.py --keep`, bạn mở `http://127.0.0.1:8799` để xem |
| `nhớ rằng …` | lưu vào memory cho các phiên sau |

## 4. Kế hoạch nằm ở đâu
Trong [docs/plans/](plans/), bảng tổng hợp ở [docs/plans/README.md](plans/README.md). Nhật ký nằm ngay đầu mỗi file, nên dừng giữa chừng hay đổi laptop vẫn làm tiếp được: chỉ cần nói *"làm tiếp"*.

## 5. Tiết kiệm token & giữ ngữ cảnh gọn
- **Chi phí ≈ số lượt × độ dài ngữ cảnh.** Mỗi lượt Claude đọc lại cả ngữ cảnh, nên một lượt ở 200k tốn gấp 4 lần một lượt ở 50k. Đo lại: `.venv\Scripts\python.exe scripts\do_token.py`.
- **2 mốc nên `/clear`:**
  - (a) Khi duyệt kế hoạch, chọn **"Yes, clear context…"**. Kế hoạch đã nằm trong file nên không mất gì.
  - (b) Khi Claude báo `PR_MO: #N · ngu canh ~120k → nen /clear`, gõ `/clear` rồi nói *"review và merge PR #N"*.
  - Merge xong thì luôn `/clear`.
- **Xem ngữ cảnh:** chỉ báo ngữ cảnh ở khung chat VS Code, hoặc gõ `/context`.
- **Nêu tên file/hàm** nếu bạn biết, Claude đỡ phải tìm.
- **Chọn model theo việc:**
  - `/model sonnet`: tài liệu, sửa nhỏ, hỏi nhanh, phiên "review và merge" của PR tài liệu;
  - Opus + `/effort high`: DSP, bug khó, thiết kế.
- **Phiên dài mà chưa xong:** `/compact` (giữ ý chính, bỏ chi tiết cũ), hoặc ghi Nhật ký → `/clear` → "làm tiếp".
- **Sửa hướng 2 lần mà vẫn sai:** `/clear` rồi viết lại yêu cầu rõ hơn, thay vì sửa lần thứ 3.
- **Việc kéo dài nhiều ngày:** `/rename <tên>`, quay lại bằng `claude --resume <tên>`.
- **Dừng và quay lui:** `Esc` để dừng Claude đang làm; `Esc Esc` hoặc `/rewind` để quay lui. Checkpoint không hoàn tác lệnh shell, nên Git vẫn là chỗ dựa chính.

## 6. Bật Plan mode khi nào (Shift+Tab)
- Sửa từ 2 module trở lên, đổi API `server.py`/`routes/`, đụng chuỗi DSP (`rubberband`, `loudnorm`).
- Khi bạn chưa chắc cách làm và muốn xem phương án trước.
- Sửa nhỏ, rõ ràng → không cần.

## 7. Mẹo
- **Dán log lỗi đầy đủ** (cả traceback), đừng tóm tắt.
- **Nêu tên file** nếu bạn biết, Claude đỡ phải tìm.
- **Nói rõ "xong khi"**, Claude dựa vào đó để tự kiểm tra.
- Không ưng kết quả → nói cụ thể chỗ nào sai, thay vì "làm lại".
- Chạy `claude` ở terminal ngoài VS Code lần đầu: chấp nhận hộp thoại "trust", nếu không quyền tự cho phép trong `.claude/settings.json` sẽ bị bỏ qua.

## 9. Lên kế hoạch + nhờ Gemini phản biện (chỉ đọc)
- Nói "lên kế hoạch cho …" → Claude chạy skill `len-ke-hoach`: tra đã có/đã bác chưa → viết kế hoạch ≤ 60 dòng (spec dài ở `docs/specs/`) → tự soát → nhờ Gemini phản biện → trình bạn duyệt 1 lần.
- Lệnh Gemini (cần Antigravity đã đăng nhập, 0đ, mất 2–4 phút; Gemini chỉ đọc, đổi file nào là script báo lỗi):
  - `.venv\Scripts\python.exe scripts\hoi_gemini.py --review-plan docs\specs\video_kien_thuc.md`
  - `.venv\Scripts\python.exe scripts\hoi_gemini.py --review-diff main --about "mục tiêu"` (Claude không tự chạy lệnh này nữa vì `/code-review` đã soát mọi PR; muốn thêm ý kiến Gemini thì bạn nói)
  - `.venv\Scripts\python.exe scripts\hoi_gemini.py --ideas <file đề bài>`
- Chạy từ thư mục `C:\Users\duyqu\Documents\ai-voice-studio`.

## 8. Laptop mới
```
gh repo clone duyquy2552006-debug/ai-voice-studio
cd ai-voice-studio
chay_voice_studio.bat            (tự dựng .venv, mở phòng video; trang làm đẹp giọng ở nút góc trên)
dong_goi_usb_ffmpeg.bat          (nếu máy chưa có FFmpeg)
```
Muốn máy đọc bằng giọng của bạn: nhập lại key trả phí và mã giọng ở «⚙ Cài giọng» trong phòng video. Key không đồng bộ qua Git, và đó là chủ ý.
