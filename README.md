# AI Voice Studio v3.0 (Làm video kiến thức bằng giọng của bạn — 0đ)

**Phòng video** (`/video.html`, mở đầu tiên khi chạy app): gõ kịch bản (hoặc nhờ Gemini/Claude viết, có sẵn prompt) → máy tự chia cảnh và vẽ đồ họa chuyển động (kho 118 hình + hiệu ứng, đọc tới đâu hình hiện tới đó) → bạn tự đọc một mạch → kéo sửa chỗ hình đổi nếu cần → xuất MP4 kèm phụ đề `.srt`. Dùng Edge hoặc Chrome (khung trong VS Code bị chặn micro: bấm lệnh «Mở Phòng Video»).

**Làm đẹp giọng** (`/`): nạp file giọng bạn đã thu (hoặc video, app tự tách tiếng) → lọc ù, khử ồn, chỉnh độ ấm, chuẩn độ to `-16`/`-14 LUFS` → nghe so trước/sau → tải về, nhiều file thì tải `.zip`.

**Máy đọc chỉ có 1 giọng: giọng nhân bản của chính bạn.** Bấm 🔊 trong phòng video mới gọi Google (trả phí, giá ghi trên nút). Tự thu giọng thì 0đ. Cách cài: [docs/SAN_XUAT_GIONG.md](docs/SAN_XUAT_GIONG.md).

## 1. Khởi động trên mọi laptop (Windows / Mac / Linux)
- **Windows:** Nhấp đúp **`chay_voice_studio.bat`** → tự dò Python thật, tự dựng `.venv`, tự kiểm tra FFmpeg (`./bin/` hoặc hệ thống) và mở `http://127.0.0.1:8765/video.html`.
- **macOS / Linux:** Chạy `bash chay_voice_studio.sh`.
- **Chế độ USB / Google Drive:** Chạy **`dong_goi_usb_ffmpeg.bat`** (Windows) để tự chép `ffmpeg.exe` và `ffprobe.exe` vào thư mục `bin/` mang sang máy khác chạy ngay không cần cài FFmpeg hệ thống. Nếu máy dùng FFmpeg thiếu `librubberband`, app tự chuyển sang chế độ DSP fallback an toàn.

## 2. Dùng từ VS Code
- Chạy **`cai_extension_vscode.bat`** (hoặc `bash cai_extension_vscode.sh`) để đóng gói và cài **`ai-voice-studio-vscode.vsix`**.
- Bấm biểu tượng **🎙️ AI Voice Studio** ở thanh bên trái: có nút «Mở phòng video» (cửa sổ Edge, vì VS Code chặn micro), «Làm đẹp giọng», «Khởi động lại máy chủ». Máy chủ tự bật ở `127.0.0.1:8765`.
