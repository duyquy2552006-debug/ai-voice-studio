# Bộ làm tập video: AI khác soát lời trước, máy soát hình sau, lỗi cũ không quay lại
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/soat-loi-tung-cau → refactor/bo-do-nghe-tap → feat/may-soat-tap (chỉ PR cuối truyền `--ke-hoach`) · PR: #52· Tạo: 2026-12-26 · Cập nhật: 2026-12-26

## Nhật ký
- 2026-12-26: đã thử máy soát hình trên bản B, C và soát lời từng câu trên A, B, C. · Bước tiếp: người dùng duyệt → GĐ1.
- 2026-12-26: người dùng duyệt cả kế hoạch và lời C mới. Xong code GĐ1. Câu lệnh soát phải giữ giọng khó tính: bản viết lại nhẹ hơn để lọt câu dở của bản A 3/6 lần, bản cuối bắt 6/6 và không chặn lời C mới lần nào (6 lần). · Bước tiếp: gộp PR 1 → GĐ2 dời đồ nghề.
- 2026-12-26: PR 1 đã gộp (#50). GĐ2 xong: bản C cũ làm lại bằng `scripts/tap/` giống hệt (25/25 khung, tiếng từng byte, 2006 khung). `tap.json` khai báo giọng, quãng nghỉ, tiếng động nên tập sau không phải viết Python. · Bước tiếp: gộp PR 2 → GĐ3 máy soát.
- 2026-12-26: PR 2 đã gộp (#51). GĐ3, GĐ4 xong. GĐ5: đọc giọng 1 lần ≈ 130đ (ước 110đ), xuất đúng 1 lần, 69,4 giây. Máy soát bắt 6 lỗi trước khi xuất; thêm luật «chữ chìm vào nền» vì nhìn tờ ảnh mới thấy. `cham_video.py video` → ĐẠT (nền 4,6 · hồn 4). So mù với bản cũ: 5/6 lượt chọn bản mới. 6/6 lượt hỏi «muốn lướt» trả lời không có, nhưng bản cũ cũng từng vậy nên không tính là bằng chứng. Chỗ còn yếu theo Gemini: đoạn vào thí nghiệm (giây 16–25), 3 ví dụ cuối hơi dài. Giọng đọc «Ở Mỹ á», «Không tin à» khác lời, giữ. · Bước tiếp: người dùng xem và cho sao.

## Bối cảnh
Người dùng: «muốn cách sửa lâu dài cho lần sau, sửa vậy lần sau bị lại thì cũng sửa tiếp vậy à».
**Kẹt ở đâu thật:** tập đầu phải xuất 5 lượt, có 8 file vá (`sua1..8.py`), vì lỗi chỉ lộ ra sau khi xuất và nhờ AI xem. Đồ nghề nằm trong thư mục của 1 tập (`workspace_data/outputs/tap_ao_trai/`, không vào git), tập sau phải chép tay.
**Đã thử (`thu_soat.py`, 7 giây/bản, 0đ, không AI):** móc vào hàm vẽ chữ và so khung hình 0,1 giây một lần. Trên bản C tự bắt được: thẻ căn cước «Người Khác» hiện 0,7 giây trong khi cần 1,0; phòng họp gần như đứng hình giây 21,0–32,1 (11,1 giây) – trùng hai chỗ Gemini chê; thêm đoạn cuối 55,5–66,8 chưa ai nêu. Bản B: phòng họp cũng 11,1 giây.
**Soát lời từng câu, đã thử (`soat_kich_ban.py`, Gemini, 3 lần/bài, khoảng 1 phút, 0đ):** cổng cũ chấm chung cả bài nên cho bản C qua. Chấm từng câu thì chỉ đọc chữ đã bắt được «Họ cho một sinh viên…» (2,0–2,3 điểm ở cả A, B, C) và «Mắt bạn tinh thật» (2,0–2,7 ở cả ba). Viết lại đoạn thí nghiệm bản C theo đó: 3–4 điểm, không lần nào bị nêu tụt nhịp nữa.
Tra ngoài: không thấy số liệu chính thức nào cho «đổi hình mỗi mấy giây»; các hướng dẫn chỉ nói tụt người xem sau đoạn mở là do nhịp chậm hoặc trả lời lâu – https://buffer.com/resources/the-creators-guide-to-youtube-shorts-analytics . Vì vậy ngưỡng là của mình, chỉnh theo số người xem thật.
Kiếm tiền: 1) có: bộ này chỉ giữ công cụ (vẽ người, xuất, soát), cảnh và lời mỗi tập viết mới 2) có, lời tự viết 3) có, máy soát bắt hình đứng lâu 4) không, nhân vật vẽ 5) có, dọc và ngang (ngang làm khi cần)
Thước đo: số phút làm 1 video (ít lượt xuất lại) và ⭐ Hình, ⭐ Giọng; loại 📱 9:16 trước.

## Các hướng đã cân
| Hướng | Lợi | Rủi ro |
|---|---|---|
| KHÔNG CODE: danh sách nhắc trong spec, Claude tự nhớ | 0 công | đã có bài học mà vẫn sót; không đo được |
| Sửa riêng bản C | nhanh | tập sau bị lại, đúng điều người dùng chê |
| Chỉ thêm soát lời từng câu | rẻ nhất, chặn chỗ chán trước khi tốn công | không thấy lỗi chữ nhỏ, hình đứng, giọng đọc sai |
| **Soát lời từng câu + máy soát hình, tiếng + bộ đồ nghề dùng chung, bản C là phép thử đầu tiên** | chặn cả hai loại; lỗi đo được thì không lọt lần hai | không bắt được «nhạt, không buồn cười» |

## Các bước
| GĐ | Làm | File | Chờ |
|---|---|---|---|
| 1. AI khác soát lời từng câu (PR 1) | `cham_video.py loi` chấm thêm từng câu, 3 lần. Máy tự tách và đánh số câu (dòng dài thì tách theo dấu chấm, không tách số thập phân), chỉ chạy khi vòng chấm chung đã qua, dưới 2 lượt đủ → CHƯA CHẤM ĐƯỢC. Câu có điểm giữa < 3, hoặc bị nêu tụt nhịp ≥ 2/3 lần → CHƯA ĐẠT, in rõ câu nào. ≥ 3 câu liền điểm 3 → nhắc, không chặn. Tối đa 3 vòng, không lên thì bỏ câu hoặc đổi ý. Đạt rồi **bạn đọc lời và gật** mới đọc giọng | `scripts/cham_video.py`, mới `scripts/prompts/cham_tung_cau.txt`, `tests/test_cham_video.py`, `tests/mau_cham/tung_cau.txt`; `docs/DECISIONS.md`, `docs/specs/kenh_cam_xuc.md` | – |
| 2. Bộ đồ nghề (PR 2, chỉ dời chỗ) | Dời phần dùng chung vào `scripts/tap/`: vẽ người và phông, trang xem, ghép tiếng, tiếng động, xuất, tờ ảnh soi. Riêng mỗi tập giữ ở thư mục tập: lời, cảnh, bảng nghỉ, bảng tiếng động. Phông chữ dùng `static/fonts/`; độ to vẫn qua `dsp.py`. Dữ liệu tập chuyển (chép) sang `workspace_data/tap/<tên>/` vì `outputs/` là vùng tạm; thêm `workspace_data/tap/` vào `.gitignore`. Kiểm cú pháp V8 cho `scripts/tap/*.js` + 1 tập giả tí hon | mới `scripts/tap/{ve.js,video.html,tieng.py,dong.py,xuat.py,soi.py}`, `tests/test_tap.py`; `docs/DECISIONS.md` | – |
| 3. Máy soát hình, tiếng (PR 3) | **Hình:** chữ quá nhỏ; chữ hiện ngắn hơn 0,3 giây + số chữ cái ÷ 15; chữ đè nhau; chữ ra ngoài khung; hình ít đổi > 5 giây. **Tiếng:** tiếng động đè chữ đang đọc; đọc sai (tách từ `motion_review._hear` một hàm nhận file tiếng + `.srt`, nghe cả bài 2 lượt ngay sau khi ghép tiếng, chỉ báo lỗi có ở cả hai; hết lượt Gemini thì báo «chưa nghe được», không cho qua im lặng). Còn lỗi nặng thì `xuat.py` không xuất; cố ý thì ghi `bo_qua.json` kèm lý do. Luật là hàm thuần để GitHub test được | mới `scripts/tap/{soat.js,soat.py}`, `tests/test_soat_tap.py`; sửa `scripts/tap/xuat.py`, `routes/motion_review.py` | 2 |
| 4. Sổ lỗi (cùng PR 3) | Bảng trong spec: lỗi bị chê · bằng chứng · luật nào bắt. Lỗi mới có thật mà đo được → **thêm luật + test trước, sửa video sau** | `docs/specs/kenh_cam_xuc.md`, `AGENTS.md` (1 dòng) | 1, 3 |
| 5. Bản C đi trọn quy trình | Lời mới qua GĐ1 → **bạn gật** → đọc giọng 1 lần ≈ 110đ (9 câu mới, còn lại dùng giọng cũ) → vẽ lại cảnh thí nghiệm → soát sạch → xuất 1 lần | `workspace_data/tap/vay-nham/` | lời: 1 · hình: 3 |

Ngưỡng nằm trong 1 bảng theo loại video: ngắn dọc (61–80 giây, chữ ≥ 44 px) và dài ngang (không giới hạn 80 giây, cỡ chữ tính theo chiều cao khung).
KHÔNG làm: đưa vào app (BUOI_THU còn 9 mục chưa thử), nút tạo hàng loạt, khuôn cảnh điền chữ, máy chấm hài, sửa bản A và B, xóa thư mục cũ.
**Xin phép luôn:** (0) làm bộ này dù BUOI_THU còn 9 mục chưa thử (`--van-lam`), và cho vẽ nhân vật 2D ngoài app ở mọi tập, không riêng tập đầu; (1) nới trần «video tối đa 3 bản» cho bản C đúng 1 lượt nữa; (2) bấm 🔊 1 lần ≈ 110đ, trong 70 lần đã cho, sau khi bạn gật lời.
Hoàn tác: 3 PR riêng, gỡ bằng `git revert`; bản C cũ giữ ở `video/ban_4/`.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`. Test cài lỗi cố ý, máy phải bắt đủ và bản sạch phải im (GĐ3): chữ 30 px, chữ dài hiện 0,5 giây, hai chữ đè nhau, chữ ngoài khung, hình đứng 6 giây, tiếng «vút» đè chữ đọc; lời dán thô một dòng dài, CRLF; `bo_qua.json` có và thiếu lý do; `xuat.py` dừng khi còn lỗi nặng; AI nghe giả báo sai 1/2 lượt thì im, 2/2 thì báo.
- GĐ1: AI giả cho câu 2 điểm → CHƯA ĐẠT và nêu đúng câu; bị nêu tụt 1/3 lần → im; thiếu câu hoặc số câu lạ trong trả lời → bỏ lượt đó. Chạy thật: lời A, B, C cũ phải bị chặn, lời C mới phải qua.
- GĐ2: xuất lại bản C cũ bằng bộ mới: cùng số khung, 20 khung lấy mẫu giống hệt từng điểm ảnh, tiếng giống từng mẫu.
- Bản C cũ: phải báo thẻ căn cước và phòng họp. Bản C mới: 0 lỗi nặng, `ffprobe` 1080×1920, 61–70 giây; `cham_video.py video` → ĐẠT. Hỏi lại câu «muốn lướt chỗ nào» 6 lượt chỉ để báo số (trước 5/6), không để sửa tiếp.
- PR 3 đụng `routes/motion_review.py` → thêm `/verify` → `SMOKE_OK`; PR 1, 2 không cần.
Gemini phản biện lần 1: nhận 5/5 (đổi `chore` thành `feat` và xin phép rõ; tách PR; luật hình test được trên GitHub; nghe cả bài 2 lượt; ngưỡng theo loại video).
Gemini phản biện lần 2: nhận 5/5 (hàm nghe riêng cho file tiếng, cách tách câu, 3 nhánh cho 3 PR, thêm test cho PR 2, chuyển dữ liệu tập khỏi vùng tạm).
Lượt soát sau Gemini: chạy thật lời C mới 3 lần: không câu nào < 3, không câu nào bị nêu 2/3 lần → qua được mức chặn; cùng mức đó chặn đúng cả A, B, C cũ.
Qua các lượt soát: đã đổi từ «sửa riêng bản C» sang quy trình cho mọi tập; người dùng góp ý đưa AI khác soát lời lên đầu; bỏ luật «thí nghiệm ≤ 10 giây» vì điểm từng câu bắt đúng hơn; bỏ khuôn cảnh điền chữ vì dễ giống nhau hàng loạt.
