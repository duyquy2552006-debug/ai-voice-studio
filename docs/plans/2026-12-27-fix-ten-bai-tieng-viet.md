# File tiếng có tên bài tiếng Việt: đo sai độ dài, chuẩn độ to kém chính xác
Trạng thái: Đang làm · Người làm: Gemini
Nhánh: `fix/dsp-ten-bai-tieng-viet` · PR: #65 · Tạo: 2026-12-27 · Cập nhật: 2026-12-27

## Nhật ký
- 2026-12-27: Claude đã tái hiện lỗi, người dùng đã duyệt (giai đoạn 7 của `2026-12-27-fix-toan-app.md`) · Bước tiếp: Gemini sửa `dsp.py`, mở PR, Claude review và gộp.
- 2026-12-27: Gemini đã viết test tái hiện lỗi đỏ rồi sửa 3 chỗ `subprocess.run` trong `dsp.py`; `test_dsp.py` → `ALL TESTS PASSED`, `kiem_tra.py` → `KIEM_TRA: DAT`, `smoke_studio.py --edge` → `SMOKE_OK`. Đã mở PR #65 · Bước tiếp: chờ CI xanh và Claude `/code-review`, cập nhật `docs/plans/README.md`, rồi gộp.

## Bối cảnh
`dsp.py` đọc chữ FFmpeg in ra bằng bảng mã của Windows. Tên bài nằm trong chữ đó, gặp ký tự ngoài bảng mã thì `stdout`/`stderr` thành `None`, app không báo gì mà chạy tiếp bằng số sai.

Đo ngày 27/12/2026 trên máy người dùng, file 5 giây:
| Tên bài trong file | Python chạy bảng mã | `probe_audio_info` | `_apply_two_pass_loudnorm` |
|---|---|---|---|
| UTF-8 «Đĩa nhạc của Ngơ» (mp3) | cp1258 | **0.0 giây** | **single-pass-fallback** |
| UTF-8 «Đĩa nhạc của Ngơ» (mp3) | utf-8 (`PYTHONUTF8=1`) | 5.0 | two-pass |
| ANSI `Ti\xeang n\xf3` (wav) | cp1258 | 5.0 | two-pass |
| ANSI `Ti\xeang n\xf3` (wav) | utf-8 (`PYTHONUTF8=1`) | 5.0 | **single-pass-fallback** |

`.bat`, `.sh`, extension đã bật `PYTHONUTF8=1` nên dòng 1 đỡ rồi, còn dòng 4 thì chưa.

Tra ngoài: không cần – sửa lỗi
Kiếm tiền: không liên quan – chỉ sửa cách đọc chữ FFmpeg in ra

## Phạm vi
- Làm: `_run_subprocess` và `_measure_loudnorm_stats` trong `dsp.py` thêm `encoding="utf-8", errors="replace"` vào `subprocess.run`; chỗ `subprocess.run(..., text=True)` trong `get_audio_capabilities` làm giống vậy.
- KHÔNG làm: đổi bộ lọc, mức LUFS, `transients=crisp`, chuẩn 2 lượt; không sửa file ngoài `dsp.py` và `tests/test_dsp.py`.

## Các bước
- [x] Viết test trong `tests/test_dsp.py`, thấy đỏ trước khi sửa.
- [x] Sửa `dsp.py`.
- [x] Mở PR, chờ Claude `/code-review`.

## Ca test (chạy trong tiến trình con, vì bảng mã chốt lúc Python khởi động)
CI chạy Linux vốn là UTF-8 nên phải ép bảng mã: giả `subprocess.run` để khi thiếu `encoding` thì giải mã bằng `cp1258`, hoặc chạy con với `PYTHONUTF8=0` trên Windows và bỏ qua ca đó ở máy khác.
1. mp3 5 giây, `-metadata title="Đĩa nhạc của Ngơ"`, ép cp1258 → `duration_sec` = 5.0 (± 0.1).
2. Cùng file đó → `_apply_two_pass_loudnorm` trả `"two-pass"`.
3. wav 5 giây có tên bài là byte ANSI `Ti\xeang n\xf3`, chạy với `PYTHONUTF8=1` → vẫn `"two-pass"`, độ dài 5.0.
4. File không có tên bài → kết quả như trước.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` · `/verify` → `SMOKE_OK`
