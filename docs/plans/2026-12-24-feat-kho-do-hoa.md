# Kho đồ họa chuyển động dùng chung, nói tới đâu ghép tới đó
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/kho-do-hoa, feat/kho-do-hoa-trang · PR: #28 (GĐ1) · Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: người dùng bảo "lên kế hoạch tự thử và làm luôn", cho bỏ qua luật 5 mục chưa thử · Bước tiếp: GĐ1
- 2026-12-24: GĐ1 xong (118 hình, 6 hiệu ứng, 4 mẫu cảnh), đã xem ảnh 2 khung × 2 nền · Bước tiếp: GĐ2 trang kho
- 2026-12-24: GĐ1 merge #28; GĐ2 xong, Gemini thật viết kịch bản bằng prompt mới: 7 cảnh, 0 cảnh báo · Bước tiếp: review + merge PR GĐ2

## Bối cảnh
Ý gốc của người dùng: app có sẵn KHO đồ họa chuyển động dùng chung, đọc tới đâu ghép hiệu ứng tới đó. Đo trên code: 10 loại cảnh, 0 hình minh họa, hình chỉ đổi theo dòng (câu dài thì đứng yên).
Thước đo: ⭐ Hình, số phút/video (máy tự ghép, AI tự chọn hình), 0đ · Loại video: kiến thức 16:9 + 9:16.

## Hướng (Claude ghi trước, Gemini --ideas nghĩ riêng)
| Hướng | Lợi | Công | Rủi ro | Chọn |
|---|---|---|---|---|
| Nét vector trong code + thẻ `{tiền}` trong câu, giờ từng từ lấy từ `MotionSubs.wordTimes` (C-H1 = G-H2) | cao | vừa | lệch 0,3–0,8 s ở câu dài ít dấu phẩy → kéo mốc hình | ✅ cả 2 phía |
| Kho SVG/PNG ở máy chủ + lớp mốc riêng trong project.json (C-H2 = G-H3) | cao | lớn | đổi dữ liệu, lọc SVG độc, thu lại là lệch | ❌ |
| Không code: gom ảnh nền trong, chẻ nhỏ dòng (G-H1) | thấp | 0 | tốn phút mỗi video | ❌ |

## Phạm vi
Cú pháp: `{tiền}` ngay trước từ nào thì hình hiện khi đọc tới từ đó (`{tiền +0,3}` = trễ thêm 0,3 giây). Ở đầu gạch đầu dòng/hộp sơ đồ → hình đứng cạnh chữ. Hiệu ứng cùng cách gõ: `{khoanh tròn}` `{gạch chân}` `{gạch bỏ}` `{mũi tên}` `{phóng to}` `{tia sáng}`.
Loại cảnh mới: `[hình]`, `[dòng thời gian]`, `[vòng lặp]`, `[kim tự tháp]`. Tên không có trong kho → giữ nguyên chữ + cảnh báo.
KHÔNG làm: nhận dạng giọng nói, tải hình từ mạng lúc chạy app, đổi project.json, sửa lõi âm thanh.
Bất biến: thẻ bị bóc khỏi `say`/`text` trước khi tính `sceneKey` → thêm hiệu ứng sau khi thu không mất giọng.

## Các bước
- [x] GĐ1 bộ vẽ (PR 1): `scripts/them_hinh.py` (SVG Lucide, ISC → nét) → `mo_icons.js`; `mo_lib.js` (tên Việt, từ khóa, bóc thẻ); `mo_pics.js` (vẽ hình tự hiện nét + chuyển động riêng, 6 hiệu ứng); `mo_stage.js` (giờ từng thẻ, chừa chỗ cột phải / dải dưới, phóng to); `mo_types2.js` + `mo_scenes3.js` (4 loại cảnh). Bộ vẽ cũ chỉ thêm `c.mark` (vùng của nhịp) để hiệu ứng biết khoanh vào đâu.
- [x] GĐ2 trang (PR 2): `mo_kho.js` khung «🎨 Kho đồ họa» (hình, hiệu ứng, mẫu cảnh chạy thử, tìm, bấm là chèn); «✨ Tự ghép hình» theo từ khóa + hoàn tác; hình hiện trên dòng thời gian, kéo được (sửa `+0,3` trong kịch bản); prompt AI biết danh sách kho.
Hoàn tác: revert PR; kịch bản cũ không có `{}` vẽ y như trước (test so từng lệnh vẽ).

## File ảnh hưởng
- mới: các file trên, `tests/test_motion_kho.py`; sửa: `mo_core.js`, `mo_scenes*.js`, `mo_subs.js`, `mo_ai.js`, `mo_assets.js`, `mo_timeline.js`, `mo_page.js`, `video.html`, `smoke_edge.py`, docs.

## Kiểm tra
- `/kiem-tra` → DAT: 2 khung × 2 nền, mọi hình và 14 loại cảnh không tràn; thẻ hiện đúng giây của từ (cả giọng thu có chỗ lặng); `sceneKey` trước/sau khi thêm thẻ bằng nhau; vẽ lại trùng khớp.
- `smoke_studio.py --edge` → SMOKE_OK, có bước mở kho, chèn hình, tự ghép. Tự xem ảnh ghép mọi hình + cảnh mới.

Qua các lượt soát: (1) dùng lại `wordTimes` thay vì viết cách khớp mới; (2) kéo mốc hình ghi vào kịch bản, không thêm trường dữ liệu; (3) hình lấy từ bộ Lucide thay vì tự vẽ tay 100 hình.
Gemini phản biện (24/12, nhận 5/5): truyền chỗ lặng cho bộ vẽ cả khi tắt phụ đề (`infoOf`) · bóc thẻ ở mọi trường hiển thị, nhận `{thẻ} **chốt**`, gỡ `\{` do AI thêm · độ trễ có dấu âm, sửa đúng thẻ theo thứ tự, ghi vào ô chữ sao cho Ctrl+Z còn dùng được · thêm file test phải đổi · test đo biên từng nét vẽ có xoay.
Lượt soát sau Gemini: so 684 khung hình với bản cũ, kịch bản không có thẻ vẽ giống hệt.
