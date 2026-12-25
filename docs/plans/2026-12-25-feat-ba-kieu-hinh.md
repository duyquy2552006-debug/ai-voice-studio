# Ba kiểu hình mới cho video: Sáng, Tối rực, Khối màu
Trạng thái: Xong #47 · Người làm: Claude
Nhánh: feat/ba-kieu-hinh · PR: #47· Tạo: 2026-12-25 · Cập nhật: 2026-12-25

## Nhật ký
- 2026-12-25: người dùng xem video thử, chê hình xấu; xem 3 mẫu vẽ thử và chọn «lấy hết, video nào dùng kiểu nào thì chọn». · Bước tiếp: đã duyệt 25/12, làm sau khi xong docs/plans/2026-12-25-feat-an-toan-kiem-tien.md.
- 2026-12-25: xong bước 1–6; soát chéo ra 7 lỗi (nặng nhất: kiểu Khối màu bẻ đôi chữ), đã sửa hết và có test. · Bước tiếp: gộp → bước 7 xuất video thử 3 kiểu.

## Bối cảnh
Thước đo: ⭐ Hình, cho cả video 16:9 và 9:16. Video thử 50 giây: chữ dồn trái, hơn nửa khung trống, hình nét mảnh, cảnh nào cũng cùng nền xanh; 4 lần chỉ có mỗi tên phần giữa khung trống. Lỗi ở cách vẽ, không ở kịch bản.
Mẫu đã vẽ: scratchpad/mau_hinh/ve.js (3 kiểu, 6 cảnh), người dùng đã xem.

Tra ngoài: phông hình màu «Segoe UI Emoji» có sẵn trong Windows, Microsoft cho dùng trong video kể cả bán, miễn không phát tán file phông – https://learn.microsoft.com/en-us/typography/fonts/font-faq . Bộ Fluent Emoji (MIT, ~13–35 KB/hình) là đường dự phòng nếu sau này cần chạy ngoài Windows.
Kiếm tiền: 1) 5 kiểu hình thay vì 2, khác cả bố cục nên video bớt giống nhau; 2) không đụng nội dung, kịch bản vẫn của người dùng; 3) hình màu hiện đúng lúc đọc, giữ cảnh báo đứng hình; 4) chỉ hình vẽ, không có người giả như thật; 5) thử cả 16:9 và 9:16.
Đã đo (Edge không GPU, ms/khung): cả khung hiện tại 13,7, trong đó nền 11,9; vẽ 3 emoji 12,1; dán 3 ảnh đã vẽ sẵn 1,5; 3 thẻ có bóng mờ 7,6.

## Hướng đã cân
| Hướng | Lợi ⭐ Hình | Công | Rủi ro |
|---|---|---|---|
| Không code: chỉ sửa kịch bản | gần 0 (đã thử hôm nay) | 0 | – |
| Chỉ đổi màu nền cũ | thấp, vẫn trống khung | nhỏ | thấp |
| **Bố cục mới + hình màu có sẵn của Windows (chọn)** | cao, đã thấy ở mẫu | vừa | chữ tràn → test sẵn có bắt |
| AI vẽ ảnh từng cảnh | cao nhưng không đều | lớn | tốn tiền, chữ Việt sai |

## Phạm vi
- Làm: thêm 3 mục vào ô «Kiểu hình» đã có. Dự án mới mặc định «Sáng»; dự án cũ giữ nguyên kiểu, «Bảng phấn» và «Vở ô ly» còn nguyên hình như cũ.
- KHÔNG làm: không đổi cú pháp kịch bản, không đổi giờ/giọng (đổi kiểu không phải đọc lại, 0đ), không tải bộ hình, không tự chọn kiểu theo chủ đề.

## Các bước (1 nhánh, 1 PR)
- [x] 1. `mo_draw.js` THEMES thêm `sang`, `toi`, `khoi` (đủ khóa cũ + `look`, `colors[4]`, `soft[4]`, `card`, `on`); `background` rẽ sang nền của kiểu mới, nền tĩnh vẽ sẵn 1 lần rồi dán. `routes/motion_store.py` nhận thêm 3 tên, mặc định máy chủ vẫn `bang` (dự án cũ thiếu khóa không bị đổi); chỉ giao diện đặt `sang` khi tạo mới.
- [x] 2. `mo_look.js` (mới): thẻ (bóng vẽ rẻ), ô hình, mảng hình lớn, hình màu. Tên phần: sang/toi là vạch màu + chữ góc trên; khoi là cột màu trái (khung dọc: dải trên), vẽ ở `renderFrame` TRƯỚC `MotionStage.show` và thu `F` còn phần bên phải, nên thẻ `{hình}`, `{phóng to}` và mọi loại cảnh cũ không đè lên cột.
- [x] 3. `mo_lib.js` PICS thêm cột emoji (118 hình, thêm hình mới không quên được). `mo_pics.js` `draw`: kiểu mới thì dán hình màu đã vẽ sẵn (vẫn dùng chuyển động nảy/lắc cũ); dò phông bằng đọc màu điểm ảnh; không có phông hoặc hình không có emoji → về nét vẽ cũ. Mọi bộ nhớ vẽ sẵn xóa cùng `Draw.clearCache()`.
- [x] 4. `mo_look_ve.js` (mới): vẽ lại 6 loại cảnh: tiêu đề, gạch đầu dòng (≤ 4 mục ngang → cột thẻ; nhiều hơn → hàng thẻ), số, so sánh (2 thẻ + VS), biểu đồ (2–6 mục, toàn % và cộng 100 → vòng tròn; còn lại → thanh ngang), chữ chốt. Khung thẻ trống hiện mờ ngay từ lúc đọc tên phần để khung không bao giờ trống; tới lời nào chữ và hình của thẻ đó mới bật ra. Giữ `c.mark` để khoanh tròn, mũi tên… vẫn đúng chỗ.
- [x] 5. Các loại còn lại (trích dẫn, sơ đồ, hình lớn, dòng thời gian, vòng lặp, kim tự tháp, ảnh, code) dùng hàm vẽ cũ + màu, tên phần, hình màu của kiểu mới; sang/toi vẫn hiện tên phần to giữa khung lúc đọc. Sửa chú thích ảnh `mo_scenes2.js:68` căn theo vùng nội dung.
- [x] 6. Mục không có `{hình}` → ô màu ghi số thứ tự. Muốn có hình thì bấm «✨ Tự ghép hình» đã có (hình ghi rõ trong kịch bản, bỏ được).
- [ ] 7. Xuất video thử số 2 thành 3 bản MP4, mỗi kiểu 1 bản, dùng lại giọng đã đọc (0đ) để người dùng so.

Hoàn tác: chọn lại «Bảng phấn»; gỡ 1 PR là hết, dữ liệu dự án không đổi cấu trúc.

## File ảnh hưởng
`static/motion/`: mo_look.js, mo_look_ve.js (mới, ≤ 400 dòng), mo_draw.js, mo_lib.js, mo_pics.js, mo_scenes.js, mo_scenes2.js, mo_page.js, mo_project.js · static/video.html · routes/motion_store.py · scripts/smoke_edge.py · tests · DECISIONS, AGENTS, BUOI_THU (gộp vào mục «Hình chuyển động», không thêm mục).

## Kiểm tra
- `test_motion_draw.py` đã chạy mọi kiểu × 2 khung × mọi loại cảnh với bài cố ý dài: không tràn khung, chữ ≥ 24, đọc xong nhịp nào chữ nhịp đó hiện đủ, vẽ 2 lần giống nhau → 3 kiểu mới tự vào.
- Thêm ca: kiểu cũ vẽ ra y hệt trước khi sửa (so dấu vết lệnh vẽ); % cộng 100 ra vòng, không đủ 100 ra thanh; mỗi hình trong kho có emoji hoặc có lối về nét; thiếu phông vẫn vẽ được; tên phần đang đọc thì khung đã có thẻ; máy chủ nhận 3 tên mới, từ chối tên lạ.
- `smoke_edge.py` thêm bước `kieu`: vẽ 3 kiểu trong Edge, đo ms/khung 1920×1080 (đích ≤ 14, bằng hiện tại), có hình màu thật; chụp mỗi kiểu 6 cảnh ngang + dọc để soi chữ đè nhau.
- `/kiem-tra` → `KIEM_TRA: DAT`; `/verify` → `SMOKE_OK` có `--edge`; `/code-review`.
- `pr.py mo` cần `--van-lam`: BUOI_THU đang 10 mục chưa thử, nhưng đây là sửa điều người dùng vừa xem và chê.

Gemini phản biện: nhận 5/5 (đều kiểm trên code): cột màu bị kéo theo khi phóng to; bỏ máy tự đoán hình lúc vẽ (trái quyết định «kịch bản là nguồn duy nhất»); giữ mặc định máy chủ; xóa bộ nhớ vẽ sẵn; 118 hình chứ không phải 106.
Lượt soát sau Gemini: thu `F` thay vì sửa từng loại cảnh → 14 loại cảnh dùng chung một chỗ sửa. Qua các lượt soát: đã đổi 5 điểm trên, bỏ 1 bước, thêm phép đo tốc độ.
