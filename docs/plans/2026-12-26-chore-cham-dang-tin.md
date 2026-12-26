# Chấm lời đáng tin hơn: xếp hạng nhiều câu cùng lúc, có câu bẫy, có bài thi
Trạng thái: Hoãn (việc đã gộp vào [tập «Tin nhắn»](2026-12-26-chore-tap-tin-nhan.md); file này giữ số đo) · Người làm: Claude
Nhánh: chore/cham-dang-tin · PR: — · Tạo: 2026-12-26 · Cập nhật: 2026-12-26

## Nhật ký
- 2026-12-26: thử xong 5 cách trên bộ đề có đáp án thật · Bước tiếp: người dùng duyệt, xếp hạng câu cho tập «Tin nhắn».

## Bối cảnh
Người dùng muốn AI chấm đáng tin hơn mà không phải nhờ người thật, tận dụng thông tin trên mạng. Điểm hài 1–5 hiện tại gần như bài nào cũng 4–5 nên không chọn được bản nào.
**Đã đo (Gemini, 26/12/2026).** Hai bộ đề: tiêu đề báo sửa cho hài, 5 hoặc 10 người chấm mỗi câu · tiêu đề báo Upworthy có số người bấm thật.
| Cách chấm | Hài | Bấm vào |
|---|---|---|
| Cho điểm 0–10 cả danh sách, cặp chênh rõ (100 cặp) | 85,5% | 79,5% |
| So từng cặp, xuôi / ngược (100 cặp) | 85 / 83% | 75 / 74% |
| So cặp + học 40 cặp mẫu, xuôi / ngược | 85 / 81% | 77 / 78% |
| Dịch sang tiếng Việt, 3 lượt cộng lại (50 cặp; tiếng Anh cùng 50 cặp: 85 / 76%) | 84% | 77% |
| Cặp chênh ít, 3 lượt cộng lại (60 cặp) | 69% | 68% |
| Trong đó chênh ≥ 2 điểm | 18/21 | 6/9 |

Đọc ra: AI phân biệt được khi chênh rõ, kém khi sít nhau; học mẫu và so cặp không hơn cách đơn giản. **Chưa chứng minh:** đề là câu ngắn, gu người Mỹ, có thể AI từng thấy bộ đề; chưa đo cho cả bài dài và người xem Việt. Mỗi con số sai lệch khoảng ±8–12%.
**Thử trên tập «Tin nhắn»:** 7 câu mở đầu + 2 câu bẫy, 3 lượt: 4 câu có chi tiết cụ thể 8,3–9,0; 3 câu chung chung 3,3–5,5; bẫy 1,0 và 1,5.

Thước đo (docs/PRODUCT.md): số chỗ cười, ⭐ của người dùng; ít vòng sửa lời hơn · Loại: ngắn và dài
Tra ngoài: bộ hài Humicroedit (https://aclanthology.org/2020.semeval-1.98/, không ghi giấy phép dữ liệu nên chỉ để trên máy) · Upworthy (https://osf.io/jd64p/, CC BY 4.0) · dạy bằng hàng nghìn cặp số bấm thì tăng mạnh nhưng phải huấn luyện AI (https://arxiv.org/abs/2611.31999) · đóng vai 10 khán giả kém hơn hỏi thường (https://arxiv.org/abs/2609.25010) · YouTube cấm cào (https://developers.google.com/youtube/terms/developer-policies)
Kiếm tiền: 1) chỉ chọn câu, không tạo khuôn lời 2) câu do mình viết, bộ đề không vào lời đọc 3) không đụng hình 4) không tạo người giả 5) dùng cho cả dài và ngắn

## Các hướng (Claude + Gemini nghĩ riêng)
| # | Hướng | Kết quả | Chọn |
|---|---|---|---|
| 1 | Chấm chung một danh sách, thang 0–10, 3 lượt xáo thứ tự | đã thử, tách rõ câu hay và nhạt | làm |
| 2 | Bộ đề có đáp án thật làm bài thi cho AI (cả hai phía) | đã thử, có số % | đã làm, giữ đề để thi lại |
| 3 | Gài câu bẫy cố ý nhạt | đã thử, 3/3 lượt bẫy rớt cuối | làm |
| 4 | Chênh dưới 2 điểm thì nói «ngang nhau» | đã thử, dưới đó hay sai | làm |
| 5 | Tra mạng xem câu đùa đã cũ chưa, KHÔNG CODE | chưa đo; chỉ chấm độ mới | làm tay |
| 6 | So cặp hai chiều (cả hai phía) | đã thử, không hơn, tốn gấp đôi lượt | bỏ |
| 7 | Cho AI học cặp mẫu (cả hai phía) | đã thử, không giúp rõ | bỏ |
| – | Che câu chốt bắt AI đoán (Gemini) | chưa thử | ghi `docs/ideas.md` |
| – | Chỉ chờ số người xem thật (Gemini khuyên), KHÔNG CODE | tin nhất, nhưng phải đăng trước | vẫn làm sau khi đăng |

## Phạm vi
- Làm: dùng cách xếp hạng này cho tập «Tin nhắn», bằng file chạy tay đã thử, để ở `workspace_data/tap/`. KHÔNG làm: lệnh mới trong repo, nút trong app, đổi mức đạt của `cham_video.py`, cào mạng, đưa bộ đề vào git.

## Các bước
- [ ] 1. Từ `viet.py` đã thử, tách file chạy tay `xep.py`: mỗi lượt trộn 2 câu bẫy; 3 lượt xáo khác nhau, lấy trung bình; bẫy nào quá 3 điểm thì bỏ lượt đó, còn dưới 2 lượt thì không dùng kết quả. Chỗ cười phải kèm 3–4 câu đứng trước để AI hiểu tình huống.
- [ ] 2. Viết 5 cách cho câu mở đầu, câu lật giữa bài và câu cuối của «Tin nhắn» rồi xếp hạng. Kém câu đầu bảng dưới 2 điểm = ngang nhau. Câu đang dùng chỉ thay khi câu mới hơn ≥ 2 điểm **và** người dùng thích hơn.
- [ ] 3. Tra mạng 2 câu đùa chính («nghe như sắp mượn tiền», «nghe như sắp gửi thiệp cưới») xem đã cũ chưa.
- [ ] 4. Spec `kenh_cam_xuc.md` mục 4: bảng đo và cách làm; DECISIONS 1 dòng; `docs/ideas.md` 2 dòng (che câu chốt; lệnh `xep_hang.py`). Đi chung PR tài liệu của tập «Tin nhắn».

**Khi nào mới viết thành lệnh:** sau tập này, nếu xếp hạng giúp đổi được ≥ 1 câu mà người dùng thấy hay hơn → xin phép làm `scripts/xep_hang.py` có test và bài thi lại khi đổi mẫu AI. Không đổi được câu nào thì thôi. Sau 5 video đăng thật, câu AI xếp đầu không khớp chỗ người xem ở lại thì bỏ hẳn.
**Cần xin phép:** không tốn tiền, dùng hạn mức Gemini gói Pro.
**Hoàn tác:** không có code trong repo; tài liệu thì hoàn lại commit.
## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` (tài liệu) · 2 câu bẫy ≤ 3 điểm ở mọi lượt được dùng

Gemini phản biện (5 ý): nhận 4: chỗ cười phải kèm câu đứng trước · bẫy tính theo điểm, không theo thứ hạng · chưa viết lệnh mới khi còn 9 mục chưa thử và chưa đăng video nào · vì vậy bỏ luôn phần test của lệnh. Nhận một nửa 1 ý: cách thi lại khi đổi mẫu AI để dành tới lúc viết lệnh (`MODEL` là biến của module, gán lại được).
Lượt soát sau Gemini: bỏ việc cần chọn kênh hài Việt để làm 20 cặp mẫu, vì đã đo là học mẫu không giúp.
Qua các lượt soát: đã đổi từ «dạy AI bằng mẫu» sang «xếp hạng cả danh sách», rồi từ «viết lệnh mới» sang «làm tay 1 tập trước».
