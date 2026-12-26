# Giọng kể không đờ, không vội ngay từ lần đọc đầu
Trạng thái: Xong #55 · Người làm: Claude
Nhánh: fix/giong-khong-voi · PR: #55 · Tạo: 2026-12-26 · Cập nhật: 2026-12-26

## Nhật ký
- 2026-12-26: người dùng ưng giọng bản `tin-nhan-4`, hỏi vì sao bản đầu không được vậy và muốn sửa tận gốc · Bước tiếp: làm 7 bước.
- 2026-12-26: xong 7 bước. Khác kế hoạch: vai đổi cao dưới 2 nửa cung vẫn tính là người kể (tập «Tin nhắn» dùng vai để chỉnh chính câu người kể); mức hãm 0,84 tính gộp với phần vai đã chỉnh chậm; tập chưa ghi `giong` thì tự lấy dự án trong `du_an.txt`; kiểu dặn khai một chỗ ở `KIEU`. Hai tập cũ muốn xuất lại thì phải ghi `toi_da` hoặc `bo_qua.json` · Bước tiếp: gộp, rồi 20 giây phim thật của «Tin nhắn».

## Bối cảnh
Bản đầu «đờ», bản sau được khen. Bốn thứ đã đổi, đo trên cùng lời (câu dài = từ 8 tiếng, không tính Cục Lo):

| | Bản đầu | Đọc lại, chưa chỉnh | Bản được khen |
|---|---|---|---|
| Lượt đọc | 5 lượt, 5–6 câu | 12 lượt theo mạch chuyện, 1–3 câu | như bên trái |
| Lời dặn | 1 câu chung «nói một mạch» | đoạn hài thêm 1 dòng, đoạn trầm chỉ câu nền | như bên trái |
| Câu dài đọc quá 4,2 tiếng/giây | 1 (chính là câu chốt, 4,7) | 2 (4,9 và 4,5) | 0 |
| Quãng nghỉ giữa các câu | 15% thời lượng | 15% | 19% |

Gốc: phòng video gộp tới 320 ký tự một lượt với một lời dặn (`mo_giong.js` `LOT`, `motion_read.py` `STYLE`), và máy soát chỉ kiểm đọc đúng chữ, **không kiểm đọc vội**. Hai tập trước cũng dính: 5/15 và 7/14 câu dài quá 4,2. App ghép video đã sửa phần lượt đọc từ 17/12, app này chưa mang về.
Chưa biết: thứ nào trong bốn thứ có công nhiều nhất (đổi cùng lúc), nên mang cả bốn.

Tra ngoài: Google bảo cảm xúc kéo dài thì ghi ở lời dặn của lượt đọc, dặn dài làm giọng trôi – https://aistudio.google.com/docs/speech-generation · App ghép video, nghe mù cùng giọng: 3 câu/lượt và dặn ngắn, hài 7,75 so với 5,5, trầm 7 so với 5 (`docs/specs/giong_cua_toi.md` bên đó)
Kiếm tiền: 1) có, nhịp đọc theo từng chuyện, không một khuôn 2) giọng của người dùng 3) hình vẫn đi theo giờ từng chữ 4) không đổi, vẫn bật nhãn AI 5) dùng cho cả bản dài và ngắn
Thước đo: ⭐ Giọng, phút/video · Loại: ngắn và dài

## Các hướng
| Hướng | Được gì | Giá phải trả | Chọn |
|---|---|---|---|
| KHÔNG CODE: ghi quy tắc, mỗi tập Claude chỉnh tay | 0 công | dễ quên, đã quên 3 tập liền | không |
| Máy hãm câu vội và máy soát bắt lỗi; lượt đọc ngắn trong app | đúng ngay lần đầu | khoảng 2 PR nhỏ | **có** |
| Thêm ô chọn «kiểu đọc» trong phòng video | người dùng tự chọn | nút mới, còn 9 mục chưa thử | để sau |

## Các bước (nối tiếp, 1 PR)
- [x] 1. **Máy soát bắt câu vội** (`soat.py`): luật `voi`, câu người kể từ 8 tiếng mà quá 4,2 tiếng/giây là lỗi; in thêm 1 dòng tốc độ trung bình và phần trăm nghỉ (chỉ để xem). Câu của vai như Cục Lo được miễn. Thử: tiếng bản đầu báo đúng K24, bản được khen im.
- [x] 2. **Tự hãm câu vội** (`tieng.py`, `chung.py`): `tap.json` thêm `toi_da` (tiếng/giây, tập mới ghi 3,6; không ghi thì như cũ), dùng lại `doi_vai`, hãm nhiều nhất còn 0,84 lần, không bao giờ tăng tốc. Thử: mốc chữ khớp, câu đã chậm không đổi 1 byte, tập cũ y nguyên.
- [x] 3. **App đọc lượt ngắn** (`mo_giong.js`): mỗi lượt tối đa 3 cảnh và 200 ký tự (đang 320). Cảnh dài hơn vẫn đứng riêng. Tiền tính theo giây tiếng nên gần như không đổi; video 10 phút khoảng 50 lượt, trần của key là 100 lượt/ngày.
- [x] 4. **Dặn theo đoạn** (`motion_read.py`): yêu cầu đọc nhận `kieu` = `nen` (mặc định, y câu cũ) hoặc `hai`. Tên file tiếng mua dở phải tính cả `kieu`.
- [x] 5. **Lệnh đọc giọng cho tập** `scripts/tap/doc.py <tập> --tran <đồng> [--bam]`, thay 3 bản chép tay `doc_giong.py`: đọc bảng `luot` trong `tap.json` (câu nào chung lượt, kiểu gì), in giá, quá trần thì không bấm, bấm đúng 1 lần. Đứt giữa chừng thì chạy lại chỉ mua phần thiếu.
- [x] 6. **Tài liệu:** bảng chọn kiểu kể theo chuyện vào `docs/specs/kenh_cam_xuc.md` (kể bình thường là mặc định, không tăng tốc bằng máy; nghỉ dài khi chuyển cảnh, trước cú lật, trước câu cuối), sổ lỗi thêm `voi`, DECISIONS 1 dòng.
- [x] 7. Lấy bản được khen làm nháp chính của «Tin nhắn», ghi vào kế hoạch tập đó.

KHÔNG làm: nút mới, đụng `dsp.py`, hãm giọng trong app (video kiến thức có thể cần nhanh hơn, chưa có số đo), làm lại hai tập cũ, mua giọng để thử.
**Hoàn tác:** hoàn lại commit; tập nào không ghi `toi_da`, `luot` thì chạy như cũ.

## File ảnh hưởng
`scripts/tap/{chung,tieng,soat,doc}.py`, `static/motion/mo_giong.js`, `routes/motion_read.py`, `tests/test_{tap,tap_doc,soat_tap,motion_giong,motion_read}.py`, `docs/specs/kenh_cam_xuc.md`, `docs/DECISIONS.md`
## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` · `/verify` → `SMOKE_OK` · `doc.py` chạy không `--bam` in đúng giá, 0đ. Lần mua thật đầu tiên là ở tập sau, có trần và xin phép như thường.

Claude phản biện: **nhận** 4 ý: chưa tách được nguyên nhân nên ghi rõ và mang cả bốn · đọc lại phần thiếu thì bảng `luot` phải bỏ câu đã có, bản thử của tôi chưa làm · cùng lời khác `kieu` sẽ dùng nhầm tiếng mua dở nên tên file phải tính `kieu` · hãm giọng trong app chưa có bằng chứng nên bỏ. **Bác** 1 ý: đặt `toi_da` mặc định cho mọi tập, vì làm đổi tiếng tập đã xuất.
Qua các lượt soát: đã đổi từ «đưa cả cách làm vào app» sang «app chỉ đổi lượt đọc, phần hãm và soát nằm ở bộ làm tập».
