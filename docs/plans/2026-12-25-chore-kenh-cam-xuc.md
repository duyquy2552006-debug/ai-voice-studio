# Kênh cảm xúc, hài, giá trị tinh thần: đổi bộ AI chấm và làm tập đầu
Trạng thái: Đang làm (bộ chấm đã gộp #49, còn tập đầu) · Người làm: Claude
Nhánh: chore/kenh-cam-xuc (tách từ main) · PR: #49 · Tạo: 2026-12-25 · Cập nhật: 2026-12-25

## Nhật ký
- 2026-12-25: đã viết thiết kế kênh, chạy thử bộ chấm mới trên 11 bài. · Bước tiếp: GĐ1, đồng thời viết 3 bản lời của GĐ2.
- 2026-12-25: người dùng duyệt; bộ chấm mới xong; 3 bản lời tập đầu đều ĐẠT (nền 4,3–4,5 · hồn 4,5–4,8 · hài 4–5), «ý riêng» lên 4 nhờ con vịt giấu trong đám đông để thử chính người xem. · Bước tiếp: người dùng chọn bản lời + góp 1 câu chuyện → đọc giọng, làm hình.
- 2026-12-25: bộ chấm mới đã gộp vào main (#49). · Bước tiếp: chờ người dùng chọn 1 trong 3 bản lời ở `workspace_data/outputs/tap_ao_trai/` và góp 1 câu chuyện ngượng có thật; rồi mới đọc giọng, làm hình (nhánh feat/tap-ao-trai).
- 2026-12-25: người dùng muốn xem cả 3 bản bằng video. Đã đọc giọng 1 lần (590đ, 3 bản dùng chung đoạn thí nghiệm, dự án `20261225-183941-c59ba5`) và xuất 3 video dọc ở `workspace_data/outputs/tap_ao_trai/video/`. AI chấm (nền · hồn): A 4,6 · 4,5; B 4,6 · 4,5; C 4,4 · 4,0; đều ĐẠT, 63–68 giây. Xuất lại: `tieng.py` → `dong.py` → `xuat3.py`. · Bước tiếp: người dùng chọn 1 bản và cho sao → sửa chỗ AI chê (nghỉ sau câu chạm, tua lại chậm hơn, chữ nguồn to hơn), nghe lại chữ «chào» giây 41 bản B, làm bản ngang.
- 2026-12-25: sửa hết chỗ AI chê đúng ở cả 3 bản. Lượt chấm 2 (nền · hồn): A 4,6 · 5; B 4,6 · 5; C 4,8 · 5. Sửa tiếp rồi chấm lượt 3: A 4,4 · 4,5; B 4,4 · 4; C 4,6 · 5: video sửa thêm mà điểm lại tụt, tức điểm lệch 0,2–1 giữa các lần chấm, không đuổi 5/5 nữa. Đọc lại 1 lần (≈ 40đ, dự án `20261225-185952-faccc8`) câu con vịt vì AI nghe riêng sai 3/3, câu mới đúng 3/3. Bản A, B xuất cuối chưa chấm lại (Gemini hết lượt). Đã dùng 2/70 lần, ≈ 630đ. · Bước tiếp: người dùng chọn 1 bản và cho sao → làm bản ngang.
- 2026-12-25: người dùng giao Claude + Gemini tự nhận xét. Gemini xem cả 3 bản cùng lúc, 6 lượt đổi thứ tự, tên ẩn: C đứng đầu 4/6, A 2/6, B 0/6 (hai lượt A thắng đều là lượt C chiếu trước, có thể do thứ tự xem). Chọn **C – Vẫy nhầm người**. Đã cắt «nhìn là thấy quê» và rút quãng chờ (còn 67 giây), chấm lại C: 4,8 · 4, ĐẠT. Bản trước cắt giữ ở `video/ban_3/`. · Bước tiếp: người dùng xem C và đồng ý đăng → làm bản ngang, bật nhãn AI khi đăng, ghi số xem thật vào `docs/SO_VIDEO.md`.

## Bối cảnh
Người dùng: kênh phải mang cảm xúc, hài, giá trị tinh thần; được đổi bộ AI chấm và mọi thứ liên quan. Thay cho bản nháp «khán giả khó tính», chỉ giữ lại vòng chê của nó, bỏ so mù.
**Kẹt ở đâu thật:** bộ chấm cũ không hỏi cảm xúc hay hài. Bài «23 người trùng sinh nhật» được 4,8 sao, chấm lại theo tiêu chí mới thì nhóm cảm xúc chỉ 2,6. Bài sến, bài hài vô duyên, bài sách giáo khoa đều bị đánh trượt cả 2 lần. 0 video đã đăng.
Thiết kế đầy đủ (lời hứa kênh, khung tập, 9 chủ đề có nguồn, bộ chấm, số chạy thử): [specs/kenh_cam_xuc.md](../specs/kenh_cam_xuc.md)

Tra ngoài: cảm xúc mạnh như kinh ngạc, buồn cười được chia sẻ nhiều, buồn thì ít – https://faculty.wharton.upenn.edu/wp-content/uploads/2011/11/Virality.pdf ; AI chấm hài chỉ khớp người vừa phải – https://arxiv.org/pdf/2511.09133 ; chấm theo tiêu chí đi khá sát tương tác thật (0,71) còn AI đóng vai khán giả thì kém (0,14) – https://arxiv.org/abs/2512.21402 , https://arxiv.org/pdf/2606.07541 ; YouTube đo xem so với vuốt đi – https://support.google.com/youtube/answer/12220281
Kiếm tiền: 1) có, 4 dạng tập, không 2 tập liền cùng dạng, mỗi tập hình chính riêng 2) lời tự viết, có nguồn, mỗi tập ít nhất 1 câu chuyện hoặc góc nhìn thật của người dùng 3) có, nhân vật diễn theo lời 4) không, nhân vật vẽ; giọng máy gắn nhãn AI ở Facebook, TikTok, Việt Nam 5) có, ngắn trên 60 giây, 4–5 tập viết lại thành bài dài
Thước đo: ⭐ Hình, ⭐ Giọng, thêm «số chỗ bạn cười / chạm»; video ngắn trước, dài sau.

## Các hướng đã cân (C = Claude, G = Gemini, nghĩ riêng)
| Hướng | Ai | Lợi | Rủi ro |
|---|---|---|---|
| KHÔNG CODE: viết lại câu lệnh chấm, sổ gu, đăng sớm 5–6 video | G chọn | nhanh, có số người thật sớm | không có cờ chặn sến; điểm nền cao vẫn che bài khô |
| **Chấm 2 nhóm riêng + cờ trượt, bạn quyết chỗ hài, rồi đăng sớm** | C chọn, G xếp nhì | chặn được sến, đã chạy thử thấy tách được | AI vẫn kém về hài |
| Dồn vào hình và tiếng, thử 2 bản mở đầu | G | đúng chỗ người xem nghe thấy | tốn tiền giọng gấp đôi, đăng 2 bản giống nhau dễ dính luật |
Chọn hướng 2, lấy thêm ý «đăng sớm» của Gemini: AI chỉ lọc, không sửa mãi trên giấy.

## Các bước
| GĐ | Làm | File | Chờ |
|---|---|---|---|
| 1. Bộ chấm + quy tắc (1 PR) | `cham_video.py`: nhóm nền và nhóm hồn tính riêng (mỗi nhóm ≥ 4, không mục nào < 3), hài chỉ báo, cờ trượt khi ≥ 2/3 lần nêu. Hình thêm «nhân vật», «khoảng nghỉ» và cờ: `doc_hinh` tự đọc phần mới, phần cũ vẫn qua `clean_view`, giữ nguyên 5 điểm số trần. Hết lượt Gemini: đặt cờ dừng, lượt chưa chạy thì bỏ, in nguyên câu báo giờ mở lại. `cham_hinh.txt` bỏ câu cấm gợi ý tiếng động | `scripts/cham_video.py`, `scripts/prompts/cham_loi.txt`, `cham_hinh.txt`, `tests/test_cham_video.py`, `tests/mau_cham/{sen,vo_duyen}.txt`; `docs/{PRODUCT,DECISIONS,KIEM_TIEN,ideas}.md`, `docs/plans/README.md`, `AGENTS.md`, spec | – |
| 2. Lời tập đầu | «Cái áo mặc trái»: viết 3 bản, mở nguồn gốc kiểm số, chữa chỗ hụt «ý riêng», chấm bằng bộ mới (tối đa 3 vòng). **Bạn đọc 3 bản khoảng 5 phút, đánh dấu chỗ cười, chỗ chạm, góp 1 câu chuyện ngượng có thật** | `workspace_data/outputs/tap_ao_trai/` | chấm: 1 |
| 3. Hình và tiếng | Dùng lại máy quay, đám đông, cách xuất của bản sinh nhật. Nhân vật áo vàng có mắt, miệng, đỏ mặt, nhìn trộm; phụ đề bản dọc; bỏ sọc chéo; tiếng động tự tạo bằng FFmpeg; nghỉ trước câu bất ngờ. Đọc giọng khoảng 270đ | cùng thư mục + 1 dự án mới trong `workspace_data/motion/` | 2 |
| 4. Tự chê | Dùng lại script 8 vai đã có (không đưa vào app): AI chỉ **tìm chỗ sửa**, không cho điểm; Claude kiểm từng điều trên khung hình thật rồi mới sửa. Dừng khi hết điều nặng, tối đa 3 bản. Hết 3 bản mà chưa đạt: đưa bạn bản cao nhất kèm chỗ hụt, bạn chọn đăng hay đổi sang tập khác | cùng thư mục | 1, 3 |
| 5. Đăng, ghi sổ | **Bạn cho sao và tự đăng**; ghi % xem, % thời lượng, chia sẻ. Đủ 5 video thì so với điểm AI, mục nào không khớp người thật thì bỏ | mới `docs/SO_VIDEO.md` | 4 |

**Quy tắc xin sửa:** (1) cổng 4 sao theo 2 nhóm + cờ; (2) trần «video 2 vòng» → tối đa 3 bản; (3) riêng tập này Claude được bấm 🔊 tối đa 2 lần, tổng ≤ 600đ, xem giá trên nút trước; (4) vẽ nhân vật 2D ngay ở video mẫu ngoài app, trong app vẫn chờ như đã chốt.
KHÔNG làm: công cụ chê hay so mù mới, sửa app (BUOI_THU còn hơn 5 mục chưa thử), nhạc nền, bịa chuyện đời người dùng, nâng cấp tiếp bài sinh nhật, đăng 2 bản gần giống nhau.
Hoàn tác: GĐ1 là 1 PR riêng, gỡ bằng `git revert`; bản video cũ giữ nguyên.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`. Test bằng AI giả: nền 5 mà hồn 2 → CHƯA ĐẠT; cờ 1/3 lần không trượt, 2/3 lần trượt; cờ loại lạ; hài 1 vẫn ĐẠT; hết lượt giữa chừng (câu báo lỗi thật của `agy`) → bỏ lượt chưa chạy, mã thoát 2; JSON hình thiếu phần mới → không ĐẠT, không văng lỗi.
- Chạy thật: 3 bài dở đều trượt vì cờ; bài sinh nhật trượt ở nhóm hồn. Video: `ffprobe` ra 1920×1080 và 1080×1920, dài > 60 giây, số khung = giây × 30 (lệch ≤ 2), tiếng và hình lệch < 0,1 giây; `cham_video.py video` → ĐẠT.
Gemini phản biện: nhận 5/5. Bỏ công cụ `che_video.py` và so mù; tự đọc phần chấm mới, không để `clean_view` loại mất; hết lượt thì chỉ hủy được lượt chưa chạy; sửa cột Chờ và File; ghi ngoại lệ nhân vật 2D, ngưỡng đo và đường rẽ. Giữ vòng chê vì người dùng yêu cầu và lần trước nó tìm ra sọc chéo, thiếu tiếng động; nhưng chỉ để tìm chỗ sửa.
Lượt soát sau Gemini: đã mở `motion_review.py:98`, `review_text.py:163`, dòng «Tra ngoài» của kế hoạch cổng 4 sao: 3 ý đầu đúng.
Qua các lượt soát: đã đổi từ «1 điểm trung bình» sang 2 nhóm tính riêng, bỏ chấm giọng, bỏ World Cup, bỏ 1 công cụ mới, thêm đăng sớm.
