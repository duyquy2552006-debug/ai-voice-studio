# Tự chia cảnh khi dán bài chữ thường
Trạng thái: Xong #31 · Người làm: Claude
Nhánh: feat/tu-chia-canh · PR: #31· Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: xong 3 bước, test 29 bài thô đạt · Bước tiếp: người dùng dán bài thật, bấm «✂ Tự chia cảnh» rồi báo

## Bối cảnh
Người dùng dán kịch bản vào, «chạy được khúc đầu là hết». Đo bằng code thật (V8, 24/12):
- Bài chữ thường 20 dòng → 1 cảnh, 1 nhịp, hình đứng 81 giây. `# Tên` + 20 dòng → đứng 85 giây, 0 cảnh báo.
- Lỗi có sẵn: bài không ký hiệu, nhiều dòng → dòng ĐẦU mất khỏi lời đọc (`say` của dòng sau thay cho `text`).
Thước đo: ⭐ Hình + số phút/video, cho mọi video dán từ bài viết thường. Hợp DECISIONS 23/12 «máy tự chia cảnh, 0 AI».

## Các hướng đã cân
| Hướng | Lợi | Công/rủi ro | Chọn |
|---|---|---|---|
| Không code: nhờ AI chia (GĐ7 đã có) | Hình đẹp nhất | 0, nhưng người dán thẳng không biết | Giữ, nhắc trong cảnh báo |
| Bộ đọc tự chia ngầm mọi lời dài | 0 bấm | Đổi nghĩa kịch bản cũ, lệch giọng đã thu, không sửa tay được | Bỏ |
| Nút «✂ Tự chia cảnh» viết ký hiệu vào ô kịch bản | Nhìn thấy, sửa được, Ctrl+Z được | Nhỏ | **Chọn** |

## Phạm vi
- Làm: 3 bước dưới. KHÔNG làm: gọi AI, tự rút gọn chữ, tự ghép hình cùng lúc (đã có nút riêng), đụng lõi âm thanh, `routes/`.

## Các bước
- [x] 1. `mo_core.js` `parseScript`: bài mở đầu không ký hiệu → lần nối đầu tiên đưa dòng đầu vào `say` (thẻ `{tên}` chỉ giữ ở `say`, để số thứ tự thẻ khi kéo nhãn không lệch). Không tự chia. File đang đúng 400 dòng → không thêm dòng.
- [x] 2. `static/motion/mo_split.js` (mới, ~100 dòng), hàm thuần `split(script)` → `{text, made}`:
  - Chỉ đụng phần chữ thường chưa có ký hiệu và lời đọc có đoạn > 15 giây không có hình/hiệu ứng nào hiện thêm. Câu đầu ở lại làm lời của dòng phía trên.
  - Tách theo câu (không cắt ở `3.5`, `1.`, `TS.`), câu > 80 chữ cái thì cắt bằng `MotionSubs.splitLines` có sẵn rồi dời tới từ nối gần nhất (và, nhưng, vì…).
  - Mỗi nhóm tối đa 4 ý: ý đầu `**chữ chốt**`, còn lại `- ý`; nhóm luôn bắt đầu ở đầu câu; dòng trống = nhóm mới. Thẻ `{tên}` không bị xé đôi, không tính vào 80 chữ. Gỡ `**` nằm giữa câu; câu còn dấu `*` thì dùng `- `.
  - Bỏ qua: bên trong khối code; lời dẫn trước mục đầu; mọi nhịp chưa phải cuối (kể cả nhịp 0) của cảnh có `cont` (so sánh, ảnh, dòng thời gian…): chèn vào sẽ làm vỡ bảng, chỉ cảnh báo.
  - `Core.onParsed`: lời đứng > 15 giây → cảnh báo đúng dòng: «Hình đứng yên khoảng N giây. Bấm «✂ Tự chia cảnh» hoặc nhờ AI viết kịch bản.»
- [x] 3. `static/video.html` nút «✂ Tự chia cảnh» cạnh «✨ Tự ghép hình»; ghi vào ô bằng `MotionKho.write` (Ctrl+Z được). `mo_split.js` tự gắn nút (`create`), `mo_kho.js` không đổi. Có chỗ để chia và có cảnh đang dùng giọng (`timing.scenes[].voice`) → hỏi trước. Xong báo «Đã chia thành N cảnh. Bấm tiếp «✨ Tự ghép hình»». `mo_page.js` đang 400 dòng → `MotionKho` và `MotionSplit` nhận chung 1 bộ hàm nối, không thêm dòng.
- Hoàn tác: revert 1 PR; không đổi dữ liệu dự án.

## File ảnh hưởng
- `static/motion/mo_core.js`, `mo_split.js` (mới), `mo_page.js`, `static/video.html`, `tests/test_motion_split.py` (mới), `tests/test_motion.py`, `tests/test_motion_page.py`, `AGENTS.md` (1 tên file), `docs/BUOI_THU.md` (gộp vào mục 5)

## Kiểm tra
- `test_motion_split.py`: 29 kiểu bài (nhiều dòng, cách dòng, một dòng dài, có `#`/`##`, bảng đầu/giữa/cuối, ảnh, lời dẫn, code, thẻ hình dài, `**`/`*` giữa câu, không dấu câu, rỗng, mẫu). Mỗi bài kiểm: ghép lời đọc trước = sau từng chữ · không nhịp nào đứng > 15 giây (trừ giữa bảng/ảnh, phải có cảnh báo) · bấm lần 2 không đổi · kịch bản mẫu không đổi, 0 cảnh báo.
- `test_motion.py`: dòng đầu còn trong lời đọc. `test_motion_page.py`: bấm nút → ô đổi + chuyển dự án thì bị hỏi (chưa lưu); đã thu giọng mà bấm «Hủy» → giữ nguyên.
- `/kiem-tra` → `KIEM_TRA: DAT` · `/verify` → `SMOKE_OK`

## Soát
- Lượt 1 (chạy nháp 12 bài): thêm sửa lỗi mất dòng đầu; đo đoạn đứng yên dài nhất thay cho trung bình (bài 36 giây lọt vì có 2 thẻ hình); nhóm bắt đầu ở đầu câu (nháp đầu ra «**đồng nào dù lương…**»).
- Gemini phản biện (5 ý): nhận «bước 1 vẫn tự chia ngầm» → bỏ; nhận dấu `*` làm hỏng chữ chốt; nhận nói rõ luật bảng/ảnh; nhận cách kiểm «đã thu giọng» + tự gắn nút. Thẻ bị xé đôi: nháp đã chặn sẵn, chỉ nhận phần không tính độ dài + thêm ca test.
- Lượt soát sau Gemini (chạy lại 19 bài): bắt thêm ca câu đầu có `**từ nhấn**` ở giữa bị bỏ sót (đứng 22 giây) → so đúng mẫu cả dòng.
- Lúc làm: câu dài không dấu câu chia tiếp mỗi 4 ý 1 nhóm (nháp dồn hết vào 1 cảnh); «năm 2024.» là hết câu; gạch đầu dòng quá dài hoặc có khối code rỗng thì chỉ cảnh báo.
