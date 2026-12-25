"""Test khung nhờ AI viết kịch bản (static/motion/mo_ai.js): prompt đủ luật, dọn câu trả lời của AI, nút chép và nút đưa vào."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from test_studio_e2e import _find_js_runtime  # noqa: E402

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG), window = {};
let chep = [], cho_chep = true, tay = true;
const ctx = { window, navigator: { clipboard: { writeText: async (s) => { if (!cho_chep) throw new Error("cấm"); chep.push(s); } } },
  document: { execCommand: () => { chep.push("tay:" + els.moAiIdea.value.slice(0, 7)); return tay; } } };
vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const { MotionCore: M, MotionAi: A } = window;
const r = {}, p = A.buildPrompt("  Ý thô của tôi  "), loai = (s) => M.parseScript(s).scenes.map((x) => x.type);
r.du_luat = [M.SCENE_TYPES.length, M.SCENE_TYPES.every((t) => p.includes(t.rule)), p.endsWith("NỘI DUNG:\nÝ thô của tôi"), p.includes(M.SAMPLE_SCRIPT)];
// Luật kiếm tiền nằm trong phần yêu cầu (trước ví dụ), không hỏi AI «có ý riêng không» vì nó không biết được.
const yeu_cau = p.slice(p.indexOf("YÊU CẦU:"), p.indexOf("VÍ DỤ:"));
r.luat = ["Sức khỏe, pháp luật, tiền bạc, chính trị", "Không khuyên như chuyên gia", "Không tự nghĩ ra nguồn", "Giữ trải nghiệm", "không chép nguyên câu"].map((s) => yeu_cau.includes(s));
// Ví dụ trong prompt, đi hết một vòng dọn câu trả lời, phải ra đúng kịch bản mẫu.
r.vong_mau = A.cleanAnswer("Chào bạn, đây là kịch bản:\n\n````text\n" + M.SAMPLE_SCRIPT + "\n````\n\nBạn muốn sửa gì không?") === M.SAMPLE_SCRIPT;
const kb = "# Tên\nlời\n```python\n# in ra\nprint(1)\n```\ngiải thích\n**Hết**";
r.boc_3_dau = [A.cleanAnswer("Đây:\n```\n" + kb + "\n```\nChúc bạn vui!"), A.cleanAnswer("```markdown\r\n" + kb.replace("```python", "```") + "\n```")].map((s) => [s.endsWith("**Hết**"), loai(s).join()]);
r.khong_boc = A.cleanAnswer("Dạ vâng ạ.\n" + kb) === kb;
r.khong_co_ten = A.cleanAnswer("Đây nhé:\n## Phần 1\n- ý\n```\n# chú thích\n```\nđọc").split("\n")[0];
r.co_tieu_de_dan = ["```", "````"].map((m) => A.cleanAnswer("## Kịch bản\n- ghi chú\n\n" + m + "\n" + kb + "\n- thêm\n" + m)).map((s) => s === kb + "\n- thêm");
const khong_ten = "- a\nlời\n```\n# cmt\nx=1\n```\nđọc\n**Hết**";
r.khong_ten_co_code = [A.cleanAnswer(khong_ten) === khong_ten, A.cleanAnswer("```\n" + khong_ten + "\n```") === khong_ten, A.cleanAnswer("## V\n```python\n# in\nx\n```\nđọc").split("\n").length];
r.boc_ngoai_khong_ten = A.cleanAnswer("Đây:\n````\nMở lời\n- a\n````\nxong") === "Mở lời\n- a" && A.cleanAnswer("````plain text\n# A\n- b\n````") === "# A\n- b";
r.dau_gach_cheo = A.cleanAnswer("\\# Tên\n\\[số\\] 70% | quên\n\\- ý\n\\*\\*Chốt\\*\\*");
r.ke_ngang = A.cleanAnswer("# A\n---\n### Phần nhỏ\n- b\n***\n```\n---\n```\nc");
r.khong_phai = [A.cleanAnswer("Xin lỗi, tôi không làm được."), A.cleanAnswer("")];

const els = {}, $ = (id) => (els[id] = els[id] || { value: "", textContent: "", h: {}, addEventListener(t, f) { this.h[t] = f; }, select() {} });
const bam = (id) => $(id).h.click(), ghi = () => $("moAiNote").textContent;
(async () => {
  let nhan = [], dong_y = true;
  A.create($, (s, tom) => { nhan.push([s, tom]); return dong_y; });
  await bam("moAiCopy"); r.chua_co_y = [chep.length, ghi().startsWith("Dán bài viết")];
  $("moAiIdea").value = "ý của tôi"; await bam("moAiCopy"); r.chep = [chep[0].endsWith("ý của tôi"), ghi().startsWith("Đã chép")];
  cho_chep = false; await bam("moAiCopy"); r.chep_tay = [chep[1], $("moAiIdea").value, ghi().startsWith("Đã chép")];
  tay = false; await bam("moAiCopy"); r.chep_hong = [ghi().startsWith("Lỗi"), $("moAiIdea").value];
  $("moAiAnswer").value = "không có gì"; bam("moAiUse"); r.khong_thay = [nhan.length, ghi().startsWith("Chưa thấy")];
  $("moAiAnswer").value = "Đây:\n# A\n- b\n[lạ] c"; dong_y = false; bam("moAiUse"); r.khong_thay_kich_ban_cu = [nhan[0], $("moAiAnswer").value !== ""];
  $("moScript").readOnly = true; bam("moAiUse"); r.dang_thu = [nhan.length, ghi().startsWith("Đang thu")]; $("moScript").readOnly = false;
  dong_y = true; bam("moAiUse"); r.dua_vao = [$("moAiAnswer").value, ghi()];
  fs.writeFileSync(cfg.out, JSON.stringify(r));
})().catch((e) => { console.error(e); process.exit(1); });
"""

MONG_DOI: dict[str, Any] = {
    "du_luat": [14, True, True, True],
    "luat": [True] * 5,
    "vong_mau": True,
    "boc_3_dau": [[True, "title,code,kinetic"], [True, "title,code,kinetic"]],
    "khong_boc": True,
    "khong_co_ten": "## Phần 1",
    "co_tieu_de_dan": [True, True],
    "khong_ten_co_code": [True, True, 6],
    "boc_ngoai_khong_ten": True,
    "dau_gach_cheo": "# Tên\n[số] 70% | quên\n- ý\n**Chốt**",
    "ke_ngang": "# A\n## Phần nhỏ\n- b\n```\n---\n```\nc",
    "khong_phai": ["", ""],
    "chua_co_y": [0, True],
    "chep": [True, True],
    "chep_tay": ["tay:Bạn là ", "ý của tôi", True],
    "chep_hong": [True, "ý của tôi"],
    "khong_thay": [0, True],
    "khong_thay_kich_ban_cu": [["# A\n- b\n[lạ] c", "2 cảnh, 1 chỗ cần xem lại"], True],
    "dang_thu": [1, True],
    "dua_vao": ["", "Đã đưa vào kịch bản: 2 cảnh, 1 chỗ cần xem lại (ghi ở phần cảnh báo)."],
}


def test_nho_ai() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_ai_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        files = [str(ROOT / "static" / "motion" / n) for n in ("mo_core.js", "mo_types.js", "mo_lib.js", "mo_types2.js", "mo_ai.js")]
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps({"files": files, "out": str(out)})}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=20, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay mo_ai.js loi: {proc.stderr[-800:]}"
        got = json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [f"{k}: {got.get(k)} != {want}" for k, want in MONG_DOI.items() if got.get(k) != want]
    assert not bad, "khung nho AI sai:\n" + "\n".join(bad)
    print(f"[OK] {len(MONG_DOI)} ca nho AI viet kich ban")


if __name__ == "__main__":
    test_nho_ai()
    print("ALL TESTS PASSED")
