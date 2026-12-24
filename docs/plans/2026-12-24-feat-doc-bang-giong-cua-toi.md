# Phòng video: đọc bằng giọng của chính bạn
Trạng thái: Xong #37 · Người làm: Claude
Nhánh: feat/doc-bang-giong-cua-toi · PR: #37· Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: người dùng duyệt («clear rồi làm»), chưa có code.
- 2026-12-24 (chiều): tra tài liệu Google → giữ cách làm đã duyệt, bỏ bước bạn phải thử tay trước · Bước tiếp: gọi 2 agent `lam-gd` làm GĐ1 + GĐ2 cùng lúc. Không mở file mã giọng, không đọc key. Nói với người dùng bằng tên việc, không dùng mã.
- 2026-12-24 (tối): máy chủ + trang xong, đã ghép; `KIEM_TRA: DAT`, `SMOKE_OK`; agent `soat-loi` ra 6 lỗi, đã sửa hết kèm test (1 lần bấm nhiều nhất 1 lượt gọi: gọi thẳng `_synthesize_gemini_chunks(max_retries=0)`; quá dài → 413, trang tự chẻ đôi lô; tiếng đã mua mà FFmpeg hỏng thì giữ lại) · Bước tiếp: người dùng dán key + mã vào «⚙ Cài giọng» → đọc 1 câu ngắn cho người dùng nghe → `pr.py mo --van-lam`.
- 2026-12-24 (14:40): chủ dự án cho phép script chép key + mã từ app ghép video (không in ra); đọc thử 1 câu chạy được. Đổi câu dặn «miền Trung» sang câu của app ghép video (không dặn vùng miền), không cần sửa lõi · Bước tiếp: người dùng nghe so 2 bản → bài mẫu 56 giây → `pr.py mo --van-lam`.
- 2026-12-24 (14:45): chủ dự án nghe, chốt giọng («ok»). Bài mẫu 7 cảnh/38 giây qua trang thật: 2 lượt gọi, 9,4 giây, 0 nhịp chưa chắc, mốc cảnh giữa bài sớm hơn tiếng 0,10–0,15 giây (đo trên sóng âm; đệm cố ý). Tổng ước tính ≈ 170đ · Bước tiếp: PR → `/code-review` → merge.

## Bối cảnh
Bạn muốn máy đọc bằng key như app ghép video, và **chỉ dùng giọng của chính bạn** cho hợp chính sách. Thước đo: số phút/video, cho video kiến thức 16:9 và 9:16.
Số đo thật (24/12):
- Nghỉ giữa câu ≥ 0,2 giây → `splitTake` chia đúng 9/9 cảnh, lệch ≤ 0,16 giây; nghỉ 0,12 giây → lệch tới 1 giây. Cần chèn thẻ nghỉ giữa các cảnh.
- App ghép video: Flash-Lite trả về sau 3–6 giây/lượt; nghe mù 17/12 chọn đọc từng lô 3 câu; dặn vùng miền không giúp giống hơn.
- Giá Flash-Lite: 6 USD/1 triệu token tiếng, 25 token/giây ≈ 230đ/phút; **từ 1/1/2027 gấp đôi**, ≈ 470đ/phút. Giọng riêng cần key trả phí.
- Lõi (`_resolve_gemini_voice`) gặp mã giọng lạ thì **lặng lẽ đổi sang giọng Charon**: phải chặn trước khi gọi. Lõi luôn chèn câu dặn vùng miền; app ghép video đo: có dặn 0,78, không dặn 0,84 (độ giống ngữ điệu).

Tra ngoài: đường gọi của lõi (`/v1beta/interactions`) nhận mã giọng nhân bản `voice_…`, cần key trả phí, mã hết hạn sau 1 năm không dùng (https://aistudio.google.com/docs/voice-replication); Flash-Lite có hỗ trợ giọng nhân bản (https://aistudio.google.com/docs/speech-generation); đường app ghép video dùng (`generateContent`) bị Google gọi là «legacy», vẫn chạy (https://aistudio.google.com/docs/interactions-overview).

## Phạm vi
- Làm: nút «🔊 Đọc bằng giọng của tôi (≈ …đ)» đọc các cảnh chưa có giọng hoặc lời đã sửa; nút «🔊» ở từng cảnh để đọc lại; ô cài key trả phí + mã giọng.
- KHÔNG làm: giọng có sẵn của Google, tạo giọng mới, xoay nhiều key, tự đọc khi chưa bấm, sửa lõi. Thu giọng tự đọc giữ nguyên.

## Chia việc
| GĐ | Ai làm | File chạm | Chờ | Đợt |
|---|---|---|---|---|
| 1. Máy chủ | agent `lam-gd` | `routes/motion_read.py` (mới), `common.py` (thêm 2 ô), `server.py`, `scripts/scan_secrets.py`, `tests/test_motion_read.py` (mới), `test_studio_e2e.py` | – | 1 |
| 2. Trang | agent `lam-gd` | `static/motion/mo_giong.js` (mới), `mo_take.js`, `mo_list.js`, `mo_page.js`, `video.html`, `tests/test_motion_giong.py` (mới), `test_motion_page.py`, `scripts/smoke_edge.py` | – | 1 |
| 3. Ghép + đọc thật | Claude chính, `soat-loi` soát lại | tài liệu | 1, 2 | 2 |

Hẹn trước: `POST /api/motion/projects/{id}/read` `{scenes: [[lời từng nhịp]]}` → `{take, duration_sec}`; `GET/POST /api/motion/voice-config`: trả `has_paid_key`, `has_my_voice`; nhận `gemini_paid_key`, `my_voice_id`. Không sửa `chat.py` (đã 288/300 dòng).

## Các bước
- [x] GĐ1: cấu hình mới chỉ trả về có/chưa. Key trả phí tách khỏi key ⚙️ để khung chat không tiêu tiền.
- [x] GĐ1: `/read` chặn trước khi gọi: đủ key, mã dạng `voice_`/`voicekey_`, ≤ 750 ký tự/lượt (1 lượt bấm máy = đúng 1 lần gọi Google). Chèn `<short pause>` giữa nhịp, `<long pause>` giữa cảnh; gọi `synthesize_with_dsp(engine="gemini", tts_model="lite", region="central", apply_dsp=False, abbreviations=…)`, ghi thẳng vào `takes/` (không vào `outputs/` vì mở ra web), rồi 1 lệnh FFmpeg đổi 24 → 48 kHz mono và đệm 0,3 giây đầu + 0,5 giây cuối. Không khử ồn/de-ess: tiếng máy đã sạch, xử lý thêm dễ méo.
- [x] GĐ1: lỗi chỉ trả câu chung + mã HTTP, không chép chữ của Google; `scan_secrets.py` bắt thêm mã giọng.
- [x] GĐ2: chia lô cảnh liền nhau ≤ 320 ký tự (cảnh dài đứng riêng; quá 750 thì báo bấm «✂ Tự chia cảnh»); nút «🔊» có lớp riêng, sửa `smoke_edge.py:70` chọn nút thu theo lớp thay vì theo số thứ tự; xong lô nào lưu lô đó. Có tiếng rồi mà bước sau hỏng → thử lại bằng tiếng đã mua, không gọi Google lần nữa. Không ghi tốc độ của máy vào tốc độ đọc của bạn (`keepRate`).
- [x] GĐ2: giá ước tính ngay trên nút, bảng giá 1 chỗ có ngày đổi giá; chưa cài thì mở ô cài; đang đọc mà đóng trang thì hỏi. Hoàn tác chỉ bỏ được lô cuối.
- [x] GĐ3: người dùng dán key + mã vào ô cài mới → đọc 1 câu ngắn (~20đ) cho người dùng nghe; không giống vì câu dặn vùng miền → giao Gemini thêm lựa chọn «không dặn» trong lõi. Đúng giọng mới đọc bài mẫu 56 giây (tổng tối đa 3 lượt ≈ 700đ), đạt khi mốc cảnh lệch ≤ 0,2 giây và 0 nhịp chưa chắc; gửi bạn nghe; ghi `DECISIONS.md` (phòng video chỉ dùng giọng của bạn, trả phí khi bấm nút), `PRODUCT.md`, `BUOI_THU.md`.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`; `smoke_studio.py --edge` → `SMOKE_OK` (chưa cài thì nút mở ô cài, không gọi Google).
- Ca test: thiếu key/mã, mã sai dạng, quá dài → 400 và **không gọi lõi**; lỗi có chứa mã (kể cả bị cắt nửa) → không lọt ra; `GET` cấu hình không lộ key/mã; lưu key trả phí không mất key ⚙️; lỗi thì không để file rác.
- Ca test trang: chỉ đọc cảnh thiếu/đã sửa; lô 2 hỏng thì lô 1 còn; chia nhịp hỏng → thử lại không gọi `/read`; đang đọc thì khóa nút; bài thô, CRLF, có thẻ `{hình}`.
- Hoàn tác: gỡ 1 PR; dự án cũ không đổi cấu trúc.

## Cần bạn duyệt kèm
- Trả tiền Google khi bấm nút (thước đo cũ là 0đ/video); đọc thử tối đa 700đ.
- Còn 9 mục chưa thử trong `BUOI_THU.md` (luật: quá 5 thì dừng tính năng mới) → mở PR bằng `--van-lam`.
- Bạn tự dán key trả phí + mã giọng vào ô cài.

## Qua các lượt soát: đã đổi
- Bạn chốt chỉ dùng giọng mình → bỏ phần chọn giọng Google, bỏ xoay nhiều key.
- Agent soi code (chạy thử với Google giả): thêm nghỉ giữa các nhịp (thiếu là cả cảnh «chưa chắc»), không mua lại tiếng đã có, máy chủ tự chặn độ dài, không chép lỗi Google, đệm đầu/cuối, thêm 2 file vào bảng.
- Agent tra tài liệu: Google không nói rõ đường gọi của app nhận giọng nhân bản với Flash-Lite → thêm GĐ0.
- Gemini phản biện, nhận: nghỉ giữa nhịp (trùng agent), thiếu `test_studio_e2e.py`, tách ô cài khỏi `chat.py`, ghi rõ đơn vị ký tự, bỏ khử ồn, thêm ngưỡng đạt, thử không code trước. Bác: «bỏ `region`», vì lõi để trống là tự ép giọng Bắc; `central` gần giọng bạn nhất.
- Lượt soát sau Gemini: lõi trả 24 kHz nên vẫn cần 1 bước đổi sang 48 kHz; bước thử Edge chọn nút theo số thứ tự nên phải sửa cùng GĐ2; `motion_voice.py` không phải sửa nữa.
- Chiều 24/12: định đổi sang `generateContent` vì tưởng đường của lõi chưa chắc chạy; tra tài liệu thì ngược lại, nên bỏ ý đó. Bỏ GĐ0 vì tài liệu đã trả lời; thay bằng đọc 1 câu ngắn ở GĐ3. Còn rủi ro: lõi tự gọi lại khi quá giờ, tài liệu không nói lượt quá giờ có tính tiền không.
