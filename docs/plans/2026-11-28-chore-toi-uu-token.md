# Tối ưu token & quy trình làm việc với Claude
Trạng thái: Đang làm · Người làm: Claude
Nhánh: chore/toi-uu-token · PR: #8 · Tạo: 2026-11-28 · Cập nhật: 2026-11-28

## Nhật ký
- 2026-11-28: kế hoạch rà 3 vòng (đo transcript, đọc bundle Claude Code 2.1.332) · Bước tiếp: tạo nhánh, làm bước 1.
- 2026-11-28: xong 10 bước. `do_token.py` phát hiện số đo ban đầu đếm trùng `message.id` (~2,5×), đã sửa Bối cảnh. `/kiem-tra` → `DAT` (2 file test); phá tạm 1 assert → `KHONG_DAT` + tên file. · Bước tiếp: `pr.py mo` (dogfood) → `/code-review` → `pr.py xong`.
- 2026-11-28: `/code-review` PR #8: 3 important (`xong` không push bản sửa; `mo` ghi `Xong` khi PR mới mở; lấy nhầm PR đã đóng) + 5 nit — sửa hết: `mo` chỉ ghi `PR: #N`, `xong` push → ghi `Xong #N` → CI → merge `--match-head-commit`. · Bước tiếp: `pr.py xong 8`.

## Bối cảnh
4 phiên lớn nhất (`do_token.py`, đã khử trùng `message.id`; số ban đầu đếm trùng ~2,5×): 60–129 lượt, ngữ cảnh đỉnh 190–314k, **10–22 triệu token đọc lại cache/phiên**; output tool chỉ ~100k ký tự. Chi phí ≈ số lượt × độ dài ngữ cảnh. Chỗ tốn nhất: đoạn cuối phiên (PR → review → CI → merge → cập nhật kế hoạch ≈ 10+ lượt lệnh lẻ ở ~200k), kế hoạch bị trả lại 2–7 lần, review chạy lại 3–5 lần.
Mục tiêu: cắt phiên ở 2 mốc, gộp đoạn cuối thành 2 lệnh script, có công cụ đo lại.

## Qua các vòng rà (đã đổi so với bản trước)
- Bỏ statusline + hook nhắc ngữ cảnh: extension VS Code có sẵn chỉ báo ngữ cảnh, statusline là tính năng CLI. Mốc (a) dùng luôn nút có sẵn `showClearContextOnPlanAccept`.
- Thêm `scripts/pr.py`: gộp các lệnh git/gh lẻ ở đoạn cuối phiên (đây mới là chỗ tốn nhất).
- C10: giữ `_make_synthetic_voice_wav` (vì `smoke_studio.py:84` import) và mở phạm vi GEMINI.md cho file test mới.
- Rà kế hoạch: 2–3 vòng cho mọi task vừa/lớn (người dùng lại trả kế hoạch 1 vòng), vì rà trước khi trình rẻ hơn bị trả lại.

## Phạm vi
- Làm: `do_token.py`, `pr.py`, `kiem_tra.py` chạy mọi `tests/test_*.py`, `tests/test_scripts.py`, settings, AGENTS/GEMINI/cheat sheet/skill, memory, lộ trình C10 + C6.
- KHÔNG làm: tách test lõi (C10 → Gemini), tách `app.js`/`server.py` (C6 riêng), file lõi.

## Các bước
- [x] 1. `scripts/do_token.py` (stdlib, chỉ đọc `~/.claude/projects/<slug repo>/`): `ngu_canh_hien_tai()` lấy `usage` lượt assistant cuối của transcript mới nhất (đọc ~256KB cuối file, lỗi → None); CLI `[N]` in bảng N phiên lớn nhất: lượt, ngữ cảnh đỉnh, cache_read, output.
- [x] 2. `scripts/pr.py` (stdlib, không force/reset, mỗi bước 1 dòng, lỗi thì dừng kèm 30 dòng cuối):
  - `mo --title T --body-file F [--ke-hoach <file.md>]`: cây phải sạch và không ở `main` → `fetch` + `merge origin/main` (xung đột thì **để nguyên**, in file và đánh dấu file lõi để trả Gemini, thoát 1) → `kiem_tra.py` phải `DAT` → `push -u` → PR đã có thì lấy số, chưa có thì `gh pr create` → có `--ke-hoach` thì ghi `PR: #N` (vẫn `Đang làm`) vào file kế hoạch + dòng README, commit `docs(plans)`, push → in `PR #N` + `ngữ cảnh ~Xk` (từ bước 1).
  - `xong [N]`: PR phải `OPEN` → về nhánh PR, push bản sửa sau review → kế hoạch có `PR: #N` thì ghi `Xong #N` → chờ GitHub nhận đúng HEAD + check xuất hiện → `gh pr checks --watch`; đỏ thì dừng → `gh pr merge --squash --delete-branch --match-head-commit` → `switch main` + `pull --ff-only`. Điều kiện review vẫn do Claude bảo đảm.
  - Hàm thuần `ghi_pr_ke_hoach(..., xong)` + `tim_ke_hoach(so_pr)` tách riêng để test.
- [x] 3. `scripts/kiem_tra.py`: chạy lần lượt mọi `tests/test_*.py`, mỗi file phải mã 0 + `ALL TESTS PASSED`; `V8_SYNTAX_OK` xét trên output gộp; khối lỗi ghi tên file.
- [x] 4. `tests/test_scripts.py` (stdlib, chạy được trên Ubuntu): `ghi_pr_ke_hoach` + `tim_ke_hoach` (đúng dòng header, idempotent, không có dòng README thì báo); `ngu_canh_hien_tai` với transcript giả trong thư mục tạm (dòng hỏng, không có usage → None).
- [x] 5. `.claude/settings.json`: `"showClearContextOnPlanAccept": true`; allow `scripts/pr.py *`, `scripts/do_token.py *` (PowerShell + Bash).
- [x] 6. AGENTS.md (thay chữ, file không dài thêm):
  - "Tiết kiệm token": chi phí ≈ lượt × ngữ cảnh. Mốc (a): duyệt kế hoạch thì chọn "clear context". Mốc (b): `pr.py mo` in ngữ cảnh ≥100k → dừng, đề xuất `/clear` rồi "review và merge PR #N".
  - Gom Edit cùng file và gửi song song. Sau khi sửa lỗi review, chỉ chạy lại `/code-review` nếu phần sửa có logic mới.
  - Sonnet cho tài liệu/merge; Opus cho DSP, bug khó, thiết kế. Rà kế hoạch 2–3 vòng cho task vừa/lớn.
  - Mục "Merge" và "Tự động" rút gọn thành `pr.py mo` → `/code-review` → `pr.py xong`.
- [x] 7. Memory `feedback-iterate-plans` + dòng `MEMORY.md`: 2–3 vòng cho mọi task vừa/lớn, kể cả task quy trình; hết mâu thuẫn mô tả ↔ thân.
- [x] 8. `GEMINI.md`: §2–3 bỏ phần chép invariant/deny/kiểm chứng, thay bằng trỏ tới mục AGENTS.md; §1 thêm `tests/test_loi_am_thanh.py`. AGENTS phân công thêm file đó vào "test lõi". `docs/LAM_VIEC_VOI_CLAUDE.md` §2/§5: 2 mốc, chỉ báo ngữ cảnh VS Code/`/context`, `do_token.py`. Skill `kiem-tra`: sửa mô tả cũ ("build VSIX nếu đổi" → luôn build lại, chạy mọi `tests/test_*.py`).
- [x] 9. `docs/plans/README.md`: thêm dòng kế hoạch này; lộ trình thêm **C10 (P2, Gemini)**: chuyển `test_vi_text`, `test_dsp_pipeline`, `test_audio_core_*` sang `tests/test_loi_am_thanh.py` có `main()` in `ALL TESTS PASSED`, chép helper cần thiết, giữ `_make_synthetic_voice_wav` ở e2e; đầu ra `KIEM_TRA: DAT`, tổng số ca không đổi. **C6 → P2**, tách C6a (`server.py` → `APIRouter`) và C6b (`app.js` → ES module theo tab; kiểm webview VSIX tải được module).
- [x] 10. `git mv` file này thành `2026-11-28-chore-toi-uu-token.md`, trạng thái `Đang làm`.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`, có dòng của `test_scripts.py`; phá tạm 1 assert → `KHONG_DAT` ghi tên file → hoàn lại.
- `do_token.py 4` → 19.9M/22.4M/10.5M/11.2M (mốc so sánh).
- Dogfood: PR này mở bằng `pr.py mo --ke-hoach …`, merge bằng `pr.py xong`; CI xanh 3.10 + 3.14. `/verify` bỏ qua vì không đổi hành vi app.
- Lần duyệt kế hoạch sau: hộp thoại có nút "clear context". Sau ~1 tuần: `do_token.py` → mục tiêu ngữ cảnh đỉnh < 150k, cache_read/task giảm ≥ 40%.
