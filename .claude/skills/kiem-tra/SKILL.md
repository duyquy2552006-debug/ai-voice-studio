---
name: kiem-tra
description: Cổng DoD của AI Voice Studio — build lại VSIX + mọi tests/test_*.py + quét key, gộp trong 1 lệnh. Dùng trước khi báo một task là xong, hoặc khi người dùng gõ /kiem-tra.
---

# /kiem-tra — Definition of Done (lớp 1)

Chạy 1 lệnh từ gốc repo (tool PowerShell):
```
.venv\Scripts\python.exe scripts\kiem_tra.py
```
Script tự chạy mọi `tests/test_*.py` (mỗi file phải in `ALL TESTS PASSED`), `scripts/scan_secrets.py` và `scripts/build_vsix.py` (luôn build lại trước test). Trên CI (`CI=true`) thiếu V8 = `KHONG_DAT`.

- `KIEM_TRA: DAT` → đạt.
- `DAT_MOT_PHAN` → máy thiếu VS Code nên bỏ qua kiểm tra cú pháp V8. Báo nguyên văn.
- `KHONG_DAT` → script in thêm 40 dòng cuối của bước hỏng. Giữ nguyên traceback, không đoán "lỗi môi trường" khi chưa kiểm tra.
  - Nếu `SECRET_SCAN_FAIL`: dừng, không commit. Nếu là key thật thì người dùng phải thu hồi key đó và tạo key mới.

Báo cáo: dán nguyên khối 4 dòng script in ra (cộng phần lỗi nếu có). Lớp 2 (app chạy thật) là `/verify`.
