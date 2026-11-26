---
name: verify
description: Chạy kiểm thử E2E của AI Voice Studio và đóng gói lại VSIX nếu extension thay đổi. Dùng trước khi báo một task là xong, hoặc khi người dùng gõ /verify.
---

# /verify — Definition of Done của AI Voice Studio

Chạy từ thư mục gốc repo (tool PowerShell).

## 1. Kiểm thử E2E
```
.venv\Scripts\python.exe -u tests\test_studio_e2e.py
```
- **ĐẠT** khi output có cả `V8_SYNTAX_OK` và `ALL TESTS PASSED`.
- `V8_SYNTAX_OK` chỉ in khi máy có `%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe`. Thiếu dòng này mà vẫn có `ALL TESTS PASSED` → báo **ĐẠT MỘT PHẦN (bỏ qua kiểm tra cú pháp V8)**, không báo đạt trọn.
- Lỗi → giữ nguyên traceback, không tự đoán là "lỗi môi trường" khi chưa kiểm tra.

## 2. Đóng gói VSIX (chỉ khi cần)
Chạy `git status --porcelain` và `git diff --name-only main...HEAD`. Nếu có đường dẫn bắt đầu bằng `vscode-voice-studio/` (bỏ qua `studio_root.json`):
```
.venv\Scripts\python.exe scripts\build_vsix.py
```

## 3. Báo cáo (tiếng Việt, ngắn)
```
/verify: ĐẠT | ĐẠT MỘT PHẦN | KHÔNG ĐẠT
- Test E2E: …
- VSIX: đã build lại | không cần
- Lỗi (nếu có): <đoạn traceback liên quan>
```
