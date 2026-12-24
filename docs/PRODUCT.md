# Sản phẩm

## App làm gì
AI Voice Studio có 2 phòng:
- **Phòng giọng** (`/`, 4 tab + khung chat): giọng AI (edge-tts, Gemini TTS), làm đẹp giọng thu (`dsp.py`), xuất Colab F5-TTS.
- **Phòng video kiến thức** (`/video.html`, đang làm từ v3.0, spec: [specs/video_kien_thuc.md](specs/video_kien_thuc.md)): gõ kịch bản → máy tự chia cảnh, vẽ đồ họa chuyển động → **bạn tự đọc theo nháp**, hoặc bấm 🔊 cho máy đọc bằng giọng nhân bản của chính bạn → xuất MP4.

## Dành cho ai
Chỉ chủ dự án tự dùng (Windows, máy không GPU). Không làm cài đặt cho người khác, tài khoản, máy chủ.

## Thước đo chính (mỗi kế hoạch mới ghi 1 dòng: cải thiện thước đo nào, cho loại video nào)
1. **⭐ Hình** và **⭐ Giọng**: bạn chấm 1–5 mỗi video (mục A của [BUOI_THU.md](BUOI_THU.md)). Điểm quan trọng nhất.
2. **Số phút làm 1 video** (kịch bản → MP4). Mục tiêu ≤ 30 phút cho video 1–2 phút.
3. **Tiền/video = 0đ** (không gọi API trả tiền; edge-tts và gói Pro thì được). Ngoại lệ duy nhất: bạn tự bấm 🔊, giá ước tính ghi trên nút (≈ 230đ/phút, từ 1/1/2027 ≈ 470đ/phút).
Không cải thiện được thước đo nào → ghi `docs/ideas.md`, chưa làm.

## Loại video ưu tiên
1. 🎓 Kiến thức 16:9 (YouTube): sơ đồ, số chạy, so sánh, chữ chốt.
2. 📱 Kiến thức 9:16 (Shorts): cùng kịch bản, khung dọc.
Loại mới này ghi từ GĐ0 (23/12/2026). Video không cần đồ họa chuyển động (vlog, quay thật) chưa thuộc phạm vi.

## Nhịp làm việc
Claude làm vài mục → bạn thử 1 buổi ([BUOI_THU.md](BUOI_THU.md)) → sửa lỗi → vòng mới. Quá 5 mục chưa thử thì không làm tính năng mới.

## Ưu tiên
- Video ra phải đẹp và khớp giọng hơn là tiết kiệm từng xu; việc chắc chắn/đo được để máy làm.
- Tiếng Việt là chính (kịch bản, giao diện).
- Giữ Zero-Bloat: `requirements.txt` không thêm gói, không Node, không thư viện JS ngoài (AGENTS.md, Invariants).
