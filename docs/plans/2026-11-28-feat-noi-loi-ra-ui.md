# Nối lõi âm thanh mới ra app (N1)
Trạng thái: Xong #6 · Người làm: Claude
Nhánh: feat/noi-loi-ra-ui · PR: #6 · Tạo: 2026-11-27 · Cập nhật: 2026-11-28

## Nhật ký
- 2026-11-28: Lập kế hoạch sau khi merge PR #2, rà 2 vòng trên code thật. · Bước tiếp: duyệt → tạo nhánh, sửa `server.py`.
- 2026-11-28: Làm xong server/static/test/smoke/AGENTS. `kiem_tra` DAT; `smoke_studio --tts` SMOKE_OK (tts-edge 200, gemini BLOCKED vì chưa có key). · Bước tiếp: PR → `/code-review` → merge.
- 2026-11-28: PR #6, `/code-review` 1 lỗi quan trọng (nút reset Tab 3 không tắt khử xì) + 3 lỗi nhỏ (smoke luôn đạt, thứ tự cảnh báo trong chat, khối chuẩn hóa không thu lại) — đã sửa hết. `kiem_tra` DAT, `smoke --tts` SMOKE_OK → squash-merge. · Bước tiếp: C4 hoặc C2 theo lộ trình.

## Bối cảnh
`tts_engine.synthesize_with_dsp` (`tts_engine.py:366-380`) trả `elapsed_sec`, `tts_model`, `normalized_text`, `warnings` nhưng `/api/synthesize` (`server.py:735-745`) bỏ đi → người dùng không thấy cảnh báo (style prompt bị cắt…) hay văn bản sau chuẩn hóa. `dsp.apply_vocal_dsp` có `deess` (`dsp.py:339`) nhưng UI không có nút và `_normalize_voice_dna` (`server.py:290-300`) làm rơi khóa này. Tiêu đề app còn "v2" dù phiên bản là 2.1.0.

## Phạm vi
- Làm: `server.py`, `static/` (`index.html`, `app.js`, `presets.js`), test E2E phần server/UI, `smoke_studio.py`, `AGENTS.md`, tài liệu kế hoạch.
- KHÔNG làm: lõi (`dsp.py`, `tts_engine.py`, `vi_text.py`); câu lệnh chat "khử xì" trong `_parse_tuning_intent` (chưa có nhu cầu); khử xì ở Tab 2; đổi `version`. Không cần build VSIX (extension không đóng gói `static/`).

## Thiết kế
**server.py**
- Helper `_synth_payload(res, engine)`: 1 chỗ duy nhất dựng dict trả về từ kết quả engine (các khóa cũ + 4 khóa mới, đọc bằng `res.get`). Dùng cho `/api/synthesize` và `audio_info` của khung chat (`server.py:1127-1134`, hiện đang chép tay bản rút gọn) → thêm khóa sau này chỉ sửa 1 nơi.
- Khung chat: có `warnings` thì nối `⚠️ …` vào `reply_text` (chat hiển thị sẵn text, không đổi UI chat).
- `_normalize_voice_dna`: hằng `_DSP_BOOL_DEFAULTS = {"low_cut": True, "denoise": False, "deess": False, "normalize_lufs": True}` thay 3 dòng `bool(...)` chép tay. `presets.js` (parse DNA ~447) thêm `deess: Boolean(rd.deess)` cho khớp server.

**Tab 1 (`app.js`, `index.html`)**
- Checkbox `dDeessCheck` "Khử xì (De-esser)" cạnh `dLufsSelect`. `readDesignDsp()` đọc; `writeDesignDsp(d)` đặt `Boolean(d.deess)` — cùng kiểu "ghi đè đủ khóa" như các slider, nên nạp hồ sơ cũ (không có khóa) sẽ tắt đúng, không giữ trạng thái của hồ sơ trước.
- `syncAutoDspIfEnabled()` (2 nhánh server/local): auto chỉ tính giọng (formant/pitch/bass/presence/speed), giữ nguyên phần hoàn thiện người dùng đã chọn: `writeDesignDsp(Object.assign({}, suggested, readFinishingDsp()))`, `readFinishingDsp()` trả `{deess, target_lufs}`. Sửa luôn lỗi hiện có: `/api/auto-dsp` không trả `target_lufs` nên đổi Form là chọn -14 LUFS bị reset về -16.
- Kết quả (`synthResultBox`): nhãn meta thêm `xử lý {elapsed_sec}s` và `tts_model` khi engine gemini (edge thì `tts_model` = tên giọng, trùng `base_voice`); `<div id="synthWarnBox" class="warn-banner">` (class có sẵn, ẩn khi rỗng) + toast `⚠️ …` thay toast thành công; `<details id="synthNormalizedBox">` tiêu đề "Văn bản sau chuẩn hóa" (không gọi "máy đọc": edge còn lọc thẻ sau bước này) chứa `<pre id="synthNormalizedText">` cuộn, `max-height`. Gán chuỗi bằng `textContent`.
- `<title>` + `<h1>` → "v2.1".

**Tab 3**: `pDeessCheck` cạnh `pDenoiseCheck`; `readPolishDsp()` đọc, `applyPolishDspValues()` đặt khi `d.deess !== undefined` (giống `denoise`). `/api/polish` truyền thẳng `req.dsp`, nút đồng bộ Tab 1→3 tự mang theo.

**AGENTS.md**: mục Review chéo thêm "kết quả review PR của Gemini đăng lên PR bằng `gh pr comment`"; mục Phiên bản thêm `static/index.html`.

## Các bước
- [x] Nhánh `feat/noi-loi-ra-ui`; chép kế hoạch thành `docs/plans/2026-11-28-feat-noi-loi-ra-ui.md`, thêm dòng bảng README, bỏ dòng N1 khỏi Lộ trình.
- [x] `server.py` theo thiết kế.
- [x] `static/` theo thiết kế.
- [x] `tests/test_studio_e2e.py`, hàm mới `test_server_synthesize_payload` (không đụng test lõi): thay tạm `server.tts_engine.synthesize_with_dsp` bằng hàm giả (khôi phục trong `finally`) → `server.synthesize(...)` trả đủ 4 khóa; `_normalize_voice_dna` giữ `deess=True`, mặc định `False`. `test_frontend_and_vsix_integrity` thêm: tiêu đề chứa `v{major.minor}` lấy từ `package.json` (bump quên sửa tiêu đề → đỏ). Test DOM ID có sẵn bắt ID thiếu.
- [x] `smoke_studio.py` `f_tts`: kiểm phản hồi có `warnings` và `normalized_text`.
- [x] `AGENTS.md`; xóa memory `project-handoff-pr2`.
- [x] Kiểm chứng → commit → PR → `/code-review` → merge → `Xong #PR`.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`.
- `/verify` → `SMOKE_OK`; thêm `smoke_studio.py --tts` (edge cần mạng; gemini BLOCKED khi chưa có key là chấp nhận) để thấy khóa mới trong phản hồi thật.
