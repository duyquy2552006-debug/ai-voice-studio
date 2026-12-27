# Nền móng dùng chung cho mọi kịch bản
Trạng thái: Hoãn · Người làm: Claude + người dùng
Nhánh: chore/tap-tin-nhan · PR: — · Tạo: 2026-12-26 · Cập nhật: 2026-12-26

## Nhật ký
- 2026-12-27: đóng: hướng kênh và bộ ba 3D đã xong, «Tin nhắn» đã bỏ; sổ gu, sổ nghề (bước 2, 3, 6) chưa làm, cần thì mở kế hoạch mới.
- 2026-12-26: viết nháp · Bước tiếp: người dùng chốt mục 1 (hướng kênh).
- 2026-12-26: chốt hướng, ghi ở docs/PRODUCT.md; đưa nhân vật lên làm ngay sau hướng · Bước tiếp: tra trùng tên và hình bộ ba, vẽ tờ ảnh 3 kiểu mỗi nhân vật cho người dùng chọn.
- 2026-12-26: người dùng chọn 3D (bản thử ở `workspace_data/tap/_nhan_vat/so2d3d/`) · Bước tiếp: chốt dấu riêng của bộ ba, người dùng vẽ phác tay, tra trùng, rồi dựng 3D.
- 2026-12-26: người dùng chọn hình bộ ba trên tờ phác: Ngơ chỏm tóc cong, sơ mi vàng cài lệch nút; Cục Lo là cuộn len rối; Tỉnh là bạn nữ cầm ly trà đá (`workspace_data/tap/_nhan_vat/phac/`) · Bước tiếp: người dùng gật đồ mang theo và câu cửa miệng ở tờ phác 2, rồi dựng 3D.
- 2026-12-26: người dùng góp tật thật khi ngại, hay nhất là cười trừ, rồi gãi đầu, bấm điện thoại giả bộ bận → xếp thành 3 nấc ngại của Ngơ; dựng xong bộ ba 3D bản 1 (`bo_ba_3d.js`) · Bước tiếp: người dùng sửa tối đa 2 vòng rồi khóa hình; sau đó sửa lời «Tin nhắn» cho bộ ba.
- 2026-12-26: người dùng thêm luật kể chuyện «tưởng vậy mà không phải vậy» (docs/PRODUCT.md) · Bước tiếp: viết lại «Tin nhắn» theo luật này, vì lời cũ lộ đầu bên kia ngay câu đầu.
- 2026-12-26: đo độ dễ đoán (`tin-nhan/doan_ket*.py`): kết cũ của «Tin nhắn» bị đoán 5/5; hướng mới «thiệp cưới» chưa bị đoán lần nào ở phần thiệp (0/5), phần người kể là đứa bạn thì bị đoán 5/5 nhưng đề đã mách trước. Gemini hết hạn mức tới khoảng 30/12 · Bước tiếp: người dùng gật hướng thiệp cưới thì viết lời.
- 2026-12-26: Gemini có lại hạn mức; viết `tin-nhan/loi_cuoi3.txt` (kết đám cưới). Bản 2 bị đoán: bên kia cũng ngại 5/5, thiệp cưới là ý đoán phụ 3/5, người kể là chú rể 0/5; bản 3 chưa đo lại · Bước tiếp: người dùng đọc và sửa lời, rồi đo lại, khóa lời.

## Bối cảnh
Người dùng muốn làm tốt từng thứ dùng chung trước, rồi mới tới kịch bản. Kẹt thật: sổ gu 0 dòng, 0 video đã đăng, «Vẫy nhầm» chưa có sao, hướng kênh chưa chốt câu cuối. Nền móng chỉ biết đúng hay sai khi đem làm một tập thật, nên làm vừa đủ dùng rồi thử ngay bằng «Tin nhắn», không mài mãi.

Thước đo (docs/PRODUCT.md): ⭐ Hình, ⭐ Giọng, số chỗ cười; phút làm mỗi tập giảm dần · Loại: ngắn và dài
Tra ngoài: không cần – tài liệu (dùng lại kết quả đã tra ở 2026-12-26-chore-cham-dang-tin.md và docs/KIEM_TIEN.md)
Kiếm tiền: 1) dùng chung nhân vật, giọng, đồ vật; chuyện, cú lật, cảnh mới mỗi tập 2) bộ ba nhân vật tự nghĩ và chi tiết thật của người dùng 3) hình đi theo từng câu 4) nhân vật vẽ, giọng máy có nhãn AI 5) 4–5 tập cùng ý ghép lại thành bản dài

## Các mục, làm đúng thứ tự
| # | Mục | Đã có | Còn thiếu | Ai làm chính | Đạt khi |
|---|---|---|---|---|---|
| 1 | Hướng kênh | **xong 26/12/2026** | – | người dùng | đọc 1 câu là biết ý tưởng nào hợp, ý nào loại |
| 2 | Gu của người dùng | chưa có gì | sao và chỗ cười, chỗ nhạt của «Vẫy nhầm», «Tin nhắn»; 10 cặp câu chọn 1 hoặc 2 | người dùng | sổ có ≥ 15 dòng, rút được 3–5 điều nên viết và nên tránh |
| 3 | Cách kể chuyện | thứ tự soát, 3 câu hỏi, cách chấm đã đo | sổ nghề ≤ 15 luật có nguồn; kho 10 chuyện, mỗi chuyện 2 câu gồm cả cú lật | Claude | người dùng thích ≥ 5 trong 10 chuyện |
| 4 | Nhân vật | người áo vàng hay bị quê, đổi được mắt, miệng, tay | hình Ngơ, Cục Lo, Tỉnh; tra trùng tên và hình; 6 dáng diễn | Claude vẽ, người dùng chọn | người dùng nhìn tờ ảnh và chọn được 1 kiểu |
| 5 | Giọng kể | giọng nhân bản, nghỉ có chủ ý, máy soát tiếng | quy ước nhịp: nghỉ trước cú lật, sau chỗ cười | Claude | người dùng nghe và không thấy chỗ nào chững |
| 6 | Kho vẽ | người, giường, phòng ngủ, phố, bong bóng | `kho.js`: đồ vật và bối cảnh của tập đang làm | Claude | tập sau đếm được món dùng lại |

Mục 5 và 6 làm **trong lúc** làm «Tin nhắn», vì phải có lời thật mới biết cần nhịp nào, món nào.

## Các bước
- [x] 1. Chốt hướng → ghi vào mục «Hướng đang theo» ở `docs/PRODUCT.md`.
- [ ] 2. Người dùng cho sao, đánh dấu chỗ cười và chỗ nhạt, chọn 10 cặp câu (chưa nói AI chọn gì) → `docs/SO_GU.md`.
- [ ] 3. Claude đọc nguồn công khai, viết `docs/SO_NGHE.md` và 10 chuyện 2 câu; tra trùng từng chuyện. Người dùng chọn chuyện thích.
- [ ] 4. (làm trước bước 2 và 3) Tra trùng tên và hình, rồi vẽ tờ ảnh Ngơ, Cục Lo, Tỉnh, mỗi nhân vật 3 kiểu; người dùng chọn. Một kiểu của Ngơ giữ nét «Vẫy nhầm».
- [ ] 5. Sửa lời «Tin nhắn» theo sổ gu, thử cho Cục Lo nói các câu «Nghe như…», rồi làm tiếp 2026-12-26-chore-tap-tin-nhan.md (nhịp giọng, kho vẽ làm ở đó).
- [ ] 6. Xong tập thì ghi lại thứ dùng tốt, bỏ thứ không dùng.

**Giới hạn để không mài mãi:** mỗi mục 1–4 tối đa 2 vòng sửa rồi đi tiếp.
**KHÔNG làm:** nút mới trong app, khuôn kịch bản điền chữ, vẽ sẵn cả kho. **Cần xin phép:** không tốn tiền; đọc giọng xin riêng ở kế hoạch tập.
**Hoàn tác:** chỉ thêm tài liệu; hoàn lại commit.
## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` · mỗi mục đạt đúng cột «Đạt khi»

Gemini phản biện: chưa chạy được (hết hạn mức gói Pro, còn khoảng 38 phút); chạy lại trước khi làm bước 3.
Qua các lượt soát: đã đổi từ «làm xong hết nền móng rồi mới tới kịch bản» sang làm xong mục 1–4 trước, mục 5–6 làm cùng tập «Tin nhắn»; thêm giới hạn 2 vòng mỗi mục.
