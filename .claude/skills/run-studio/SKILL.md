---
name: run-studio
description: Khởi chạy server AI Voice Studio ở port thử 8799, gọi các API chính qua HTTP và dừng sạch — gộp trong 1 lệnh. Dùng làm handle cho /verify và /run khi cần kiểm chứng app chạy thật (thay đổi hành vi ở server.py, routes/, dsp.py, tts_engine.py, static/).
---

# run-studio — chạy app thật để kiểm chứng (lớp 2)

Chạy 1 lệnh từ gốc repo (tool PowerShell). Script **luôn dùng port 8799**, không bao giờ 8765: đó là instance người dùng đang dùng, và `chay_voice_studio.bat` kill mọi process khớp 8765.
```
.venv\Scripts\python.exe scripts\smoke_studio.py          # health, UI, profiles, upload→polish→tải, 404
.venv\Scripts\python.exe scripts\smoke_studio.py --edge   # thêm mở video.html bằng Edge chạy ẩn (đổi static/motion, video.html)
.venv\Scripts\python.exe scripts\smoke_studio.py --tts    # thêm edge-tts (cần mạng) + Gemini (cần key)
.venv\Scripts\python.exe scripts\smoke_studio.py --keep   # giữ server cho người dùng mở UI xem bằng mắt
```
- Mỗi luồng in 1 dòng `PASS | FAIL | BLOCKED`, cuối cùng là `SMOKE_OK` hoặc `SMOKE_FAIL`. Khi fail có kèm 30 dòng log server.
- `BLOCKED` (không có mạng/key) không tính là FAIL của thay đổi; báo riêng.
- Script tự dừng server và xóa đúng các file thử mà API trả về.
- Với `--keep`: script in PID. Người dùng xem xong thì chạy `Stop-Process -Id <PID>`.
- Luồng mới cần kiểm (endpoint mới…) → thêm vào `scripts/smoke_studio.py`, đừng gõ tay từng lệnh.
- Không đọc hay in `workspace_data/chat_config.json` (chứa API key).
