# C6a — Tách server.py thành APIRouter theo nhóm endpoint
Trạng thái: Xong #11 · Người làm: Claude
Nhánh: refactor/server-api-router · PR: #11 · Tạo: 2026-11-28 · Cập nhật: 2026-11-28

## Nhật ký
- 2026-11-28: đã tách 6 module bằng script AST (chép nguyên văn), OpenAPI trước/sau giống hệt; FastAPI mới bọc router thành `_IncludedRouter` nên test đọc bảng route từ `openapi()` · Bước tiếp: `/code-review` PR #11 → sửa lỗi important (nếu có) → `pr.py xong 11`
- 2026-11-28: `/code-review` PR #11: 0 important; sửa nit tài liệu (thêm `routes/` vào AGENTS/GEMINI/LAM_VIEC/run-studio). 7 lỗi pre_existing để task sau: "am hon" khớp trong "tram/cham hon" (voice_dna), lệnh chỉnh đọc cả phần sau "đọc thử:", profiles.json hỏng → mất hết khi lưu, chat nuốt lỗi Gemini, `bool("false")` trong DNA, FFmpeg đồng bộ chặn event loop, polish-batch lỗi để rác zip/WAV · Bước tiếp: `pr.py xong 11`

## Bối cảnh
`server.py` dài 1191 dòng, nên task nào cũng phải đọc nhiều ngữ cảnh. Tách theo nhóm để mỗi task chỉ mở 1 file dưới 300 dòng. **Chỉ chuyển code đi chỗ khác**: URL, schema, phản hồi và lệnh chạy `uvicorn server:app` (bat, VSIX, smoke) giữ nguyên.

## Phạm vi
- Làm: package `routes/` (code chuyển nguyên văn, giữ nguyên tên kể cả tên có `_` để diff dễ đối chiếu), test chặn mất route + tên chưa định nghĩa, cập nhật tài liệu.
- KHÔNG làm: đổi logic/tên endpoint, thêm thư viện, đụng lõi (`dsp.py`, `tts_engine.py`, `vi_text.py`).

## Thiết kế (dòng hiện tại → file mới, ước lượng)
- `routes/common.py` (~240): đường dẫn `BASE_DIR…STATIC_DIR` + mkdir (`BASE_DIR` lùi thêm 1 cấp: `.parent.parent`), starter profiles, `_load/_save_profiles`, `_load/_save_chat_config`, `_safe_filename`, `_cleanup_temp_files`, `_temp_usage_stats`, `_synth_payload` (dùng chung bởi synthesize + chat) (32–275). Hằng số/đường dẫn **chỉ** định nghĩa ở đây, nơi khác `from routes.common import …`.
- `routes/voice_dna.py` (~260, không có router, không import FastAPI): `VALID_*`, `_clamp` (chỉ hàm này dùng), `_normalize_voice_dna`, `_extract_voice_dna_json`, `_build_gemini_dna_prompt_text`, `_parse_tuning_intent`.
- `routes/chat.py` (~250): `_call_gemini_api`, chat config ×2, chat/message + 2 model.
- `routes/polish.py` (~240): upload, analyze-sample, promote-output, polish, polish-batch, master-samples, export-colab + model.
- `routes/system.py` (~130): `ALLOWED_PRO_TARGETS`, health, cleanup, auto-dsp, profiles ×4, open-pro-window + model.
- `routes/synthesize.py` (~60): `/api/synthesize`, `/api/gemini/design-voice` + model.
- `server.py` (~40): lifespan, `FastAPI(...)` + CORS, `include_router` ×4, rồi mới mount `/media` và `/` (StaticFiles `/` mount sau cùng, nếu không sẽ nuốt mọi `/api`).
- Router là `APIRouter()` không prefix, decorator giữ đường dẫn đầy đủ (`@router.post("/api/polish")`) để grep URL vẫn ra đúng file.

## Các bước
- [x] Trên `main`: lưu `server.app.openapi()` ra scratchpad (`openapi_truoc.json`); tạo nhánh.
- [x] Tạo `routes/__init__.py` (chỉ docstring) + 6 module; chuyển code kèm đúng import; rút gọn `server.py`.
- [x] `tests/test_studio_e2e.py`: `server.X` → `system.X`/`polish.X`/`chat.X`/`common.X`/`voice_dna.X` (`patch.object(server.tts_engine…)` → `patch.object(tts_engine…)`, cùng object module nên vẫn tác dụng). Thêm `test_server_structure` vào `main()`:
  - tập (method, path) của các `APIRoute` == 20 endpoint chép từ main; route cuối là `Mount` tên `static`;
  - `symtable` duyệt mọi scope của `server` + `routes.*`: symbol `is_global() and is_referenced()` phải có trong module hoặc `builtins` (đã thử trên `server.py` hiện tại: không báo sai). Lý do: không có pyflakes, smoke/e2e không gọi 8/20 endpoint.
- [x] So `app.openapi()` mới với `openapi_truoc.json` → phải giống hệt (chứng minh URL + schema không đổi).
- [x] Tài liệu: AGENTS.md (dòng `server.py` ở "Kiến trúc lõi" → `server.py` + `routes/*.py`; mục ">500 dòng" bỏ `server.py`; DoD thêm `routes/`), `docs/LAM_VIEC_VOI_CLAUDE.md` dòng 13 → `routes/polish.py`, README lộ trình: C6a → "Đang có".

## File ảnh hưởng
- `server.py`, `routes/*.py` (7 file mới), `tests/test_studio_e2e.py`, `AGENTS.md`, `docs/LAM_VIEC_VOI_CLAUDE.md`, `docs/plans/README.md`.

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`; so OpenAPI → giống hệt.
- `/verify` → `SMOKE_OK` (chạy thật `uvicorn server:app`: health, profiles, upload, polish, synthesize qua HTTP).

## Đã đổi qua các vòng rà
- V2: bỏ `python -W error` (không bắt được import thừa); thêm kiểm bằng `symtable`.
- V3: thêm 2 chỗ tài liệu còn nhắc `server.py`; ghi rõ `BASE_DIR` lùi 1 cấp và thứ tự mount.
- V4: đo lại thì `chat.py` ~510 dòng, vượt ngưỡng 500 → tách `voice_dna.py` (hàm thuần, test riêng được). Chạy thử `symtable` trên code thật để chắc không báo sai.
- V5: thêm bước so OpenAPI trước/sau (chứng minh cả schema giữ nguyên, mạnh hơn chỉ so URL); kiểm route `/` mount sau cùng.
