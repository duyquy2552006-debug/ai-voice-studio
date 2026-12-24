# AI chấm video vừa xuất
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/ai-cham-video · PR: #41 · Tạo: 2026-12-25 · Cập nhật: 2026-12-25

## Nhật ký
- 2026-12-25: đo thử xong, viết kế hoạch · Bước tiếp: agy_cli.py + routes, rồi giao diện (đã duyệt).
- 2026-12-25: code + test xong; chấm thật 34–42 s: 2 bản tốt 0 báo nhầm, bản hỏng bắt đủ 3 (thêm 1 báo nhầm chữ «hãy» ngay chỗ cắt ghép) · Bước tiếp: PR, soát, merge.
- 2026-12-25: soát ra 9 lỗi, sửa hết: rào quyền `agy`, kẹt khóa, 20 năm/25, số cắt đôi phụ đề, video dài/nặng (≤ 15 phút, gửi bản 720p), mở lại dự án thấy video + lần chấm gần nhất · Bước tiếp: soát lại, merge.
- 2026-12-25: soát lượt 2, sửa tiếp 7 lỗi (cất kịch bản gốc cạnh video, giới hạn giờ FFmpeg, số gạch nối, kết quả bản xuất trước); lối tắt Windows đã thử thật, rào vẫn chặn · Bước tiếp: merge.

## Bối cảnh
Người dùng muốn app tự chấm. Thước đo: ⭐ Hình + ⭐ Giọng (bắt chữ đọc sai trước khi đăng), số phút soát lại; loại video 16:9 và 9:16.
Đo thật 25/12 bằng `agy -p` (gói Pro, 0đ), 2 video 43–54 s:
- Nghe riêng tiếng rồi chép lời: bản tốt chép đúng hết; bản cố ý hỏng (đọc nhầm 1 câu, nuốt «phẩy tám triệu», mất 1 câu) lộ đủ cả 3, kể cả với `gemini-4-neon-low` (18 s; model high 92 s).
- So lời chép với `.srt` bằng `vi_text` + `difflib`: báo nhầm chỉ còn số chưa đổi ra chữ («50/30/20», «1 năm») và «hai mươi bảy/hai bảy».
- Chấm hình: 2 lần lệch ≤ 1 điểm, nhận xét theo giây đúng chỗ. Điểm GIỌNG luôn 4/2/2 ở cả 2 video → không phân biệt được, KHÔNG hiện.

Tra ngoài: API trả phí nhận video/tiếng, 20 MB/lượt, giá Flash gấp đôi từ 1/1/2027, gói miễn phí thì Google được dùng dữ liệu – https://ai.google.dev/gemini-api/docs/pricing · AI chấm giọng chưa tin được ở phát âm – https://arxiv.org/pdf/2608.09930

## Các hướng (Claude + Gemini `--ideas`, cả hai chọn B)
| Hướng | Lợi | Công | Rủi ro |
|---|---|---|---|
| A. Không code: kéo MP4 + prompt vào Gemini web | vừa | 0 | làm tay mỗi lần, dễ bỏ |
| **B. Nút «🔎 AI chấm» gọi `agy` gói Pro** | cao, 0đ | vừa | phụ thuộc `agy` đã đăng nhập |
| C. Gọi API trả phí | cao | vừa | tốn tiền mỗi lần, trái thước đo 0đ |
| D. Whisper trên máy | chỉ nghe chữ | cao | tải 150–470 MB, chậm, không chấm hình |

## Phạm vi
- Làm: 1 nút ở khung «đã xuất»; 2 lượt `agy` song song (nghe mp3, không được thấy kịch bản; xem mp4 + kịch bản); bảng lỗi theo giây, bấm là nhảy tới.
- KHÔNG làm: tự sửa kịch bản, điểm giọng, chọn chấm video cũ hơn lần xuất gần nhất, tự chạy sau khi xuất, API trả phí, đổi `vi_text.py`/`dsp.py`.

## Các bước (1 nhánh, làm nối tiếp)
- [x] `agy_cli.py` (gốc repo): dời `find_agy` (thiếu → `None`, không `sys.exit`), `build_agy_args`, `parse_answer` từ `scripts/hoi_gemini.py`; script đó gọi lại từ đây.
- [x] `routes/review_text.py` (hàm thuần): đọc `.srt`; so lời qua `normalize_vietnamese_for_tts` + từ điển riêng, số còn sót đổi ra chữ, gộp ngàn/nghìn, lăm/năm, «hai mươi bảy/hai bảy»; giây lấy từ câu `.srt`; kiểm JSON của AI (kiểu, độ dài, ≤ 5 lỗi).
- [x] `routes/motion_review.py`: `POST /api/motion/projects/{id}/review` {name, script, rules}. Chỉ nhận đuôi `.mp4`; 2 thư mục tạm RIÊNG (nghe: chỉ mp3 · xem: mp4 + kịch bản), không thấy repo; `gemini-4-neon-low`; 120 s; 1 lượt/lần (409); thiếu `agy` → 503 kèm cách sửa; không có `.srt` → bỏ phần so lời; 1 lượt hỏng vẫn trả lượt kia; luôn dọn thư mục tạm. Cất `<tên video>.cham.json` cạnh MP4.
- [x] `static/motion/mo_review.js` (≤ 150 dòng) + nút «🔎 AI chấm (0đ, ~30 giây)» trong `video.html`; `mo_page.js`/`mo_export_ui.js` giữ `{name, script}` lúc bấm xuất. Hiện «Nghi đọc sai» (đúng ra / nghe thành), «Hình» (điểm, ghi «chỉ để tham khảo»), «Nên sửa»; bấm giây là nhảy tới; kịch bản đã sửa sau khi xuất thì báo giây có thể lệch. Chữ của AI chỉ đi qua `textContent`.
- [x] Prompt xem hình ghi app có gì (`Core.SCENE_TYPES`) và KHÔNG có gì (nhạc nền).
- [x] `server.py` + `EXPECTED_ROUTES`; tài liệu DECISIONS, AGENTS; BUOI_THU gộp vào mục «Vòng chạy thật» (không thêm mục mới). `pr.py mo --van-lam "chủ dự án yêu cầu; công cụ này giúp thử nhanh hơn"`.

## Kiểm tra
- `tests/test_motion_review.py` (`agy` giả, không gọi mạng): lời đúng → 0 lỗi (cả «50/30/20», «1 năm»); 3 lỗi cố ý → đủ 3; JSON hỏng/cụt/thừa chữ; hết giờ; thiếu `agy`; hỏng 1 lượt; không `.srt`; bấm đúp; tên lạ; dọn thư mục tạm; mp4/srt không đổi; `<script>` hiện ra là chữ.
- `/kiem-tra` → `KIEM_TRA: DAT` · `/verify --edge` → `SMOKE_OK` (chặn `window.fetch` như `giong()`).
- Thử thật với 2 video đang có và bản tiếng hỏng (0đ).

Hoàn tác: gỡ 1 router + 1 file JS + 1 nút; dữ liệu cũ không đổi.

Gemini phản biện: nhận cả 5 ý (luật >5 mục chưa thử; `sys.exit`; đuôi .srt + tách 2 thư mục; lệch kịch bản sau xuất; tách file). Không nhận riêng việc đổi mp3 → m4a: mới đo với mp3.
Qua các lượt soát: đã đổi model high → low (nhanh gấp 4–5), bỏ điểm giọng, để máy so lời thay AI, gộp mục thử.
