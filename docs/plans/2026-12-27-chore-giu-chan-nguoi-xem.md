# Chặn kiểu phim «bình thường, coi xíu là thoát» + phim thử «Trộm phong bì»
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/kho-3d-phim · PR: #57 · Tạo: 2026-12-27 · Cập nhật: 2026-12-27

## Nhật ký
- 2026-12-27: người dùng xem `tin-nhan-lat`: «bình thường quá, không kéo chân người xem, coi xíu là thoát», chê Cục Lo dở; bảo lên kế hoạch và làm luôn bản xem thử. Bỏ chuyện «Tin nhắn». Lời mới qua 3 bản, người dùng gật và cho đọc giọng (trần 450đ) · Bước tiếp: dựng phim thử, Claude + Gemini chê, gửi người dùng.
- 2026-12-27 (trưa): dựng xong nơi mới `phong_tien`, 29 cảnh; gửi người dùng **bản câm trọn bài** (122 giây) vì Google báo hết lượt đọc (429), mới có 7/25 câu. Đã sửa cho bản có giọng: ôm thật, sổ không che mặt, phụ đề không đè chữ trên thùng. Kho: SẠCH, 8 món · Bước tiếp: chạy lại `doc.py trom-phong-bi --tran 450 --bam` tới khi đủ câu → `tieng.py` → `nhap/tieng_nen.py moi` → `lam.py canh` → `blender.py trom-phong-bi --nhap` → `xuat.py --nhap` → chấm → gửi.
- 2026-12-27 (chiều): người dùng xem bản câm: «Sao nó không logic vậy». Bỏ lời cũ (đã đọc 7 câu, không dùng), thêm câu 7 «có hợp lý không» vào cổng cốt truyện, viết lại chuyện: chú rể núp ăn vụng đùi gà thấy Ngơ lục thùng · Bước tiếp: người dùng gật `loi/v10.txt` và cho phép đọc giọng → viết lại `lam.py`, `canh.py` → dựng phim thử.
- 2026-12-27 (chiều): người dùng chốt quy trình 5 bước có phim phác. Gửi phim phác «Trộm phong bì» lời v11 (115 giây, 35 tranh, 0đ); đã sửa theo người xem lạ: phong bì tự biến mất, cửa không mở, giấu gà mà vẫn giơ ra · Bước tiếp: người dùng gật phim phác (đã dùng 0/2 lần sửa) → hỏi giá đọc giọng → dựng thật từ `trom-phong-bi-phac/phac.py`.

## Bối cảnh
**Kẹt ở đâu thật:** không phải hình hay giọng mà ở **cốt truyện**. «Tin nhắn» được Gemini cho Hồn 5/5 cả 3 đời lời, nhưng 2/2 người xem thật không hiểu và người dùng chê 2 lần. Mỗi lần bị chê, tôi sửa đoạn kết, không hỏi lại «chuyện này có đáng xem không».
**Số đo 27/12 (2 người đọc lạ, đọc từng khúc, đảo thứ tự):**
| | «Tin nhắn» | «Trộm phong bì» bản 1 |
|---|---|---|
| Muốn biết tiếp sau khúc đầu | 7 và 4 | 9 và 6 |
| Có lướt không | 1/2 lướt, ngay câu giới thiệu Cục Lo | 0/2 |
| Bất ngờ · chạm · cười | 6–5 · 7–7 · 4–4 | 8–7 · 7–6 · 6–5 |

Phép đo này chê đúng phim người dùng chê; Gemini chấm cả bài thì không (cho cả hai 5/5).
Tra ngoài: mở giữa hành động, đừng lộ kết quả sớm, viết câu mở và câu kết trước rồi mới nối (https://www.opus.pro/blog/youtube-shorts-hook-formulas); đều là kinh nghiệm người làm, số liệu không chắc, nên mình tự đo.
Kiếm tiền: 1) có, mỗi tập một chuyện, một nỗi sợ, một kiểu kết 2) lời, góc kể và giọng của người dùng 3) nhân vật diễn theo từng câu 4) nhân vật đồ chơi, giọng máy vẫn bật nhãn AI 5) bản dọc trước, khung 3D xoay ngang được

## Các hướng
| Hướng | Được gì | Giá phải trả | Chọn |
|---|---|---|---|
| Sửa tiếp «Tin nhắn» | dùng lại phim đã dựng | gốc không có gì để mất, đã sửa 3 lần không cứu được | không |
| Thêm máy chấm điểm giữ chân | tự động | máy chấm cả bài đã sai; thêm code trong khi còn 10 mục chưa thử | không |
| Thêm **cổng cốt truyện** và **đo chỗ thoát** trước khi viết lời, KHÔNG CODE | chặn từ lúc còn 0đ | mỗi chuyện thêm khoảng 5 phút | **có** |

## Phạm vi
- Làm: 1 mục mới trong spec, 1 câu lệnh mẫu, 1 phim thử. KHÔNG làm: code mới trong app, đụng `dsp.py`, vẽ bản nét trước khi người dùng ưng.

## Các bước
- [x] 1. **Cổng cốt truyện** (`docs/specs/kenh_cam_xuc.md` mục 3b): 6 câu phải trả lời được, rớt 1 câu là đổi chuyện.
- [x] 2. **Đo chỗ thoát** (`scripts/prompts/do_cho_thoat.txt`): người đọc lạ đọc từng khúc, luôn kèm 1 chuyện đã bị chê làm mốc. Mốc không bị chê thì lượt đo bỏ.
- [x] 3. **Luật dừng:** bị chê «bình thường», «không chạm», «không cuốn» → về cổng cốt truyện, cấm chỉ sửa đoạn kết; quá 2 lần thì bỏ chuyện.
- [x] 4. **Cục Lo thôi nói**, không giới thiệu tên: chỉ diễn bằng hành động (PRODUCT, DECISIONS).
- [ ] 5. **Phim thử «Trộm phong bì»** `workspace_data/tap/trom-phong-bi/`: lời gật → giọng (≤ 450đ, đã cho phép) → nơi mới `phong_tien` trong kho, dùng lại Ngơ, chú rể, tiệc cưới, quán phở → `blender.py --nhap` → `xuat.py --nhap` → Claude + Gemini chê, sửa → gửi trọn bài.
- [ ] 6. 🧑 Người dùng cho sao. Ưng → 2 người thật xem 15 giây đầu rồi dừng, phải hỏi «rồi sao nữa?» → xem hết, kể lại đúng → mới vẽ bản nét. Không ưng → bước 3.

**Hoàn tác:** tài liệu hoàn lại commit; tập cũ giữ nguyên.

## File ảnh hưởng
`docs/specs/kenh_cam_xuc.md`, `docs/{PRODUCT,DECISIONS}.md`, `scripts/prompts/do_cho_thoat.txt`; kho riêng: `_kho_3d/mon/phong_tien.py`, `trom-phong-bi/`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` · `KIEM_KHO: SẠCH` · máy soát phim SẠCH · người dùng ≥ 4 sao

Claude phản biện: (1) «2 người đọc là agent, có thể đoán ý mình» → nhận: chỉ dùng để loại, người thật vẫn quyết ở bước 6, và luôn kèm chuyện làm mốc. (2) «Có làm 6 câu thành khuôn, tập nào cũng giống tập nào?» → nhận: 6 câu hỏi về lực kéo, không quy định tình huống hay kiểu kết; luật cấm lặp kiểu kết vẫn giữ. (3) «Bỏ lời Cục Lo là trái quyết định bộ ba» → bác: hình giữ nguyên, chỉ bỏ nói, đúng ý người dùng vừa chê. (4) «Điểm khúc đầu chỉ hơn 2» → nhận, nên lấy việc có lướt hay không làm tiêu chuẩn chính, không lấy điểm.
Lượt soát sau phản biện: thêm chuyện làm mốc vào câu lệnh mẫu, thêm điều kiện bỏ lượt đo.
Qua các lượt soát: đã đổi từ «viết thêm máy chấm» sang «hỏi 6 câu trước khi viết, đo chỗ lướt, có luật bỏ chuyện».
