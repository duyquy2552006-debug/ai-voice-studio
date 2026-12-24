# Phòng video: đọc bằng giọng của chính bạn
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/doc-bang-giong-cua-toi · PR: · Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: người dùng duyệt bản đầu («clear rồi làm»), chưa có code.
- 2026-12-24 (chiều): đổi đường gọi Google, bỏ bước thử tay · Bước tiếp: chờ người dùng duyệt riêng phần đổi (mục cuối); duyệt → gọi 2 agent `lam-gd` làm GĐ1 + GĐ2 cùng lúc. Không mở file mã giọng, không đọc key. Nói với người dùng bằng tên việc, không dùng mã.

## Bối cảnh
Bạn muốn máy đọc bằng key như app ghép video, và **chỉ dùng giọng của chính bạn** cho hợp chính sách. Thước đo: số phút/video, cho video kiến thức 16:9 và 9:16.
Số đo thật (24/12):
- Nghỉ giữa câu ≥ 0,2 giây → `splitTake` chia đúng 9/9 cảnh, lệch ≤ 0,16 giây; nghỉ 0,12 giây → lệch tới 1 giây. Cần chèn thẻ nghỉ giữa các cảnh.
- App ghép video: Flash-Lite trả về sau 3–6 giây/lượt; nghe mù 17/12 chọn đọc từng lô 3 câu; dặn vùng miền không giúp giống hơn.
- Giá Flash-Lite: 6 USD/1 triệu token tiếng, 25 token/giây ≈ 230đ/phút; **từ 1/1/2027 gấp đôi**, ≈ 470đ/phút. Giọng riêng cần key trả phí.
- App ghép video đọc được giọng này thật từ 14/12 qua `models/{model}:generateContent` + `speechConfig.voiceConfig.voice` (`tts/gemini_engine.py`), không dặn vùng miền thì giống nhất (ngữ điệu 0,84 so với 0,78).
- Lõi app này gọi đường khác (`/v1beta/interactions`), chưa ai thử với giọng nhân bản; nó còn luôn chèn câu dặn vùng miền, và gặp mã giọng lạ thì **lặng lẽ đổi sang giọng Charon**.

## Phạm vi
- Làm: nút «🔊 Đọc bằng giọng của tôi (≈ …đ)» đọc các cảnh chưa có giọng hoặc lời đã sửa; nút «🔊» ở từng cảnh để đọc lại; ô cài key trả phí + mã giọng.
- KHÔNG làm: giọng có sẵn của Google, tạo giọng mới, xoay nhiều key, tự đọc khi chưa bấm, sửa 3 file lõi (`tts_engine.py` vẫn lo mọi giọng khác). Thu giọng tự đọc giữ nguyên.

## Chia việc
| GĐ | Ai làm | File chạm | Chờ | Đợt |
|---|---|---|---|---|
| 1. Máy chủ | agent `lam-gd` | `routes/motion_read.py` (mới), `routes/common.py` (thêm 2 ô), `server.py`, `scripts/scan_secrets.py`, `tests/test_motion_read.py` (mới), `test_studio_e2e.py` | – | 1 |
| 2. Trang | agent `lam-gd` | `static/motion/mo_giong.js` (mới), `mo_take.js`, `mo_list.js`, `mo_page.js`, `video.html`, `tests/test_motion_giong.py` (mới), `test_motion_page.py`, `scripts/smoke_edge.py` | – | 1 |
| 3. Ghép + đọc thật | Claude chính, `soat-loi` soát lại | tài liệu | 1, 2 | 2 |

Hẹn trước: `POST /api/motion/projects/{id}/read` `{scenes: [[lời từng nhịp]]}` → `{take, duration_sec}`; `GET/POST /api/motion/voice-config`: trả `has_paid_key`, `has_my_voice`; nhận `gemini_paid_key`, `my_voice_id`. Không sửa `chat.py` (đã 288/300 dòng).

## Các bước
- [ ] GĐ1: cấu hình mới chỉ trả về có/chưa. Key trả phí tách khỏi key ⚙️ để khung chat không tiêu tiền.
- [ ] GĐ1: `/read` chặn trước khi gọi: đủ key, mã giọng không rỗng và chỉ gồm chữ/số/`_-./`, ≤ 750 ký tự/lượt. Lời qua `vi_text.normalize_vietnamese_for_tts(…, abbreviations=…)`, chèn `<short pause>` giữa nhịp, `<long pause>` giữa cảnh.
- [ ] GĐ1: gọi thẳng `generateContent` bằng `httpx` (model Flash-Lite, 1 cách gửi, không câu dặn). 1 lượt bấm = 1 lần mua tiếng: chỉ thử lại khi Google báo 429/500/503 (chưa có tiếng), **không** thử lại khi quá giờ. Nhận PCM hoặc WAV → 1 lệnh FFmpeg đổi sang 48 kHz mono, đệm 0,3 giây đầu + 0,5 giây cuối, ghi thẳng vào `takes/` với tên khớp `TAKE_RE`. Không khử ồn/de-ess.
- [ ] GĐ1: lỗi chỉ trả câu chung + mã HTTP, không chép chữ của Google; `scan_secrets.py` bắt thêm mã giọng.
- [ ] GĐ2: chia lô cảnh liền nhau ≤ 320 ký tự (cảnh dài đứng riêng; quá 750 thì báo bấm «✂ Tự chia cảnh»); nút «🔊» có lớp riêng, sửa `smoke_edge.py:70` chọn nút thu theo lớp thay vì theo số thứ tự; xong lô nào lưu lô đó. Có tiếng rồi mà bước sau hỏng → thử lại bằng tiếng đã mua, không gọi Google lần nữa. Không ghi tốc độ của máy vào tốc độ đọc của bạn (`keepRate`).
- [ ] GĐ2: giá ước tính ngay trên nút, bảng giá 1 chỗ có ngày đổi giá; chưa cài thì mở ô cài; đang đọc mà đóng trang thì hỏi. Hoàn tác chỉ bỏ được lô cuối.
- [ ] GĐ3: người dùng dán key trả phí + mã giọng vào ô cài mới → đọc 1 câu ngắn trước (~20đ), đúng giọng mới đọc bài mẫu 56 giây (tổng tối đa 3 lượt ≈ 700đ); đạt khi mốc cảnh lệch ≤ 0,2 giây và 0 nhịp chưa chắc; gửi bạn nghe; ghi `DECISIONS.md` (phòng video chỉ dùng giọng của bạn, trả phí khi bấm nút, gọi Google ở `motion_read.py`), `PRODUCT.md`, `BUOI_THU.md`.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`; `smoke_studio.py --edge` → `SMOKE_OK` (chưa cài thì nút mở ô cài, không gọi Google).
- Ca test (Google giả): thiếu key/mã, mã sai dạng, quá dài → 400 và **không gọi Google**; 503 rồi 200 → 2 lần gọi, quá giờ → đúng 1 lần; Google trả 200 mà không có tiếng → báo lỗi, không để file rác; lỗi có chứa mã (kể cả bị cắt nửa) → không lọt ra; `GET` cấu hình không lộ key/mã; lưu key trả phí không mất key ⚙️.
- Ca test trang: chỉ đọc cảnh thiếu/đã sửa; lô 2 hỏng thì lô 1 còn; chia nhịp hỏng → thử lại không gọi `/read`; đang đọc thì khóa nút; bài thô, CRLF, có thẻ `{hình}`.
- Hoàn tác: gỡ 1 PR; dự án cũ không đổi cấu trúc.

## Cần bạn duyệt kèm
- Trả tiền Google khi bấm nút (thước đo cũ là 0đ/video); đọc thử tối đa 700đ.
- Còn 9 mục chưa thử trong `BUOI_THU.md` (luật: quá 5 thì dừng tính năng mới) → mở PR bằng `--van-lam`.
- Bạn tự dán key trả phí + mã giọng vào ô cài (sau khi làm xong, chỉ 1 lần).
- **Mới, cần duyệt riêng:** Claude viết phần gọi Google cho giọng nhân bản ở `routes/motion_read.py`, ngoài lõi của Gemini. Không duyệt → quay lại cách cũ: bạn thử 1 câu ở Phòng giọng, hỏng thì chuyển Gemini sửa lõi.

## Qua các lượt soát: đã đổi
- Bạn chốt chỉ dùng giọng mình → bỏ phần chọn giọng Google, bỏ xoay nhiều key.
- Agent soi code (chạy thử với Google giả): thêm nghỉ giữa các nhịp (thiếu là cả cảnh «chưa chắc»), không mua lại tiếng đã có, máy chủ tự chặn độ dài, không chép lỗi Google, đệm đầu/cuối, thêm 2 file vào bảng.
- Agent tra tài liệu: Google không nói rõ đường gọi của app nhận giọng nhân bản với Flash-Lite → thêm GĐ0.
- Gemini phản biện, nhận: nghỉ giữa nhịp (trùng agent), thiếu `test_studio_e2e.py`, tách ô cài khỏi `chat.py`, ghi rõ đơn vị ký tự, bỏ khử ồn, thêm ngưỡng đạt, thử không code trước. Bác: «bỏ `region`», vì lõi để trống là tự ép giọng Bắc; `central` gần giọng bạn nhất.
- Lượt soát sau Gemini: lõi trả 24 kHz nên vẫn cần 1 bước đổi sang 48 kHz; bước thử Edge chọn nút theo số thứ tự nên phải sửa cùng GĐ2; `motion_voice.py` không phải sửa nữa.
- Lượt soát chiều 24/12 (so code 2 app): bỏ GĐ0 vì đường `generateContent` đã đọc đúng giọng này; bỏ câu dặn vùng miền (trước đây phải để `central` vì lõi ép); bỏ điều kiện mã phải bắt đầu bằng `voice_`; thêm «quá giờ thì không gọi lại» vì có thể đã bị tính tiền; thêm đọc 1 câu ngắn trước bài dài. Không gọi Gemini phản biện lại: phần đổi nhỏ, dùng đường đã chạy thật.
