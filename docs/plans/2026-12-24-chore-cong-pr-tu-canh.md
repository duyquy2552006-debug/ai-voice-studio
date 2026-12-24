# Máy tự canh trong `pr.py mo` (L2, đợt 2)
Trạng thái: Đang làm · Người làm: Claude
Nhánh: chore/cong-pr-tu-canh-2 · PR:  #33· Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: xong cổng trong `pr.py`, `BUOI_THU.md` đổi sang ô `- [ ]`, test trong `test_scripts.py` · Bước tiếp: mở PR, `/code-review`, merge.
- 2026-12-24: sửa sau review: đếm lại mục chờ thử sau khi gộp main; `smoke_studio.py` tự dừng sau 600 giây và tự dọn · Bước tiếp: người dùng thử theo `BUOI_THU.md`

## Bối cảnh
Phần còn lại của L2 trong [lộ trình bền vững](../specs/lo_trinh_ben_vung.md) (`tests/test_cau_truc.py` đã có).
Hai luật trước đây chỉ nhờ trí nhớ: thử phòng video bằng Edge trước khi mở PR, và không làm tính năng mới khi còn quá 5 mục chờ thử.

## Phạm vi
- Làm: `pr.py mo` tự canh hai luật trên; `--van-lam "lý do"` khi người dùng đồng ý làm tiếp.
- KHÔNG làm: đổi `pr.py xong`, CI.

## Các bước
- [x] Mỗi mục chờ thử trong `BUOI_THU.md` là một dòng `- [ ] **Tên**`
- [x] Cổng mục chờ thử (title `feat`) và cổng smoke (chạm phòng video) + test
- [x] Cập nhật `AGENTS.md`
- [ ] PR + review + merge

## File ảnh hưởng
- `scripts/pr.py`, `scripts/smoke_studio.py`, `tests/test_scripts.py`, `docs/BUOI_THU.md`, `AGENTS.md`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`
- Cổng smoke đã chạy thật 1 lần bằng Edge (24/12). Ép dừng ở giây thứ 6: báo `SMOKE_FAIL`, dọn sạch, nhả cổng 8799.
