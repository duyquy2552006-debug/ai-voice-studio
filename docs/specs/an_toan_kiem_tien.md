# Spec: làm video kiếm tiền mà không phạm luật

Kế hoạch: docs/plans/2026-12-25-feat-an-toan-kiem-tien.md. Luật: docs/KIEM_TIEN.md. 4 PR (GĐ1, 2a, 2b, 3) + điều kiện luật cho 2 việc nối tiếp.
Thước đo: mục tiêu «không bị tắt kiếm tiền». Dùng cho cả 16:9 và 9:16.

Tra ngoài (đọc nguyên văn 25/12/2026):
- YouTube, cấm cả kênh: nhân vật AI đưa thông tin nhạy cảm (sức khỏe, pháp luật, tài chính, chính trị), khuôn hàng loạt, chỉ đọc lại chữ người khác – https://support.google.com/youtube/answer/1311392?hl=en · nhân bản giọng của chính mình không phải khai báo – https://support.google.com/youtube/answer/14328491?hl=en
- Meta: **âm thanh nghe như thật do AI tạo PHẢI khai báo**; không khai thì không được đề xuất, tái phạm bị cả tài khoản; hoạt hình không phải khai – https://transparency.meta.com/enforcement/taking-action/transparency-for-ai-generated-media/ (cập nhật 2/12/2026)
- TikTok: hình, tiếng AI trông/nghe như thật phải gắn nhãn – https://www.tiktok.com/support/faq_detail?id=7636670084747893268
- Việt Nam, Nghị định 142/2026 Điều 18 (từ 1/5/2026): âm thanh AI giả lập **giọng nói của người thật** phải gắn nhãn dễ nhận biết khi đưa ra công cộng trong hoạt động thương mại; nhãn được đặt ở mô tả, tiêu đề, trên hình hoặc giao diện nền tảng – https://lsvn.vn/thong-bao-va-gan-nhan-nhan-biet-noi-dung-do-ai-tao-ra-the-nao-a172678.html

Kiếm tiền: 1) khác nhau thật: máy so với các video trước; 2) nội dung của người dùng: nhắc khi kịch bản chỉ là bài chép; 3) hình đi theo lời: giữ cảnh báo hình đứng yên; 4) người giả như thật: chỉ vẽ hoạt hình, mặc định tắt, cảnh báo ở chủ đề nhạy cảm; 5) dùng cho cả dài và ngắn. Không tìm thấy điểm nào làm kênh dễ bị tắt hơn.

## Phạm luật ở đâu được (đã dò cả đường đi của 1 video)
| Bước | Dễ phạm gì | Hiện app có chặn? | Sẽ có |
|---|---|---|---|
| Nghĩ ý tưởng tính năng | thêm thứ bị cấm (vd người 3D) | chỉ kiểm có dòng «Kiếm tiền» | GĐ1: phải trả lời đủ 5 câu |
| Viết code, gộp | quên luật giữa chừng | không | GĐ1: bước gộp kiểm lại |
| Luật đổi | dùng luật cũ | không | GĐ1: quá 30 ngày thì báo; GĐ3: mỗi tháng đọc lại trang luật |
| Nhờ AI viết kịch bản | giọng chuyên gia khuyên tiền bạc, bịa nguồn | cấm bịa số | GĐ2: thêm luật vào prompt |
| Gõ kịch bản | chủ đề nhạy cảm + giọng máy | không | GĐ2: cảnh báo tại chỗ |
| Máy đọc giọng | quên nhãn AI ở Facebook, TikTok, luật VN | không | GĐ2: biết đoạn nào máy đọc |
| Nạp ảnh | ảnh chép trên mạng, ảnh AI như thật | không | GĐ2: 1 dòng nhắc nguồn ảnh |
| Xuất nhiều video | giống nhau hàng loạt | không | GĐ2: so với 10 video trước |
| Đăng | quên bật nhãn, quên ghi mô tả | không | GĐ2: bảng «Trước khi đăng» |

## GĐ1 – Chốt cho mọi ý tưởng và việc mới
- Làm:
  - `docs/KIEM_TIEN.md`: thêm luật Meta, luật Việt Nam, bảng chủ đề an toàn/rủi ro; sửa câu cũ còn thiếu.
  - `thieu_kiem_tien` (`scripts/hoi_gemini.py`): dòng «Kiếm tiền:» phải đủ `1)`…`5)`, hoặc «không liên quan – <lý do>». Sửa `_MAU.md`, skill theo; dòng cũ trong `docs/specs/video_kien_thuc.md` viết lại cho đạt.
  - `scripts/pr.py mo`, title `feat`: có `--ke-hoach` thì kiểm kế hoạch, không có thì kiểm mô tả PR; dùng lại đúng hàm trên, thiếu thì dừng trước khi chạy test.
  - `scripts/session_brief.py`: đọc «Tra ngày dd/mm/yyyy», quá 30 ngày hoặc không đọc được ngày thì in «LUẬT KIẾM TIỀN QUÁ HẠN, tra lại».
- Không làm: không bắt PR sửa lỗi, tài liệu, dọn code.
- PR `chore(scripts)`; sửa cả «60 ngày» thành «30 ngày» ở `docs/KIEM_TIEN.md`. Hoàn tác: gỡ PR. Thử (`test_scripts.py`): thiếu từng câu, mẫu chưa điền, «không liên quan» có/không lý do, `feat` có/không kế hoạch, `fix` không bị bắt, 30/31 ngày, ngày hỏng.

## GĐ2 – Bảng «📋 Trước khi đăng» trong app (0đ, không gửi gì ra mạng)
- Nguồn giọng, 3 loại: `motion_read.py` ghi file dấu `<lượt>.may`; `mo_take.js` gửi `nguon=mic` khi thu thật → `motion_voice.py` ghi `<lượt>.mic`; nạp file → «không rõ nguồn: nếu là giọng AI thì bật nhãn». Lượt cũ: không có `.goc.*` = máy đọc, có `.goc.*` = không rõ. Không đổi project.json.
- `routes/motion_luat.py` (mới) `GET /api/motion/projects/{id}/luat`: số giây mỗi nguồn + kịch bản, kiểu hình của 10 video xuất gần nhất ở dự án khác. Lúc xuất, `motion_export.py` ghi luôn số giây từng nguồn giọng (tính từ `req.parts`) + kiểu hình (trang gửi lên) vào `.goc.json`, nên bảng khớp đúng tiếng trong MP4 dù sau đó thu lại; video cũ thì tính từ `mark` (đoạn giọng lúc xuất), không có `mark` = không rõ nguồn; file cũ thiếu khóa hoặc hỏng thì bỏ qua video đó.
- `static/motion/mo_luat.js` (mới, hàm thuần): bảng luật {nền tảng, khi nào, nói gì, link}; `chuDe()` dò 4 nhóm từ nhạy cảm kèm số dòng; `giong()` nhắc khi trùng ≥ 50% cụm 3 chữ với 1 video, hoặc ≥ 3 video trước cùng kiểu hình và thứ tự loại cảnh giống ≥ 80% (từ 5 cảnh trở lên); `soat()` gộp thành danh sách việc phải làm. Ngưỡng là mức khởi đầu, chỉnh lại khi có ≥ 10 video thật.
- Hiện ở 2 chỗ: lúc viết (chỉ khi chủ đề nhạy cảm), và dưới nút tải sau khi xuất: mỗi nền tảng 1–3 dòng, nhắc nguồn ảnh, nhắc bản dọc dưới 1 phút không vào được quỹ TikTok. Nút «Chép mô tả»: tên video, câu «Giọng đọc trong video được tạo bằng AI từ giọng của chính tôi.» (chỉ khi có đoạn máy đọc), chỗ ghi nguồn.
- (PR 2b) `mo_ai.js`: chủ đề nhạy cảm thì kể và giải thích có nguồn, không khuyên như chuyên gia; giữ trải nghiệm của người viết; không chép nguyên câu bài nguồn.
- (PR 2b) «🔎 AI chấm»: cùng lượt gọi, thêm khóa `luat` tùy chọn, chỉ 2 câu nhìn/nghe được: có giọng khuyên như chuyên gia không, đoạn nào đứng hình. `.cham.json` cũ thiếu khóa thì không hiện mục này.
- Không làm: không chặn xuất, không tự đăng, không đóng dấu lên hình, không hứa «an toàn 100%».
- Hoàn tác: gỡ PR; file dấu thừa vô hại. Thử: bài thô (không dấu, 1 dòng dài, CRLF), «tiền sử», «tiền đề» không bị coi là tiền bạc; máy đọc / thu mic / nạp file / lẫn lộn / lượt cũ; 2 dự án y hệt và khác hẳn; `.goc.json` thiếu, hỏng; `.cham.json` cũ; `smoke_studio.py --edge` thêm bước `luat`.

## GĐ3 – Cập nhật luật mỗi tháng (0đ)
Đã đo 25/12/2026: đọc thẳng (httpx) thì Meta và TikTok ra trang rỗng dù báo 200. Mở bằng Edge ẩn, bấm mở các mục gập rồi lấy chữ: 8/8 trang. Lúc làm thật phát hiện thêm: 2 trang Facebook giấu phần giải thích và chỉ vẽ mục đang trong màn hình, nên phải cuộn hết trang (khoảng 28 giây). Không mở mục gập thì mất tới 3/4 chữ (YouTube 6.277 → 25.963 ký tự). Đọc 2 lần: 7/8 trang y hệt, 1 trang Meta lệch ở phần đầu/chân trang.
- `scripts/kiem_luat.py` (mới): danh sách 8 trang {tên, link, từ mỏ neo, mốc đầu, mốc cuối}; mở `about:blank` rồi chuyển trang bằng `Edge` của `scripts/edge_cdp.py` (hồ sơ trống, không đăng nhập), bấm mở mục gập, chỉ so chữ giữa 2 mốc. Khác bản mốc thì đọc lại, chỉ tin khi có 2 lần đọc giống hệt nhau (tối đa 4 lần), không thì `DOC_HONG`.
- 3 kết quả, không lẫn nhau: `KHONG_DOI` · `DA_DOI` (kèm dòng cũ/mới) · `DOC_HONG` (thiếu mỏ neo hoặc mốc, ngắn hơn 60% bản cũ, bị chuyển trang, không có Edge). Đọc hỏng không bao giờ thành «không đổi».
- Bản mốc ở `workspace_data/luat/` (thêm vào `.gitignore`: repo công khai, không đăng lại nguyên văn trang của người khác). Chỉ thay khi chạy `--da-cap-nhat`, nên thay đổi chưa xử lý thì báo mãi. Máy mới chưa có bản mốc → nói rõ «chưa có bản cũ để so» và đọc cả trang.
- Skill `/cap-nhat-luat`: chạy script → trang hỏng thì mở bằng cách khác, vẫn hỏng thì ghi rõ trang nào chưa kiểm → tra mạng luật MỚI ở 4 nơi → sửa `docs/KIEM_TIEN.md` + bảng luật trong `mo_luat.js` + ngày → báo bằng lời dễ hiểu: đổi gì, video đã đăng loại nào cần sửa → gộp → `--da-cap-nhat`. Không đổi gì cũng cập nhật ngày. Còn trang chưa kiểm được thì KHÔNG đổi ngày.
- Tự nhắc: quá 30 ngày thì (a) `session_brief.py` in lệnh, và `AGENTS.md` ghi: thấy dòng này thì làm `/cap-nhat-luat` trước khi nhận việc mới; (b) phòng video hiện dòng «Luật tra lần cuối ngày …, đã quá 1 tháng» ở đầu trang, không chờ xuất video.
- Một ngày duy nhất: `mo_luat.js` và `KIEM_TIEN.md` cùng ngày; mọi link trong `kiem_luat.py` phải có trong `KIEM_TIEN.md` (test kiểm; test không phụ thuộc ngày hôm nay).
- Không làm: AI không tự sửa luật khi chưa đối chiếu nguyên văn; app không tự chạy ngầm; không đăng nhập, không vượt captcha; không đặt lịch Windows.
- Hoàn tác: gỡ PR, xóa `workspace_data/luat/`. Thử (`tests/test_kiem_luat.py`, chữ giả, `Edge` giả, không mạng): đổi 1 dòng, thêm/bớt mục, chỉ đổi chân trang, trang rỗng, captcha, thiếu mốc, lệch chỉ 1 lần đọc, chưa có/hỏng bản mốc, 30/31 ngày. Chạy thật 1 lần đủ 8 trang.

## Điều kiện luật cho 2 việc nối tiếp
- 3 kiểu hình: chọn theo từng video, phải làm hình khác nhau thật (bố cục, hình vẽ), không chỉ đổi màu.
- Nhân vật 2D: mặc định tắt; chủ đề nhạy cảm → cảnh báo đỏ ngay lúc bật; không dáng bác sĩ, luật sư, chuyên gia; không giống người thật, không 3D. Kỹ thuật phải có: thẻ `{dáng nghĩ}` (vì `suy nghĩ` đã là từ khóa hình `não`), truyền độ to của giọng từ `mo_page.js` vào `buildModel`, chừa chỗ trong `split()` của `mo_stage.js`.
