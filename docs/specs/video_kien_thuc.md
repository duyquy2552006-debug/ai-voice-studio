# 🎬 Video kiến thức: kịch bản → đồ họa chuyển động → bạn tự đọc → MP4 (AI Voice Studio v3.0)

## Context
Bạn muốn biến AI Voice Studio thành app làm **video chia sẻ kiến thức có đồ họa chuyển động**. Bạn **tự đọc, tự thu giọng**, không dùng giọng AI.
Áp dụng quy tắc, quy trình và skill của repo app-gh-p-video. Đọc code thật ngày 23/12:
| Thứ | Hiện có | Dùng lại |
|---|---|---|
| Xử lý giọng thu | `dsp.apply_vocal_dsp` (dsp.py:324): cắt trầm, khử ồn afftdn, EQ, de-esser, chuẩn âm lượng 2 lượt, `sample_rate` tùy chọn. Rubberband tự bỏ qua khi tốc độ/cao độ để mặc định | Gọi nguyên hàm, **không sửa dsp.py** (lõi của Gemini) |
| Thu âm / vẽ / xuất video | 0 (grep `MediaRecorder\|getUserMedia\|canvas\|VideoEncoder` trong static/ = 0) | — |
| FFmpeg 9.1 của máy | libx264, h264_nvenc/amf, libvpx-vp9, libass, xfade, bộ lọc whisper | Ghép hình + giọng ra MP4 |
| Edge máy này (đo thật) | WebCodecs: H.264 annexb ✅, VP9 ✅; 90 khung 1080p = 1,47 s (~61 khung/s) | Xuất video trong trình duyệt |
| Test JS | V8 qua Electron/node (tests/test_studio_e2e.py:232, test_chon_engine.py) | Test hàm JS thuần |
| Repo video | Chữ động 5 kiểu (steps/kinetic_text.py), khớp giờ từ bằng chỗ lặng (steps/word_timing.py), đọc theo nháp + ✓/⚠ + giữ 5 lượt thu (steps/own_take.py, docs/specs/tu_doc.md), font Be Vietnam Pro (OFL) | Dời **ý + thuật toán** sang JS (code bên đó gắn chặt pydantic/ASS của nó). Chép font |
| Quyết định của bạn (repo video, DECISIONS 15/12) | «Đọc theo hình 1 mạch như lồng tiếng phim, **không phải nhớ bấm phím**»; đã bác «nhắc chữ + bấm → sang cảnh» | Giữ nguyên ở đây: đọc theo nháp, máy tự chia |

Đạt khi: (máy) `/kiem-tra` → `KIEM_TRA: DAT` có ≥ 25 ca V8 cho `mo_core.js` + test xuất: kịch bản mẫu 6 cảnh + 2 WAV giả → MP4 có 2 luồng, `r_frame_rate=30/1`, độ dài = dòng thời gian ±0,1 s, giọng −14 ±1 LUFS; `smoke_studio.py --edge` (Edge chạy ẩn xuất 2 s từ video.html, khung không đen) → `SMOKE_OK`. (bạn) BUOI_THU: 1 video 1–2 phút làm từ đầu tới cuối ≤ 30 phút, chấm Hình + Giọng ≥ 4/5.
Ảnh hưởng: 4 tab giọng cũ giữ nguyên, không xóa. requirements.txt không đổi (0 gói pip, 0 Node, 0 thư viện JS ngoài). Dữ liệu mới ở `workspace_data/motion/<id>/` (thêm .gitignore). Không đụng dsp.py/tts_engine.py/vi_text.py. Thêm 4 file route `routes/motion*.py`, mỗi file < 300 dòng; file JS mới ≤ 400 dòng.
Thước đo: ⭐ Hình + ⭐ Giọng (bạn chấm 1–5), số phút làm 1 video (kịch bản → MP4), tiền/video = 0đ · Loại video: kiến thức 16:9 (YouTube) + 9:16 (Shorts) — loại mới, GĐ0 ghi vào docs/PRODUCT.md
Kẹt ở đâu: app có 0/3 khả năng cần (thu âm 0, vẽ đồ họa 0, xuất video 0); 4/4 tab là giọng AI mà bạn không dùng cho loại video này.
Tra ngoài: W20261223-211636 – https://motioncanvas.io/docs/media/ · https://www.remotion.dev/docs/cli/whisper/transcribe · https://www.manim.community/plugin/manim-voiceover/ · find_repos: https://github.com/PansaLegrand/dojo-video-engine (MIT, cùng kiến trúc JSON cảnh → vẽ trong trình duyệt → xuất)
Kiếm tiền: 1) rủi ro chính là các video trông giống nhau, bớt bằng thêm kiểu hình và bố cục; 2) kịch bản và giọng của chính người dùng; 3) đồ họa hiện đúng lúc đọc; 4) không có người giả như thật, giọng máy đọc thì gắn nhãn ở Facebook, TikTok, Việt Nam; 5) cả 16:9 và 9:16 (docs/KIEM_TIEN.md).
Không code: PowerPoint Morph + Record (Microsoft 365 có phí) hoặc CapCut/Canva (kéo thả tay mỗi video, mẫu đẹp trả phí). Dùng được ngay hôm nay, nhưng video nào cũng phải kéo tay và tự khớp hình với giọng. App này tự sinh cảnh từ kịch bản và tự khớp hình theo giọng bạn.

## Hướng (Claude ghi trước, Gemini --ideas nghĩ riêng 23/12)
| Hướng | Lợi Hình / phút sửa | Công | Rủi ro | Hoàn tác | Chọn |
|---|---|---|---|---|---|
| C-H1 = G-H2: Canvas 2D trong trình duyệt, xem trước = bản xuất, WebCodecs → FFmpeg ghép giọng | cao: sơ đồ, số chạy, chữ động mượt, xem tức thì | 5 phiên | vừa: webview VS Code chặn mic → mở bằng Edge | xóa static/motion + routes/motion* | ✅ cả 2 phía chọn |
| C-H2 = G-H1: FFmpeg + ASS (libass) phía server | vừa: sơ đồ/biểu đồ khó, xem trước phải dựng lại | 3 phiên | thấp | dễ | ❌ không xem tức thì → tốn phút sửa |
| C-H3 = G-H3: Remotion / Motion Canvas (Node) | cao nhất | 4+ phiên | cao: phá Zero-Bloat, 2 hệ ngôn ngữ | khó | ❌ |

## Cú pháp kịch bản (bạn gõ, máy tự chia cảnh, 0 AI)
`# Tên video` → cảnh tiêu đề · `## Tên phần` → cảnh mới · `- ý` → gạch đầu dòng (mỗi dòng 1 nhịp) · `> câu` → trích dẫn ·
`[số] 75% | người dùng điện thoại` → số chạy · `[so sánh] Trước | Sau` + dòng `- a | b` · `[sơ đồ] A -> B -> C` (mỗi hộp 1 nhịp) · `**chữ chốt**` → chữ động.
Dòng thường (không ký hiệu) = **lời đọc** của nhịp ngay trên. Nhịp không có lời thì đọc chính chữ hiện. Màn hình hiện chữ ngắn, lúc thu thì hiện lời đọc.
Mỗi loại cảnh = 1 mục trong bảng `SCENE_TYPES` (cú pháp, bố cục, hàm vẽ, luật cho prompt AI) → thêm loại mới chỉ thêm 1 mục + test.

**Phát file dự án:** mọi file trong `workspace_data/motion/<id>/` (bản thu, MP4, `.srt`, ảnh) phát qua endpoint riêng có kiểm id + tên file; không mount tĩnh (xem DECISIONS «Bảo mật»).

## GĐ0 – Mang quy trình repo video sang (agent general-purpose sonnet, worktree riêng)
- Làm: `docs/PRODUCT.md` (app làm gì, thước đo, loại video ưu tiên) · `docs/BUOI_THU.md` (mục cần mắt/tai bạn; quá 5 mục chưa thử thì không làm tính năng mới) · `docs/DECISIONS.md` (mỗi quyết định 1 dòng + lý do; mở đầu bằng quyết định của kế hoạch này + chép dòng 15/12 «không bấm phím khi đọc») · `docs/specs/video_kien_thuc.md` = kế hoạch này (spec dài ở docs/specs; file docs/plans vẫn ≤ 60 dòng, trỏ tới spec) · skill `.claude/skills/len-ke-hoach/` (bản hợp repo này) · `.claude/agents/lam-gd.md` + `soat-loi.md` (đường dẫn repo này, cổng `/kiem-tra`, `pr.py`) · `scripts/hoi_gemini.py` (~150 dòng: `agy -p` chạy TRONG repo này, chế độ `--review-plan`/`--review-diff`/`--ideas`, chữ lệnh chép từ tools/prompts repo video, so `git status` trước/sau để bắt Gemini lỡ sửa file) · AGENTS.md thêm 4 dòng (spec, PRODUCT, BUOI_THU, file mới ≤ 400 dòng) · docs/LAM_VIEC_VOI_CLAUDE.md.
- Không làm: hook check_process, selftest, merge_agent, ab_branch (repo này đã có `/kiem-tra` + CI + `pr.py`). Không đổi phân công: Gemini vẫn chỉ sửa lõi âm thanh, thêm việc **chỉ đọc** là phản biện kế hoạch/diff.
- Hoàn tác: revert 1 PR (tài liệu + 1 script).
- Thử: `tests/test_scripts.py` thêm ca dựng lệnh agy (không gọi Gemini thật); `/kiem-tra` → DAT; chạy thật 1 lần `hoi_gemini.py --review-plan docs/specs/video_kien_thuc.md`.

## GĐ1a – Nền: dữ liệu dự án + đọc kịch bản (Claude, opus)
- Làm: `routes/motion_store.py` (pydantic Project/Scene/Beat/Segment{take,in,out,gain}, đọc/ghi `workspace_data/motion/<id>/project.json`, id chỉ `[a-z0-9-]`) · `routes/motion.py` (`GET/POST /api/motion/projects`, `GET/PUT /api/motion/projects/{id}`) · server.py `include_router` · `static/motion/mo_core.js` kiểu IIFE(window) như presets.js: `parseScript` (theo `SCENE_TYPES`), `estimateTiming` (âm tiết ÷ tốc độ đọc, mặc định 4 âm tiết/s, GĐ2 đo tốc độ thật của bạn), easing, số ngẫu nhiên có hạt giống (cấm `Date.now`/`Math.random` để bản xuất trùng bản xem) · `static/video.html` khung: ô kịch bản + danh sách cảnh · .gitignore.
- Không làm: vẽ, thu, xuất, sửa app.js (1814 dòng).
- Hoàn tác: revert PR; dữ liệu cũ không bị đụng.
- Thử: `tests/test_motion.py`: V8 `parseScript` (kịch bản mẫu → đúng số cảnh/nhịp/loại, lời gắn đúng nhịp, dòng trống/ký hiệu lạ không vỡ), `estimateTiming`; API lưu → đọc lại y nguyên, id `../x` → 400; `EXPECTED_ROUTES`; smoke: `GET /video.html` 200 + vòng lưu/đọc.

## GĐ1b – Bộ vẽ: 6 loại cảnh + chữ động + xem trước (Claude, opus)
- Làm: `mo_scenes.js` (bảng `SCENE_TYPES`: tiêu đề, gạch đầu dòng, số chạy, so sánh, sơ đồ hộp–mũi tên, trích dẫn; tách 2 file nếu gần 400 dòng) · `mo_kinetic.js` (chữ chốt 5 kiểu nảy/bay/lật/gõ/xuyên như kinetic_text) · `mo_draw.js` (nền chuyển màu chậm, khung an toàn 16:9/9:16, chủ đề màu) · `mo_page.js` (gõ kịch bản ↔ xem trước tức thì, ▶/kéo thời gian) · `static/fonts/` Be Vietnam Pro (ExtraBold chép từ repo video + Regular/SemiBold tải Google Fonts, OFL), chờ `document.fonts.load` trước khi vẽ.
- Không làm: thu, xuất.
- Hoàn tác: revert PR.
- Thử: V8 với canvas giả ghi lệnh: vẽ cùng t 2 lần → cùng lệnh; chữ dài ở 9:16 tự xuống dòng không tràn khung; grep cấm `Math.random`/`Date.now`. `smoke_studio.py --edge`: Edge chạy ẩn mở video.html, chờ font, chụp 1 khung → không đen/trống. BUOI_THU: dán kịch bản mẫu, xem 6 loại chạy, chấm Hình.

## GĐ2 – Thu giọng đọc theo nháp, máy tự chia nhịp (Claude, opus)
- Làm: `mo_record.js` + `mo_rec_worklet.js`: đếm 3-2-1 → video nháp chạy theo giờ ước tính, dưới hình hiện lời nhịp đang đọc to, nhịp sau nhỏ → bạn đọc 1 mạch, **không bấm phím**, ⏹ khi xong. Thu bằng AudioWorklet PCM 48 kHz mono, tắt echoCancellation/noiseSuppression/autoGainControl. Nạp file thu ngoài (điện thoại) dùng chung bước chia.
  `mo_core.js` thêm: `findPauses` (chỗ lặng ≥ 0,25 s từ PCM) + `alignBeats` (quy hoạch động: ghép mốc ước tính, đã co giãn theo độ dài thật, với chỗ lặng gần nhất theo thứ tự, chỗ lặng dài được ưu tiên) → mốc nhịp/cảnh; độ tin thấp → ⚠ · `encodeWav` · `speechGain` (bù to/nhỏ giữa các lượt) · `replaceRange` (thu lại cảnh = thay đoạn trong segments, không cắt file) · đo tốc độ đọc thật (âm tiết/s) lưu `workspace_data/motion/settings.json` để lần sau ước tính sát hơn.
  `routes/motion_voice.py`: `POST /api/motion/projects/{id}/take` → FFmpeg đổi 48 kHz mono → `dsp.apply_vocal_dsp` (low_cut, denoise, deess, **normalize_lufs=False**: chuẩn âm lượng 1 lần cho cả bài lúc xuất, vì đoạn thu lại < 3 s chuẩn riêng dễ sai). Giữ bản gốc; lượt không dùng giữ 5 bản.
- Không làm: Whisper (xem «Để sau»), sửa dsp.py.
- Hoàn tác: revert PR; dự án GĐ1 vẫn mở được (chưa thu = dùng giờ ước tính).
- Thử: V8 `findPauses`/`alignBeats` trên PCM giả (5 nhịp, lặng giữa nhịp; đọc nhanh hơn/chậm hơn ước tính 30% vẫn đúng mốc ±0,1 s; thiếu 1 chỗ lặng → ⚠ đúng nhịp đó), `encodeWav` (44 byte đầu), `replaceRange` 4 ca (cảnh đầu/giữa/cuối, lượt dài hơn/ngắn hơn). Python: WAV giả (`_make_synthetic_voice_wav`) → file sạch 48 kHz; > 200 MB/đuôi lạ → 400. BUOI_THU: thu thử 1 phút, chấm Giọng.

## GĐ3 – Xuất MP4 (Claude, opus)
- Làm: `mo_export.js`: vẽ từng khung `render(t)` lên OffscreenCanvas → VideoEncoder (H.264 annexb, `latencyMode:"realtime"` để không có khung B; máy không có thì VP9 bọc IVF bằng `mo_core.ivfWrap`), chờ khi `encodeQueueSize` cao (không đầy RAM) → gửi từng khúc ~2 s · thanh tiến độ, hủy được · không có WebCodecs → báo «mở bằng Edge/Chrome».
  `routes/motion_export.py`: `POST …/export/chunk` (ghi nối, kiểm số thứ tự) + `POST …/export/finish` → FFmpeg dựng đường tiếng theo segments (atrim + fade 10 ms 2 mép + `volume=gain`, khoảng không lời chèn `anullsrc`, phủ đủ [0, tổng thời lượng]) → `dsp._apply_two_pass_loudnorm(…, -14, 48000)` chuẩn cả bài (KHÔNG gọi `apply_vocal_dsp` lần 2: hàm đó luôn nén `acompressor` → nén kép) → ghép: H.264 `-framerate 30 -c:v copy`, VP9 → libx264 crf 18; aac 192k, `+faststart` → `workspace_data/motion/<id>/exports/<tên>.mp4` (không để ở `outputs/`: bị dọn sau 24 giờ).
- Không làm: .srt (GĐ4), nhạc nền.
- Hoàn tác: revert PR; video đã xuất là file rời.
- Thử: Python: FFmpeg tự tạo khúc H.264 annexb + VP9/IVF (testsrc) + 2 WAV giả + 1 khoảng lặng → finish → ffprobe 2 luồng, `r_frame_rate=30/1`, độ dài đúng ±0,1 s, ebur128 −14 ±1 LUFS; khúc sai thứ tự/thiếu → 400. V8 `ivfWrap` (header 32 byte «DKIF»). `smoke_studio.py --edge` xuất 2 s thật qua WebCodecs → MP4 khung không đen. BUOI_THU: xuất video đầu tiên, xem trên máy + điện thoại.

## GĐ4 – Dòng thời gian sóng âm + sửa mốc + phụ đề (Claude)
- Làm: `mo_timeline.js`: sóng âm, mốc cảnh/nhịp kéo được (hút vào chỗ lặng), ▶ nghe theo segments đồng bộ xem trước, «Thu lại cảnh này» / «Thu lại từ đây», ↩ bỏ lượt vừa thu, ✓/⚠ mỗi cảnh (⚠ từ alignBeats hoặc tốc độ đọc lệch > 40%). Phụ đề: `mo_core.wordTimes` = thuật toán word_timing.py (chỗ lặng ↔ dấu câu, chia giờ theo âm tiết trên phần có tiếng) → vẽ trên hình (bật/tắt) + `.srt` xuất kèm MP4.
- Không làm: tự nghe ra chữ.
- Hoàn tác: revert PR (mốc tự chia ở GĐ2 vẫn dùng được).
- Thử: V8 `wordTimes` (từ sau dấu phẩy bắt đầu sau chỗ lặng), định dạng srt, lịch phát segments; Python: finish có `.srt` cạnh MP4. BUOI_THU: kéo mốc, nghe chỗ khớp.

## GĐ5 – Đổi mặt app v3.0 (Claude, sonnet)
- Làm: `chay_voice_studio.bat/.sh` mở thẳng `/video.html` («/» vẫn là phòng giọng cũ, có nút qua lại) · `routes/system.py` thêm đích «video» cho cửa sổ Edge `--app` (webview VS Code chặn mic) · vscode-voice-studio có nút mở bằng Edge · bump 3.0.0 (package.json, test_studio_e2e, `<title>` index.html + video.html, tiêu đề AGENTS.md) · README, AGENTS «Kiến trúc lõi», LAM_VIEC_VOI_CLAUDE.
- Không làm: xóa tab giọng AI (hỏi bạn sau 1–2 tuần dùng).
- Hoàn tác: revert PR.
- Thử: `/kiem-tra` (test bản 3.0.0 + build VSIX), `/verify`.

## GĐ6 – Thêm loại cảnh: ảnh/chụp màn hình (Ken Burns + khung tô sáng), biểu đồ cột, khối code (Claude)
- Làm: 3 mục mới trong `SCENE_TYPES`: `[ảnh] tên.png | chú thích`, `[biểu đồ] A 30 | B 70`, khối ``` code ```; `POST /api/motion/projects/{id}/asset` (png/jpg/webp ≤ 20 MB) + nút tải ảnh ở video.html.
- Không làm: tải ảnh từ mạng (Pixabay như repo video).
- Hoàn tác: revert PR.
- Thử: V8 parse 3 cú pháp + vẽ không lỗi khi thiếu ảnh; API ảnh sai đuôi → 400; `EXPECTED_ROUTES`.

## GĐ7 – AI gợi ý chia cảnh (Claude, sonnet)
- Làm: nút «📋 Chép prompt»: kịch bản thường + luật cú pháp (lấy từ `SCENE_TYPES`) → bạn dán vào Gemini/Claude gói Pro (0đ) → dán kết quả lại, máy kiểm cú pháp (cách PR #9 làm prompt Claude Project).
- Không làm: gọi API trả tiền.
- Hoàn tác: revert PR.
- Thử: V8: prompt có đủ luật của mọi loại cảnh; kết quả mẫu từ AI parse ra đúng cảnh.

## Chia việc
| GĐ | Ai làm | File chạm | Chờ | Đợt |
|---|---|---|---|---|
| GĐ0 | agent general-purpose sonnet | docs/PRODUCT.md, docs/BUOI_THU.md, docs/DECISIONS.md, docs/specs/, .claude/skills/len-ke-hoach/, .claude/agents/, scripts/hoi_gemini.py, tests/test_scripts.py, AGENTS.md, docs/LAM_VIEC_VOI_CLAUDE.md | -- | 1 |
| GĐ1a | Claude opus | static/video.html, static/motion/, routes/motion.py, routes/motion_store.py, server.py, .gitignore, tests/test_motion.py, tests/test_studio_e2e.py, scripts/smoke_studio.py | -- | 1 |
| GĐ1b | Claude opus | static/video.html, static/motion/, static/fonts/, static/index.html, tests/test_motion.py, scripts/smoke_studio.py, docs/BUOI_THU.md | GĐ0, GĐ1a | 2 |
| GĐ2 | Claude opus | static/video.html, static/motion/, routes/motion_voice.py, server.py, tests/test_motion.py, tests/test_motion_voice.py, tests/test_studio_e2e.py, scripts/smoke_studio.py, docs/BUOI_THU.md | GĐ1b | 3 |
| GĐ3 | Claude opus | static/video.html, static/motion/, routes/motion_export.py, server.py, tests/test_motion_export.py, tests/test_studio_e2e.py, scripts/smoke_studio.py, docs/BUOI_THU.md | GĐ2 | 4 |
| GĐ4 | Claude | static/video.html, static/motion/, routes/motion_export.py, tests/test_motion.py, tests/test_motion_export.py, docs/BUOI_THU.md | GĐ3 | 5 |
| GĐ5 | Claude sonnet | chay_voice_studio.bat, chay_voice_studio.sh, routes/system.py, vscode-voice-studio/, static/index.html, static/video.html, tests/test_studio_e2e.py, AGENTS.md, README.md, docs/LAM_VIEC_VOI_CLAUDE.md | GĐ4 | 6 |
| GĐ6 | Claude | static/motion/, static/video.html, routes/motion.py, tests/test_motion.py, tests/test_studio_e2e.py | GĐ5 | 7 |
| GĐ7 | Claude sonnet | static/motion/, static/video.html, tests/test_motion.py | GĐ6 | 8 |
Mỗi GĐ: 1 nhánh `feat/video-<gd>` + `pr.py mo` → `/code-review` → `pr.py xong` (tự merge khi xanh, như bạn đã cho phép). Trước đợt 1: đóng PR #16 đang mở (Bước tiếp trong kế hoạch của nó); `workspace_data/profiles.json` đang sửa dở thì để nguyên, không commit.

## Kiểm tra
Cuối mỗi GĐ: `/kiem-tra` → DAT; GĐ1a–5 thêm `/verify` → SMOKE_OK (GĐ1b, GĐ3 có `--edge`); GĐ có JS mới → ca V8. Đầu–cuối (sau GĐ3): kịch bản mẫu → thu 1 phút → xuất MP4 → BUOI_THU chấm Hình/Giọng, ghi số phút làm.
Để sau (docs/ideas.md): Whisper nghe ra chữ → mốc chắc hơn + bắt đọc sai (bộ lọc whisper có sẵn trong FFmpeg 9.1, cần tải model ggml 150–470 MB → hỏi bạn trước) · nhạc nền tự hạ khi nói · ảnh stock · nâng khử ồn arnndn (việc lõi → dòng `Gemini`).

Qua các lượt soát: (1) kiểm trên máy thật: Edge mã hóa H.264/VP9 + đo tốc độ; rubberband tự tắt khi mặc định; FFmpeg có libx264/vp9 → bỏ thư viện ghép MP4 bằng JS (IVF tự viết ~30 dòng, H.264 annexb thì FFmpeg đọc thẳng). (2) Thu bằng AudioWorklet thay MediaRecorder: giờ tính theo số mẫu nên không lệch. Thu lại cảnh = thay đoạn trong segments, không cắt file → không sửa dsp.py, không phải giao Gemini. (3) Trang riêng video.html thay vì tab trong app.js 1814 dòng → không đụng file to, không chờ C6b. (4) Đổi thứ tự: Xuất MP4 lên trước dòng thời gian → sau GĐ3 đã ra video đầu tiên. (5) Whisper sang «Để sau»: cần tải model, và kịch bản đã có chữ nên phụ đề không cần nghe ra chữ.
Gemini phản biện (23/12, 5 ý, nhận cả 5 sau khi kiểm): [Cao] FFmpeg đọc H.264 thô mặc định 25 khung/s → thêm `-framerate 30`, chặn khung B, chờ `encodeQueueSize`, fade mép + `anullsrc` khoảng lặng · [Cao] bấm Space trái DECISIONS 15/12 (đã Grep, đúng: «không phải nhớ bấm phím») + tiếng gõ phím lọt vào bản thu → đổi sang đọc theo nháp, máy tự chia nhịp bằng chỗ lặng; chuẩn LUFS 1 lần lúc xuất (thu lại < 3 s chuẩn riêng dễ sai, tu_doc.md:148) · [Vừa] bảng Chia việc: GĐ0 dùng agent lam-gd mà chính GĐ0 mới tạo → dùng agent general-purpose; .srt dời sang GĐ4; bổ sung file chạm (BUOI_THU, EXPECTED_ROUTES, video.html) · [Vừa] GĐ1 quá to → tách GĐ1a nền / GĐ1b vẽ + bảng `SCENE_TYPES` · [Vừa] thiếu test đường xuất thật → `smoke_studio.py --edge` + kiểm `r_frame_rate` và LUFS.
Lượt soát sau Gemini: soát riêng phần sửa. (a) Chia nhịp tự động: lượt thu lại 1 cảnh chỉ chia nhịp trong lượt đó; «thu lại từ đây» dùng cùng `replaceRange`. (b) Bỏ chuẩn LUFS từng lượt thì 2 lượt to/nhỏ khác nhau → thêm `speechGain` lưu ở Segment.gain, áp cả lúc nghe thử (WebAudio) lẫn lúc xuất (`volume=`), không đổi file. (c) Đọc theo nháp mà ước tính sai tốc độ thì bạn bị hụt → đo tốc độ đọc thật lưu settings.json. (d) `--edge` chỉ chạy trên máy bạn (CI Ubuntu không có Edge) → `/verify`, không đưa vào CI.
