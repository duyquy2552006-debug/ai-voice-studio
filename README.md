# AI Voice Studio v3.0 (Làm video kiến thức bằng giọng của bạn — 0đ)

**Phòng video** (`/video.html`, mở đầu tiên khi chạy app): gõ kịch bản (hoặc nhờ Gemini/Claude viết, có sẵn prompt) → máy tự chia cảnh và vẽ đồ họa chuyển động (kho 118 hình + hiệu ứng, đọc tới đâu hình hiện tới đó) → bạn tự đọc một mạch → kéo sửa chỗ hình đổi nếu cần → xuất MP4 kèm phụ đề `.srt`. Dùng Edge hoặc Chrome (khung trong VS Code bị chặn micro: bấm lệnh «Mở Phòng Video»).

**Phòng giọng** (`/`): giọng AI và làm đẹp giọng thu, như bản trước.

Ứng dụng thiết kế, giải mã DNA giọng mẫu, nghe thử tiếng Việt kịch bản dài và chuẩn hóa giọng độc bản chuẩn phát sóng (**Two-Pass EBU R128 `-16` / `-14 LUFS`** + `librubberband`), tối ưu cho **mọi laptop** (không cần GPU rời) và tích hợp **Khung Chat Đạo Diễn Giọng trong VS Code**.

## 1. Khởi động trên mọi laptop (Windows / Mac / Linux)
- **Windows:** Nhấp đúp **`chay_voice_studio.bat`** → tự dò Python thật, tự dựng `.venv`, tự kiểm tra FFmpeg (`./bin/` hoặc hệ thống) và mở `http://127.0.0.1:8765/video.html`.
- **macOS / Linux:** Chạy `bash chay_voice_studio.sh`.
- **Chế độ USB / Google Drive:** Chạy **`dong_goi_usb_ffmpeg.bat`** (Windows) để tự chép `ffmpeg.exe` và `ffprobe.exe` vào thư mục `bin/` mang sang máy khác chạy ngay không cần cài FFmpeg hệ thống. Nếu máy dùng FFmpeg thiếu `librubberband`, app tự chuyển sang chế độ DSP fallback an toàn.

## 2. Mở Khung Chat & Bảng Studio ngay trong VS Code
- Chạy **`cai_extension_vscode.bat`** (hoặc `bash cai_extension_vscode.sh`) để đóng gói và cài extension **`ai-voice-studio-vscode.vsix`** vào VS Code.
- Mở biểu tượng **🎙️ AI Voice Studio** ở thanh công cụ bên trái VS Code (Activity Bar) để chat trực tiếp:
  - Tự động bật máy chủ DSP nền tại `127.0.0.1:8765`.
  - Bấm icon **🎛️ Studio** trên thanh tiêu đề để mở toàn bộ giao diện 4 Tab ngay trong tab Editor của VS Code.

## 3. Phòng giọng có gì
- **Dual Engine đọc thử ở Tab 1 & Chat:** Chọn **Edge-TTS 0đ** (chạy mọi máy không cần Key) hoặc **Gemini 3.8 Flash TTS** (dán API Key miễn phí vào ⚙️ Khung Chat để mở khóa chuẩn giọng Bắc/Trung/Nam, Voice Design / Remix `voice_...` ID và thẻ `<short pause>`, `<breath>`).
- **Xử lý kịch bản dài tự động:** Bộ tách câu tiếng Việt (`vi_text.py`) tự chia câu mượt, ghép linear fade 10ms chống click trên cả máy local và Notebook Colab **`F5-TTS-Vietnamese-ViVoice`** (tự chuẩn hóa chữ thường giữ dấu).
- **Âm thanh chuẩn phát sóng Two-Pass LUFS + `transients=crisp`:** Tuỳ chọn `-16 LUFS` (Podcast / Sách nói) hoặc `-14 LUFS` (YouTube / TikTok / Shorts).
- **Tab 2 nghe nhanh đoạn cắt & Tab 3 Hậu kỳ hàng loạt:** Nghe trước đúng khoảng `Từ`–`Đến` giây ở Tab 2; kéo thả nhiều file WAV/MP3 cùng lúc ở Tab 3 để xử lý đồng loạt và tải file `.ZIP`.

## 4. Quy trình tối ưu tận dụng Claude Pro + Gemini Pro
1. **Cài 1 lần duy nhất (Tab 1 → `⚡ Cài 1 Lần (Gem & Project)`):**
   - Tạo 1 **Gem trên Gemini Pro** (`Quét DNA Giọng Mẫu`).
   - Tạo 1 **Project trên Claude Pro** cho kênh của bạn.
2. **Tạo giọng bám theo giọng mẫu:**
   - Thả file giọng mẫu (`.mp3`/`.wav` 10–20s) vào Gemini Pro Gem → nhận khối JSON (`ref_text` + thông số giọng + DSP).
   - Dán JSON vào **Khung Chat VS Code** (hoặc nút `📥 Dán JSON Giọng Mẫu` ở Tab 1) → tự điền toàn bộ Form, DSP và `ref_text` → lưu vào Tủ Hồ Sơ.
   - Đưa kịch bản thô qua Claude Pro Project để ngắt nhịp thở (`<short pause>`, `<breath>`) → đọc bằng **Gemini 3.8 Flash TTS**, Google AI Studio hoặc **Colab T4 (`F5-TTS-Vietnamese-ViVoice`)** từ Tab 2 → đưa qua **Tab 3** phủ chữ ký DSP `-16` / `-14 LUFS`.
