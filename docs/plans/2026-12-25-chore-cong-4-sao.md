# Cổng 4 sao: máy đọc và AI chấm trước, đạt rồi mới tự thu giọng
Trạng thái: Đang làm · Người làm: Claude
Nhánh: chore/cong-4-sao (tách từ main, chỉ GĐ1 + quy tắc) · PR: #48 · Tạo: 2026-12-25 · Cập nhật: 2026-12-25

## Nhật ký
- 2026-12-25: người dùng cho làm luôn không cần duyệt. GĐ1 xong (bài mẫu: dở 1,4 · vừa 1,8 · hay 4,4; video cũ 3,6 CHƯA ĐẠT). GĐ2 xong: 3 bản lời 4,6 · 4,4 · 4,4, sửa bản cao nhất thành `loi_chot.txt`, chấm lại 4,2 ĐẠT (lệch vài phần mười giữa các lần là bình thường). · Bước tiếp: gộp PR, GĐ3 tạo dự án rồi chờ người dùng bấm 🔊.
- 2026-12-25: viết kế hoạch, thử AI chấm nội dung trên 3 bài. · Bước tiếp: người dùng duyệt → GĐ1.

## Bối cảnh
Người dùng: chưa muốn thu giọng; muốn video đọc bằng giọng nhân bản (Gemini), nội dung hay, AI chấm theo mục tiêu app đạt 4 sao rồi mới thu. Được sửa quy tắc, bí thì mở nhiều hướng.
Kẹt ở đâu thật: 0 video đã đăng. «AI chấm» chỉ chấm hình; 5 lần chấm cũ ra trung bình 2,6 · 3,2 · 3,4 · 3,2 · 3,6, chưa lần nào tới 4.
Đã thử 25/12: AI chấm nội dung 5 mục, mỗi bài 3 lần (9 lượt, 48 giây, 0đ): bài dở cố ý 1,4 · bài 50/30/20 2,0 · bài «ba cánh cửa» viết kỹ 4,0; cùng bài cùng mục lệch nhiều nhất 1 điểm. → phân biệt được bài hay và dở.

Tra ngoài: chấm bằng tiêu chí rồi tính tiếp thì tương quan 0,71 với tương tác thật của Shorts kiến thức – https://arxiv.org/abs/2512.21402 ; AI đóng vai từng người xem thì kém, độ khớp 0,14 so với 0,29 giữa người với người – https://arxiv.org/pdf/2606.07541 ; so từng cặp dễ bị đánh lừa hơn chấm điểm (đổi ý 35% so với 9%) – https://arxiv.org/abs/2504.14716 . Mới đọc phần tóm tắt.
Kiếm tiền: 1) có, mục «ý riêng» dưới 3 là trượt nên chặn bài khuôn mẫu 2) ý, câu kể là của người dùng; Claude không bịa trải nghiệm 3) có, chấm cả khớp tiếng và nhịp 4) không có người giả; giọng máy là của chính người dùng, đăng Facebook/TikTok/Việt Nam phải có nhãn AI 5) có, cả 16:9 và 9:16
Thước đo: ⭐ Hình, ⭐ Giọng; video ngắn trước, dài sau. Đổi lại: thêm khoảng 300đ và 1 lần xuất cho mỗi video đi đường này.

## Các hướng đã cân (C = Claude, G = Gemini, nghĩ riêng)
| Hướng | Ai nêu | Lợi | Công | Rủi ro |
|---|---|---|---|---|
| KHÔNG CODE: dán phiếu Đạt/Chưa đạt vào Gemini bằng tay | G chọn | 0 dòng code | 0 | người dùng chép dán mỗi vòng, dễ bỏ dở |
| **Script `cham_video.py` do Claude chạy, không thêm nút** | C chọn | người dùng không phải làm gì, chấm 3 lần tự động | nhỏ | thêm 1 script |
| Nút chấm nội dung trong app | C, G | tự bấm được | vừa | đụng luật dừng tính năng (10 mục chờ thử) |
| So với video mẫu 4–5 sao | C, G | có mốc ngoài đời | vừa | phải tải video người khác, dễ bị đánh lừa |
Chọn script: vẫn không đụng app như ý Gemini. Lấy từ Gemini: bắt AI chép câu làm bằng chứng trước khi cho điểm, giới hạn số vòng. Nút trong app để sau 3 video.

## Thế nào là đạt
- **Lời** (trước khi tốn tiền đọc): mở đầu, tò mò, dễ hiểu, ý riêng, đáng nhớ. **Video**: minh họa, bố cục, dễ đọc, nhịp, khớp tiếng.
- Mỗi mục lấy điểm giữa của 3 lần, cần ≥ 2 lần đủ 5 mục và có phần luật; thiếu → «CHƯA CHẤM ĐƯỢC», không bao giờ là ĐẠT. Đạt = trung bình ≥ 4,0, không mục nào < 3, không lỗi luật nào bị ≥ 2 lần nêu (1 lần thì in ra để Claude xem lại), mọi chỗ nghi đọc sai đã nghe lại. AI chỉ là cổng lọc: **người dùng xem và cho ≥ 4 mới là đạt thật.**
- Trần: lời 3 vòng, video 2 vòng. Hết trần thì rẽ theo bảng dưới, không sửa mãi cho đẹp điểm.

## Khi bí thì rẽ
| Kẹt | Rẽ |
|---|---|
| Mở đầu / tò mò < 4 | viết 3 câu mở khác hẳn nhau, chấm cùng lúc, lấy bài cao nhất |
| Ý riêng < 4 | hỏi người dùng 1 câu chuyện thật, hoặc đổi thí nghiệm |
| Hết 3 vòng lời | chấm 3 chủ đề khác (ba cánh cửa, hàng bên cạnh luôn nhanh hơn, tung đồng xu 10 lần ngửa), làm cái cao nhất |
| Hình / nhịp < 4 | đổi cách diễn trong bản mẫu; vẫn kẹt → «vật chứng thật» (ảnh, bảng tự đo) |
| AI ≥ 4 mà người dùng < 4 | theo người dùng, hỏi đoạn nào chán, sửa đoạn đó |
| AI < 4 mà người dùng ≥ 4 | theo người dùng, ghi lại chỗ AI chấm lệch |

## Các bước
- [x] GĐ1. `scripts/cham_video.py`: `loi <file…>` và `video <mp4>`; dùng lại `_ask`, `_join`, `_hear` (routes/motion_review.py), `clean_view`; câu lệnh chấm video viết riêng, vì `VIEW` đòi cú pháp kịch bản của app. Tạo đủ thư mục trước rồi mới chạy 3 lần xem + 1 lần nghe song song (rào `fence` phải thấy nhau). `tests/test_cham_video.py` (AI giả): điểm giữa, dưới 3, thiếu mục, thiếu luật, thiếu câu bằng chứng, câu không có trong bài, thiếu `.srt`, hỏng 1 và hỏng cả 3 lần. Kèm sửa quy tắc bên dưới → PR riêng, gộp khi xanh.
GĐ2–5 thay cho Đợt 1 của [thí nghiệm ảo](2026-12-25-feat-thi-nghiem-ao.md), làm trên nhánh `feat/thi-nghiem-ao`, ghi nhật ký ở đó:
- [x] GĐ2. Chấm lời «trùng sinh nhật», sửa tới khi đạt hoặc rẽ. 0đ.
- [ ] GĐ3. Tạo dự án trong phòng video với lời đã đạt → **người dùng bấm 🔊** (khoảng 300đ).
- [ ] GĐ4. Khớp giờ `render(t)` của bản mẫu theo mốc nhịp của dự án → mã hóa bằng WebCodecs qua `edge_cdp.py`, tiếng lấy từ `_voice_track` + chuẩn âm lượng của `motion_export.py`, `.srt` từ `segments` → 1920×1080 và 1080×1920. Script để cạnh bản mẫu, không vào app. Kiểm: đủ khung, dài bằng tiếng, chạy 2 bản song song.
- [ ] GĐ5. AI chấm cả 2 bản, sửa tối đa 2 vòng → người dùng cho sao. Đạt → người dùng tự thu (hoặc đăng luôn bản máy đọc), thay tiếng, khớp lại giờ, xem lại nhãn AI theo nguồn giọng.

## Quy tắc xin sửa
1. `DECISIONS.md` «AI chấm chỉ chạy khi bạn bấm» → thêm: Claude được chạy `cham_video.py` cho video thuộc kế hoạch đã duyệt (lời và video được gửi cho Google).
2. `PRODUCT.md` + 1 dòng `AGENTS.md`: thêm **đường tùy chọn** «lời đạt → máy đọc → video đạt → tự thu» khi chưa muốn thu ngay; mặc định 0đ giữ nguyên.
3. `BUOI_THU.md`: gộp «Video đầu tiên» vào mục A vì trùng việc (10 → 9 mục). Giữ luật dừng ở 5.
Giữ nguyên: 🔊 chỉ người dùng bấm; chủ đề không dính tiền bạc, sức khỏe, pháp luật, chính trị.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`. Không cần `/verify` (không đổi app). Chạy thật: `loi` trên 3 bài thử (chép vào `tests/`, bỏ bài lấy từ dữ liệu riêng thì viết lại) phải ra thứ tự dở < trung bình < hay; `video` trên bản xuất cũ 3,6 điểm phải ra CHƯA. Hoàn tác: xóa 1 script + test, trả lại dòng luật.
Gemini phản biện: nhận 4/5 – tách nhánh, siết điều kiện ĐẠT, nói rõ cách xuất ở GĐ4, thêm test và chạy thử `video`; nhận một nửa ý «1 lần nêu lỗi luật là trượt» (đổi thành ≥ 2 lần, vì AI có thể bắt nhầm). Quy trình mới chỉ là tùy chọn.
Lượt soát sau Gemini: đã Grep `_voice_track`, `_exports_dir`, `VIEW`, chú thích rào ở `_review`.
Qua các lượt soát: đã đổi chấm tay → script, thêm trần số vòng, bảng rẽ, tách PR.
