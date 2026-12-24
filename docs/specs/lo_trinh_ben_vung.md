# Lộ trình bền vững: dự án lớn dần mà vẫn dễ sửa, dễ thêm, chạy đúng
Trạng thái: Đang làm · Người làm: Claude · Tạo: 2026-12-24 · Thời gian: tới hết tháng 3/2027

## Bối cảnh (đo 24/12/2026)
- Code chạy đúng: `/kiem-tra` đạt (16 giây), `/verify --edge` đạt (51 giây). Nhưng lần dán bài thật đầu tiên đã lộ lỗi mà mọi test bỏ qua, vì test chỉ dùng kịch bản đúng ký hiệu.
- 10 PR tính năng video trong một đêm, 0 video thật được lưu, 8 mục chờ thử.
- Điểm nóng: `mo_page.js` bị sửa trong 9 lần gộp gần nhất và đúng 400 dòng. Trần 400 dòng chưa có test canh.
- Dữ liệu: đóng trang khi chưa lưu thì có hỏi, nhưng trình duyệt/máy treo thì mất bài (chưa có nháp). `project.json` hỏng thì dự án lặng lẽ biến khỏi danh sách; hiếm, vì file luôn được ghi trọn rồi mới thay.
- `/verify` do người nhớ mà chạy, `pr.py` không bắt.
Thước đo: ⭐ Hình/Giọng, số phút/video (không mất bài, không phải làm lại). Loại video: cả 16:9 và 9:16.

## Các hướng đã cân (Claude và Gemini nghĩ riêng, 24/12)
| Hướng | Ai nêu | Lợi | Công / rủi ro | Kết quả |
|---|---|---|---|---|
| KHÔNG CODE: dừng tính năng, làm 3 video, chỉ sửa lỗi | cả hai | Biết đúng chỗ kẹt | 0 | Chọn, là mốc giữa |
| Rào chắn nhỏ: bài thô vào test, không mất bài, máy canh quy trình | cả hai | Chặn lỗi lặp lại | Nhỏ, gỡ từng PR | **Chọn** |
| Đại tu: đổi 27 file sang ES module, tách `app.js` | cả hai | Chỉ lợi về sau | Lớn, dễ gãy test V8 | Bỏ, cả hai cùng bỏ |
| Thêm `schema: 1` vào `project.json` ngay | Gemini | Dễ nâng cấp dữ liệu | Rất nhỏ | Chưa: file thiếu số = bản 1, thêm lúc đổi định dạng lần đầu; thay bằng test «dự án mẫu 3.0 luôn mở được» |

## Nguyên tắc
1. Dùng thật dẫn đường: chỉ tách code khi việc kế tiếp cần chạm vào nó.
2. Mỗi lỗi bạn gặp → 1 ca test từ chính bài gây lỗi, trước khi sửa.
3. Tách code và đổi hành vi không nằm chung 1 PR.

## Các giai đoạn
### L1 – Tự chia cảnh + quy tắc (`fix`, kế hoạch riêng: 2026-12-24-feat-tu-chia-canh.md)
- Làm: sửa mất dòng đầu, nút «✂ Tự chia cảnh», 19 bài thô vào test. Vì sao trước mốc: không có nó thì bài dán vào không ra video được.
- Quy tắc: `BUOI_THU.md` đổi mỗi mục chờ thử thành `- [ ]`, đếm cả A+B+C; tính năng nhận chữ dán vào phải có test bài thô.
### MỐC 1 – bạn làm 1 video thật, rồi thêm 2 video nữa
- Mỗi video ghi: ⭐ Hình, ⭐ Giọng, số phút, chỗ khó chịu nhất. Trong lúc này chỉ sửa lỗi bạn báo, không tính năng mới.
### L2 – Máy tự canh (`chore`, làm được trong lúc bạn thử)
- `tests/test_cau_truc.py`: `static/motion` ≤ 400 dòng/file, `routes/` ≤ 300; mọi `mo_*.js` (trừ `*_worklet.js`) có trong `video.html`, nạp đúng thứ tự; dự án mẫu bản 3.0 luôn mở được. Vẽ đủ loại cảnh: `test_motion_draw.py` đã có, không viết lại.
- `pr.py mo`: chạm `static/motion`, `static/video.html`, `routes/motion*` → tự chạy `smoke_studio.py --edge`; phải `SMOKE_OK` và không có dòng `BLOCKED`. PR `feat` khi còn quá 5 mục chờ thử → dừng, in tên mục; bạn đồng ý thì `--van-lam "lý do"`.
- Thử: `test_scripts.py` thêm ca: 6 mục + `feat` → dừng; 6 mục + `fix` → chạy; smoke có `BLOCKED` → dừng.
### L3 – Tách `mo_page.js` (`refactor`, ngay trước L4 vì L4 cần thêm vào đó)
- Nhóm dự án/lưu (75 dòng) → `mo_project.js`; nhóm thu giọng (58 dòng) → `mo_take.js`. Không đổi hành vi, không sửa ca test nào.
### L4 – Không mất bài (`feat`)
- `mo_draft.js` (mới): giữ nháp trong trình duyệt theo mã dự án + `rev`, mở lại thì hỏi «Lấy lại bài chưa lưu?». Danh sách dự án báo «N dự án không đọc được» thay vì im lặng.
- Không làm: bản sao `project.prev.json` + màn khôi phục (file ghi trọn mới thay nên hiếm hỏng; lại phải giữ thêm giọng cũ).
- Thử: gõ → tắt ngang → mở lại đúng từng chữ; nháp của dự án A không hiện ở dự án B; `rev` đã đổi thì không đề nghị lấy nháp cũ.
### L5 – Quyết định phòng giọng (sau 3 video)
- Bạn chọn: giữ / chỉ giữ phần làm đẹp giọng / bỏ. Trước đó hoãn cả 7 việc lộ trình (C6b, C8, C9, C11, C12, C13, G3), trừ khi bạn gặp lỗi.
Hoàn tác: mỗi giai đoạn revert đúng 1 PR; không giai đoạn nào đổi định dạng `project.json`.

## Thứ tự làm (bạn chốt 24/12: cấu trúc và lỗ hổng trước, thử video sau)
| Đợt | Việc | Ai làm | File chạm |
|---|---|---|---|
| 1 ✅ #30 | L3 tách `mo_page.js` + `tests/test_cau_truc.py` (phần test của L2) | Claude | mo_page, mo_project, mo_take, video.html, AGENTS, tests |
| 2 ✅ | Phần còn lại của L2: cổng trong `pr.py` | Claude | scripts/pr.py, test_scripts, BUOI_THU, AGENTS |
| 3 | Vá lỗ hổng C15 (Claude) ✅ #32 · C14 (Gemini) chưa làm | cả hai | xem lộ trình `docs/plans/README.md` |
| 4 ✅ #31 | L1 tự chia cảnh | Claude | mo_core, mo_split, mo_page, video.html, tests |
| 5 | Mốc: 3 video thật | Bạn | – |
| 6 | L4 không mất bài · L5 chọn số phận phòng giọng | Claude · Bạn | mo_draft, mo_project, motion_store |

## Lỗ hổng tìm thấy khi soát 24/12 (đã tái hiện hoặc thấy rõ trong code)
- Không thấy đường cho người ngoài vào app: chặn Host/Origin lạ, `/media` có sandbox, key không trả ra web, tên file đều lọc.
- C14 (Gemini): FFmpeg trả chữ tiếng Việt mà `dsp.py` đọc theo bảng mã máy (cp1258) → độ dài ra 0 giây.
- C15 (Claude): cấu hình chat hỏng rồi lưu lại là mất key · dự án hỏng biến mất im lặng · máy chủ tắt thì trang báo «Failed to fetch» · `/api/upload` âm thanh không có trần dung lượng.
- C16 (Gemini): giọng đọc miễn phí edge-tts hỏng 1 đoạn là bỏ cả bài, cần tự thử lại.

## Chia PR thế nào
- 1 PR = 1 việc bạn thử được hoặc hoàn tác được riêng. Sửa nhỏ cùng khu vực thì gom 1 PR; tài liệu đi kèm tính năng, không mở PR riêng.
- Tách riêng khi: chỉ chuyển code, đụng dữ liệu đã lưu, đụng lõi âm thanh (Gemini).

## Đo lại (cuối tháng 1, 2, 3)
- Lỗi bạn gặp mà test không bắt · số phút/video · số mục chờ thử · số file chạm trần.

## Soát
- Lượt 1: bỏ đại tu và C6b; tách code chỉ khi việc kế tiếp cần.
- Gemini phản biện (5 ý): nhận tách `mo_page.js` trước khi thêm việc (L3 đứng trước L4); nhận dời «không mất bài» ra sau mốc, bác bỏ dời L1 (là lỗi bạn đang gặp); nhận rủi ro của bản sao dự án → bỏ hẳn phần đó; nhận trần 300 dòng của `routes/`, trừ file worklet, chặn `BLOCKED`; nhận bổ sung file chạm + mẫu `- [ ]`.
- Lượt soát sau Gemini: sửa câu «tắt trang là mất bài» (trang có hỏi trước khi đóng); nháp phải khớp `rev`; L3 không được sửa ca test để chứng minh không đổi hành vi.
