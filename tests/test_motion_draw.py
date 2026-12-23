"""Test bộ vẽ video (mo_draw, mo_scenes, mo_kinetic) trên canvas giả: lặp lại được, không tràn khung, đúng chữ đúng lúc."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from test_studio_e2e import _find_js_runtime  # noqa: E402

MOTION_JS = ROOT / "static" / "motion"
MODULES = ["mo_core.js", "mo_draw.js", "mo_kinetic.js", "mo_scenes.js", "mo_subs.js"]

KHO = """# Tiêu đề video rất dài để thử xem chữ có tự thu nhỏ và xuống dòng mà không tràn ra ngoài khung hình hay không nhé
## Một tiêu đề phần khá dài để xem chữ có tự thu nhỏ và xuống dòng gọn gàng hay không
- Ý thứ nhất có **từ khóa** quan trọng nằm giữa một câu dài hơn bình thường rất nhiều
- Hai
- Ba dài vừa phải thôi
- Bốn
- Năm
- Sáu
- Bảy
- Tám
- Chín
[số] 1.200.000 đồng | học phí trung bình mỗi năm
[số] 3,5x | nhanh hơn
[số] 45% | người dùng điện thoại
[số] nhiều vô kể | chưa đếm được
[sơ đồ] Lập kế hoạch -> Làm thử -> Đo kết quả -> Sửa lỗi -> Nhân rộng cho toàn bộ công ty -> Tổng kết -> Nghỉ
[so sánh] Cách cũ tốn thời gian | Cách mới
- Đọc hết cả cuốn sách từ đầu tới cuối rồi mới bắt đầu làm | Làm ngay
- 10 giờ | 2 giờ
- Chán |
- Khó | Dễ
- Xa | Gần
- Tối | Sáng
> Người thầy **vĩ đại** là người biết truyền cảm hứng cho học trò của mình.
**Một câu**
**Hai câu**
**Ba câu**
**Bốn câu dài hơn hẳn để xuống dòng**
**Năm câu**
## Phần có chữ chốt ngay sau
**Chốt liền, (**nhấn**), xong**
# Tiêu đề rất dài nhưng lời đọc rất ngắn nên từng từ phải hiện dồn cho kịp trước khi sang cảnh sau mới được tính là đạt yêu cầu
Chào.
## Tên phần dài mà lời đọc cũng chỉ có một tiếng thôi nên phải hiện nhanh hơn bình thường nhiều lần
Rồi.
[số] 2024 | năm
[số] 1111 | bốn số một
[số] 3.5x | gõ kiểu Anh
## Phần cuối
"""

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG);
const fake = require(cfg.fake);
const ctx = { window: {} };
vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const { MotionCore: M, MotionDraw: D, MotionScenes: S, MotionKinetic: K } = ctx.window;
const loi = [];
const model = (src, o) => S.buildModel(M.parseScript(src).scenes, o);
const ve = (m, t) => { const c = fake(); S.renderFrame(c.ctx, m, t); if (c.depth()) loi.push("save/restore lệch ở giây " + t); return c; };
const seen = (c) => c.texts.filter((x) => x.alpha > 0.3).map((x) => x.s);
const words = (s) => s.replace(/\*\*/g, " ").split(/[\s|]+/).filter(Boolean);
let khung = 0;

for (const src of [M.SAMPLE_SCRIPT, cfg.kho]) for (const aspect of ["16:9", "9:16"]) for (const theme of Object.keys(D.THEMES)) {
  const m = model(src, { aspect, theme }), F = m.frame, id = aspect + " " + theme;
  m.scenes.forEach((sc, i) => sc.beats.forEach((b, j) => {
    const tm = m.timing.scenes[i].beats[j];
    const cho = id + " cảnh " + (i + 1) + " " + sc.type + " nhịp " + (j + 1);
    for (const k of [0, 0.1, 0.5]) { ve(m, tm.start + tm.dur * k); khung++; }
    const c = ve(m, tm.start + tm.dur - 0.02); khung++;
    // Chữ đã hiện xong: nằm trong khung an toàn (chữ chốt phóng thêm 3%).
    const du = sc.type === "kinetic" ? 40 : 3;
    c.texts.filter((x) => x.alpha > 0.02).forEach((x) => {
      if (x.x0 < F.x - du || x.x1 > F.x + F.w + du || x.y0 < F.y - 20 || x.y1 > F.y + F.h + 20)
        loi.push(cho + ": '" + x.s + "' tràn khung " + [x.x0, x.y0, x.x1, x.y1].map(Math.round));
      if (x.size < 24) loi.push(cho + ": chữ quá nhỏ " + x.size);
    });
    // Đọc xong nhịp nào thì chữ của nhịp đó phải đang hiện đủ.
    const co = seen(c), thieu = words(b.text).filter((w) => !co.includes(w));
    if (thieu.length) loi.push(cho + ": thiếu chữ " + thieu);
  }));
  // Lặp lại được: vẽ lại sau khi xóa bộ nhớ đệm vẫn ra đúng từng lệnh.
  for (const t of [0, 1.3, m.timing.total / 2, m.timing.total]) {
    const a = JSON.stringify(ve(m, t).log); D.clearCache();
    if (a !== JSON.stringify(ve(m, t).log)) loi.push(id + ": giây " + t + " vẽ 2 lần khác nhau");
  }
}

const r = { khung };
const b = model("## Phần\n- mèo\n- chó"), tb = b.timing.scenes[0].beats;
r.chua_doc_chua_hien = [seen(ve(b, tb[2].start - 0.05)), seen(ve(b, tb[2].start + 0.6))].map((s) => ["mèo", "chó"].map((w) => s.includes(w)));
const st = model("[số] 80% | người"), t0 = st.timing.scenes[0].beats[0];
r.so_chay = [0.05, 0.3, t0.dur - 0.02].map((d) => ve(st, d).texts[0].s);
r.so_khong_am_giua_chung = seen(ve(model("[số] -5 | độ"), 1.9))[0];
r.sang_trang = (() => { const m = model(cfg.kho.split("[số]")[0].split("\n").slice(1).join("\n")), bs = m.timing.scenes[0].beats;
  return seen(ve(m, bs[bs.length - 1].start + 0.6)).filter((w) => ["Hai", "Năm", "Sáu", "Chín"].includes(w)); })();
r.so_do_lap_hop = (() => { const m = model("[sơ đồ] A->B->C->D->E->F"), bs = m.timing.scenes[0].beats;
  return seen(ve(m, bs[4].start + 0.8)); })();
r.moi_loai_co_ham_ve = M.SCENE_TYPES.every((t) => typeof S.PAINT[t.id] === "function");
r.chu_chot_doi_kieu = [K.NAMES.length, model("**a**\n- b\n**c**\n**d**").kineticNo];
r.canh_cu_tat_truoc_khi_sang = (() => { const m = model("**mot**\n**hai**"), a = m.timing.scenes[0]; return seen(ve(m, a.start + a.dur + 0.4)); })();
r.theo_dong = [0, 1, 3, 4, 99].map((n) => S.sceneAt(model("# A\n\n- b\n**c**"), S.spotAtLine(model("# A\n\n- b\n**c**"), n).at));
r.rong = [ve(model(""), 0).texts.length, S.spotAtLine(model(""), 3).at];
r.nhan_manh = ve(model("- a **b** c"), 0.9).texts.map((x) => x.color === D.THEMES.bang.accent);
r.sao_le = ve(model("- a **b c"), 0.9).texts.map((x) => x.s + (x.color === D.THEMES.bang.accent ? "!" : ""));
r.dau_phay_dinh_lien = (() => { const x = ve(model("- a **b**, (**c**) d**e**"), 1.5).texts;
  return x.slice(1).map((w, i) => (Math.abs(w.x0 - x[i].x1) < 0.01 ? "liền" : "cách")); })();
r.khong_xuong_dong_truoc_phay = (() => { const c = fake().ctx, L = D.layout(c, "aaaa **bbbb**, cc", { size: 100, min: 100, maxW: 560 });
  return L.lines.map((l) => l.toks.map((k) => k.w).join("")); })();
r.ngoac_kep_cho_ten_phan = (() => { const m = model("## Phần\n> Câu"), q = m.timing.scenes[0].beats[1].start, net = (t) => ve(m, t).log.filter((x) => x[0] === "stroke").length;
  return net(q + 0.5) - net(q - 0.3); })();
r.so_dang_chay = (() => { const m = model("[số] 2024 | a\n[số] 1111 | b\n[số] 3.5x | c"), bs = m.timing.scenes[0].beats, out = [];
  bs.forEach((b) => { for (let k = 0; k < 40; k++) out.push(...ve(m, b.start + b.dur * k / 40).texts.map((x) => x.s)); });
  return out.filter((s) => s.includes("…") || s.includes(",") || /\d\.\d{3}/.test(s)); })();
r.can_dong = (() => { const c = fake().ctx, L = D.layout(c, "một hai ba bốn năm sáu bảy tám chín", { size: 100, min: 100, maxW: 1750 });
  return L.lines.map((l) => l.toks.length); })();
fs.writeFileSync(cfg.out, JSON.stringify({ loi: loi.slice(0, 12), so_loi: loi.length, r }));
"""

MONG_DOI: dict[str, Any] = {
    "chua_doc_chua_hien": [[True, False], [True, True]],
    "so_khong_am_giua_chung": "-5",
    "sang_trang": ["Sáu", "Chín"],
    "so_do_lap_hop": ["D", "E"],
    "moi_loai_co_ham_ve": True,
    "chu_chot_doi_kieu": [5, [0, 0, 1, 2]],
    "canh_cu_tat_truoc_khi_sang": [],
    "theo_dong": [0, 0, 1, 2, 2],
    "rong": [0, 0],
    "nhan_manh": [False, True, False],
    "sao_le": ["a", "b", "c"],
    "can_dong": [5, 4],
    "dau_phay_dinh_lien": ["cách", "liền", "cách", "liền", "liền", "cách", "liền"],
    "khong_xuong_dong_truoc_phay": ["aaaa", "bbbb,cc"],
    "ngoac_kep_cho_ten_phan": 2,
    "so_dang_chay": [],
}


def test_bo_ve() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_draw_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        cfg = {"fake": str(ROOT / "tests" / "fake_canvas.js"), "files": [str(MOTION_JS / m) for m in MODULES],
               "out": str(out), "kho": KHO}
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay bo ve loi: {proc.stderr[-800:]}"
        data = json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert not data["loi"], f"{data['so_loi']} loi ve:\n" + "\n".join(data["loi"])
    r = data["r"]
    bad = [f"{k}: {r.get(k)} != {want}" for k, want in MONG_DOI.items() if r.get(k) != want]
    assert not bad, "bo ve sai:\n" + "\n".join(bad)
    so = [int(re.sub(r"\D", "", s)) for s in r["so_chay"]]
    assert so[0] < so[1] < so[2] == 80, f"so phai chay tang dan toi 80: {r['so_chay']}"
    print(f"[OK] {r['khung']} khung hinh: khong tran, du chu, ve lai trung khop; {len(MONG_DOI) + 1} ca rieng")


def test_khong_ngau_nhien() -> None:
    for name in MODULES:
        code = re.sub(r"/\*.*?\*/|//[^\n]*", "", (MOTION_JS / name).read_text(encoding="utf-8"), flags=re.S)
        m = re.search(r"Math\.random|Date\.now|new Date|performance\.", code)
        assert not m, f"{name}: cam {m.group(0) if m else ''} (ban xuat phai trung ban xem truoc)"
    print("[OK] bo ve khong dung gio may / so ngau nhien")


if __name__ == "__main__":
    test_bo_ve()
    test_khong_ngau_nhien()
    print("ALL TESTS PASSED")
