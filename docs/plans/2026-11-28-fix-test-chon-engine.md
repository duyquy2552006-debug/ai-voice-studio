# Test cho logic tự chọn engine Gemini/Edge (sau PR #14)
Trạng thái: Đang làm · Người làm: Claude
Nhánh: fix/test-chon-engine · PR: #15 · Tạo: 2026-11-28 · Cập nhật: 2026-11-28

## Nhật ký
- 2026-11-28: duyệt kế hoạch · Bước tiếp: A1 hàm thuần trong `presets.js`.
- 2026-11-28: xong A1–A3, test mới xanh, đảo nhánh manual → test đỏ đúng ca · Bước tiếp: `/kiem-tra`, `/verify`, mở PR.

## Bối cảnh
PR #14 (+ sửa `b03c7db`) cho UI tự chọn Gemini TTS khi có key, giữ lựa chọn tay qua reload/hồ sơ/đồng bộ cửa sổ
(cờ `engineManual` trong snapshot). Logic nằm trong `updateChatKeyStatus` + `applyFormState` của `static/app.js`
(IIFE dính DOM) → không test được; review bắt 3 lỗi important mà `/kiem-tra` vẫn `DAT`. Mục tiêu: tách phần quyết
định thành hàm thuần, có test V8 khóa đúng 3 kịch bản lỗi đó.

## Phạm vi
- Làm: 2 hàm thuần trong `static/presets.js`; `app.js` gọi chúng (hành vi giữ nguyên); test mới chạy bằng V8.
- KHÔNG làm: snapshot cũ (trước PR #14, thiếu `engineManual`) vẫn tự chuyển Gemini 1 lần + toast — không phân biệt
  được với mặc định cũ. Không đụng lõi, không đổi API.

## Các bước
- [x] A1. `presets.js`, export trong `global.VoiceStudioPresets`:
  - `decideEngine({engine, hasKey, manual, auto})` → `{engine, auto, changed}`: manual → giữ; có key + `edge` →
    `gemini` auto; không key + auto + `gemini` → `edge`; còn lại giữ.
  - `restoreEngineFlags(snap, manualNow)` → `{engine, manual, auto}`: `manual = snap.engineManual ?? manualNow`;
    `auto = !manual && engine === "gemini"`.
- [x] A2. `app.js` gọi 2 hàm trên (giữ broadcast khi `syncReady` + toast), xóa bản logic cũ.
- [x] A3. `tests/test_chon_engine.py` (mẫu `tests/test_prompt_claude.py`). Ca: có key+edge → gemini · có key+edge+manual
  → giữ (lỗi 1) · không key+gemini auto → edge, manual → giữ · có key+gemini auto → không đổi · reload
  `{edge, engineManual:true}` + key → giữ (lỗi 1) · `{gemini, engineManual:false}` + không key → edge (lỗi 2) · sync
  `{edge, engineManual:true}` vào cửa sổ mới → manual (lỗi 3) · `{gemini}` thiếu cờ + `manualNow=true` → vẫn manual ·
  tĩnh: `readFormState` có `engineManual`, `initCrossViewSync()` trước `await initChatDrawer()`.

## File ảnh hưởng
- `static/presets.js`, `static/app.js`, `tests/test_chon_engine.py` (mới).

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT` (file mới in `ALL TESTS PASSED`, không `[BO QUA]`).
- Đảo tạm 1 nhánh `decideEngine` → test đỏ đúng ca, rồi hoàn tác.
- `/verify` → `SMOKE_OK` (đổi JS trong `static/`).
