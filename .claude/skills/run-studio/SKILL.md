---
name: run-studio
description: Khởi chạy server AI Voice Studio ở port thử 8799, gọi các API chính và dừng sạch. Dùng làm handle cho /verify và /run khi cần kiểm chứng app chạy thật (thay đổi ở server.py, dsp.py, tts_engine.py, static/).
---

# run-studio — chạy app thật để kiểm chứng

Tool PowerShell, thư mục gốc repo. **Luôn dùng port 8799**, không bao giờ 8765: đó là instance người dùng đang dùng, và `chay_voice_studio.bat` kill mọi process khớp `8765`.

## 1. Khởi động (nền) + chờ sẵn sàng
```powershell
$p = Start-Process -FilePath ".venv\Scripts\python.exe" -ArgumentList "-m","uvicorn","server:app","--host","127.0.0.1","--port","8799" -PassThru -WindowStyle Hidden -RedirectStandardOutput "$env:TEMP\avs8799.out" -RedirectStandardError "$env:TEMP\avs8799.err"
$p.Id | Out-File "$env:TEMP\avs8799.pid"
for ($i=0; $i -lt 30; $i++) { try { Invoke-RestMethod http://127.0.0.1:8799/api/health -TimeoutSec 2 | ConvertTo-Json; break } catch { Start-Sleep -Milliseconds 500 } }
```
`/api/health` trả `ok`, `ffmpeg`, `rubberband`, `dsp_mode`, `gemini_api_configured`.

## 2. Các luồng nên chạy (chọn theo phần bị sửa)
- **Hồ sơ:** `GET /api/profiles`
- **DSP (upload → polish → tải output):** tạo WAV giọng tổng hợp bằng stdlib (xem `_make_synthetic_voice_wav` trong `tests/test_studio_e2e.py`), rồi:
  ```powershell
  $up  = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8799/api/upload -InFile <wav> -ContentType "audio/wav" -Headers @{ "x-filename" = "probe.wav" }
  $pol = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8799/api/polish -ContentType "application/json" -Body (@{ file_id = $up.file_id; dsp = @{ normalize_lufs = $true; target_lufs = -16.0 } } | ConvertTo-Json)
  Invoke-WebRequest ("http://127.0.0.1:8799" + $pol.audio_url) -UseBasicParsing   # 200 audio/wav
  ```
  Kỳ vọng: `dsp_mode: rubberband`, `loudnorm_mode: two-pass`.
- **Lỗi:** polish với `file_id` không tồn tại → `404 {"detail":"Không tìm thấy file âm thanh đã tải lên."}`
- **UI:** `GET http://127.0.0.1:8799/` → 200. Giao diện 4 Tab nằm trong `static/`.
- **TTS:** `POST /api/synthesize` với `engine: "edge"` cần mạng; với `engine: "gemini"` cần key (xem `gemini_api_configured`). Không có mạng/key → báo BLOCKED cho riêng luồng này, không FAIL cả thay đổi.

## 3. Dừng + dọn
```powershell
Stop-Process -Id ([int](Get-Content "$env:TEMP\avs8799.pid")) -Force
```
Xóa file thử vừa tạo trong `workspace_data/uploads/` và `workspace_data/outputs/` (chỉ đúng file `file_id`/`filename` mà API trả về).

## Lưu ý
- Lúc khởi động, `lifespan` tự xóa file tạm cũ hơn 24h, giống chạy bình thường.
- Log server: `%TEMP%\avs8799.err` (uvicorn ghi log ra stderr).
- Không đọc hay in `workspace_data/chat_config.json` (chứa API key).
