# Quy trình 2 tác tử: Claude + Gemini (Antigravity)
Trạng thái: Xong · Người làm: Claude
Nhánh: chore/quy-trinh-2-tac-tu · PR: #5 · Tạo: 2026-11-27 · Cập nhật: 2026-11-27

## Nhật ký
- 2026-11-27: Sửa xong AGENTS/GEMINI/settings/README/_MAU/session_brief/cheat sheet. Rào `Edit(dsp.py)` bị deny ngay trong phiên. `/code-review low`: thêm deny `Write` 3 file lõi, regex Người làm bỏ qua giá trị mẫu. `kiem_tra` DAT. Tạo PR #5.
- 2026-11-27: Người dùng chỉnh: Gemini **chỉ làm âm thanh**. Sửa AGENTS/GEMINI/cheat sheet/C1: lộ trình, merge `main` vào nhánh, xung đột tài liệu, merge PR → Claude; Gemini ghi nhu cầu API/UI trong mô tả PR. 
- 2026-11-27: Người dùng cho phép lâu dài: kiểm chứng xanh → Claude tự commit/push/PR/review/merge. Ghi vào AGENTS.md + allow rule (deny force-push vẫn ưu tiên). `/code-review low` PR #5: không lỗi → tự merge. · Bước tiếp: Gemini sửa PR #2 → Claude review → merge → N1.

## Bối cảnh
Người dùng chốt: lõi âm thanh do Gemini/Antigravity làm, Claude không sửa. Rà soát nhiều vòng có kiểm chứng tìm ra 4 lỗ hổng:
1. Hai tác tử dùng chung một thư mục (`git worktree list` chỉ có 1) → chạy cùng lúc là đổi nhánh của nhau.
2. PR lõi #3, #4 merge không qua review → `_TAG_PROTECT_RE` trùng regex của PR #2.
3. Lõi có tính năng mới (`warnings`, `normalized_text`, `deess`) nhưng không ai nối ra API/UI, vì không có chỗ giao việc.
4. Hook đầu phiên không hiện PR đang mở → không biết bên kia đang làm gì.

## Phạm vi
- Làm: mục "Phân công" trong `AGENTS.md`; phần phối hợp trong `GEMINI.md`; deny `Edit` 3 file lõi; cột "Người làm" + kiểm kê lộ trình; trường Người làm trong `_MAU.md`; `session_brief.py` in PR đang mở và người làm; 1 đoạn trong cheat sheet.
- KHÔNG làm: tách file test theo tác tử (git vẫn tự merge, chỉ tách khi xung đột lặp lại); worktree riêng cho Gemini (cần `.venv` thứ hai, quy tắc "không chạy song song" là đủ); động vào nhánh PR #2 (đã giao Gemini).

## Các bước
- [x] `AGENTS.md`, `GEMINI.md`, `docs/LAM_VIEC_VOI_CLAUDE.md`.
- [x] `.claude/settings.json`: deny `Edit(...)` + `Write(...)` cho `dsp.py`, `tts_engine.py`, `vi_text.py`.
- [x] `docs/plans/README.md` (Người làm + kiểm kê), `_MAU.md`.
- [x] `scripts/session_brief.py`: PR đang mở (timeout 5s, im lặng nếu lỗi) + Người làm.
- [x] Kiểm chứng + `/code-review low` (không lỗi) → tự merge PR #5.

## File ảnh hưởng
- `AGENTS.md`, `GEMINI.md`, `.claude/settings.json`, `docs/plans/README.md`, `docs/plans/_MAU.md`, `docs/LAM_VIEC_VOI_CLAUDE.md`, `scripts/session_brief.py`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`
- `session_brief.py` → có dòng `[PR đang mở] #2 …`
- Thử Edit `dsp.py` với `old_string` không tồn tại → bị deny (nếu không bị chặn thì file vẫn không đổi; khi đó kiểm lại ở phiên sau)
- Không cần `/verify`: không đổi hành vi app.
