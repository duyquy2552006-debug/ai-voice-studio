# Bỏ bước Gemini soát code khỏi quy trình
Trạng thái: Đang làm · Người làm: Claude
Nhánh: chore/bot-gemini-soat-code · PR: #35· Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: đã sửa luật, script, test · Bước tiếp: mở PR, `/code-review`, merge khi xanh; rồi quay lại việc đọc bằng giọng của bạn.

## Bối cảnh
Bạn thấy quy trình gọi Gemini quá nhiều. Đo 23–24/12 ở repo này: 11 lượt (soát diff 5, phản biện kế hoạch 4, nghĩ hướng 2). Soát diff trùng với `/code-review`.
Bạn chốt: chỉ bỏ soát diff, hai bước còn lại vẫn hữu dụng.

## Phạm vi
- Làm: Claude không tự gọi `--review-diff`; `hoi_gemini.py` chọn cố định Neon High và ghi token mỗi lượt vào `workspace_data/.hoi_gemini/luot.jsonl`.
- KHÔNG làm: đổi điều kiện của `--ideas`/`--review-plan`; xóa chế độ `--review-diff`; đổi phân công lõi âm thanh; đụng Gemini trong app.

## Các bước
- [x] Luật: `AGENTS.md`, skill `len-ke-hoach`, agent `soat-loi`, `LAM_VIEC_VOI_CLAUDE.md`, `DECISIONS.md`
- [x] `scripts/hoi_gemini.py` + ca test trong `tests/test_scripts.py`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`. Không cần `/verify`: hành vi app không đổi.
- Hoàn tác: gỡ 1 PR.
