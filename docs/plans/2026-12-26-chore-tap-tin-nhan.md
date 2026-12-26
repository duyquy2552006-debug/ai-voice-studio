# Tập «Tin nhắn gõ rồi xóa»: hai AI cùng làm lời, nghe thử trước khi vẽ
Trạng thái: Nháp · Người làm: Claude
Nhánh: chore/tap-tin-nhan · PR: — · Tạo: 2026-12-26 · Cập nhật: 2026-12-26

## Nhật ký
- 2026-12-26: người dùng bỏ giới hạn giây, muốn tập này hay hết mức; đã gộp 2 lời ngắn thành 1 lời dài, chưa đọc giọng · Bước tiếp: người dùng gật lời và tiền đọc giọng.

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

## Các bước
- [ ] 1. `soat.py`: `DAI = (61, 180)`, sửa câu báo lỗi nếu có ghi số; `test_soat_tap.py`: 60,4 và 181 giây bị bắt, 61, 90 và 180 giây im. Người dùng đọc `loi_chot.txt`, sửa chữ nào không giống miệng mình, thêm 1 chi tiết thật nếu có. Lời hiện tại đã ĐẠT. Có đổi thì chấm lại; tôi phải viết lại câu nào thì người dùng gật lại câu đó rồi mới sang bước 2.
- [ ] 2. Đọc giọng 1 lần, `tieng.py`, `soat.py --chi-tieng`. Quãng nghỉ đặt theo nhịp chuyện, không ép cho ngắn.
- [ ] 3. Gemini nghe 4 lượt bằng `nghe_yeu.py` đã chạy thử (`tron.wav` → MP3, gọi `motion_review._ask` có rào, trả JSON), nêu 3 đoạn yếu nhất. Trùng đoạn = cùng câu; dưới 3 lượt trả lời được thì chạy lại. Chỉ xét sửa chỗ ≥ 3/4 lượt nêu; sửa quãng nghỉ trước, sửa lời sau, đọc lại riêng câu đổi. Tối đa 2 vòng, vòng 2 chỉ khi vòng 1 còn chỗ ≥ 3/4 lượt nêu. Người dùng nghe tiếng 1 lần, gật là **khóa lời**.
- [ ] 4. Kho vẽ: thêm `scripts/tap/kho.js` (nạp sau `ve.js`), cất điện thoại, khung chat, ba dấu chấm, chia đôi màn hình, phòng ngủ đêm, và chuyển xe buýt, mèo, vali từ tập «Vẫy nhầm»; làm 1 tờ ảnh cả kho cho người dùng xem; đếm món dùng lại và món vẽ mới. Vẽ cảnh (gồm 2 dòng nghiên cứu ở bước 5): hai căn phòng, hai đầu điện thoại, đổi hình mỗi 2–3 giây ở đoạn kể; máy soát sạch, `xuat.py`, `cham_video.py video`. Từ đây chỉ sửa hình, nghỉ, tiếng động.
- [ ] 5. Nghiên cứu lên hình 2 dòng ngắn, hiện ≥ 4 giây: «Thử ở nước ngoài, gần 6.000 người» / «người nhận vui hơn người gửi đoán»; soạn mô tả video có nguồn đầy đủ và dòng nhãn AI.
- [ ] 6. Spec `kenh_cam_xuc.md`: cách làm này; «lời đọc phải nói ra» nới thành «lời đọc hoặc chữ trên hình». DECISIONS 1 dòng. Tạo `docs/SO_VIDEO.md` (tập, ai viết, phút làm, số lần xuất, ⭐ Hình/Giọng, điểm AI, % xem so với vuốt, % thời lượng, chia sẻ, theo dõi mới).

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
Qua các lượt soát: đã đổi từ «video nháp + sửa code» sang «nghe tiếng»; bỏ câu kể nghiên cứu khỏi lời.
