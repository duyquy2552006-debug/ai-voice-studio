# Tập «Tin nhắn gõ rồi xóa»: hai AI cùng làm lời, nghe thử trước khi vẽ
Trạng thái: Nháp · Người làm: Claude
Nhánh: chore/tap-tin-nhan · PR: — · Tạo: 2026-12-26 · Cập nhật: 2026-12-26

## Nhật ký
- 2026-12-26: người dùng bỏ giới hạn giây, muốn tập này hay hết mức; đã gộp 2 lời ngắn thành 1 lời dài, chưa đọc giọng · Bước tiếp: người dùng gật lời và tiền đọc giọng.
- 2026-12-26: gộp kế hoạch chấm vào đây, xếp hạng xong 4 chỗ, thay 3 câu · Bước tiếp: người dùng gật `loi_chot2.txt`; Gemini có lại hạn mức thì chấm cả bài.

## Bối cảnh
Người dùng hỏi: Gemini viết, Claude soát, làm video, Gemini chê, Claude chốt lời rồi ra video cuối có hay hơn không. Giữ ý đó, chỉ đổi chỗ chê: chê lúc mới có **tiếng**, vì vẽ cảnh tốn công nhất và đổi lời sau khi vẽ là vẽ lại.
**Đã thử thật (0đ):** Gemini viết 2 bài, Claude viết 1 bài, Claude sửa thành 2 lời cuối, Gemini phiên mới soát từng câu. Hai lời có mượn ý nhau và đều qua tay Claude nên chọn mù 1 lần chỉ là gợi ý.
**Chỗ kẹt đo được:** 4/4 lượt soát từng câu của lời có kể nghiên cứu đều chê câu nghiên cứu. Kể chuyện thay vào đó thì hết bị chê chỗ này.
**Nghe thử có ích không:** cho Gemini nghe tiếng bản cũ «Vẫy nhầm», 4/4 lượt chỉ trúng đoạn thí nghiệm giây 18–22 và câu giảng «Đội nguyên con vịt…», 3/4 lượt chỉ câu đệm «Mắt bạn tinh thật» (2 trong 3 chỗ đã có trong sổ lỗi). Câu hỏi bắt nêu đủ 3 đoạn nên bài hay cũng bị nêu: chỉ dùng để xem lại, không để đậu hay trượt.

**Bỏ trần 80 giây (người dùng, 26/12/2026):** 80 là số tự đặt, không phải luật nền tảng. Giữ sàn 61 giây; trần mới 180 giây vì quá 3 phút YouTube không xếp vào Shorts. Dài ra chỉ khi có thêm chuyện: bản dài đầu lặp trò «gõ rồi xóa» lần thứ 4 là bị chê ngay.

Thước đo (docs/PRODUCT.md): ⭐ Giọng và nhịp, phút làm 1 video · Loại: ngắn, dọc
Tra ngoài: Shorts dài tối đa 3 phút (https://support.google.com/youtube/answer/15424877) · nghiên cứu: người nhận vui hơn người gửi đoán, 13 thí nghiệm, gần 6.000 người (https://business.ku.edu/people-underestimate-surprising-impact-reaching-out-study-finds, https://www.apa.org/news/press/releases/2022/07/friends-enjoy-being-reached) · AI hay thiên vị bài của chính nó (https://arxiv.org/abs/2404.13076) nên người dùng chọn mù · phim hoạt hình dựng nháp để sửa nhịp trước khi vẽ (https://blog.frame.io/2019/07/15/animation-editing/)
Kiếm tiền: 1) khác tập trước: chuyện 2 đầu màn hình, không diễn lại thí nghiệm 2) lời viết riêng, giọng của người dùng; xin thêm 1 câu chuyện thật nếu có, không bịa 3) hình vẽ chuyển động theo từng câu 4) nhân vật vẽ; giọng máy phải bật nhãn AI ở TikTok, Facebook và ghi ở mô tả theo luật Việt Nam 5) làm bản dọc; bản ngang chờ gom 4–5 tập

## Các hướng (Claude + Gemini nghĩ riêng)
| Hướng | Được gì | Giá phải trả | Chọn |
|---|---|---|---|
| Khóa lời rồi vẽ luôn (Gemini khuyên), KHÔNG CODE | nhanh nhất | không bắt được chỗ chững chỉ lộ khi nghe | dự phòng |
| Chọn mù 2 lời ngắn (cả hai phía nêu), KHÔNG CODE | bớt thiên vị AI tự khen | mỗi lời chỉ kể được nửa chuyện | đổi: gộp thành 1 lời dài |
| Nghe thử tiếng rồi mới vẽ (Gemini phản biện), KHÔNG CODE | sửa lời, nhịp khi còn rẻ | thêm 1 lượt nghe khoảng 1 phút | có |
| Video nháp hình đứng (Claude) | thấy cả hình | sửa `xuat.py`, vẽ 2 lần, hình đứng gây chê nhầm | bỏ |
| Làm video đẹp rồi mới chê, sửa lời | thấy đúng bản cuối | đổi lời là vẽ lại | bỏ |

## Phạm vi
- Làm: 1 tập dọc, dài theo chuyện (61–180 giây); nới luật `dai` của máy soát; ghi cách làm vào spec. KHÔNG làm: nút mới trong app, bản ngang, tự đăng.

## Các bước (gộp cả kế hoạch chấm đáng tin; làm nối tiếp, 1 người làm)
- [x] 0. Xếp hạng 5 cách viết cho 4 chỗ (`xep.py`, 0đ, 11/12 lượt chạy được, cả 11 lượt bẫy ≤ 3 điểm): thay 3 chỗ hơn câu cũ ≥ 2 điểm (đếm tiền 7,0 → 9,2 · nó gõ lại 6,2 → 8,8 · câu cuối 7,2 → 9,2), giữ câu mở đầu (9,0, câu hơn nhất 9,2). Tra mạng: đùa «mượn tiền / mời cưới» đã quen (https://vnexpress.net/moi-cuoi-kieu-tan-thu-4199778.html); phần mới là cú lật: bên kia đếm sẵn tiền cho mượn.
- [ ] 1. Người dùng đọc `loi_chot2.txt`, sửa chữ không giống miệng mình, thêm 1 chi tiết thật nếu có. Hết chờ hạn mức thì `cham_video.py loi` cả bài phải ĐẠT; tôi phải viết lại câu nào thì người dùng gật lại câu đó. **Chưa đủ 2 điều này thì chưa đọc giọng.**
- [ ] 2. `soat.py`: `DAI = (61, 180)`; `test_soat_tap.py`: 60,4 và 181 giây bị bắt, 61, 90 và 180 giây im.
- [ ] 3. Đọc giọng 1 lần, `tieng.py`, `soat.py --chi-tieng`. Quãng nghỉ đặt theo nhịp chuyện.
- [ ] 4. Gemini nghe 4 lượt bằng `nghe_yeu.py` (đã chạy thử), nêu 3 đoạn yếu nhất. Trùng đoạn = cùng câu; chỉ xét chỗ ≥ 3/4 lượt nêu; sửa quãng nghỉ trước, sửa lời sau, đọc lại riêng câu đổi. Tối đa 2 vòng. Người dùng nghe 1 lần, gật là **khóa lời**.
- [ ] 5. Kho vẽ `scripts/tap/kho.js` (nạp sau `ve.js`): dùng lại người, giường, phòng ngủ, bong bóng thoại; vẽ mới điện thoại, khung chat, ba dấu chấm, chia đôi màn hình, đêm, tiền, heo đất; chuyển vào kho xe buýt, mèo, vali của «Vẫy nhầm» (tập cũ giữ bản của nó, không sửa). Test: mọi món vẽ được, không lỗi. 1 tờ ảnh cả kho cho người dùng xem.
- [ ] 6. Vẽ cảnh: hai căn phòng, đổi hình mỗi 2–3 giây ở đoạn kể; 2 dòng nghiên cứu ngắn, hiện ≥ 4 giây: «Thử ở nước ngoài, gần 6.000 người» / «người nhận vui hơn người gửi đoán». Máy soát sạch, `xuat.py`, `cham_video.py video`. Từ đây không đổi lời.
- [ ] 7. Mô tả video có nguồn và dòng nhãn AI. Spec `kenh_cam_xuc.md` (mục 2, 3, 4), DECISIONS, `docs/ideas.md` (che câu chốt; lệnh `xep_hang.py`), tạo `docs/SO_VIDEO.md` (tập, ai viết, phút làm, số lần xuất, món vẽ mới / dùng lại, ⭐ Hình/Giọng, điểm AI, % xem so với vuốt, % thời lượng, chia sẻ, theo dõi mới).

**Giữ hay bỏ sau tập này:** nghe thử bắt được ≥ 1 chỗ người dùng cũng thấy dở, và không phải đổi lời sau khi vẽ → giữ, đưa câu hỏi vào `cham_video.py`. Không thì bỏ.
**Cần xin phép:** đọc giọng tối đa 1.000đ cho cả tập (cả bài khoảng 300đ + đọc lại vài câu).
**Hoàn tác:** dữ liệu nằm riêng ở `workspace_data/tap/tin-nhan/`; tài liệu thì hoàn lại commit.

## File ảnh hưởng
`scripts/tap/soat.py`, `scripts/tap/kho.js`, `scripts/tap/video.html`, `tests/test_soat_tap.py`, `tests/test_tap.py`, `docs/specs/kenh_cam_xuc.md` (mục 2, câu dưới bảng mục 3, hàng `dai` ở sổ lỗi), `docs/DECISIONS.md`, `docs/SO_VIDEO.md`, `docs/plans/README.md`
## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` · máy soát tập → SẠCH · `cham_video.py video` → ĐẠT · người dùng cho ≥ 4 sao

Gemini phản biện (5 ý): nhận 4: bỏ video nháp và cờ `--nhap`, nghe tiếng thay cho xem hình · bắt lời ĐẠT trước khi đọc, xin chi tiết thật · chữ nghiên cứu tách 2 dòng, ghi việc nới quy ước · thêm thước đo và ngưỡng giữ/bỏ. Nhận một nửa 1 ý: không cần `shrink` vì chỉ gửi MP3.
Lượt soát sau Gemini: chạy thử câu hỏi nghe trên bản cũ trước khi đưa vào kế hoạch; tính lại độ dài (226 tiếng = 69 giây) 2 lời ngắn đều ĐẠT; sau khi bỏ giới hạn giây thì gộp thành 1 lời dài.
Gemini phản biện lần 2 (sau khi bỏ giới hạn giây): nhận 5/5: gật lại câu bị viết lại · chốt cách đếm trùng · nhãn AI Việt Nam · vẽ dòng nghiên cứu trước khi soát · đủ cột sổ video.
Lượt gộp 2 kế hoạch: tự soát (thứ tự, cổng trước khi tốn tiền, không sửa tập cũ); Gemini phản biện lần 3: không chạy được (hết hạn mức gói Pro).
Qua các lượt soát: đã đổi từ «video nháp + sửa code» sang «nghe tiếng»; bỏ câu kể nghiên cứu khỏi lời.
