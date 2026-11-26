# Làm việc với Claude — Cheat sheet

## 1. Mẫu yêu cầu (copy rồi điền)
```
Mục tiêu:     <muốn đạt được gì, cho ai dùng>
Khu vực:      <file/tab/endpoint liên quan, nếu biết>
Xong khi:     <tiêu chí kiểm tra được>
Ràng buộc:    <vd: không thêm thư viện, giữ -16 LUFS>
```
Ví dụ:
```
Mục tiêu:  thêm nút "Tải tất cả" ở Tab Polish để tải mọi file đã xử lý thành 1 zip
Khu vực:   static/app.js, static/index.html, server.py (/api/polish-batch)
Xong khi:  bấm nút ra file .zip đủ file; /verify đạt
Ràng buộc: không thêm thư viện Python mới
```

## 2. Vòng làm việc
```
Bạn yêu cầu ─► Claude phân loại
   ├─ Nhỏ (1 file, rõ ràng)         → làm luôn
   ├─ Vừa/lớn (nhiều module, API,   → lên kế hoạch → bạn duyệt
   │   DSP, invariant)
   └─ Mơ hồ                         → hỏi ≤3 câu
─► Claude tạo nhánh feat/… fix/… từ main
─► Sửa code ─► /verify
─► Claude báo: đã đổi gì · kết quả test · rủi ro
─► Bạn xem diff ─► "commit" ─► "merge"
```

## 3. Câu lệnh ngắn bạn có thể nói
| Bạn nói | Claude làm |
|---|---|
| `commit` | commit trên nhánh hiện tại, message Conventional tiếng Việt |
| `merge` | squash vào `main` (1 task = 1 commit), xóa nhánh |
| `bỏ nhánh này` | hỏi xác nhận rồi quay về `main`, xóa nhánh |
| `/verify` | chạy test E2E + build VSIX nếu sửa extension |
| `nhớ rằng …` | lưu vào memory cho các phiên sau |

## 4. Khi nào bật Plan mode (Shift+Tab)
- Sửa từ 2 module trở lên, đổi API `server.py`, đụng chuỗi DSP (`rubberband`, `loudnorm`).
- Khi bạn chưa chắc cách làm và muốn xem phương án trước.
- Sửa nhỏ, rõ ràng → không cần.

## 5. Lệnh hữu ích khác
- `/code-review` — soát lỗi diff hiện tại trước khi merge.
- `/simplify` — dọn code vừa sửa cho gọn.
- `/run` — chạy app thật để xem thay đổi.
- `/clear` — bắt đầu phiên mới khi đổi sang chủ đề khác.

## 6. Mẹo để Claude làm tốt nhất
- **1 task = 1 nhánh = 1 phiên.** Đổi chủ đề hẳn thì `/clear`.
- **Dán log lỗi đầy đủ** (cả traceback), đừng tóm tắt.
- **Nêu tên file** nếu bạn biết — Claude đỡ phải tìm.
- **Nói rõ "xong khi"** — Claude dựa vào đó để tự kiểm tra.
- Không ưng kết quả → nói cụ thể chỗ nào sai, thay vì "làm lại".
