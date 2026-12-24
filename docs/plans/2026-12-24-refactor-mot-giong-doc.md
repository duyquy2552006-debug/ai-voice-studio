# Một nguồn đọc duy nhất: giọng của bạn; gỡ edge-tts và mọi giọng AI khác
Trạng thái: Xong #40 · Người làm: Claude
Nhánh: (mỗi GĐ 1 nhánh) · PR: #40· Tạo: 2026-12-24 · Cập nhật: 2026-12-24

## Nhật ký
- 2026-12-24: người dùng duyệt cả 4 bước; GĐ1 xong (PR #37); GĐ2 xong (PR #38); GĐ3 xong (PR #39); GĐ4 xong code: gỡ thêm phần «gộp mẫu + quét giọng mẫu» vì chỉ phục vụ Colab/thiết kế giọng, đóng luôn C6b (`app.js` còn ~300 dòng); VS Code: thanh bên còn 3 nút · Bước tiếp: soát, gộp, bạn làm 1 video thật. Nói với người dùng bằng tên việc, không dùng mã.

## Bối cảnh
Bạn muốn «dùng một kiểu đọc tốt nhất thôi, có thể bỏ edge», và lo Claude sửa phần âm thanh thì tiếng có tốt không. Thước đo: ⭐ Giọng + số phút/video (đọc đúng chữ), video kiến thức 16:9 và 9:16.
Số đo (24/12): giọng của bạn đã chốt, đọc 38 giây mất 9,4 giây. Phòng video không dùng edge-tts. Phòng giọng: 0 hồ sơ tự tạo. Chưa có video thật nào; 10 mục chờ thử. Lõi sửa lần cuối 27/11, 6 việc đang chờ. Chạy thử: từ điển riêng có `4K → bốn ca` vẫn đọc «bốn nghìn» (dính cả phòng video).

Tra ngoài: giọng nhân bản chỉ chạy với key trả phí, mã hết hạn sau 1 năm không dùng (https://aistudio.google.com/docs/voice-replication); Flash-Lite TTS 6 USD/1 triệu token tiếng, từ 1/1/2027 là 12 USD (https://aistudio.google.com/docs/pricing); edge-tts không chính thức, nhiều người gặp lỗi 403 / không có tiếng (https://github.com/rany2/edge-tts/issues/458, https://pyvideotrans.com/replace-edgetts).

## Các hướng
| Hướng | Ai nghĩ | Lợi | Công | Rủi ro | Hoàn tác |
|---|---|---|---|---|---|
| A. Không code, chỉ làm video rồi tính | Claude | lộ đúng chỗ kẹt | 0 | lỗi đọc «4K» còn nguyên | – |
| B. Mở khóa lõi + sửa lỗi đọc chữ ngay, bỏ edge sau | Claude + Gemini (Gemini chọn) | sửa thứ đang ảnh hưởng video | ~10 file | thấp | gỡ từng PR |
| C. Chỉ gỡ edge ngay, giữ giọng Google có sẵn | cả hai | bớt 1 gói | 13 file | vẫn 2 kiểu giọng, video không hơn | gỡ 1–2 PR |
| D. Phòng giọng thôi đọc, chỉ còn làm đẹp giọng thu | Claude | đúng «một kiểu đọc», bớt nhiều code | ~20 file | dễ xóa nhầm từ điển viết tắt | gỡ 2 PR |
| E. Xóa hẳn phòng giọng | cả hai | gọn nhất | ~20 file | mất luôn chỗ làm đẹp file thu lẻ | khó hơn |
**Chọn B rồi D liền nhau**: bạn chốt «muốn 1 nguồn đọc tốt nhất thôi» nên không chờ làm xong video.
Ai sửa lõi: Gemini đề nghị giao cả 3 file cho Claude. Tôi chọn **`tts_engine.py` + `vi_text.py` cho Claude, `dsp.py` vẫn của Gemini**: phần chữ và gọi Google kiểm được bằng test, còn lọc ồn/độ to phải nghe bằng tai.

## Chia việc (Claude làm cả, lần lượt, mỗi GĐ 1 PR)
| GĐ | File chạm |
|---|---|
| 1. Gộp phần đọc giọng | PR #37 |
| 2. Mở khóa 2 file | `.claude/settings.json`, `.claude/agents/lam-gd.md`, skill `len-ke-hoach`, `scripts/pr.py`, `AGENTS.md`, `GEMINI.md`, `docs/DECISIONS.md`, `docs/plans/README.md` |
| 3. Từ điển viết tắt | `vi_text.py`, `static/motion/mo_giong.js`, `static/video.html`, `tests/test_doc_chu.py` (mới), `test_motion_giong.py`, `smoke_edge.py` |
| 4. Gỡ giọng AI | `static/index.html`, `app.js`, `presets.js`, `routes/{synthesize,chat,voice_dna,polish,common,system}.py`, `server.py`, `colab_gen.py`, `tts_engine.py`, `vi_text.py`, `requirements.txt`, `chay_voice_studio.bat/.sh`, `extension.js`, `package.json`, `smoke_studio.py`, các test đi kèm, tài liệu |

## Các bước
- [x] GĐ1: `/code-review` → sửa → `pr.py xong 37`.
- [x] GĐ2: bỏ 4 dòng chặn `tts_engine.py`, `vi_text.py`; `dsp.py` vẫn khóa. Đổi cách nghe → bạn nghe so 2 bản. C13 → Claude; C14 giữ Gemini; C8, C9, C11, C16 → đóng khi xong GĐ4.
- [x] GĐ3: từ điển riêng áp TRƯỚC bước đọc số, khóa dài nhất trước, khóa kết quả lại (như `_lock_tag`); thêm ô từ điển vào «⚙ Cài giọng» của phòng video (dùng `/api/abbreviations` sẵn có).
- [x] GĐ4: phòng giọng chỉ còn «Làm đẹp giọng»; gỡ edge-tts, giọng Google có sẵn, thiết kế giọng, khung chat, Colab, tủ hồ sơ. Test lõi: tách phần `dsp` sang `tests/test_dsp.py` (giữ nguyên từng ca, khóa cho Gemini) rồi mới bỏ phần edge. Kế hoạch chi tiết của GĐ này soát lại 1 lượt trên code trước khi xóa.
KHÔNG làm: đổi `dsp.py`, đổi cách nghe của giọng bạn, xóa file trong `workspace_data` (hồ sơ, key cũ để nguyên trên đĩa).

## Kiểm tra
- Mỗi PR: `/kiem-tra` → `KIEM_TRA: DAT`; GĐ3, GĐ4 thêm `smoke_studio.py --edge` → `SMOKE_OK`. GĐ2: sửa `dsp.py` vẫn bị chặn.
- GĐ3: `{"4K": "bốn ca"}`, `{"24/7": …}`, `{"4K": "4 ca"}` ra đúng chữ bạn ghi; không có từ điển → y như cũ; lưu ở phòng video, mở lại còn.
- GĐ4: `git grep -i edge_tts` rỗng; key trả phí + mã giọng + từ điển còn; chữ gửi Google cho bài mẫu giống hệt trước khi gỡ (so chữ, 0đ); làm đẹp 1 file WAV ra tiếng; `.venv` thiếu `edge_tts` vẫn mở được app.
- Hoàn tác: gỡ riêng từng PR.

## Cần bạn duyệt kèm
- Cho Claude tự bỏ 4 dòng chặn trong `.claude/settings.json` (GĐ4 bỏ thêm khóa của `tests/test_loi_am_thanh.py` sau khi tách, khóa `tests/test_dsp.py` thay vào).
- Mất hẳn: đọc thử 0đ, giọng Google có sẵn, thiết kế giọng, khung chat, Colab, tủ hồ sơ. Mốc cũ «sau 3 video» bỏ.

## Qua các lượt soát: đã đổi
- Lượt 1: thấy ô từ điển viết tắt nằm ở phòng giọng mà phòng video đang dùng → xóa phòng giọng ngay sẽ mất chỗ sửa.
- Gemini phản biện, nhận 4 ý (kiểm trên code): sót `.bat/.sh`/extension/test; thiếu bảng chia việc + `lam-gd.md`; bỏ giọng AI phải tách kế hoạch riêng; khóa kết quả từ điển. Nhận một phần ý test lõi: tách test `dsp` để đợt 2, test mới vẫn ở file riêng vì test lõi còn khóa.
- Lượt soát sau Gemini: bỏ việc bọc lại `tts_engine.py` (sẽ phải sửa lại ở đợt 2); C11 cũng hoãn vì chỉ phục vụ phòng giọng.
- Sau khi trình: bạn chốt chỉ 1 nguồn đọc → bỏ mốc chờ video, gộp hướng D vào kế hoạch này.
