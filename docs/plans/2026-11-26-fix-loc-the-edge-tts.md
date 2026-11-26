# Lọc thẻ cảm xúc Gemini 3.8 trước edge-tts / F5 (C1)
Trạng thái: Đang làm
Nhánh: fix/loc-the-edge-tts · PR: — · Tạo: 2026-11-26 · Cập nhật: 2026-11-26

## Nhật ký
- 2026-11-26: Bản nháp đầu chỉ thêm 4 thẻ. Đối chiếu docs Gemini thấy có ~45 thẻ khuyến nghị → đổi sang lọc tổng quát. `kiem_tra` DAT, `smoke_studio` SMOKE_OK. · Bước tiếp: chờ người dùng bảo commit → PR → `/code-review` → merge.

## Bối cảnh
`vi_text.py` chỉ biết 7 thẻ (`short pause|long pause|pause|breath|sigh|laugh|cough`). Các thẻ khác của Gemini 3.8 lọt sang edge-tts/F5 và bị đọc thành tiếng. Gemini vẫn phải nhận nguyên thẻ (invariant 3).

## Nguồn
- Docs chính thức (aistudio.google.com/docs/speech-generation, cho `gemini-3.8-flash-tts` và `-lite-tts`): thẻ `<…>` bằng tiếng Anh kể cả với kịch bản tiếng Việt. Mục "Recommended vocal tags include" có ~45 thẻ (`<heavy breath>`, `<exhales>`, `<throat-clearing>`, `<whispering>`, `<pff>`…), không nói là đủ.
- Bên thứ ba (Replicate, MindStudio): bản 3.1 dùng `[...]`. Docs 3.8 không nhắc tới.

## Thiết kế
- `INLINE_TAG_PATTERN` = `<\s*/?[^\W\d_][\w \-]{0,40}>`: xóa mọi thẻ bắt đầu bằng chữ cái, bên trong chỉ có chữ/số/khoảng trắng/gạch nối. Bỏ `_VOCAL_EVENT_RE`.
- `_PAUSE_SHORT_RE` thêm `heavy breath`, `exhales` → dấu phẩy. `<long pause>` giữ như cũ.
- Không đụng `x<5 và y>3`, `a < b, c > d`. Chấp nhận xóa nhầm `a<b và c>d` (văn nói hiếm gặp).
- Gemini (`tts_engine.py:201`) không qua bộ lọc → không sửa. Colab (`colab_gen.py`, `presets.js` ~518) đã xóa mọi `<[^>]+>` → không sửa.

## Phạm vi
- KHÔNG làm: thẻ `[...]` và backchannel `|…|` → C8; danh sách thẻ trong prompt → C2.

## Các bước
- [x] `vi_text.py` theo thiết kế.
- [x] `test_vi_text`: vòng lặp qua toàn bộ thẻ chính thức (edge + F5), ca `heavy breath`, ca biểu thức toán.
- [x] `/kiem-tra` → `KIEM_TRA: DAT`; `smoke_studio` → `SMOKE_OK`.
- [ ] Commit → PR → `/code-review` → merge.

## File ảnh hưởng
- `vi_text.py`, `tests/test_studio_e2e.py`, `docs/plans/README.md`

## Kiểm tra
- `/kiem-tra` → `KIEM_TRA: DAT`
- `smoke_studio.py` không `--tts`: chỉ đổi hàm văn bản thuần, đã có test trực tiếp.
