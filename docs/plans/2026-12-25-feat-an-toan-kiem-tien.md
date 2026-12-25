# Làm video kiếm tiền mà không phạm luật, từ ý tưởng tới lúc đăng
Trạng thái: Đang làm · Người làm: Claude
Nhánh: 1 nhánh mỗi GĐ · PR: #45· Tạo: 2026-12-25 · Cập nhật: 2026-12-25

## Nhật ký
- 2026-12-25: đã tra luật 4 nơi (YouTube, Meta, TikTok, Việt Nam), viết spec. · Bước tiếp: người dùng duyệt.
- 2026-12-25: người dùng duyệt cả 4 việc (gồm 3 kiểu hình), cho vượt «quá 5 mục chờ thử» và tự gộp. Code xong GĐ1. · Bước tiếp: gộp GĐ1 → GĐ2a.
- 2026-12-25: GĐ1 đã gộp (số 44). GĐ2a, 2b, 3 code bằng 3 agent song song nên gộp chung 1 PR; sửa 9 lỗi sau khi soát; phát hiện luật Facebook «text montage». · Bước tiếp: gộp → 3 kiểu hình → xuất video thử.

## Bối cảnh
Người dùng muốn mỗi ý tưởng, mỗi việc mới, mỗi video đều không phạm luật mà không phải tự nhớ. Đã dò cả đường đi của 1 video: 9 chỗ dễ phạm, app mới có rào ở 2 chỗ và cả 2 còn lỏng. Chi tiết: docs/specs/an_toan_kiem_tien.md.

Tra ngoài: Meta và luật Việt Nam bắt gắn nhãn giọng AI giống người thật; YouTube thì không – https://transparency.meta.com/enforcement/taking-action/transparency-for-ai-generated-media/ , https://lsvn.vn/thong-bao-va-gan-nhan-nhan-biet-noi-dung-do-ai-tao-ra-the-nao-a172678.html (đủ link ở spec)
Kiếm tiền: 1) máy so với các video trước để bớt giống nhau; 2) nhắc khi kịch bản chỉ là bài chép; 3) giữ cảnh báo hình đứng yên; 4) chỉ người hoạt hình, mặc định tắt, cảnh báo ở chủ đề nhạy cảm; 5) dùng cho cả video dài và ngắn.

## Hướng đã cân
| Hướng | Lợi | Công | Rủi ro |
|---|---|---|---|
| Không code: chỉ ghi luật vào tài liệu | nhắc được Claude, không nhắc được lúc làm video | nhỏ | quên khi đăng |
| **Chốt quy trình + bảng «Trước khi đăng» trong app (chọn)** | chặn ở cả 9 chỗ | vừa | dò từ khóa có thể sót |
| Bắt AI chấm luật trước mỗi lần xuất | hiểu nghĩa tốt hơn | nhỏ | phải gửi video đi, chậm; nên chỉ gộp vào nút đã có |

Cập nhật luật mỗi tháng (Claude và Gemini nghĩ riêng, cùng chọn hướng 2):
| Hướng | Lợi | Công | Rủi ro |
|---|---|---|---|
| Không code: tự nhớ lịch, bảo Claude tra | 0đ | 0 | dễ quên |
| **2. Tới hạn thì app và Claude tự báo; máy đọc 8 trang luật so cũ/mới, Claude sửa (chọn)** | không phải nhớ, có chữ cũ/mới để đối chiếu | vừa | cả tháng không mở app lẫn Claude thì trễ |
| GitHub hoặc Claude chạy trên mạng theo lịch | máy tắt vẫn chạy | vừa | Facebook, TikTok dễ chặn máy chủ; GitHub tự tắt lịch khi dự án công khai im 60 ngày |

Nghĩ riêng 2 phía (GĐ2): Gemini chọn cùng hướng. Nhận thêm: nhắc video dọc dưới 1 phút (TikTok), ghi dấu nguồn giọng rõ ràng. Bác: đóng nhãn cố định lên hình (bẩn hình, luật cho đặt ở mô tả).

## Chia việc
| GĐ | Ai làm | File chạm | Chờ | Đợt |
|---|---|---|---|---|
| 1 Chốt quy trình | Claude | docs/KIEM_TIEN.md, scripts/hoi_gemini.py, pr.py, session_brief.py, skill, _MAU, test_scripts | – | 1 |
| 2a Bảng «Trước khi đăng» | Claude | mo_luat.js, motion_luat.py (mới), mo_take, mo_export, mo_export_ui, mo_page, motion_voice, motion_read, motion_export, video.html, server.py, smoke_studio, test_studio_e2e, test | 1 | 2 |
| 2b Dặn AI + AI chấm | Claude | mo_ai, mo_review, motion_review, review_text, test | 2a | 3 |
| 3 Cập nhật luật mỗi tháng | Claude | scripts/kiem_luat.py (mới), .claude/skills/cap-nhat-luat (mới), mo_luat, mo_page, session_brief, AGENTS.md, KIEM_TIEN.md, LAM_VIEC_VOI_CLAUDE.md, .gitignore, test | 2a | 4 |

Việc nối tiếp, kế hoạch riêng: 3 kiểu hình (sau GĐ3) → nhân vật 2D (sau khi người dùng xem 3 kiểu hình). Điều kiện luật của 2 việc đó ghi sẵn ở cuối spec.

## Kiểm tra (mỗi GĐ 1 PR)
- `/kiem-tra` → `KIEM_TRA: DAT` · GĐ2a, 2b, 3 thêm `/verify` → `SMOKE_OK` có `--edge` · `/code-review` · CI xanh.
- Smoke tự dựng dự án có chữ tiền bạc + lượt máy đọc: bảng phải báo đủ nhãn Facebook, TikTok, Việt Nam và cảnh báo chủ đề. Xong GĐ3: chạy thật 1 lần, đủ 8/8 trang.

## Soát
Gemini phản biện: nhận 5/5 (đã kiểm trên code): tách kiểu hình và nhân vật ra; thẻ dáng không trùng từ khóa hình `não`; 3 nguồn giọng thay vì 2; AI chấm không đoán «có ý riêng»; giữ ngoại lệ «không liên quan – lý do».
Gemini phản biện lần 2 (sau khi thêm GĐ3): nhận 4,5/5: bỏ phần app tự chạy ngầm; ghi nguồn giọng vào `.goc.json` lúc xuất; tách GĐ2 thành 2a, 2b; smoke tự dựng dự án; đồng bộ 30 ngày. Bác nửa ý 1 (bỏ cả script đọc trang): đo thật cho thấy đọc thường mất chữ ở Facebook, TikTok; script mở `about:blank` rồi chuyển trang nên không phải sửa `edge_cdp.py`.
Lượt soát sau Gemini: `_prune` xóa theo `<lượt>.*` nên file dấu tự được dọn; so giống nhau làm ở trình duyệt vì chỉ `mo_core.js` đọc được loại cảnh; đo 3 dự án thật: trùng chữ cao nhất 30%, quá ít mẫu nên ngưỡng chỉ dùng để nhắc.
Qua các lượt soát: đã tách kiểu hình và nhân vật ra; thêm chốt cho `feat` nhỏ không có kế hoạch; thêm luật Meta và Việt Nam.

## Cần duyệt cùng lúc
Bỏ qua luật «quá 5 mục chưa thử» cho GĐ2–3 và 3 kiểu hình; mỗi tháng 1 lần Claude mở Edge ẩn đọc 8 trang luật công khai (không gửi dữ liệu của bạn), rồi sửa luật và tự gộp; tự gộp khi xanh. Không tốn tiền, không cài gì, không xóa gì.
