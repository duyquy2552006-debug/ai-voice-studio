---
name: kiem-tra
description: Cổng DoD của AI Voice Studio — chạy kiểm thử E2E và đóng gói lại VSIX nếu extension thay đổi. Dùng trước khi báo một task là xong, hoặc khi người dùng gõ /kiem-tra.
---

# /kiem-tra — Definition of Done (lớp 1: test)

Chạy từ thư mục gốc repo (tool PowerShell). Lớp 2 (app chạy thật) là `/verify`, dùng skill `run-studio`.

## 1. Kiểm thử E2E
```
.venv\Scripts\python.exe -u tests\test_studio_e2e.py
```
- **ĐẠT** khi output có cả `V8_SYNTAX_OK` và `ALL TESTS PASSED`.
- `V8_SYNTAX_OK` chỉ in khi máy có `%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe`. Thiếu dòng này mà vẫn có `ALL TESTS PASSED` → báo **ĐẠT MỘT PHẦN (bỏ qua kiểm tra cú pháp V8)**.
- Lỗi → giữ nguyên traceback, không tự đoán là "lỗi môi trường" khi chưa kiểm tra.

## 2. Quét key / secret
```
.venv\Scripts\python.exe scripts\scan_secrets.py
```
- **ĐẠT** khi in `SECRET_SCAN_OK`. `SECRET_SCAN_FAIL` → **KHÔNG ĐẠT**, dừng lại, báo file:dòng (giá trị đã được che). Không commit cho tới khi xử lý xong. Nếu là key thật: người dùng phải thu hồi key đó và tạo key mới.

## 3. Đóng gói VSIX (chỉ khi cần)
Chạy `git status --porcelain` và `git diff --name-only main...HEAD`. Nếu có đường dẫn bắt đầu bằng `vscode-voice-studio/` (bỏ qua `studio_root.json`):
```
.venv\Scripts\python.exe scripts\build_vsix.py
```

## 4. Báo cáo (tiếng Việt, kèm output thật)
```
/kiem-tra: ĐẠT | ĐẠT MỘT PHẦN | KHÔNG ĐẠT
- Test E2E: <2 dòng cuối output>
- Quét key: SECRET_SCAN_OK | SECRET_SCAN_FAIL (<file:dòng>)
- VSIX: đã build lại | không cần
- Lỗi (nếu có): <đoạn traceback liên quan>
```
