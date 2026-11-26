# Kế hoạch v2 — Làm việc với Claude: quy trình code · sản xuất giọng · lộ trình
Trạng thái: Xong
Nhánh: chore/quy-trinh-v2 · PR: #1 · Tạo: 2026-11-26 · Cập nhật: 2026-11-26

## Nhật ký
- 2026-11-26: Đã duyệt. Đã làm A0, A1, A2, A4, A5, B1 trên nhánh. Đã chạy thử `run-studio` thật (port 8799: health → upload → polish rubberband/two-pass → tải output 200 → 404 khi thiếu file). A3 (`gh repo create`) bị auto mode chặn → người dùng tự chạy. Bước tiếp: tạo remote → push nhánh → PR → merge.
- 2026-11-26: `/kiem-tra` ĐẠT (`V8_SYNTAX_OK` + `ALL TESTS PASSED`). Thử deny bằng `claude -p --settings`: `reset --hard`, `git clean -n`, `push --force`, Read `chat_config.json` đều bị chặn; `git fetch` chạy. Deny vẫn có hiệu lực khi workspace chưa trust. Chưa kiểm được `plansDirectory` (cần một phiên plan mode mới; xem mục Kiểm tra 0).
- 2026-11-26: Bổ sung bảo vệ key: `scripts/scan_secrets.py` (stdlib, che giá trị; đã thử bắt được key giả rồi sạch lại) nằm trong `/kiem-tra`; `.gitignore` thêm `.env*`/`*.pem`/`*.key`; AGENTS.md invariant 4; SAN_XUAT_GIONG.md bước 0 (key riêng theo dự án Google Cloud, không bật thanh toán). Đã quét repo `app-gh-p-video` (319 file, bản mới nhất): không có key. **Bước tiếp:** người dùng chạy `! gh repo create ai-voice-studio --private --source . --remote origin` → nói "push" → Claude đẩy `main` + nhánh, tạo PR, `/code-review` → "merge". Sau đó thử Kiểm tra 0 (`plansDirectory`).
- 2026-11-26: Rà soát token, làm Phần D (10/10). Đã kiểm chứng:
  - `kiem_tra.py` → `KIEM_TRA: DAT`; có key giả → `KHONG_DAT` (đã che giá trị).
  - `smoke_studio.py` → 5 PASS + `SMOKE_OK`; port 8799 đã giải phóng, không còn file thử.
  - `git hook run pre-commit`: có key giả → chặn, sạch → qua.
  - `session_brief.py` qua bash: in đúng 3 dòng.

  `plansDirectory` vẫn chưa có tác dụng trong phiên VS Code này (phiên đã chạy từ trước), quy trình không phụ thuộc vào nó nữa.
  Bước tiếp:
  1. Mở phiên mới → kiểm tra hook SessionStart có in tóm tắt.
  2. Người dùng chạy `! gh repo create ai-voice-studio --private --source . --remote origin` → nói "push" → PR → `/code-review` → "merge".
  3. Làm C4.
- 2026-11-26: Đã tạo repo private, PR #1. `/code-review medium` tìm 8 lỗi, đã sửa hết (commit `1d66232`). `kiem_tra` DAT, `smoke --tts` SMOKE_OK. Squash-merge PR #1. Bước tiếp: phiên mới kiểm tra hook SessionStart, rồi làm C1 hoặc C4.

## Phần D — Tiết kiệm token & tự động hóa (2026-11-26)
- [x] `scripts/kiem_tra.py`: gộp `/kiem-tra` thành 1 lệnh, đạt thì in 4 dòng.
- [x] `scripts/smoke_studio.py`: gộp `/verify` thành 1 lệnh (port 8799, tự dọn); có `--tts` và `--keep`.
- [x] `.githooks/pre-commit` quét key; `chay_voice_studio.bat` tự bật `core.hooksPath`.
- [x] `scripts/session_brief.py` + hook SessionStart: tóm tắt nhánh, kế hoạch đang làm và Bước tiếp.
- [x] AGENTS.md:
  - thêm mục "Tiết kiệm token" (không gọi subagent, Grep + offset, kế hoạch ≤ 60 dòng, `/verify` chỉ khi hành vi đổi, `/code-review low`);
  - vòng đời kế hoạch còn 4 trạng thái.
- [x] Một nguồn sự thật:
  - cheat sheet trỏ về AGENTS.md;
  - `plans/README.md` bỏ mục Quy ước;
  - `_MAU.md` đưa Nhật ký lên đầu.
- [x] Memory: rà soát kế hoạch 1 vòng có kiểm chứng.

## Context
Quy trình v1 đã chạy (nhánh theo task, AGENTS.md, allowlist, skill test). Lần kiểm chứng `/verify` lộ ra 3 vấn đề:
1. Skill dự án `verify` trùng tên với `/verify` có sẵn của Claude Code. Theo docs, skill dự án sẽ **thay thế** bản có sẵn, tức là mất luôn khả năng kiểm chứng app chạy thật.
2. Các luật "cấm" trong AGENTS.md chỉ là hướng dẫn. Bạn đang chạy auto mode, nên muốn chặn chắc chắn phải dùng **deny rule**.
3. Dự án ghi "Đa Laptop" nhưng chưa có remote: chưa có sao lưu, đồng bộ máy bằng USB.

Bạn đã chọn: GitHub private + làm cả 3 phần (quy trình code, quy trình sản xuất giọng, lộ trình phát triển).
`gh` đã đăng nhập (`duyquy2552006-debug`, scope `repo`).

---

## Phần A — Quy trình code (làm ngay, trên nhánh `chore/quy-trinh-v2` → PR đầu tiên)

### A0. Cấu trúc file kế hoạch (làm đầu tiên)
**Vấn đề:** plan mode đang ghi vào `~/.claude/plans/` với tên ngẫu nhiên. Kế hoạch nằm ngoài repo, không theo sang laptop khác, không có trạng thái để biết việc nào đang dở.

- **Đưa kế hoạch vào repo:** thêm `"plansDirectory": "docs/plans"` vào [.claude/settings.json](.claude/settings.json). Từ đó plan mode ghi thẳng vào `docs/plans/`.
- **Cấu trúc thư mục:**
  ```
  docs/plans/
  ├── README.md                         ← chỉ mục + lộ trình (bảng: #, ưu tiên, việc, trạng thái, file, PR)
  ├── _MAU.md                           ← mẫu kế hoạch
  └── YYYY-MM-DD-<loai>-<mo-ta>.md      ← mỗi task vừa/lớn một file, vd 2026-11-26-chore-quy-trinh-v2.md
  ```
- **Mẫu `_MAU.md`:**
  ```
  # <Tiêu đề>
  Trạng thái: Nháp | Đã duyệt | Đang làm | Hoãn | Xong
  Nhánh: <feat/...> · PR: <#> · Tạo: <ngày> · Cập nhật: <ngày>

  ## Bối cảnh        — vì sao làm, kết quả mong muốn
  ## Phạm vi         — làm / KHÔNG làm
  ## Các bước        — checklist "- [ ]", tick dần khi làm
  ## File ảnh hưởng
  ## Kiểm tra        — lệnh cụ thể + kết quả mong đợi
  ## Nhật ký         — mỗi phiên 1–3 dòng: đã xong gì, vướng gì, bước tiếp theo
  ## Nguồn tham khảo — nếu có
  ```
- **Vòng đời:**
  - **Nháp:** plan mode.
  - **Đã duyệt:** bạn bấm duyệt. Claude đổi tên file theo quy ước và thêm một dòng vào `README.md`.
  - **Đang làm:** tạo nhánh, tick checklist, ghi Nhật ký trước khi `/clear` hoặc hết phiên.
  - **Xong:** PR đã merge, ghi số PR.
  - **Hoãn:** khi bạn nói "lưu làm sau" (đúng tình huống vừa xảy ra).
- **Tiếp tục việc dở:** chỉ cần nói "làm tiếp kế hoạch `<tên file>`". Claude đọc phần Nhật ký để biết đang ở đâu (mẫu "Document & Clear" trong docs best-practices).
- **Task nhỏ** (1 file, rõ ràng): không cần file kế hoạch.
- `docs/plans/README.md` **thay cho** `docs/LO_TRINH.md` (gộp chỉ mục và lộ trình làm một, tránh hai nơi lệch nhau).
- Kế hoạch này sẽ là file đầu tiên: `docs/plans/2026-11-26-chore-quy-trinh-v2.md`. Các mục C1–C6 ghi vào bảng trong `README.md` với trạng thái "Chưa làm".

### A1. Kiểm chứng 2 lớp, tách tên skill
- Đổi `.claude/skills/verify/` thành **`.claude/skills/kiem-tra/`** (`name: kiem-tra`). Nội dung giữ nguyên: test E2E + build VSIX khi `vscode-voice-studio/` đổi. Đây là cổng DoD nhanh.
- Tạo **`.claude/skills/run-studio/SKILL.md`**: công thức khởi chạy cho `/verify` và `/run` có sẵn (docs: skill `run-*` được dùng làm "handle"):
  - Chạy `.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8799` ở chế độ nền. **Port 8799 để không đụng instance 8765 của bạn**, vì `chay_voice_studio.bat` kill mọi process khớp `8765`.
  - Poll `GET /api/health` → các luồng nên chạy: `GET /api/profiles`, `POST /api/polish` với WAV tổng hợp (cách tạo WAV đã có ở `_make_synthetic_voice_wav` trong [tests/test_studio_e2e.py](tests/test_studio_e2e.py)), mở `http://127.0.0.1:8799` cho UI.
  - Dừng đúng PID đã khởi chạy. Các lưu ý:
    - `edge-tts`/Gemini cần mạng; Gemini cần key trong `chat_config.json`.
    - `lifespan` khi khởi động sẽ xóa file tạm cũ hơn 24h (giống chạy bình thường).
    - File output thử nghiệm nằm trong `workspace_data/outputs/` (đã ignore).
- **DoD mới:** mọi task → `/kiem-tra`. Task đụng `server.py`/`static/`/`dsp.py` → thêm `/verify`. Báo cáo phải kèm **lệnh đã chạy và output thật** (docs: "ask for evidence").

### A2. Deny rules (có hiệu lực ở mọi chế độ, kể cả auto)
Thêm vào `permissions.deny` trong [.claude/settings.json](.claude/settings.json), mỗi rule ghi cả dạng `PowerShell(...)` lẫn `Bash(...)`:
- `git push --force *`, `git push -f *`, `git reset --hard *`, `git clean *`
- `Read(workspace_data/chat_config.json)`: giữ API key Gemini ngoài ngữ cảnh của Claude. Docs ghi rõ rule này không chặn được script tự mở file, nên AGENTS.md vẫn giữ dòng "không đọc/in file này".

Thêm vào allow: `git fetch *`, `git pull --ff-only *`, `gh pr view *`, `gh pr diff *`, `gh pr checks *`.
`git push`, `gh pr create`, `gh pr merge` vẫn phải hỏi.

### A3. GitHub private + luồng PR
- `gh repo create ai-voice-studio --private --source . --remote origin --push` (chỉ đẩy `main`). Kiểm tra trước bằng `git ls-files` là không có secret.
- Vòng làm việc mới:
  ```
  yêu cầu → (plan → duyệt) → nhánh → sửa → /kiem-tra (+ /verify)
  → "push" → gh pr create → /code-review → bạn xem → "merge"
  → gh pr merge --squash --delete-branch → git pull --ff-only
  ```
- Tiêu đề PR viết theo Conventional Commits tiếng Việt, vì `gh pr merge --squash` dùng tiêu đề PR làm commit trên `main`.
- Lưu ý khi squash (theo nguồn tham khảo): trước merge, rebase nhánh lên `main` mới nhất rồi chạy lại `/kiem-tra`, để kết quả test khớp đúng bản sẽ vào `main`.
- Laptop mới: `gh repo clone duyquy2552006-debug/ai-voice-studio` → `chay_voice_studio.bat` → chép `bin/` bằng `dong_goi_usb_ffmpeg.bat` nếu cần → nhập lại API key trong ⚙️ (key không đồng bộ qua Git).

### A4. Giữ ngữ cảnh gọn (theo docs best-practices)
Ghi vào cheat sheet:
- 1 task = 1 nhánh = 1 phiên; `/clear` giữa các task.
- Sau 2 lần sửa hướng mà vẫn sai → `/clear` + viết lại yêu cầu rõ hơn.
- Task nhiều ngày: `/rename <tên>`, quay lại bằng `claude --resume <tên>`; lưu tiến độ vào `docs/plans/<task>.md` ("Document & Clear").
- `Esc` để dừng, `Esc Esc` / `/rewind` để quay lui. Checkpoint không hoàn tác lệnh shell → vẫn dựa vào Git.
- `/effort high` cho bug khó, `low` cho hỏi nhanh; `/context` để xem AGENTS.md đã nạp chưa.
- Chạy `claude` ở terminal ngoài VS Code lần đầu phải chấp nhận hộp thoại trust, nếu không allowlist bị bỏ qua (đã quan sát được ở lần `/verify` trước).

### A5. Cập nhật tài liệu
- [AGENTS.md](AGENTS.md): sửa mục quy trình (tên `/kiem-tra`, DoD 2 lớp, luồng PR, yêu cầu bằng chứng, **vòng đời file kế hoạch A0**: đổi tên khi được duyệt, cập nhật `docs/plans/README.md`, ghi Nhật ký trước khi dừng phiên). Giữ ngắn, không thêm CLAUDE.md (Claude Code đọc AGENTS.md trực tiếp khi không có CLAUDE.md; sau này cần ghi chú riêng cho Claude thì tạo CLAUDE.md với dòng `@AGENTS.md`).
- [docs/LAM_VIEC_VOI_CLAUDE.md](docs/LAM_VIEC_VOI_CLAUDE.md): vòng PR, câu lệnh ngắn ("push", "mở PR", "merge"), mục A4.

---

## Phần B — Quy trình sản xuất giọng (làm ngay phần tài liệu; phần sửa prompt là task riêng ở Phần C)

### B1. `docs/SAN_XUAT_GIONG.md`: quy trình chuẩn 6 bước + checklist QC
1. Gem Gemini "Quét DNA" → JSON. 2. Dán JSON vào Tab 1 / Khung Chat → lưu hồ sơ. 3. Claude Pro Project → kịch bản có thẻ + 1 dòng style. 4. Đọc: Gemini 3.8 Flash TTS / Edge 0đ / Colab F5. 5. Tab 3 hậu kỳ −16 (podcast, sách nói) / −14 LUFS (YouTube, TikTok). 6. QC.
- **Checklist QC nghe:** không có thẻ bị đọc thành tiếng · đủ 6 thanh · không click ở chỗ ghép · style khớp nội dung · LUFS đúng đích.
- **Quy tắc thẻ đã kiểm chứng với docs Gemini 3.8:** chỉ dùng ngoặc nhọn. Thẻ hợp lệ: `<short pause>`, `<long pause>`, `<breath>`, `<heavy breath>`, `<sigh>`, `<laugh>`, `<cough>`, `<gasp>`. Không dùng thẻ hiệu ứng (vỗ tay…). Dùng thẻ cho khoảnh khắc, dùng style cho tông chung. Style ngắn gọn, vì style dài làm giọng "trôi".
- **Knowledge files cho Claude Project** (bạn tự duy trì): `tu_dien_phat_am.md` (tên riêng, từ tiếng Anh → phiên âm, số, viết tắt) + 2–3 kịch bản đã duyệt làm ví dụ.

### B2. Cải tiến prompt trong app (đưa vào backlog C2, làm trên nhánh riêng)
`buildClaudeProjectSetup` / `buildClaudeDirectorPrompt` trong [static/presets.js](static/presets.js):
- Cấu trúc bằng thẻ XML (`<nhan_vat>`, `<quy_tac>`, `<vi_du>`, `<dinh_dang>`) và thêm 2 ví dụ trước/sau. Theo docs Anthropic, ví dụ là cách định dạng đáng tin cậy nhất.
- Đầu ra gồm 2 khối code để copy 1 chạm.
- Mở rộng danh sách thẻ theo B1.
- Giới hạn style ≤ 300 ký tự, vì [tts_engine.py](tts_engine.py) `_build_gemini_tts_style` cắt ở 380 ký tự mà không báo.

---

## Phần C — Lộ trình phát triển (bảng trong `docs/plans/README.md`, mỗi mục = 1 file kế hoạch/nhánh/PR khi bắt đầu)
| # | Ưu tiên | Việc | Lý do (đã kiểm chứng) |
|---|---|---|---|
| C1 | P1 | `vi_text.py`: lọc thêm `<heavy breath>`, `<gasp>`, `<sighs>`, `<laughter>` + fallback xóa mọi thẻ `<…>` lạ trước khi gửi edge-tts; thêm ca test | `INLINE_TAG_PATTERN` hiện chỉ có `short pause/long pause/pause/breath/sigh/laugh/cough` → edge-tts có thể đọc thành tiếng các thẻ mới của 3.8 |
| C2 | P1 | Cải tiến prompt Claude Project (B2) | Chất lượng kịch bản đầu vào |
| C3 | P1 | Style quá 380 ký tự → trả cảnh báo về UI thay vì cắt ngầm | `tts_engine.py:80` |
| C4 | P2 | GitHub Actions chạy test E2E trên mỗi PR (ubuntu + `apt install ffmpeg rubberband-cli`, test V8 tự bỏ qua) | PR có kiểm chứng tự động, không thêm dependency vào app |
| C5 | P2 | Thêm lựa chọn `gemini-3.8-flash-lite-tts` | Docs: bản Lite thay `3.1-flash-tts-preview`, rẻ/nhanh hơn |
| C6 | P3 | Tách dần `static/app.js` (1593 dòng) theo tab, `server.py` (1021 dòng) bằng `APIRouter` (FastAPI, không thêm thư viện), chỉ khi đụng tới | Giảm ngữ cảnh mỗi task, giữ invariant zero-bloat |

---

## File sẽ tạo/sửa ngay
- Đổi tên: `.claude/skills/verify/` → `.claude/skills/kiem-tra/`
- Tạo: `docs/plans/README.md`, `docs/plans/_MAU.md`, `docs/plans/2026-11-26-chore-quy-trinh-v2.md` (bản sao kế hoạch này), `.claude/skills/run-studio/SKILL.md`, `docs/SAN_XUAT_GIONG.md`
- Sửa: [.claude/settings.json](.claude/settings.json), [AGENTS.md](AGENTS.md), [docs/LAM_VIEC_VOI_CLAUDE.md](docs/LAM_VIEC_VOI_CLAUDE.md)
- Hành động ra ngoài: tạo repo GitHub private + push `main` + PR `chore/quy-trinh-v2`

Không sửa code sản phẩm trong lần này: C1–C6 sẽ làm từng task sau khi bạn chọn.

## Kiểm tra
0. Vào plan mode ở phiên mới, lập một kế hoạch thử → file xuất hiện trong `docs/plans/` chứ không phải `~/.claude/plans/` (xóa file thử sau đó).
1. `/kiem-tra` chạy đúng skill dự án → `V8_SYNTAX_OK` + `ALL TESTS PASSED`.
2. `/verify` vẫn là bản có sẵn và tìm thấy `run-studio` → server lên ở 8799, `GET /api/health` trả JSON, process được dừng; 8765 không bị đụng.
3. Deny rule: chạy headless `claude -p --settings .claude\settings.json` thử `git reset --hard HEAD` và đọc `chat_config.json` → bị từ chối; `git fetch` → chạy được.
4. `gh repo view --json visibility` → `PRIVATE`; PR được tạo, `/code-review` chạy, squash merge xong, `git log` trên `main` gọn.
5. `git ls-files` trên remote không có `*.vsix`, `studio_root.json`, `chat_config.json`, `uploads/`, `outputs/`, `bin/`.

## Nguồn tham khảo
- Claude Code docs: [Best practices](https://code.claude.com/docs/en/best-practices), [Skills](https://code.claude.com/docs/en/skills) (thứ tự ưu tiên khi trùng tên, nạp live), [Memory](https://code.claude.com/docs/en/memory) (AGENTS.md), [Anthropic Engineering](https://www.anthropic.com/engineering/claude-code-best-practices)
- AGENTS.md: [philschmid.de](https://www.philschmid.de/writing-good-agents), [agents.md guide](https://mintlify.com/agentsmd/agents.md/guides/what-to-include), [addyosmani.com](https://addyosmani.com/agents/15-agents-md/)
- Git với AI agent: [Agentic Git Flow](https://matsen.fredhutch.org/general/2025/11/01/agentic-git-flow.html), [Branch-per-ask](https://dev.to/novaelvaris/branch-per-ask-a-safer-git-workflow-for-ai-assisted-coding-130b), [Verdent git workflow](https://www.verdent.ai/guides/tutorial/git-workflow)
- Prompt: [Anthropic XML tags](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/use-xml-tags), [Multishot](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/multishot-prompting)
- Gemini TTS: [Speech generation (docs chính thức)](https://ai.google.dev/gemini-api/docs/speech-generation), [LiveKit prompting guide](https://livekit.com/blog/gemini-3.1-flash-tts-prompting-guide)
