# 🧪 Buổi thử – việc chờ bạn xem/nghe

Luật dừng tính năng mới: **quá 5 mục chưa thử thì Claude không làm tính năng mới**, chỉ sửa lỗi và nhắc bạn thử. Đếm mọi mục `- [ ]` ở cả A+B+C; máy tự canh (`pr.py mo` dừng PR `feat`).
Thử xong mục nào → báo Claude (ok / lỗi gì) → Claude xóa mục đó. Thước đo: [PRODUCT.md](PRODUCT.md).
Mỗi mục ghi: tên · GĐ/ngày · thước đo (⭐ Hình/Giọng) · cách thử · báo gì.

## A. Vòng chạy thật (làm đầu tiên sau khi có xuất MP4, lặp lại sau mỗi đợt đổi hình/giọng)
- [ ] **Vòng chạy thật** · Làm 1 video 1–2 phút từ kịch bản tới MP4, bấm đồng hồ → ghi số phút.
  - Chấm ⭐ Hình và ⭐ Giọng (1–5) + 1 dòng ghi chú → báo Claude. Mục tiêu: ≤ 30 phút, Hình + Giọng ≥ 4/5.
  - Xuất xong bấm «🔎 AI chấm (0đ)» (25/12, chừng nửa phút): báo Claude nó bắt nhầm hay sót chữ nào, gợi ý sửa hình có dùng được không.

## B. Mục cần mắt/tai bạn
- [ ] **Hình chuyển động** · GĐ1b, 23/12 · ⭐ Hình. Mở `chay_voice_studio.bat`, vào `http://127.0.0.1:8765/video.html` → «Kịch bản mẫu» → ▶ Phát. Đổi thử «Bảng phấn»/«Vở ô ly» và Ngang/Dọc. Thử thêm 3 loại cảnh mới (GĐ6, 24/12): «🖼 Thêm ảnh» 1 ảnh chụp màn hình rồi viết dòng `- phải trên | Bấm nút này`; `[biểu đồ] Sách 30% | Video 70%`; đoạn code giữa 2 dòng ```` ``` ````. Báo: chấm Hình 1–5, thích kiểu nào hơn, cảnh nào xấu. Rồi đổi ô «Kiểu hình» qua Sáng, Tối rực, Khối màu: thích kiểu nào cho loại video nào (25/12).
- [ ] **Thu giọng tự đọc** · GĐ2, 23/12 · ⭐ Giọng. Cũng trang đó, mở bằng **Edge** (trong VS Code có thể bị chặn micro) → «🎙 Thu giọng cả video» → cho phép micro → đếm 3-2-1 → đọc một mạch theo dòng to → «Xong» → ▶ nghe lại. Thử thêm «Thu lại» 1 cảnh. Báo: chấm Giọng 1–5, hình có đổi đúng lúc không, chữ nhắc chạy nhanh hay chậm quá.
- [ ] **Video đầu tiên** · GĐ3, 23/12 · ⭐ Hình + Giọng + số phút. Thu xong → «🎬 Xuất MP4» → «Xem video», rồi chép file sang điện thoại xem lại. Làm luôn mục A (bấm đồng hồ từ kịch bản tới MP4). Báo: tiếng có khớp hình không, màu trên điện thoại có giống máy tính không, mất mấy phút. Xuất xong đọc luôn bảng «📋 Trước khi đăng»: có dòng nào khó hiểu hoặc nhắc sai không, rồi bấm «Chép mô tả» (25/12).
- [ ] **Sửa mốc + phụ đề** · GĐ4, 24/12 · ⭐ Hình + số phút. Thu xong → dưới khung xem có sóng âm: kéo 1 vạch sang chỗ khác → ▶ nghe xem hình đổi đúng lúc chưa; thử «↩ Bỏ lần kéo mốc», «Thu từ đây», «↩ Bỏ lượt vừa thu». Bật «Phụ đề trên hình» → xuất MP4 → xem chữ có khớp tiếng không, thử khung dọc. Báo: kéo có dễ không, phụ đề sớm hay trễ, chữ to vừa chưa.
- [ ] **Tự chia cảnh** · L1, 24/12 · ⭐ Hình + số phút. Dán nguyên 1 bài viết thường vào ô kịch bản → đọc dòng cảnh báo «Hình đứng yên…» → «✂ Tự chia cảnh» → «✨ Tự ghép hình» → ▶ Phát. Báo: chia có đúng ý không, câu nào bị cắt dở, chữ trên hình có dài quá không.
- [ ] **Kho đồ họa** · 24/12 · ⭐ Hình + số phút. Bấm «Kịch bản mẫu» → ▶ Phát: hình có hiện đúng lúc đọc tới không. Rồi dán kịch bản của bạn → «✨ Tự ghép hình» → «🎨 Kho đồ họa», rê chuột xem từng hình, bấm 1 hình và 1 hiệu ứng để chèn. Đã thu giọng thì kéo nhãn xanh trên sóng âm để dời hình. Báo: chấm Hình 1–5, máy ghép đúng nghĩa không, thiếu hình gì hay dùng.
- [ ] **Đọc bằng giọng của bạn** · 24/12 · ⭐ Giọng + số phút, **tốn tiền thật**. Giọng đã chốt là giống (24/12), key đã cài. Mở dự án «Bài mẫu – giọng của tôi» → ▶ Phát (0đ), rồi thử với kịch bản của bạn: bấm «🔊 Đọc bằng giọng của tôi». Báo: chấm Giọng 1–5, có đọc sai chữ nào không, hình có đổi đúng lúc không, tiền Google trừ có gần giá trên nút không.

## C. Thử khi dùng thật
- [ ] **Nhờ AI viết kịch bản** · GĐ7, 24/12 · số phút. Mở «✨ Nhờ AI viết kịch bản» → dán bài thô → «Chép prompt» → dán vào Gemini/Claude → chép khối mã trả lời, dán lại → «Đưa vào kịch bản». Báo: AI có viết đúng cú pháp không, lời đọc có tự nhiên không, phải sửa mấy chỗ.
- [ ] **App v3.0, bản gọn** · 24/12. Mở `chay_voice_studio.bat` → vào thẳng phòng video → nút «🎙️ Làm đẹp giọng» → thả 1 file giọng → «✨ Làm đẹp và nghe thử». Dùng trong VS Code: cài lại bằng `cai_extension_vscode.bat`, thanh bên có 3 nút. Báo: có thiếu gì từng dùng ở 4 thẻ giọng AI cũ không.
