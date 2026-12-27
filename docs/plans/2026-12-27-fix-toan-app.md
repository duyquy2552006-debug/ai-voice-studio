# Sửa hết lỗi đã tìm thấy, làm app dễ bảo trì và dễ mở rộng
Trạng thái: Xong #57–#65 · Người làm: Claude + Gemini (GĐ7)
Nhánh: mỗi GĐ 1 nhánh · PR: — · Tạo: 2026-12-27 · Cập nhật: 2026-12-27

## Nhật ký
- 2026-12-27: 3 agent soát cả app, Claude chạy lại các lỗi nặng · Bước tiếp: người dùng duyệt.
- 2026-12-27: người dùng duyệt cả kế hoạch, tự gộp khi xanh, chỉ dừng cho nghe so độ to · Bước tiếp: GĐ0 soát và gộp PR #57.
- 2026-12-27: đã `/code-review` PR #57, ra 5 lỗi quan trọng, ghi ở spec mục 0, **chưa sửa lỗi nào** · Bước tiếp: ở nhánh `feat/kho-3d-phim` sửa R1–R5 (test đỏ trước) → `/kiem-tra` → review lại phần sửa → `pr.py xong 57` → đóng kế hoạch cũ → mở đợt 1 (GĐ1, 2 giao 2 agent `lam-gd`, GĐ3 Claude làm).
- 2026-12-27: **GĐ0 xong**: sửa R1–R5, soát lại phần sửa (thêm 1 lỗi, đã sửa), gộp PR #57 · Bước tiếp: đợt 1, GĐ1 và GĐ2 giao 2 agent, GĐ3 Claude làm.
- 2026-12-27: đợt 1 **dừng giữa chừng** vì người dùng đổi tài khoản. GĐ3 ở nhánh `fix/bo-lam-phim-loi`: đã viết nhạc trong `tieng.py` (P1, P5, B2), dấu giọng (P6), dấu lời (P7); `tests/test_tap_nhac.py` còn đỏ ở ca «to dần», các test sau nó chưa chạy tới; chưa làm P2, P3, P4, P8, B8, M8 phần `doc.py`. GĐ1 (`fix/phong-video-loi-dung-that`), GĐ2 (`fix/may-chu-doc-chu`) giao agent, đã cho ngưng, bản dở nằm trong `.claude/worktrees/` · Bước tiếp: xem `git worktree list` coi 2 agent làm tới đâu rồi giao tiếp, xong GĐ3.
- 2026-12-27: **đợt 1 xong**: GĐ1 gộp PR #58, GĐ2 gộp PR #59 (soát ra 9 lỗi, sửa 7; giờ chờ của `doc.py` sửa ở GĐ3, lỗi mã chữ Windows cũ của `dsp.py` để GĐ7), GĐ3 ở nhánh `fix/bo-lam-phim-loi` (soát ra 4 lỗi, đã sửa; `KIEM_KHO: SẠCH`, phim phác thật vẽ lại giống bản cũ từng điểm ảnh) · Bước tiếp: gộp GĐ3 → đợt 2: GĐ4 làm bản nghe so độ to rồi **dừng chờ người dùng**, GĐ5 giao agent.
- 2026-12-27: GĐ3 gộp PR #60. GĐ4 xong code ở nhánh `fix/do-to-tieng`: 6 tập thật đo −14,0 (trước −15,2…−15,7), bài 10 phút chuẩn tiếng mất 51 giây (trước 44); file nghe so ở `workspace_data/tap/_nghe_do_to/`. GĐ5 gộp PR #62 (10.690 ảnh so trước/sau giống hệt) · Bước tiếp: người dùng nghe so, ưng thì gộp GĐ4 (PR #61) → GĐ6.
- 2026-12-27: người dùng nghe so và ưng độ to, GĐ4 gộp PR #61. GĐ6 xong code ở nhánh `feat/mot-lenh-lam-tap`: `scripts/tap/lam_tap.py` · Bước tiếp: gộp GĐ6 → chuyển GĐ7 cho Gemini.
- 2026-12-27: GĐ6 gộp PR #63 (soát ra 5 lỗi, đã sửa). Phần của Claude xong hết · Bước tiếp: GĐ7 do Gemini làm theo `2026-12-27-fix-ten-bai-tieng-viet.md`, gộp xong thì đóng cả 2 kế hoạch.
- 2026-12-27: GĐ7 Gemini làm (PR #65), Claude soát không thấy lỗi quan trọng, đo lại 4 ca đều đúng. **Kế hoạch xong hết** · Bước tiếp: không còn.

## Bối cảnh
**Kẹt ở đâu thật:** 32 bộ test và chạy thử đều xanh mà vẫn có 25 lỗi, 17 cái đã chạy thử ra lỗi. Test thiếu các ca người dùng thật hay gặp. Danh sách mã G, M, P, B: [../specs/loi_toan_app.md](../specs/loi_toan_app.md).
Thước đo (docs/PRODUCT.md): số phút làm 1 video, ⭐ Giọng · Loại: ngắn và dài
Tra ngoài: không cần – sửa lỗi | dọn code
Kiếm tiền: 1) gộp công cụ, không làm khuôn cảnh; lời, cảnh, nhạc mỗi tập vẫn viết mới 2) không đổi nội dung 3) không đổi hình 4) không liên quan 5) giữ cả 16:9 và 9:16

## Hướng
| Hướng | Lợi | Công | Rủi ro |
|---|---|---|---|
| A. Không code: né lỗi bằng danh sách nhắc | thấp, dễ quên | ít | mất tiền giọng, xuất nhầm tiếng |
| B. Chỉ vá 25 lỗi | app chạy đúng | vừa | chỗ chép lặp lại đẻ lỗi cũ |
| **C. Vá lỗi, rồi gộp đúng những chỗ chép lặp đã đẻ ra lỗi** | chạy đúng, làm tập mới nhanh hơn | vừa+ | giữ bằng so hình trước/sau |
| D. Viết lại app | sạch | rất lớn | mất thứ đang chạy tốt |
Chọn C.

## Các giai đoạn
| GĐ | Làm (mã trong spec) | File chạm | Ai | Chờ | Đợt |
|---|---|---|---|---|---|
| 0 | Soát và gộp nhánh kho 3D đang mở, đóng các kế hoạch đã xong hoặc đã bỏ | docs, git | Claude | – | 0 |
| 1 | G1–G6 | `static/` | agent | 0 | 1 |
| 2 | M1, M3 (tạm), M4–M11 trừ phần `doc.py` | `vi_text`, `tts_engine`, `routes/` trừ export, `.bat`, `.sh`, extension, `pr.py` | agent | 0 | 1 |
| 3 | P1 (làm trước), P2–P8, B2, B8, phần `doc.py` của M8 | `scripts/tap/`, kho riêng | Claude | 0 | 1 |
| 4 | M2, B6 | `routes/am_thanh.py`, `motion_export.py`, `xuat.py` | Claude | 2, 3 | 2 |
| 5 | B4, B5 | `static/motion/`, `motion_store.py` | agent | 1, 2 | 2 |
| 6 | B3: 1 lệnh thay 17 lệnh | `scripts/tap/lam_tap.py` | Claude | 3, 4 | 3 |
| 7 | M3 (gốc) | `dsp.py`, `tests/test_dsp.py` | Gemini | 4 | cuối |

- **Mỗi lỗi: viết test trước, thấy đỏ, rồi mới sửa.** `.bat` và extension không có test tự động được thì thử tay, ghi lại cách thử. Lỗi «nghi» chỉ thêm lưới đỡ.
- Agent đợt 1 mỗi người một thư mục làm việc riêng (worktree); GĐ3, 6 làm ở thư mục chính vì kho 3D là kho git riêng.
- **GĐ4** đổi độ to: người dùng nghe so bản cũ/mới 1 lần rồi mới gộp.
- **GĐ5** đo bằng mã ảnh: mọi loại cảnh × 5 kiểu × 2 khung trước và sau phải giống hệt.
- **Hoàn tác:** mỗi GĐ 1 PR, hoàn lại PR đó; kho 3D hoàn lại commit riêng của nó. Dự án và tập cũ vẫn mở được.

**KHÔNG làm:** nút mới, viết lại app, gỡ code lõi, tách hàm dài chưa gây lỗi, đổi giọng. B1 làm cùng tập kế tiếp. **Cần xin phép:** không có; không tốn tiền.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` · `/verify` → `SMOKE_OK` · GĐ3, 6 thêm `KIEM_KHO: SẠCH`

Claude phản biện (kèm 1 agent `Plan`): nhận gần hết, đáng nhất: chờ 180 giây sẽ đụng mức 150 giây của `doc.py`; dấu giọng mới sẽ chặn mọi tập cũ; không tắt máy chủ cũ thì code mới không chạy; luật ngày mới phá test đang có. Bác 1 ý: «hoãn B3 vì là tính năng mới», vì đây là lệnh gộp cho Claude chạy, không thêm gì vào app.
Lượt soát sau phản biện: thứ tự GĐ3 đổi thành P1 trước P6; phần `doc.py` dời từ GĐ2 sang GĐ3 để không trùng file.
Qua các lượt soát: đã đổi từ 8 GĐ gồm gỡ 480 dòng lõi và gộp file tập sang chỉ sửa lỗi có bằng chứng và gộp chỗ chép lặp đã đẻ ra lỗi.
