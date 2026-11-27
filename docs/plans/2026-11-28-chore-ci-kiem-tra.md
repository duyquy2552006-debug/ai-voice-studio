# CI GitHub Actions chạy /kiem-tra mỗi PR (C4)
Trạng thái: Xong #7 · Người làm: Claude
Nhánh: chore/ci-kiem-tra · PR: #7 · Tạo: 2026-11-28 · Cập nhật: 2026-11-28

## Nhật ký
- 2026-11-28: Lập kế hoạch, rà 3 vòng trên code thật. · Bước tiếp: duyệt → tạo nhánh, viết workflow.
- 2026-11-28: Viết xong workflow, `kiem_tra.py` (build VSIX **trước** test — trước đây test kiểm bản VSIX cũ; CI thiếu V8 = KHONG_DAT), `_find_js_runtime()`, AGENTS/GEMINI. Cục bộ: `DAT`; xóa VSIX → `da build lai (chua co file)` + `DAT`; giả lập CI không có JS → `KHONG_DAT`. · Bước tiếp: push → PR → `gh pr checks --watch`.
- 2026-11-28: PR #7, CI xanh lượt đầu (3.10: 40s, 3.14: 55s; log có `V8_SYNTAX_OK`, rubberband/deesser/alimiter). `/code-review` 0 lỗi quan trọng, 5 lỗi nhỏ đã sửa: luôn build lại VSIX (bỏ `_extension_changed`), `CI` chỉ nhận `1|true|yes`, không hủy CI của `main`, điều kiện CI cho PR của Gemini, cập nhật skill `kiem-tra`. · Bước tiếp: C2.

## Bối cảnh
Hai tác tử (Claude, Gemini) cùng mở PR; `kiem_tra.py` hiện chỉ chạy trên laptop của người mở PR, chưa có chỗ kiểm chứng chung và chưa từng chạy trên Linux (dù repo có `chay_voice_studio.sh`, `.venv_unix/`). Kết quả mong muốn: mỗi PR có dấu ✓/✗ trên GitHub, Claude chỉ merge khi xanh.

## Hiện trạng đã kiểm (chặn CI nếu không sửa)
- `*.vsix` bị `.gitignore` → clone mới không có file; `test_frontend_and_vsix_integrity` (`tests/test_studio_e2e.py:360`) assert file tồn tại → đỏ. `kiem_tra.py` chỉ build khi `vscode-voice-studio/` đổi.
- Kiểm tra cú pháp V8 chỉ chạy qua `Code.exe` trong `%LOCALAPPDATA%` → trên Linux bị bỏ qua, `kiem_tra` ra `DAT_MOT_PHAN` mà vẫn thoát mã 0 → CI "xanh giả".
- Không cần `rubberband-cli` như dòng lộ trình ghi: `dsp.resolve_media_bin` tìm `ffmpeg` qua PATH, gói `ffmpeg` của Ubuntu có bộ lọc `rubberband`; test đã assert `h["rubberband"] is True` (`:219`) nên CI tự xác nhận. Nếu sai: thêm bước in `ffmpeg -filters | grep rubberband` để chẩn đoán, rồi đổi sang bản ffmpeg tĩnh có rubberband — không nới assert.
- Test không gọi mạng (Gemini đều `patch` `httpx.AsyncClient`), không có tính năng Python ≥ 3.11 → sàn 3.10. Repo private, Actions đã bật, token `gh` có scope `workflow`.

## Thiết kế
- `.github/workflows/kiem-tra.yml`: `on: pull_request` + `push` lên `main` + `workflow_dispatch`; `permissions: contents: read`; `concurrency` hủy lượt cũ cùng nhánh. Job `ubuntu-latest`, ma trận Python `["3.10", "3.14"]` (sàn cho laptop cũ + bản đang dùng ở `.venv`) với `fail-fast: false` để thấy cả 2 kết quả, `timeout-minutes: 15`. Bước: checkout → setup-python (cache pip theo `requirements.txt`) → `sudo apt-get install -y ffmpeg` → `pip install -r requirements.txt` → `python scripts/kiem_tra.py`. Node có sẵn trên runner.
- `scripts/kiem_tra.py`: (1) build VSIX **trước** test và luôn build lại (sau review: bản cũ còn sót khi `git pull` đổi extension; bỏ `_extension_changed`); (2) khi `CI` là `1|true|yes` (GitHub đặt sẵn) thì thiếu V8 = `KHONG_DAT`, ở laptop giữ `DAT_MOT_PHAN` như cũ.
- `tests/test_studio_e2e.py` (hàm `test_frontend_and_vsix_integrity`, không phải test lõi): tách `_find_js_runtime()` → `Code.exe` (Windows, như cũ) rồi `shutil.which("node")`; giữ nguyên đoạn `vm.Script` (biến `ELECTRON_RUN_AS_NODE` vô hại với node).
- `AGENTS.md`: mục Kiểm chứng thêm 1 dòng CI; điều kiện tự merge thêm "`gh pr checks <PR> --watch` xanh" và bước này vào chuỗi Merge. `GEMINI.md`: mở PR xong kiểm `gh pr checks`; đỏ do file lõi → tự sửa, đỏ chỗ khác → báo người dùng chuyển Claude. Không bật branch protection (repo private gói Free không có; là thiết lập ngoài repo).
- Lỗi lộ ra khi CI chạy lần đầu: nằm trong file của Claude → sửa trong PR này; nằm trong lõi/test lõi → ghi dòng `Gemini` ở lộ trình, tạm không chặn PR (báo người dùng).

## Phạm vi
- KHÔNG làm: runner Windows/macOS (phút Actions ×2/×10 trên repo private), `/verify` trên CI (cần mạng edge-tts, giữ ở laptop), lint/format mới.

## Các bước
- [x] Nhánh `chore/ci-kiem-tra`; chép kế hoạch thành `docs/plans/2026-11-28-chore-ci-kiem-tra.md`, dòng bảng README, bỏ dòng C4 ở Lộ trình.
- [x] `kiem_tra.py` + `_find_js_runtime()` trong test.
- [x] Workflow `.github/workflows/kiem-tra.yml`.
- [x] `AGENTS.md`, `GEMINI.md`.
- [x] `/kiem-tra` cục bộ → push → PR → `gh pr checks --watch` (sửa đến khi cả 2 bản Python xanh) → `/code-review` mức mặc định (có đổi logic `kiem_tra.py`) → merge.

## Kiểm tra
- Cục bộ: `/kiem-tra` → `KIEM_TRA: DAT`; xóa tạm `ai-voice-studio-vscode.vsix` rồi chạy lại → dòng `vsix: da build lai` và vẫn `DAT`.
- CI: run trên PR có `KIEM_TRA: DAT` với `V8_SYNTAX_OK` ở cả 3.10 và 3.14. Bỏ `/verify`: không đổi hành vi app.
