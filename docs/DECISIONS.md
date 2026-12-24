# Quyết định đã chốt (và lý do)

Mỗi dòng: ngày – chốt gì – vì sao. Muốn làm ngược lại → hỏi chủ dự án trước, rồi sửa dòng ở đây (không xóa, ghi "đổi ngày …").

## Bảo mật
- 23/12/2026 – **App chỉ nhận yêu cầu từ chính nó (`routes/guard.py`), không CORS; `/media` chỉ phát `uploads` + `outputs`.** Vì: trước đó trang web lạ đọc được cả thư mục chứa API key và gửi được lệnh vào app; chỉ bỏ CORS thì chưa chặn được lệnh ngầm và tên miền giả.

## Video kiến thức (spec: docs/specs/video_kien_thuc.md)
- 24/12/2026 – **Phòng video được đọc bằng máy, nhưng chỉ bằng giọng nhân bản của chính bạn, và chỉ gọi Google (trả phí) khi bạn bấm 🔊. Key trả phí cất riêng, khung chat không dùng. Tự thu giọng vẫn giữ nguyên.** Vì: giảm số phút/video mà vẫn là giọng của bạn, hợp chính sách; nới quyết định 23/12 «bạn tự đọc, không dùng giọng AI». Bác: giọng có sẵn của Google, xoay nhiều key, tự đọc khi chưa bấm.
- 24/12/2026 – **Lớn dần bằng rào chắn nhỏ, không đại tu: chưa đổi sang ES module, chưa tách `app.js`; chỉ tách file khi việc kế tiếp cần chạm vào nó. Tách code và đổi hành vi không chung 1 PR.** Vì: Claude và Gemini nghĩ riêng đều chọn vậy; đại tu dễ gãy test mà video không đẹp hơn (spec: specs/lo_trinh_ben_vung.md).
- 24/12/2026 – **Kho đồ họa dùng chung: hình nét của Lucide (ISC) đổi sẵn thành số liệu trong repo; đặt bằng thẻ `{tên}` trong kịch bản, giờ từng từ tính từ chỗ lặng; kéo nhãn thì ghi độ trễ vào chính thẻ.** Vì: kịch bản vẫn là nguồn duy nhất, thêm hình sau khi thu không mất giọng. Bác: kho SVG/PNG ở máy chủ + lớp mốc riêng (đổi dữ liệu, phải lọc file lạ), nhận dạng giọng nói (nặng).
- 24/12/2026 – **Kéo mốc chỉ dời chỗ hình đổi trong cùng 1 lượt thu; ranh giới giữa 2 lượt thu khác nhau không kéo được. Phụ đề trên hình mặc định tắt, file `.srt` luôn xuất kèm.** Vì: kéo trong 1 lượt không bao giờ mất tiếng; chữ trên hình thường đã gần giống lời đọc nên bật sẵn sẽ trùng chữ.
- 23/12/2026 – **Lượt thu qua `apply_vocal_dsp` đúng 1 lần; lúc xuất chỉ chuẩn âm lượng. Video xuất để ở `workspace_data/motion/<id>/exports/`.** Vì: `apply_vocal_dsp` luôn nén nên gọi 2 lần là nén kép; `outputs/` tự dọn sau 24 giờ.
- 23/12/2026 – **Biến app thành công cụ làm video kiến thức: kịch bản → đồ họa chuyển động → bạn tự đọc → MP4 (v3.0).** Vì: bạn tự đọc, không dùng giọng AI; app chưa có thu âm, vẽ, xuất video.
- 23/12/2026 – **Vẽ bằng Canvas 2D trong trình duyệt, xuất bằng WebCodecs, FFmpeg ghép giọng; 0 gói pip, 0 Node, 0 thư viện JS ngoài.** Vì: xem trước = bản xuất nên ít phút sửa; cả Claude và Gemini chọn hướng này; giữ Zero-Bloat. Bác: FFmpeg+ASS (không xem tức thì), Remotion/Motion Canvas (phá Zero-Bloat).
- 23/12/2026 – **Trang riêng `/video.html`, không thêm tab vào `app.js`.** Vì: `app.js` ~1,8k dòng; trang riêng không đụng file to, không chờ C6b. 4 tab giọng cũ giữ nguyên.
- 23/12/2026 – **Kịch bản gõ theo cú pháp riêng, máy tự chia cảnh, 0 AI; mỗi loại cảnh = 1 mục `SCENE_TYPES`.** Vì: thêm loại mới chỉ thêm 1 mục + test.
- 23/12/2026 – **Chuẩn âm lượng −14 LUFS 1 lần cho cả bài lúc xuất; lượt thu chỉ cắt trầm/khử ồn/de-ess (`normalize_lufs=False`); bù to/nhỏ bằng `Segment.gain`.** Vì: đoạn thu lại < 3 s chuẩn riêng dễ sai. Không sửa `dsp.py` (lõi của Gemini).
- 24/12/2026 – **Kế hoạch tính năng mới / đổi cách làm / gọi dịch vụ ngoài phải tra mạng trước, ghi dòng «Tra ngoài» kèm link; thiếu thì `hoi_gemini.py --review-plan` dừng.** Vì: luật này chốt 23/12 nhưng chỉ sửa bên app ghép video, nên ở đây vẫn sót: suýt đổi sang đường gọi Google cũ («legacy») vì chỉ nhìn code.
- 24/12/2026 – **Bỏ bước Gemini soát diff khỏi quy trình (chỉ chạy khi chủ dự án yêu cầu); giữ nghĩ hướng (`--ideas`) và phản biện kế hoạch (`--review-plan`) như cũ.** Vì: `/code-review` của Claude đã soát mọi PR nên bị trùng; 5/11 lượt gọi Gemini ngày 23–24/12 là soát diff; hai bước kia chủ dự án thấy vẫn hữu dụng.
- 23/12/2026 – **Thêm việc cho Gemini chỉ ở dạng ĐỌC (phản biện kế hoạch/diff, nghĩ hướng) qua `scripts/hoi_gemini.py`; phân công sửa lõi âm thanh không đổi.** Vì: kiểm bằng so `git status` trước/sau lượt gọi, lỡ sửa file thì báo lỗi.
- 23/12/2026 – **Mỗi GĐ 1 nhánh `feat/video-<gd>`, 1 file kế hoạch ≤ 60 dòng trỏ tới spec dài ở `docs/specs/`; file mới ≤ 400 dòng.** Vì: giảm ngữ cảnh mỗi phiên.
- 15/12/2026 (chép từ repo video) – **Đọc theo hình 1 mạch như lồng tiếng phim, máy tự cắt ra từng cảnh; không làm «nhắc chữ + bấm → sang cảnh».** Vì: không phải nhớ bấm phím; tiếng gõ phím lọt vào bản thu. Ở đây: đọc theo nháp chạy theo giờ ước tính, máy chia nhịp bằng chỗ lặng, không bấm phím khi đọc.
