# Cài và dùng giọng của bạn

App chỉ đọc bằng 1 giọng: giọng nhân bản của chính bạn, qua Google (Gemini 3.8 Flash-Lite TTS, trả phí). Tự thu giọng bằng micro thì 0đ và không cần cài gì ở đây.

## Cài một lần
1. **Key trả phí** (lấy ở aistudio.google.com/apikey): giọng nhân bản chỉ chạy với key của dự án Google Cloud đã bật thanh toán. Nên để dự án riêng cho app này để dễ xem tiền đã trừ.
2. **Mã giọng** (`voice_…` hoặc `voicekey_…`): tạo trong Google AI Studio từ bản thu giọng của chính bạn. Hướng dẫn: https://aistudio.google.com/docs/voice-replication. Mã hết hạn nếu 1 năm không dùng.
3. Phòng video → «⚙ Cài giọng» → dán key và mã → «Lưu key và mã». Hai thứ này chỉ nằm trên máy bạn (`workspace_data/`), không lên Git, app không hiện lại.

Lỡ lộ key: vào AI Studio xóa key đó → tạo key mới → dán lại. Xóa trên Git không thay được bước này.

## Mỗi video
1. Viết kịch bản, hoặc «✨ Nhờ AI viết kịch bản».
2. «🔊 Đọc bằng giọng của tôi»: giá ước tính ghi trên nút (≈ 230đ/phút, từ 1/1/2027 ≈ 470đ/phút). Sửa 1 cảnh thì chỉ đọc lại cảnh đó.
3. Nghe lại theo danh sách dưới, rồi xuất MP4 (độ to tự về −14 LUFS).

## Đọc sai chữ
Số, ngày, đơn vị, viết tắt thường gặp app tự đổi thành chữ. Từ riêng (tên người, thương hiệu, tiếng Anh) thì thêm vào **Từ điển** trong «⚙ Cài giọng», mỗi dòng 1 từ: `GPU = gi pi iu`, `4K = bốn ca`. Phân biệt chữ hoa, chữ thường.

## Thẻ cảm xúc trong lời đọc
- Dùng ngoặc nhọn: `<short pause>` · `<long pause>` · `<breath>` · `<sigh>` · `<laugh>`. Ngoặc vuông và ngoặc tròn sẽ bị đọc thành tiếng.
- Dùng thật ít, chỉ ở khoảnh khắc cần. Muốn nghỉ thì dấu chấm, dấu phẩy thường là đủ.

## Nghe trước khi đăng
- [ ] Không có thẻ nào bị đọc thành tiếng
- [ ] Đủ 6 thanh, không méo dấu (chú ý dấu ngã, dấu hỏi)
- [ ] Tên riêng, số, từ tiếng Anh đọc đúng (sai → thêm vào từ điển, bấm 🔊 ở cảnh đó)
- [ ] Không có tiếng «click» hay hụt hơi ở chỗ nối cảnh

## File giọng thu ở nơi khác
Trang «🎙️ Làm đẹp giọng» (`/`): thả file hoặc video vào → chỉnh → nghe so → tải về. −16 LUFS cho podcast, −14 LUFS cho YouTube/TikTok. Giữ «Khoang họng» và «Cao độ» trong khoảng ±1,5 để giọng không bị giả. App không tách được nhạc nền.
