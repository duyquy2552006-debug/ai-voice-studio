# Tập «Tin nhắn»: phim 3D đầu tiên của Ngơ, kết đám cưới
Trạng thái: Hoãn · Người làm: Claude
Nhánh: chore/tap-tin-nhan-nhap · PR: — · Tạo: 2026-12-26 · Cập nhật: 2026-12-26

## Nhật ký
- 2026-12-26: bản kế hoạch đầu (2D, lời «Tao bao. Tối đa hai trăm.») bỏ vì đổi hướng; xem lại ở commit f7b62e7.
- 2026-12-26: có bộ ba 3D bản 1 và lời `loi_cuoi3.txt`; người dùng thấy lời ổn nhưng **chưa xúc động** · Bước tiếp: người dùng duyệt kế hoạch này và tiền đọc giọng.
- 2026-12-26: **người dùng duyệt kế hoạch và tối đa 1.000đ đọc giọng, chỉ tiêu sau khi gật bản lời cuối.** Bước 2 xong: `tap.json` có mục `vai` (giọng Cục Lo cao, nhanh từ giọng gốc), video dài tới 180 giây. Bước 1: thêm nhịp «ớt cay» ở quán phở, mở ra ở cú lật; đoán kết: đám cưới 0/20 lượt (trước là ý phụ 3/5), nhưng «ớt cay là giấu nước mắt» bị đoán gần hết. `cham_video.py loi`: nền 4,5, hồn 5, vẫn **CHƯA ĐẠT** vì 2 câu bị chê; đã hết 3 vòng, AI chê qua chê lại nên dừng · Bước tiếp: người dùng đọc `tin-nhan/loi_chot4.txt`, quyết giữ hay bỏ câu cuối của Cục Lo; gật rồi mới đọc giọng.
- 2026-12-26: người dùng gật lời, bỏ câu cuối của Cục Lo, cho đọc giọng một lần (nút ghi khoảng 370đ). Tiếng 107,5 giây, `soat.py --chi-tieng` SẠCH; câu «Ê.» bị nghe thành «ờ» nên mượn chữ «Ê» ở câu sau (0đ). Có nháp cảm xúc `tin-nhan/nhap/nhap_1.mp4`: 25 hình đứng Blender, đứa bạn và bối cảnh là hình tạm. Mẹo: ffmpeg 9.1 treo khi nén aac một kênh ở 192k, dùng 128k · Bước tiếp: người dùng xem nháp 1 lần, nói có thấy gì không; gật thì mở bước 5 kho 3D.
- 2026-12-26: người dùng chê giọng nháp «đờ», cho đọc lại cả bài 1 lần (nút ghi 370đ; tổng khoảng 740đ trong trần 1.000đ). Đọc theo cách của app ghép video: 12 lượt theo mạch chuyện, đoạn hài dặn 1 dòng, dữ liệu ở `workspace_data/tap/tin-nhan-2/`, soát tiếng SẠCH. Đo: đoạn hài cao và linh hoạt hơn, phòng người bạn trầm hơn, nhưng 2 câu cuối vẫn vội (4,9 tiếng/giây) nên có thêm bản chỉnh chậm, trầm (0đ) · Bước tiếp: người dùng nghe mù `nghe_so.mp4` (đáp án ở `dap_an.txt`); bản mới thắng thì ghép lại nháp và lên kế hoạch đưa cách đọc này vào app.
- 2026-12-26: người dùng thấy giọng mới giống người bình thường, muốn xem thử kiểu «nhanh rồi phanh lại» (0đ). `workspace_data/tap/tin-nhan-3/`: nửa đầu đẩy lên khoảng 4–4,7 tiếng/giây, nửa sau giữ nguyên, 2 câu cuối chậm và trầm; 92,9 giây, soát tiếng SẠCH. Đẩy nhanh 1,25–1,28 lần thì 2 câu bị AI nghe sai chữ (hạ còn 1,1–1,14 là sạch), các câu khác vẫn rõ · Bước tiếp: người dùng xem `nhap/doan_thu.mp4`; ưng thì lấy `nhap/nhap_1.mp4` làm nháp chính, hỏi có tự thu 2 câu cuối không.
- 2026-12-26: người dùng bác bản nhanh: vội, khó theo kịp chuyện; dặn luôn gửi video trọn bài. Bản mới `workspace_data/tap/tin-nhan-4/nhap/nhap_1.mp4` (112,2 giây): không tăng tốc câu người kể nào, câu vội hãm về khoảng 3,6 tiếng/giây, nghỉ thêm khi chuyển cảnh, hình cũ giữ nguyên, soát tiếng SẠCH · Bước tiếp: người dùng xem trọn bài, chọn giọng 2 câu cuối.
- 2026-12-26: người dùng xem trọn bài `tin-nhan-4`: «Hay nghe, bạn mới này ok đó, ổn đó.» **Nháp chính từ nay là `workspace_data/tap/tin-nhan-4/`** (giọng, quãng nghỉ, hình đứng); ba bản trước chỉ giữ để so. Cách đọc này đưa vào app ở [2026-12-26-fix-giong-khong-voi.md](2026-12-26-fix-giong-khong-voi.md) · Bước tiếp: 20 giây phim thật có cử động (bước 5 của [2026-12-26-feat-kho-3d.md](2026-12-26-feat-kho-3d.md)).
- 2026-12-26: **người dùng duyệt làm liền tới bản nháp trọn phim** (`workspace_data/tap/tin-nhan-phim/`): phòng tối có đèn ngủ nhỏ, điện thoại hắt sáng lên người · hành động nối liền (tắt đèn → úp máy → nằm → trùm mền → máy rung), chỉ cắt khi đổi chỗ, đổi ngày, Cục Lo la · vẽ 15 hình/giây, cảnh la 30 · dùng lại 4 nơi của nháp hình đứng · 2 agent làm quán phở và phòng bạn + tiệc cưới · người dùng xem **bản nháp trọn phim** rồi mới vẽ thật một lần. Phòng ngủ 14 cảnh đã xong · Bước tiếp: ghép nháp, Claude + Gemini chê, sửa, gửi người dùng.
- 2026-12-26 (bàn giao, người dùng đổi tài khoản): phòng ngủ xong (`canh_ngu.json`, `canh_dem.json`), giọng, tiếng nền, `canh.js` xong. Hai agent đã làm xong (ảnh soi đẹp, kho đã lưu) `mon/quan_pho.py` + `canh_pho.json` và `mon/phong_ban.py`, `mon/tiec_cuoi.py` + `canh_ban.json`, theo phiếu `workspace_data/tap/tin-nhan-phim/PHAN_VIEC.md`; phiên tắt thì xem file nào có rồi làm tiếp theo phiếu · Bước tiếp: `soi_phim.py tin-nhan-phim 4 --tep=pho|ban` xem hai phần đó → `kiem_kho.py` SẠCH → `lam.py canh` gộp → `blender.py tin-nhan-phim --nhap` → `soat.py`, `xuat.py --nhap` → Claude + `cham_video.py video` chê, sửa → gửi người dùng bản nháp trọn phim → gật mới vẽ thật. PR #57 còn mở, chưa `/code-review`.
- 2026-12-26 (tối): bản nháp trọn phim 113 giây, máy soát SẠCH, Gemini ĐẠT (Nền 4,4, Hồn 5), đã gửi người dùng kèm bảng lời chê. Người dùng chốt giữ kiểu 3D ban đầu. Sửa 5 lỗi agent soát ra (kho đổi giữa chừng). · Bước tiếp: người dùng gật bản nháp (và cho tên kênh nếu muốn) → tắt app nặng → `blender.py tin-nhan-phim` → `xuat.py tin-nhan-phim` → gửi bản cuối → `pr.py xong 57`.
- 2026-12-26 (tối, sau khi gửi nháp): 2 người xem thật 17–18 tuổi đều KHÔNG HIỂU («nói nhảm khó hiểu», «tự nhiên chuyển cảnh đám cưới sai sai»), dù Gemini chấm Hồn 5/5. Dừng vẽ bản thật. Bốn chỗ gãy: Cục Lo không được giới thiệu · «có một đứa» giấu tên nên không biết là thằng bạn · «đâu có bỏ ớt» phải nhớ một câu cách 45 giây · đám cưới tới không báo trước. · Bước tiếp: người dùng gật lời mới (nói thẳng, không giấu) → 2 người CHƯA xem đọc và kể lại đúng → xin phép tiền giọng → sửa cảnh, dùng lại 4 bối cảnh.
- 2026-12-26 (khuya): viết lại lời 5 bản, bản chốt `workspace_data/tap/tin-nhan/loi_v5/chot.txt`: người bạn (chú rể) kể ngôi «tui», kể xuôi, không quay ngược. · Bước tiếp: người dùng gật lời → 2 người thật chưa xem kể lại đúng → xin phép tiền giọng → đổi thứ tự cảnh, thêm Cục Lo thứ hai, sửa khung chat.
- 2026-12-26 (khuya, phim thử bản mới): tập `tin-nhan-ban` đã đọc giọng (≈ 360đ), dựng nháp trọn phim 107 giây, Gemini 2 vòng ĐẠT (nền 4,4, hồn 4,5), đã gửi người dùng. Kho thêm phòng người bạn nhìn từ trước, sân trường, Cục Lo thứ hai, ngồi cạnh nhau ở quán phở. Sửa sẵn cho bản thật, chưa vẽ lại: thiệp giơ cao khỏi phụ đề, chữ mở phim giữ lâu hơn, im thêm nửa giây trước câu chốt. · Bước tiếp: người dùng ưng → 2 người CHƯA xem kể lại đúng chuyện → chạy lại `tieng.py`, `tieng_nen.py moi`, vẽ thật → soát sạch → gộp.
- 2026-12-27 (phim thử lời mới): người dùng chê bản trước «chưa chạm cảm xúc và bất ngờ» → viết lại 9 bản, cho người lạ đọc so mù; lật: người chê bạn nhát còn nhát hơn, hai đứa xóa cùng một câu. Đọc giọng thêm ~200đ. Kho thêm thiệp nhàu, động tác vuốt thiệp, phòng bạn chưa lộ chuyện cưới, tô ăn chung. Tập `tin-nhan-lat`, 116 giây; Gemini chấm nháp ĐẠT (nền 4,8, hồn 5). Còn: Cục Lo len đỏ bị cắt mép và chữ «Thành Hôn» bị cắt ở giây 111. Bước tiếp: người dùng xem và cho sao → sửa 2 chỗ đó → 2 người CHƯA xem kể lại đúng chuyện → vẽ thật → soát sạch → gộp.
- 2026-12-27: người dùng xem bản có cú lật: «bình thường quá, coi xíu là thoát», chê Cục Lo. Bỏ chuyện này · Bước tiếp: [2026-12-27-chore-giu-chan-nguoi-xem.md](2026-12-27-chore-giu-chan-nguoi-xem.md).

## Bối cảnh
Mục tiêu: ra 1 video đăng được, người dùng cho ≥ 4 sao và **thấy gì đó** ở đoạn cuối. Rủi ro lớn nhất là dựng xong 3D mới biết chuyện không chạm, nên phải cảm được ở bản nháp rẻ trước.
**Đã đổi so với bản đầu:** 2D → 3D cộng nét truyện tranh · người áo vàng → bộ ba có dấu riêng · lời lộ kết ngay câu đầu → giấu, lật ở đám cưới · chấm điểm lời → thêm phép thử «cho AI đoán kết».
**Số đo:** kết cũ bị đoán 5/5; bản mới: «bên kia cũng ngại» 5/5, thiệp cưới là ý đoán phụ 3/5, người kể là chú rể 0/5 (đo ở `loi_cuoi2.txt`, bản 3 chưa đo). Gemini đọc 3 lượt: cười 7, xúc động 8, bất ngờ 6,5–7. 3D xuất khoảng 86 ms/khung khi Edge được dùng chip đồ họa. `rubberband` của ffmpeg chỉnh được giọng cũ thành giọng Cục Lo (0đ).

Thước đo (docs/PRODUCT.md): ⭐ Hình, ⭐ Giọng, số chỗ cười, phút làm · Loại: ngắn, dọc, 61–180 giây
Tra ngoài: Shorts tối đa 3 phút (https://support.google.com/youtube/answer/15424877) · làm phim hoạt hình thì dựng nháp có tiếng để sửa nhịp trước (https://blog.frame.io/2019/07/15/animation-editing/) · hình có AI giúp cần phần người làm quyết định, giữ hồ sơ (https://baochinhphu.vn/dieu-kien-de-tac-pham-do-ai-ho-tro-tao-ra-duoc-phap-luat-bao-ho-quyen-tac-gia-102260415163902936.htm)
Kiếm tiền: 1) có, chuyện và cú lật riêng, chỉ dùng chung nhân vật 2) lời viết riêng, giọng và tật thật của người dùng 3) nhân vật diễn theo từng câu 4) nhân vật đồ chơi, không giống người thật; giọng máy vẫn bật nhãn AI 5) bản dọc trước, khung 3D xoay sang ngang được

## Các hướng
| Hướng | Được gì | Giá phải trả | Chọn |
|---|---|---|---|
| Dựng 3D luôn theo lời hiện tại | nhanh ra hình | lời không chạm thì bỏ hết phần dựng | không |
| Nháp có giọng thật + hình đứng, gật rồi mới dựng | biết sớm chuyện có chạm không | khoảng 350đ, thêm 1 lượt xem | **có** |
| Chỉ nghe tiếng, KHÔNG CODE | rẻ nhất | cú lật nằm ở hình đám cưới, nghe không thì thiếu | dự phòng |

## Phạm vi
- Làm: 1 tập dọc; xưởng 3D đủ cho tập này. KHÔNG làm: nút mới trong app, bản ngang, cảnh không dùng tới, tự đăng, đụng `dsp.py`.

## Phiếu kịch bản
Tưởng: Ngơ làm phiền bạn vì chuyện không đâu · Thật ra: bạn nó đang ôm tấm thiệp ghi tên Ngơ mà không dám gửi, ba dấu chấm làm nó đổi ý · Đẹp hơn: hai mươi phút Ngơ xấu hổ nhất là lúc bạn nó cần nó nhất · Hai việc rời nhau: câu đùa «thiệp cưới» và đám cưới · Lặp lại lần hai thấy: người kể biết hết vì Ngơ đã khai ở quán phở.
**Dùng lại:** Ngơ, Cục Lo, bong bóng, khung chat, tiếng động, máy soát. **Làm mới:** chú rể, 4 bối cảnh, các động tác.

## Các bước (nối tiếp; 🧑 = chờ người dùng)
**Đợt A: chuyện có chạm không (rẻ)**
- [x] 1. 🧑 **Khóa lời.** (`cham_video.py loi` chưa ĐẠT sau 3 vòng; người dùng gật lời.) Người dùng nêu câu không giống miệng mình. Thử thêm một nhịp ở quán phở: bạn nghe Ngơ khai thì khựng lại, không lộ thiệp. Đo đoán kết 5 lượt; «trúng» = ý đoán chính nói ra đám cưới hoặc người kể là chú rể; ≥ 2/5 thì viết lại. `cham_video.py loi` phải ĐẠT. Tối đa 3 vòng.
- [x] 2. **Tiếng.** `tap.json` thêm mục `vai` (khóa câu → cao, nhanh; bỏ trống = như cũ) trong `chung.py`, `tieng.py`: chỉnh sau `bo_cum`, co mốc từng chữ theo độ dài mới, `rubberband` với `transients=crisp`, thiếu thì báo rõ. `soat.py`: `DAI = (61, 180)`. Test: mốc chữ khớp sau khi chỉnh, tập cũ không đổi, 60,4 và 181 giây bị bắt, 61, 90, 180 im.
- [x] 3. **Đọc giọng** 1 lần (khoảng 350đ) → `tieng.py` → `soat.py --chi-tieng` sạch.
- [x] 4. 🧑 **Nháp cảm xúc** (người dùng khen bản `tin-nhan-4`)**:** giọng thật + khoảng 12 hình đứng + tiếng động, nhạc + quãng im ở 3 chỗ (trước cú lật, sau «Đứa đó là tui», trước câu cuối của Cục Lo), ghép bằng ffmpeg, không thêm code vào bộ. Người dùng xem 1 lần, không giải thích trước. Không thấy gì → sửa chuyện, đọc lại riêng câu đổi; quá 2 vòng thì **đổi chuyện khác, không dựng 3D**.
**Đợt B: dựng phim (chỉ mở khi bước 4 gật; PR riêng).** Bước 5–7 làm theo [2026-12-26-feat-kho-3d.md](2026-12-26-feat-kho-3d.md) nếu kế hoạch đó được duyệt; bước 5–7 dưới đây chỉ dùng khi Blender không đạt.
- [ ] 5. 🧑 **Khóa hình:** tra trùng tên và hình; Cục Lo ngồi hẳn lên vai, tay có ngón, thử quay nghiêng; thêm chú rể. Tối đa 2 vòng. Mỗi bản giữ hình, câu lệnh, ý sửa của người dùng theo ngày.
- [ ] 6. **Xưởng 3D** `scripts/tap/ba_d.js` (WebGL thuần, không thư viện; ≤ 400 dòng, vượt thì tách `ba_d_nguoi.js`) từ `phac/bo_ba_3d.js`: tư thế, mắt, miệng, góc máy đổi theo giây; vẽ vào canvas chung nên giữ được mờ cảnh và phụ đề. `Edge(gpu=False)` mặc định như cũ; tập 3D bật bằng `"ba_d": true` trong `tap.json`, thiếu file thì coi là 2D. Trình duyệt báo đang vẽ bằng CPU → dừng với 1 câu dễ hiểu. Test: tập 2D cũ y nguyên, cờ `gpu`, câu báo lỗi; CI không cần chip đồ họa.
- [ ] 7. **4 bối cảnh:** phòng ngủ Ngơ · quán phở · phòng bên kia (giấu mặt) · đám cưới. **Diễn:** gõ và xóa, gãi đầu, cười trừ, trùm mền, sặc nước lèo; Cục Lo xù dần; máy lùi ra ở cú lật. Lúc hiện chữ chat, nhân vật vẫn cử động. Soi tờ ảnh từng cảnh trước khi nối.
- [ ] 8. Chữ biển hiệu khai trong `soat.js`. Máy soát SẠCH → `xuat.py` → `cham_video.py video`.
- [ ] 9. 🧑 Người dùng cho sao. ≥ 4: viết tiêu đề, mô tả (tự viết, tự dựng, giọng máy từ giọng của mình), nhãn AI theo bảng từng nơi ở `docs/KIEM_TIEN.md`; người dùng tự đăng; ghi `docs/SO_VIDEO.md`. Dưới 4: sửa đúng chỗ bị chê, tối đa 3 bản.

**Cần xin phép:** (a) đọc giọng trả phí, tối đa 1.000đ cho cả tập (b) làm xưởng 3D dù `docs/BUOI_THU.md` còn 9 mục chưa thử. **Hoàn tác:** dữ liệu ở `workspace_data/tap/tin-nhan/`; code hoàn lại commit.

## File ảnh hưởng
A: `scripts/tap/{chung,tieng,soat}.py` · B: `scripts/tap/{ba_d.js,video.html,soat.js,xuat.py,soi.py}`, `scripts/edge_cdp.py` · `tests/test_{tap,soat_tap}.py`, `docs/specs/kenh_cam_xuc.md`, `docs/{DECISIONS,SO_VIDEO}.md`
## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` · máy soát → SẠCH · người dùng ≥ 4 sao

Gemini phản biện: nhận 5/5 ý, bác một phần 2 ý: không tách thành kế hoạch thứ hai mà chia 2 đợt, 2 PR; không thêm cách chỉnh giọng dự phòng vì ffmpeg máy này có `rubberband`, thiếu thì báo.
Lượt soát sau Gemini: mốc chữ của câu Cục Lo, tập 2D cũ không có `tap.json`, trần số vòng đều đã vào bước 2, 4, 6.
Qua các lượt soát: đã đổi từ «dựng 3D rồi xem» sang «cảm được ở bản nháp rồi mới dựng».
