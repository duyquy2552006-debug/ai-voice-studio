# Lọc thẻ cảm xúc Gemini 3.8 trước edge-tts / F5 (C1)
Trạng thái: Xong #2 · Người làm: Gemini
Nhánh: fix/loc-the-edge-tts · PR: #2 · Tạo: 2026-11-26 · Cập nhật: 2026-11-27

## Nhật ký
- 2026-11-26: Bản nháp đầu chỉ thêm 4 thẻ. Đối chiếu docs Gemini thấy có ~45 thẻ khuyến nghị → đổi sang lọc tổng quát. `kiem_tra` DAT, `smoke_studio` SMOKE_OK. Tạo PR #2.
- 2026-11-26: `/code-review` tìm 5 lỗi, đã sửa hết (regex ASCII, không khoảng trắng ở biên, bỏ thẻ nghỉ thừa) + test. `kiem_tra` DAT. · Bước tiếp: người dùng bảo "merge" → squash-merge → đặt `Xong #2` → C4.
- 2026-11-27: Merge `main` (`1595ceb`) vào `fix/loc-the-edge-tts`, giải xung đột `docs/plans/README.md`, gộp `_TAG_PROTECT_RE = INLINE_TAG_PATTERN` trong `vi_text.py`, thêm test nối tiếp `prepare_text_for_edge_tts(normalize_vietnamese_for_tts(...))`, kiểm chứng `kiem_tra` + `smoke_studio`. · Bước tiếp: người dùng bảo commit/push → Claude `/code-review` → merge.
- 2026-11-27: Gemini sửa 4 lỗi review lượt 2 (`cf42bc3`): tách câu sau thẻ nghỉ, nhánh có khoảng trắng chỉ khớp `GEMINI_VOCAL_TAGS`, bỏ `,` khỏi thẻ liền, `, <long pause>.` → `.`. Review lượt 3: không còn lỗi chặn (2 lỗi "important" trùng đánh đổi đã chấp nhận), 3 lỗi nhỏ chuyển C9. `kiem_tra` DAT, `smoke_studio` SMOKE_OK → squash-merge. · Bước tiếp: N1.

## Bối cảnh
`vi_text.py` chỉ biết 7 thẻ (`short pause|long pause|pause|breath|sigh|laugh|cough`). Các thẻ khác của Gemini 3.8 lọt sang edge-tts/F5 và bị đọc thành tiếng. Gemini vẫn phải nhận nguyên thẻ (invariant 3).

## Nguồn
- Docs chính thức (aistudio.google.com/docs/speech-generation, cho `gemini-3.8-flash-tts` và `-lite-tts`): thẻ `<…>` bằng tiếng Anh kể cả với kịch bản tiếng Việt. Mục "Recommended vocal tags include" có ~45 thẻ (`<heavy breath>`, `<exhales>`, `<throat-clearing>`, `<whispering>`, `<pff>`…), không nói là đủ.
- Bên thứ ba (Replicate, MindStudio): bản 3.1 dùng `[...]`. Docs 3.8 không nhắc tới.

## Thiết kế
- `INLINE_TAG_PATTERN`: xóa mọi thẻ **ASCII** (thẻ Gemini luôn là tiếng Anh), không có khoảng trắng ngay sau `<` hoặc ngay trước `>`, dài ≤ 80 ký tự, cho phép `. ' -` (không cho `,` để giữ `a<b, c>d`). Thẻ có khoảng trắng ở biên (`< laugh >`) chỉ khớp danh sách `GEMINI_VOCAL_TAGS`. Bỏ `_VOCAL_EVENT_RE`.
- `_PAUSE_SHORT_RE` thêm `heavy breath`, `exhales` → dấu phẩy. Thẻ nghỉ ở đầu dòng hoặc ngay sau dấu câu bị bỏ hẳn (`_strip_tags_with_pauses`) → không còn `, Xin chào` hay `một.,`.
- Giữ nguyên: `x<5 và y>3`, `x < y và z > w`, `x<y và z>w`, `<rẻ nhất>`. Chấp nhận: chữ tiếng Anh liền trong ngoặc bị coi là thẻ (`<Ctrl>`, `List<String>`, `x<y and z>w`); thẻ có dấu phẩy (`<whispering, excited>`) không bị lọc.
- Review PR #2 tìm 5 lỗi (thẻ cũ bắt nhầm tiếng Việt/so sánh có khoảng trắng, bỏ sót thẻ dài/có dấu câu, dấu phẩy thừa). Đã sửa hết, mỗi lỗi có test.
- Gemini (`tts_engine.py:201`) không qua bộ lọc → không sửa. Colab (`colab_gen.py`, `presets.js` ~518) đã xóa mọi `<[^>]+>` → không sửa.

## Phạm vi
- KHÔNG làm: thẻ `[...]` và backchannel `|…|` → C8; danh sách thẻ trong prompt → C2.

## Các bước
- [x] `vi_text.py` theo thiết kế.
- [x] `test_vi_text`: vòng lặp qua toàn bộ thẻ chính thức (edge + F5), ca `heavy breath`, ca biểu thức toán.
- [x] `/kiem-tra` → `KIEM_TRA: DAT`; `smoke_studio` → `SMOKE_OK`.
- [x] Commit → PR #2 → `/code-review` (5 lỗi, đã sửa).
- [x] Merge (squash, PR #2).

## File ảnh hưởng
- `vi_text.py`, `tests/test_studio_e2e.py`, `docs/plans/README.md`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`
- `smoke_studio.py` không `--tts`: chỉ đổi hàm văn bản thuần, đã có test trực tiếp.
