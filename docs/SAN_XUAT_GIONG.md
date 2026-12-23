# Quy trình sản xuất giọng

Từ một giọng mẫu đến file âm thanh chuẩn phát sóng. Công cụ: Gemini Pro (Gem), Claude Pro (Project), AI Voice Studio.

## Cài một lần
0. **API key Gemini riêng cho app này**, tách ở **cấp dự án Google Cloud** (hạn mức tính theo dự án, không tính theo key):
   - aistudio.google.com/apikey → **Create API key** → **Create new project** tên `ai-voice-studio`.
   - **Không bật thanh toán** cho dự án này: lộ key thì cũng chỉ mất hạn mức miễn phí, không mất tiền.
   - Dán key vào ⚙️ Khung Chat. Key được lưu ở `workspace_data/chat_config.json` và không bao giờ lên Git. Kiểm tra: `http://127.0.0.1:8765/api/health` → `"gemini_api_configured": true`.
   - **Không dùng lại key của app khác** (đặc biệt key bật thanh toán), và không xóa key của app khác trong AI Studio.
   - Lỡ lộ key: AI Studio → xóa key đó → tạo key mới → dán lại vào ⚙️. Xóa commit trên Git không thay được bước này.
1. **Gem trên Gemini Pro** tên `Quét DNA Giọng Mẫu`: lấy instructions ở Tab 1 → `⚡ Cài 1 Lần (Gem & Project)`.
2. **Project trên Claude Pro** cho mỗi kênh/nhân vật giọng: dán Project Instructions từ cùng nút đó.
3. **Knowledge files cho Claude Project** (bạn tự duy trì, cập nhật dần):
   - `tu_dien_phat_am.md`: tên riêng, thương hiệu, từ tiếng Anh → cách đọc tiếng Việt, cách đọc số/ngày/đơn vị, từ viết tắt.
     Ví dụ: `AI → ây-ai`, `2026 → hai nghìn không trăm hai mươi sáu`, `TP.HCM → Thành phố Hồ Chí Minh`.
   - 2–3 **kịch bản đã duyệt** (bản gốc → bản có thẻ). Ví dụ thật là cách hiệu quả nhất để Claude giữ đúng văn phong.

## Mỗi giọng mới / mỗi video
| Bước | Ở đâu | Làm gì | Kết quả |
|---|---|---|---|
| 1 | Gem Gemini, hoặc Khung Chat Studio (có key) | Thả file giọng mẫu 10–20s, **hoặc video** `.mp4 .mov .webm .mkv .m4v .avi` (Studio tự tách tiếng 10 phút đầu, Gemini nghe 30s đầu) | 1 khối JSON (`ref_text`, thông số giọng, DSP) |
| 2 | Studio Tab 1 / Khung Chat VS Code | `📥 Dán JSON Giọng Mẫu` → kiểm tra → lưu Tủ Hồ Sơ | Hồ sơ giọng |
| 3 | Claude Project | Gửi nội dung/ý tưởng thô | Kịch bản có thẻ + 1 dòng style tiếng Anh |
| 4 | Studio Tab 2 / Chat | Đọc thử: **Gemini 3.8 Flash TTS** (chuẩn vùng miền, có thẻ) · **Edge-TTS** (0đ, thẻ tự đổi thành dấu ngắt) · **Colab T4 F5-TTS ViVoice** (bám giọng mẫu) | File thô |
| 5 | Studio Tab 3 | Hậu kỳ DSP: **−16 LUFS** cho podcast/sách nói, **−14 LUFS** cho YouTube/TikTok/Shorts | File chuẩn phát sóng |
| 6 | Tai nghe | Chạy checklist QC bên dưới | Duyệt / làm lại bước 3–5 |

## Quy tắc thẻ (đã đối chiếu tài liệu Gemini 3.8 TTS)
- **Chỉ dùng ngoặc nhọn.** Ngoặc vuông `[...]` là cú pháp của các model cũ.
- **Thẻ ưu tiên:** `<short pause>` · `<long pause>` · `<breath>` · `<heavy breath>` · `<sigh>` · `<laugh>` · `<cough>` · `<gasp>`. Các thẻ chính thức khác của Gemini 3.8 (`<chuckle>`, `<whispering>`, `<throat-clearing>`…; danh sách đầy đủ nằm trong prompt Claude Project) chỉ dùng khi cảnh thật sự cần.
- Không dùng thẻ hiệu ứng âm thanh (vỗ tay, tiếng động…), cũng không tự chế thẻ cảm xúc.
- **Thẻ dành cho khoảnh khắc, style dành cho tông chung.** Đừng nhồi thẻ vào mọi câu.
- **Không viết chỉ dẫn trong ngoặc đơn** kiểu `(nghỉ nhẹ)`, vì model sẽ đọc thành tiếng.
- **Style ngắn gọn, cụ thể, cùng hướng với nội dung.** Style dài làm giọng "trôi", và app cắt style ở 380 ký tự, nên giữ ≤ 300. Mô tả gợi hình ("ấm áp như kể chuyện bên tai") hiệu quả hơn tính từ chung chung ("ấm").
- Edge-TTS và F5-TTS: app tự lọc mọi thẻ chính thức. Thẻ nghỉ/hơi thở thành dấu ngắt, thẻ khác (`<sigh>`, `<laugh>`…) bị bỏ hẳn, nên chỗ cần ngắt vẫn phải có dấu câu. Giữ được điều đó thì cùng một kịch bản dùng được cho cả 3 engine.

## Checklist QC (nghe trước khi xuất bản)
- [ ] Không có thẻ hay chỉ dẫn nào bị đọc thành tiếng
- [ ] Đủ 6 thanh, không méo dấu (chú ý dấu ngã, dấu hỏi)
- [ ] Không có tiếng "click" hay hụt hơi ở chỗ ghép câu
- [ ] Tên riêng, số, từ tiếng Anh đọc đúng (nếu sai → thêm vào `tu_dien_phat_am.md`)
- [ ] Style khớp nội dung (không dùng giọng vui cho nội dung buồn)
- [ ] Đúng mức LUFS đích (−16 hoặc −14), không bị clip

## Khi kết quả chưa ưng
| Triệu chứng | Sửa ở đâu |
|---|---|
| Đọc sai tên riêng / số | `tu_dien_phat_am.md` trong Claude Project → chạy lại bước 3 |
| Ngắt nghỉ gượng, câu quá dài | Yêu cầu Claude Project chia câu ngắn hơn, bớt thẻ |
| Giọng lệch nhân vật, "trôi" | Rút gọn style; kiểm tra hồ sơ giọng ở bước 2 |
| Giọng mỏng / chói / đục | Chỉnh DSP ở Tab 3 (`bass_db`, `presence_db`, formant trong khoảng ±1.8) |
| Âm lượng lệch giữa các video | Luôn hậu kỳ qua Tab 3 với cùng mức LUFS |
| Giọng mẫu lấy từ video bị lẫn nhạc nền / người khác | Thả video vào Tab gộp mẫu, chỉnh **Từ/Đến giây** về đoạn 10–15s chỉ có một người nói rõ, rồi xuất master + Colab F5. App không tách nhạc nền. `ref_text` phải khớp đúng đoạn đã cắt |

Prompt Claude Project trong app (từ C2) có cấu trúc thẻ XML, 2 ví dụ trước/sau, và bắt Claude trả đúng 2 khối code: kịch bản và style ≤ 300 ký tự. Project tạo trước C2 nên dán lại Project Instructions mới.
