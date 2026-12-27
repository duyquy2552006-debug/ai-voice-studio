# Lỗi và chỗ khó bảo trì của cả app (soát 27/12/2026)
Kế hoạch: [../plans/2026-12-27-fix-toan-app.md](../plans/2026-12-27-fix-toan-app.md). Lúc soát: `KIEM_TRA: DAT` (32 bộ test), `SMOKE_OK` (20 mục), nên **không lỗi nào dưới đây đang có test bắt**. ✔ = đã chạy thử ra lỗi, 👁 = chỉ đọc code thấy, ? = nghi.

## 0. Đã sửa trước khi gộp PR #57 (`/code-review` 27/12/2026)
Cả 5 lỗi có test, thấy đỏ trước khi sửa.
| Mã | Lỗi | Ở đâu | Cách sửa · ca test |
|---|---|---|---|
| R1 | Bản nháp 540x960 có thể lọt vào file phim thật: kiểm «nháp» trước khi soát, đọc `khung.json` sau khi soát | `scripts/tap/xuat.py:148` | chụp `khung.json` trước `doc_phim`/`soat`, lấy `nhap` từ bản chụp đó, so lại sau khi mã hóa · `khung.json` đổi trong lúc soát → không xuất |
| R2 | Phụ đề đè mặt nhiều chỗ chỉ báo 1 lần; bỏ qua 1 chỗ là che hết | `scripts/tap/soat.py:180` `luat_de_mat`, `dot_lau` | mỗi đoạn ≥ 0,3 giây một lỗi, mã kèm khóa câu · đè ở giây 1 và 30 → 2 lỗi |
| R3 | Tin nhắn hiện quá nhanh rồi bị xóa từng chữ thì không báo | `scripts/tap/soat.py:100` `_dang_go` | chỉ miễn cho chữ đang gõ dở; chữ đủ vẫn phải đủ giờ đọc · hiện 0,2 giây rồi xóa → `ngan:` |
| R4 | Giọng đọc thừa chữ cạnh «tui» bị bỏ qua («tui» nghe thành «tôi không») | `scripts/tap/soat.py:250` `luat_nghe` | đổi «tui» thành «tôi» rồi so cả chuỗi, chỉ tha từ đệm như «ờ» · «tôi không» → báo |
| R5 | Đọc lại 1 câu đầu thì cảnh sau không đổi cũng vẽ lại (giờ lệch 1 phần nghìn giây) | `scripts/tap/blender.py:79` `doi_dien`, `ten_thu_muc` | làm tròn thưa hơn khi tính mã, hoặc nhận thư mục lệch ≤ 2 ms · dời 0–2000 mẫu → mã không đổi |

## 1. Phòng video và làm đẹp giọng (`static/`)
| Mã | Lỗi | Ở đâu | Cách sửa · ca test |
|---|---|---|---|
| G1 ✔ nặng | Dòng `- {tiền}` hoặc `[số] {tiền}` (chỉ có hình) làm hỏng Lưu, Phát, Xuất ở 3 kiểu Sáng/Tối/Khối | `mo_look_ve.js:64-70,155,199` `same()` trả null | chữ trống trả bản xếp rỗng; `player.draw` có lưới đỡ để lỗi vẽ không chặn Lưu · 23 loại cảnh × 5 kiểu × 2 khung chỉ có thẻ hình |
| G2 ✔ nặng | Sửa lời sau khi thu rồi xuất: tiếng cũ, chữ mới, không hỏi | `mo_page.js:177` bỏ sót `voice.stale` | đếm vào câu hỏi «Vẫn xuất?» · thu, sửa 1 chữ, xuất → phải hỏi |
| G3 ✔ | Ctrl+S lúc máy bận bị nuốt, không báo | `mo_project.js:51` | nhớ lại, xong việc thì lưu · đang tải ảnh bấm Ctrl+S → rev tăng |
| G4 ✔ | Nhiều đoạn thu cũ thì gõ khựng (100 cảnh/600 đoạn: 160 ms) | `mo_align.js:221-247` | tách từ một lần, dùng chung trong lượt vẽ · đếm số lần tách, không đo giây |
| G5 👁 | Xóa danh sách khi đang nạp nhiều file, file sau vẫn hiện lại | `app.js:194-204` | số lượt nạp |
| G6 👁 | Micro rớt lúc đếm 3-2-1 không nói lý do | `mo_record.js:69,126` | trả lỗi micro |

## 2. Máy chủ, đọc chữ, cách chạy
| Mã | Lỗi | Ở đâu | Cách sửa · ca test |
|---|---|---|---|
| M1 ✔ nặng | «9/10 người» → «ngày chín tháng mười người»; «10/10 điểm», «1/12 dân số», «16:10», «10%-20%» → «phần trămâm», «1.234.567,89» đọc sai | `vi_text.py:216-230,368-379` | mặc định vẫn là ngày/giờ, trừ khi sau nó là danh từ đếm (người, điểm, dân số…) hoặc trước nó là «đạt, tỉ lệ, khung»…; mẫu a%-b%; số nghìn có phẩy · 6 câu này, «đạt 10/10», giữ «Quà 20/11 và 02/09», «lúc 16:10» |
| M2 ✔ nặng | Video xuất đo −15,4…−16,0, đích −14 LUFS mà vẫn ghi đạt | `routes/motion_export.py:223`, `scripts/tap/xuat.py:75` (gọi lõi `dsp.py`) | hãm đỉnh trước khi chuẩn, ngưỡng tính theo mức cần bù (hãm mạnh quá nghe bẹp nên phải nghe so); đo lại sau khi xuất, lệch > 1 thì báo · mẫu tiếng giống giọng thật, phải thấy đỏ trước khi sửa |
| M3 ✔ | mp3/m4a có tên bài tiếng Việt: thời lượng 0, chuẩn tiếng sai | `dsp.py:191,273` (lõi, Gemini) | tạm: `PYTHONUTF8=1` ở `.bat`, `.sh`, extension; gốc: Gemini thêm `encoding="utf-8", errors="replace"` · file title «Đĩa nhạc của Ngơ» → thời lượng đúng; test ép bảng mã cp1258 vì CI vốn chạy UTF-8 |
| M4 ✔ | VS Code «Khởi động lại máy chủ» báo xong mà không làm | `extension.js:107-162` | chỉ xóa đúng tiến trình của mình, chờ cổng đóng, không đóng được thì nói thật |
| M5 ✔ | JSON có dấu BOM bị coi là hỏng: mất từ điển, dự án biến khỏi danh sách | `abbr_store.py:63`, `motion_store.py:104` | đọc `utf-8-sig` |
| M6 👁 | Mở lại `.bat` tắt ngang máy chủ đang đọc giọng trả phí hoặc đang xuất | `chay_voice_studio.bat:93` | `/api/health` trả thêm «đang bận»; bận thì chỉ mở trang, rảnh thì khởi động lại như cũ (để nhận code mới) |
| M7 ✔ | Tên file 250 ký tự → lỗi 500 | `polish.py:36`, `common.py:109` | cắt phần tên còn 100 ký tự, giữ đuôi file |
| M8 ? | Google chậm quá 60 giây: báo «thử lại» mà không nhắc có thể đã bị tính tiền | `tts_engine.py:56`, `motion_read.py:131` | chờ 180 giây + câu nhắc; `CHO_MOI_LUOT` ở `doc.py:29` đang chờ 150 giây nên phải nâng cùng lúc, không thì tự tắt giữa lúc Google còn đọc |
| M9 ? | Google trả nhiều khúc tiếng thì chỉ giữ khúc cuối | `tts_engine.py:109-114` | chưa có bằng chứng Google trả vậy: chỉ báo lỗi rõ khi gặp, không đoán |
| M10 ? | App và `scripts/tap/doc.py` cùng đọc 1 dự án có thể mua trùng | khóa chỉ trong 1 tiến trình | khóa file của Windows ở `motion_read.py`, chương trình tắt là tự nhả |
| M11 👁 | `pr.py` không bắt chạy thử app khi đổi `server.py`, `common.py`, `vi_text.py`, `tts_engine.py`… | `scripts/pr.py:124` | mọi `routes/` + file gốc |

## 3. Bộ làm phim (`scripts/tap/`, kho riêng `_kho_3d/`)
| Mã | Lỗi | Ở đâu | Cách sửa · ca test |
|---|---|---|---|
| P1 ✔ nặng | Ghép tiếng lại là mất nhạc nền, không ai báo | `tieng.py:212` | bước nhạc nằm trong `tieng.py`; tập khai có nhạc mà không có → máy soát báo |
| P2 ✔ nặng | Phim phác: ô vẽ lỗi vẫn báo XONG, dùng tranh cũ | `thu/phac.py`, `bl.sh` | xóa tranh cũ trước, có lỗi thì thoát mã 1; `bl.sh` thêm `pipefail` vì đang nuốt mã lỗi |
| P3 ✔ nặng | 3 tập chung một dự án giọng, tập sau đè lời tập trước, kể cả lúc chỉ xem giá | `doc.py:102` | ghi tên tập vào dự án, khác tên thì không cho ghi, vẫn cho đọc; xem giá không ghi gì |
| P4 ✔ | Sửa công thức khối ở `_kho_3d/chung.py` mà vẫn dùng khối cũ | `_kho_3d/chung.py:106` | cộng nội dung `chung.py` vào mã; mọi sửa kho gom 1 lần vì cảnh cũ phải vẽ lại |
| P5 ✔ | Chạy bước nhạc 2 lần thì nhạc chồng đôi | `nhap/tieng_nen.py:7` | hết khi gộp vào P1 |
| P6 ✔ | Đọc lại giọng, quên ghép, vẫn xuất tiếng cũ | `chung.py:155` | ghi dấu giọng thành mục riêng trong `cau.json`; tập cũ chưa có thì chỉ nhắc, không chặn |
| P7 ✔ | `bo_qua.json` che cả lỗi mới khi đổi lời mà giữ mã câu | `soat.py:267` | kèm dấu lời; cấm bỏ qua `chua-nghe` |
| P8 ? | Soi phim treo thì chiếm chỗ Blender mãi | `thu/soi_phim.py:32` | giới hạn giờ |

## 4. Khó bảo trì, khó mở rộng (có số đo)
| Mã | Chỗ khó | Làm gì |
|---|---|---|
| B1 | 1 tập mới viết khoảng 300 dòng ở 5 file; phim phác sang phim thật phải viết lại cảnh; lời nằm 2 nơi | 1 file `phim.py` mỗi tập: lời + cảnh; máy sinh `tap.json`, `canh.json`; phim thật chỉ thêm động tác. **Làm cùng tập kế tiếp**, vì phải có phim thật mới biết đúng |
| B2 | Bộ tạo nhạc và tiếng động chép ở 7 tập, tính cả bộ chung là 9 chỗ | `scripts/tap/nhac.py`, tập chỉ khai mốc |
| B3 | 17 lệnh gõ tay, 3 cách chạy Python | `scripts/tap/lam_tap.py <tập> phac / gia / giong / nhap / that`, tự biết bước nào cũ, chỉ `giong` tốn tiền và luôn hỏi |
| B4 | Thêm 1 loại cảnh phải nhớ tới 7 file, quên thì không báo; thêm 1 kiểu hình phải sửa tên cứng ở 3 file | cờ nằm trong bảng `SCENE_TYPES` và `THEMES`; test: loại hay kiểu thiếu cờ thì đỏ |
| B5 | `same` 3 bản (gốc của G1), `faded`, `isShare`, `wide` 2 bản, nhận khối ``` 5 bản, gọi máy chủ 4 bản | mỗi thứ 1 hàm chung |
| B6 | Chuẩn độ to gọi hàm riêng của lõi ở 2 nơi (`motion_export.py`, `xuat.py`) | 1 hàm chung ở `routes/am_thanh.py`; các nơi gọi khác chưa gây lỗi, để yên |
| B7 | Khoảng 480 dòng không ai dùng trong `dsp.py` | **Không làm**: không gây lỗi, đụng lõi là rủi ro |
| B8 | Phần phác, soi phim, nhạc nằm ngoài repo nên test và CI không chạm tới | chuyển công cụ **không chứa mô hình** về `scripts/tap/`, test bằng kho giả; lệnh dựng nhân vật vẫn ở kho riêng tư |
Chưa làm: tách hàm dài, gộp 4 cờ «đang bận», gọn `tts_engine.py`. Chúng chưa gây lỗi nào; chạm tới file nào thì gọn file đó.
