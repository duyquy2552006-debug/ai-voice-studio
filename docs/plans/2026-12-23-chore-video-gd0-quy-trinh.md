# GĐ0 Video kiến thức: mang quy trình repo video sang
Trạng thái: Xong #17 · Người làm: Claude
Nhánh: feat/video-gd0 · PR: #17 · Tạo: 2026-12-23 · Cập nhật: 2026-12-23

## Nhật ký
- 2026-12-23: viết xong tài liệu + skill + 2 agent + `scripts/hoi_gemini.py` + test; `/kiem-tra` → DAT; `--review-plan` chạy thật (174 s, không đổi file). Gemini góp ý (chưa sửa spec):
  - [Cao] GĐ2 + GĐ3 gọi `apply_vocal_dsp` 2 lượt → nén kép; nên xử lý 1 lượt từ bản gốc, nhớ `sample_rate=48000`.
  - [Cao] MP4/.srt để ở `workspace_data/outputs/` sẽ bị dọn sau 24 giờ → nên để `workspace_data/motion/<id>/exports/`.
  - [Vừa] Bảng Chia việc thiếu file (.gitignore, server.py ở GĐ5, endpoint settings) · [Vừa] tách GĐ2 và `mo_core.js` · [Thấp] bỏ nhánh VP9/IVF.
- 2026-12-23: kiểm 2 ý [Cao] trên code (dsp.py `acompressor` luôn bật; common.py dọn `outputs/` sau 24 giờ) → đúng, đã sửa spec GĐ3 + DECISIONS · Bước tiếp: `pr.py mo`, review, merge; 3 ý còn lại xét khi làm GĐ2/GĐ3.

## Bối cảnh
Spec đã duyệt: [docs/specs/video_kien_thuc.md](../specs/video_kien_thuc.md) (mục «GĐ0»). Repo này chưa có PRODUCT/BUOI_THU/DECISIONS, skill lên kế hoạch, agent làm GĐ, và cách nhờ Gemini phản biện (chỉ đọc). GĐ0 chép quy trình từ repo app-gh-p-video, rút gọn cho repo này.

## Phạm vi
- Làm: `docs/PRODUCT.md`, `docs/BUOI_THU.md`, `docs/DECISIONS.md`, `docs/specs/video_kien_thuc.md`, `.claude/skills/len-ke-hoach/`, `.claude/agents/lam-gd.md` + `soat-loi.md`, `scripts/hoi_gemini.py` + `scripts/prompts/`, 4 dòng AGENTS.md, mục 9 `docs/LAM_VIEC_VOI_CLAUDE.md`, ca test trong `tests/test_scripts.py`, `.gitignore` (`workspace_data/.hoi_gemini/`).
- KHÔNG làm: hook check_process, selftest, merge_agent, ab_branch; không đổi phân công (Gemini vẫn chỉ sửa lõi âm thanh, thêm việc chỉ đọc); không đụng `dsp.py`/`tts_engine.py`/`vi_text.py`.

## Các bước
- [x] Spec + PRODUCT + BUOI_THU + DECISIONS
- [x] Skill `len-ke-hoach`, agent `lam-gd`, `soat-loi`
- [x] `scripts/hoi_gemini.py` (3 chế độ, so `git status` trước/sau, mã lỗi 2 nếu file bị đổi)
- [x] AGENTS.md +4 dòng, LAM_VIEC_VOI_CLAUDE mục 9
- [x] Test dựng lệnh agy + phát hiện file đổi (không gọi Gemini thật)
- [x] `/kiem-tra` → DAT; chạy thật `hoi_gemini.py --review-plan` 1 lần

## File ảnh hưởng
Chỉ tài liệu + 1 script + test; không đổi hành vi app. Hoàn tác: revert 1 PR.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`
- `/verify` bỏ qua: không đổi API/DSP/UI.
- Chạy thật 1 lần `hoi_gemini.py --review-plan docs/specs/video_kien_thuc.md`.
