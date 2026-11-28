# feat: Từ điển viết tắt riêng (G4)
Trạng thái: Đang làm · Người làm: Claude
Nhánh: feat/tu-dien-viet-tat · PR: #13 · Tạo: 2026-11-28 · Cập nhật: 2026-11-28

## Nhật ký
- 2026-11-28: lập kế hoạch qua 3 vòng rà:
  - Vòng 1: xác nhận lõi đã nhận `abbreviations` nên không phải sửa lõi; tìm được 2 chỗ gọi `synthesize_with_dsp`.
  - Vòng 2: phát hiện `.gitignore` không còn khớp file tạm mới của PR #12; checker V8 chỉ compile nên chuyển hàm thuần sang `presets.js` để test được hành vi.
  - Vòng 3: kiểm `test_server_structure` có bảng route cần thêm; ước số dòng `common.py`.
- 2026-11-28: làm xong. Phần từ điển tách sang `routes/abbr_store.py` (theo Rủi ro: `common.py` sẽ vượt 300 dòng). `smoke_studio.py` thêm luồng `abbr` (khóa `KOLSMOKE`, khôi phục từ điển người dùng). `/kiem-tra` DAT; `/verify --tts` SMOKE_OK (tts-edge đọc đúng viết tắt riêng, tts-gemini BLOCKED vì chưa có key) · Bước tiếp: commit → `pr.py mo` → `/code-review` → `pr.py xong`
- 2026-11-28: review PR #13 ra 3 important (đều có thể mất từ điển: smoke khôi phục không có bảo vệ; đọc file vượt giới hạn trả {}; UI lưu được khi GET lỗi) → đã sửa + 5 nit; khóa có chữ số → lõi, giao Gemini dòng C13; review lại low sạch; `/kiem-tra` DAT, `/verify --tts` SMOKE_OK · Bước tiếp: `pr.py xong 13`

## Bối cảnh
5 lỗi nhỏ còn lại sau PR #12 không làm giọng hay hơn: chỉ làm app chịu lỗi tốt hơn ở ca hiếm. Việc phía Claude có lợi nhất cho chất lượng giọng là **G4**. Hiện viết tắt lạ ("GPU", "KOL", tên thương hiệu) bị đọc sai, vì lõi `vi_text.normalize_vietnamese_for_tts(text, abbreviations=…)` đã nhận từ điển riêng nhưng server chưa truyền vào. `tts_engine.synthesize_with_dsp` đã có tham số `abbreviations`, nên **không phải sửa lõi**.
Tận dụng 2 gói: Claude làm G4. Merge xong, người dùng chuyển sang Antigravity giao **C9 + C11** cho Gemini (đầu vào/đầu ra và ca test đã ghi sẵn trong lộ trình), C8 làm sau nếu còn quota. Không chạy song song (AGENTS.md).

## Thiết kế
- Lưu ở `workspace_data/abbreviations.json`, dạng `{"GPU": "gi pi iu"}`. Mục người dùng thêm sẽ ghi đè mặc định (lõi đã làm vậy). Khóa phân biệt hoa thường, như lõi.
- API (đặt trong `routes/system.py`):
  - `GET /api/abbreviations` → `{"abbreviations": {...}, "defaults": DEFAULT_VI_ABBREVIATIONS}`. Chỉ đọc hằng số của lõi.
  - `PUT /api/abbreviations` nhận `{"abbreviations": {...}}`, trả lại bản đã làm sạch.
- Làm sạch dữ liệu: ép kiểu `str` và strip, bỏ khóa hoặc giá trị rỗng. Giới hạn ≤300 mục, khóa ≤40 ký tự, giá trị ≤120 ký tự; vượt giới hạn → 400. File hỏng → coi như `{}`; khác profiles ở chỗ không cần sao lưu, vì từ điển nhỏ và nhập lại được.
- Truyền `abbreviations=_load_abbreviations()` ở cả 2 chỗ gọi `synthesize_with_dsp`: `routes/synthesize.py` và phần đọc thử trong `routes/chat.py`.
- Giao diện, Tab 1, dưới khung "Văn bản sau chuẩn hóa": thêm `<details>` "📖 Từ điển viết tắt riêng", gồm textarea (mỗi dòng `GPU = gi pi iu`), nút Lưu và dòng nhắc "đã có N viết tắt mặc định, phân biệt hoa thường". Dòng sai cú pháp → báo số dòng, không lưu. Dữ liệu tải khi mở app.

## Việc cần làm
- [x] `routes/common.py`:
  - Tách hàm `_atomic_write_json(path, data)` từ `_save_profiles` (tmp tên riêng + `_retry_locked` + replace) để dùng lại.
  - Thêm `ABBR_FILE`, `_load_abbreviations()`, `_clean_abbreviations()`, `_save_abbreviations()`. Giữ file dưới 300 dòng.
- [x] `routes/system.py`: 2 endpoint GET/PUT.
- [x] `routes/synthesize.py`, `routes/chat.py`: truyền `abbreviations`.
- [x] `static/presets.js`: thêm 2 hàm thuần vào `Presets`:
  - `parseAbbrText(text)` → `{map, errors: [số dòng]}`;
  - `formatAbbrText(map)`.
  File là IIFE `(window)` thuần, nên chạy được trong `vm`.
- [x] `static/index.html` + `static/app.js`: khối từ điển và phần tải/lưu. Dùng `Grep` + `offset` để đọc `app.js`.
- [x] `.gitignore`:
  - Thêm `workspace_data/abbreviations.json` (dữ liệu cá nhân).
  - Đổi `workspace_data/profiles.json.tmp` thành `workspace_data/*.tmp`. Từ PR #12 file tạm có dạng `profiles.json.<hex>.tmp`, dòng cũ không còn khớp.
- [x] Test:
  - `tests/test_studio_e2e.py`: thêm 2 route vào bảng route của `test_server_structure`.
  - `tests/test_routes_logic.py`, dùng file tạm qua `patch.object(common, "ABBR_FILE", …)`:
    - (a) lưu rồi đọc lại đúng; khóa rỗng bị bỏ; vượt giới hạn → 400;
    - (b) file hỏng → `{}`;
    - (c) `synthesize` truyền đúng `abbreviations` (patch `tts_engine.synthesize_with_dsp`, bắt kwargs);
    - (d) chat đọc thử cũng truyền.
  - Mở rộng checker V8 trong `test_studio_e2e.py` (hiện chỉ compile): chạy `presets.js` bằng `vm.runInNewContext(src, {window: {}})`, rồi assert `parseAbbrText("GPU = gi pi iu\nsai dòng")` cho ra map `{GPU: "gi pi iu"}` và `errors` là `[2]`. Kiểm thêm `formatAbbrText` → `parseAbbrText` cho lại đúng map ban đầu.
- [x] `docs/plans/README.md`:
  - Đánh dấu G4 là đang làm.
  - Thêm dòng **C12** (P3, Claude) gom 5 lỗi nhỏ còn lại của PR #12: `polish-batch` với id `""`/`..`, kiểm lại file trong vòng lặp batch, `_as_bool` không dấu, test ghi vào `workspace_data` thật, lost-update profiles.

## Kiểm chứng
- `/kiem-tra` → `KIEM_TRA: DAT`.
- `/verify` → `SMOKE_OK`, vì đổi API và JS. Thêm 1 lệnh thủ công: PUT `{"KOL": "cây ô eo"}` rồi gọi `/api/synthesize` với "KOL nói", trong `normalized_text` phải có "cây ô eo". Lệnh này chạy trên port 8799 qua `smoke_studio.py --keep`. Nếu thấy hữu ích, thêm bước này vào `smoke_studio.py`.
- `/code-review` mức mặc định (PR đổi API) → `pr.py mo` / `pr.py xong`, tự động theo quy tắc trong AGENTS.md.

## Rủi ro
- `common.py` đang 267 dòng, dễ vượt 300. Nếu vượt thì chuyển phần từ điển sang `routes/abbr_store.py`.
- Từ điển dài làm regex lớn hơn. Đã giới hạn 300 mục nên không đáng kể.
