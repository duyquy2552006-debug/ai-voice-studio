---
name: chon-chuyen
description: Chọn chuyện cho một tập của kênh Ngơ — đọc lại mục tiêu và hướng kênh, điền phiếu từng chuyện, tự loại chuyện rớt rồi mới đưa người dùng. Dùng MỖI KHI sắp gợi ý chuyện, cốt truyện, chủ đề tập, đổi sang chuyện khác, viết hoặc sửa lời một tập, kể cả khi người dùng chỉ hỏi ngắn «đổi chuyện khác được không».
---

# Chọn chuyện – không đưa chuyện nào chưa qua phiếu
Vì sao có: 27/12/2026 Claude đưa 5 chuyện mà không mở lại hướng kênh; đối chiếu lại thì 2 chuyện rớt luật, 2 chuyện chỉ hợp một nửa.

1. **Mở và đọc thật** (đừng dựa trí nhớ): mục «Hướng đang theo» ở `docs/PRODUCT.md`; `docs/specs/kenh_cam_xuc.md` mục 1, 3, 3a, 3b; 5 câu hỏi ở `docs/KIEM_TIEN.md`; Grep `docs/DECISIONS.md` tên chuyện đã bỏ.
2. **Nghĩ 8–10 chuyện**, từ nhiều gốc khác nhau (nhà, tiền, bạn bè, người lạ, chuyện người dùng góp). Chuyện đời thật chỉ người dùng góp, không bịa.
3. **Phiếu cho từng chuyện**, trống 1 ô là loại:
   - Hợp hướng: chuyện của chính Ngơ, nhìn từ cái đầu hay lo · đúng mùa đang làm · khác tình huống và kiểu kết của các tập trước.
   - Lời hứa của kênh: có «đúng là mình» · có chỗ bật cười · xem xong nhẹ hơn, thấy người ta tử tế hơn mình tưởng.
   - Cú lật: người xem tưởng gì · thật ra là gì · vì sao đẹp hơn · chi tiết cài sẵn.
   - Cổng 3b đủ 7 câu, nhất là: vì sao không làm cách dễ hơn, đồ vật từ đâu ra.
   - Kiếm tiền: khác nhau thật, của mình, kể được trên 1 phút.
4. **Thử chuyện xếp đầu (0đ):** 1 agent chỉ đọc tới trước cú lật rồi đoán 5 điều (đoán trúng ở 2 điều đầu là phải đổi) · 1 agent đọc trọn cốt, bắt chỗ vô lý. «Vô lý thật» thì sửa gốc, không vá bằng một câu.
5. **Đưa người dùng 3–5 chuyện đã đậu**, mỗi chuyện 3 câu, kèm 1 dòng «hợp hướng kênh ở chỗ nào» và 1 dòng điểm yếu; nói rõ chọn chuyện nào. Không đủ 3 chuyện đậu thì đưa ít hơn, không độn.
