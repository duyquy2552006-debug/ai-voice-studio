"""Test nút «✂ Tự chia cảnh» (static/motion/mo_split.js, V8) bằng bài THÔ như người dùng dán vào, không chỉ kịch bản đúng ký hiệu."""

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

P1 = ("Mỗi ngày chúng ta tiêu tiền mà không để ý, và cuối tháng thì ví trống rỗng. Bạn có bao giờ tự hỏi tiền đi đâu không? "
      "Theo TS. Nam, 70% người trẻ không ghi chép chi tiêu. Đó là lý do đầu tiên khiến ta không tiết kiệm được đồng nào "
      "dù lương có tăng đều mỗi năm đi chăng nữa.")
P2 = ("1. Hãy ghi lại mọi khoản chi. Chỉ cần 3.5 phút mỗi tối. Sau một tháng bạn sẽ thấy rõ mình tốn bao nhiêu cho "
      "{cà phê} trà sữa, cà phê và những món đồ không cần thiết.")
W = "\n".join([P1, P2, P1, P2])
LIET_KE = ("Trước hết, hãy đi ngủ và thức dậy vào một giờ cố định, kể cả cuối tuần. "
           "Thứ hai, cất điện thoại ra xa giường ít nhất ba mươi phút trước khi ngủ, vì tin nhắn khiến đầu óc khó lắng xuống. "
           "Thứ ba, thay vì học dồn một đêm, hãy chia bài thành nhiều buổi ngắn rồi ngủ một giấc giữa các buổi.")
CAU_2_Y = " ".join(["từ"] * 14) + " này, " + " ".join(["nghiên"] * 10) + "."         # 2 ý, 117 chữ cái
CAU_3_Y = " ".join(["từ"] * 14) + ", " + " ".join(["nghiên"] * 11) + ", " + " ".join(["cứu"] * 14) + "."   # nhiều ý, dài hơn 1 chữ chốt
TU = " ".join(["chữ"] * 14)
MAU = "@mau"   # thay bằng Core.SAMPLE_SCRIPT ở phía JS

# tên ca → (kịch bản, số cảnh ít nhất sau khi chia, số chỗ máy phải chừa lại + cảnh báo)
CA: dict[str, tuple[str, int, int]] = {
    "nhieu dong": (W, 6, 0),
    "cach dong": ("\n\n".join([P1, P2, P1, P2]), 6, 0),
    "mot dong dai": (W.replace("\n", " "), 6, 0),
    "co # ten": ("# Tiết kiệm\n" + W, 7, 0),
    "co ## phan": ("# T\nchào\n## Phần 1\n" + W + "\n## Phần 2\n- ý\n" + W, 14, 0),
    "giua bang": ("[so sánh] A | B\n- a | b\n" + W + "\n- c | d\nngắn", 1, 1),
    "cuoi bang": ("[so sánh] A | B\n- a | b\n" + W, 7, 0),
    "dau bang": ("[so sánh] A | B\n" + W + "\n- a | b", 1, 1),
    "giua anh": ("[ảnh] a.png | x\n" + W + "\n- phải trên | nút", 1, 1),
    "loi dan": ("[dòng thời gian]\nlời dẫn\n- 1945 | a\n" + W, 7, 0),
    "sau code": ("- a\n```\n# x\n```\n" + W, 7, 0),
    "code giua bai": ("# a\n```js\nlet a = 1\n```\n" + W + "\n**Hết**", 8, 0),
    "dau * trong cau": ("Đây là **từ nhấn** nội tuyến. Lấy 2 * 3 bằng 6 nhé bạn. " + W, 6, 0),
    "the hinh trong cau dai": ("Bạn hãy nhớ rằng thời gian trôi qua rất nhanh như chiếc {đồng hồ cát} trên bàn và {khoanh tròn +0,5} "
                               "mỗi phút đều quý giá với tất cả chúng ta. " + W, 6, 0),
    "the hinh dau bai": ("{tiền} Tiền bạc là gì\n" + W, 6, 0),
    "khong dau cau": (" ".join(["chữ"] * 120), 2, 0),
    "khong dau cau rat dai": (" ".join(["chữ"] * 1500), 15, 0),
    "CRLF": (W.replace("\n", "\r\n"), 6, 0),
    "gach dau dong qua dai": ("- " + " ".join(["chữ"] * 90) + "\n- ngắn", 1, 1),
    "khoi code rong": ("- a\n```\n```\n" + W, 1, 1),
    "bang de trong sau loi dai": ("# Lịch sử\n" + W + "\n[dòng thời gian]\nlời dẫn ngắn\n- 1945 | Độc lập\n- 1975 | Thống nhất", 8, 0),
    "the hinh sau dau cham": (P1 + " {tiền}\n" + P1 + " {sách}\n\n{não}\n" + P1, 6, 0),
    "dong dau chi co the": ("{tiền}\nHôm nay ta nói về {não} trí nhớ.\n" + W, 6, 0),
    "dau * ngay sau bang": ("[so sánh] A | B\n- a | b\nCâu dẫn. Lấy 2 * 3 bằng 6. " + W, 7, 0),
    "nhieu muc tren 1 dong": ("[dòng thời gian] " + " -> ".join(f"18{i}0 | " + " ".join(["chữ"] * 9) for i in range(6)), 1, 0),
    "ky hieu thieu noi dung": ("- a\n[số]\n" + W + "\n[biểu đồ] Doanh thu tăng mạnh\n" + W, 12, 0),
    "emoji dau cau": (W.replace(". ", ". 👉 ").replace("\n", " ✅\n✨\n"), 6, 0),
    "liet ke": ("Vậy nên làm gì? " + LIET_KE + " Chúc bạn thành công.", 2, 0),
    "gach co san phia duoi": ("# T\n" + W + "\n- một\n- hai\n- ba\n- bốn", 8, 0),
    "liet ke moi buoc 1 doan": ("Vậy nên làm gì?\n\n" + LIET_KE.replace(". ", ".\n\n"), 2, 0),
    "het chuoi nay toi chuoi kia": ("Bạn nên ngủ đủ mỗi ngày để đầu óc tỉnh táo. Thứ nhất, hãy tắt đèn sớm hơn thường lệ. Cuối cùng, hãy ngủ đủ giấc mỗi đêm.\n\n"
                                    "Đầu tiên, hãy lập bảng chi tiêu cho cả tháng. Thứ hai, ghi lại mỗi tối trước khi đi ngủ nhé bạn. Tháng sau nhìn lại, bạn sẽ thấy rõ tiền của mình đã đi đâu và nên bớt khoản nào trước.", 3, 0),
    "nhieu cau dai lien nhau": (" ".join(f"{a}mot {TU}, {a}hai {TU}, {a}ba {TU}." for a in "abcd"), 4, 0),
    "2 chuoi cung doan": ("Bạn nên ngủ đủ mỗi ngày để đầu óc tỉnh táo. Thứ nhất, hãy tắt đèn sớm hơn thường lệ. Thứ hai, hãy ngủ đủ giấc mỗi đêm. "
                          "Đầu tiên, hãy lập bảng chi tiêu cho cả tháng. Thứ hai, ghi lại mỗi tối trước khi đi ngủ nhé bạn. Tháng sau nhìn lại, bạn sẽ thấy rõ tiền của mình đã đi đâu và nên bớt khoản nào trước tiên.", 3, 0),
    "buoc nhieu con so": ("# T\nCâu mở đầu. " + " ".join(f"Thứ {k}, năm 2021 là 12.500.000 đồng, năm 2022 là 18.700.000 đồng, năm 2023 là 25.300.000 đồng." for k in ("nhất", "hai")), 2, 0),
    "cau nhieu con so": ("# T\nCâu đầu.\n" + "\n\n".join(["Chi phí năm 2021 là 12.500.000 đồng, năm 2022 là 18.700.000 đồng, năm 2023 là 25.300.000 đồng, "
                                                        "năm 2024 là 31.900.000 đồng."] * 3), 4, 0),
    "cau dai roi toi gach co san": ("# T\nCâu đầu. Câu hai.\n" + CAU_3_Y + " " + CAU_3_Y + "\n- một\n- hai", 4, 0),
    "cau 2 y rieng doan": ("# T\nCâu đầu.\n" + " ".join([" ".join(["chữ"] * 12) + "."] * 4) + "\n\n" + CAU_2_Y + "\n\n" + CAU_2_Y, 3, 0),
    "rong": ("", 0, 0),
    "mau": (MAU, 7, 0),
}

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm"), cfg = JSON.parse(process.env.AVS_CFG);
const ctx = { window: {} }; vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const C = ctx.window.MotionCore, X = ctx.window.MotionSplit, beats = (d) => d.scenes.flatMap((s) => s.beats);
const say = (d) => beats(d).map(C.spokenText).join(" ").replace(/\s+/g, " ").trim();
const cham = (d) => d.warnings.filter((w) => w.msg.startsWith("Hình đứng yên")).map((w) => [w.line, w.msg.includes("✂")]);
const hinh = (d) => beats(d).reduce((n, b) => n + (b.cues || []).length + (b.pic ? 1 : 0), 0);
const ca = {};
for (const [ten, goc] of Object.entries(cfg.ca)) {
  const kb = goc === "@mau" ? C.SAMPLE_SCRIPT : goc, a = C.parseScript(kb), r = X.split(kb), b = C.parseScript(r.text), r2 = X.split(r.text);
  ca[ten] = { bang: [a, b].map((d) => d.scenes.filter((s) => ["compare", "timeline", "image"].includes(s.type)).map((s) => s.beats.length).join()), giu_loi: say(a) === say(b), bam_lai: r2.text === r.text && !r2.made, doi: r.text !== kb, made: r.made, left: r.left,
    truoc: cham(a), sau: cham(b), canh: b.scenes.length, khac: b.warnings.length - cham(b).length - (a.warnings.length - cham(a).length), hinh: [hinh(a), hinh(b)],
    vo_the: beats(b).some((x) => /[{}]/.test(x.text + x.say)), le: [a, b].map((d) => d.scenes.filter((s) => s.type === "bullets" && s.beats.filter((x) => x.kind === "bullet").length === 1).length), gach: Math.max(0, ...b.scenes.filter((s) => s.type === "bullets").map((s) => s.beats.filter((x) => x.kind === "bullet").length)),
    dai: Math.max(0, ...beats(b).filter((x) => x.line && r.made).map((x) => x.text.length)) };
}
const cau = (s) => X.sentences(s).map((x) => x.join(" / "));
fs.writeFileSync(cfg.out, JSON.stringify({ ca, cau: cfg.cau.map(cau), mau: X.split(cfg.mau).text, liet_ke: ["liet ke", "liet ke moi buoc 1 doan"].map((k) => X.split(cfg.ca[k]).text), co_san: X.split(cfg.ca["cau dai roi toi gach co san"]).text, hai_chuoi: ["het chuoi nay toi chuoi kia", "2 chuoi cung doan"].map((k) => X.split(cfg.ca[k]).text).join("\n\n"), dai: X.split(cfg.ca["nhieu cau dai lien nhau"]).text, hai_y: X.split(cfg.ca["cau 2 y rieng doan"]).text, dong_dau: beats(C.parseScript(cfg.dong_dau)).map((x) => [x.text, x.say]) }));
"""

CAU = [
    ("Theo TS. Nam, 3.5 phút là đủ. Vậy thôi!", ["Theo TS. Nam, 3.5 phút là đủ.", "Vậy thôi!"]),
    ("1. Ghi lại. 2. Xem lại.", ["1. Ghi lại.", "2. Xem lại."]),
    ("Việc đó xảy ra năm 2024. Sau đó thì hết.", ["Việc đó xảy ra năm 2024.", "Sau đó thì hết."]),
    ("Theo PGS.TS. Nam (TS. Hoa duyệt), cần sách, vở, v.v. mới đủ. Hết.", ["Theo PGS.TS. Nam (TS. Hoa duyệt), cần sách, vở, v.v. mới đủ.", "Hết."]),
    ("Cần sách, vở, v.v. Sau đó đi. {tiền}", ["Cần sách, vở, v.v.", "Sau đó đi. {tiền}"]),
    ("Xong rồi. 👉 Tiếp theo – quan trọng – là ngủ. ✅", ["Xong rồi.", "👉 Tiếp theo – quan trọng – là ngủ. ✅"]),
    ("Anh nói: “Đi thôi.” Rồi đi.", ["Anh nói: “Đi thôi.”", "Rồi đi."]),
]
BAI_MAU = "# Tiết kiệm\nCâu mở đầu ngắn. " + P1 + "\n" + P2
RA_MAU = """# Tiết kiệm
Câu mở đầu ngắn.

- Mỗi ngày chúng ta tiêu tiền mà không để ý, và cuối tháng thì ví trống rỗng.
- Bạn có bao giờ tự hỏi tiền đi đâu không?
- Theo TS. Nam, 70% người trẻ không ghi chép chi tiêu.

**Đó là lý do đầu tiên khiến ta không tiết kiệm được đồng nào dù lương có tăng đều mỗi năm đi chăng nữa.**

- 1. Hãy ghi lại mọi khoản chi.
- Chỉ cần 3.5 phút mỗi tối.
- Sau một tháng bạn sẽ thấy rõ mình tốn bao nhiêu cho {cà phê} trà sữa,
- cà phê và những món đồ không cần thiết."""


def _chay() -> dict[str, Any] | None:
    runtime = _find_js_runtime()
    if not runtime:
        return None
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_split_"))
    try:
        js, out = tmp / "run.js", tmp / "out.json"
        js.write_text(KICH_BAN, encoding="utf-8")
        files = [str(ROOT / "static" / "motion" / f"{n}.js") for n in ("mo_core", "mo_types", "mo_lib", "mo_types2", "mo_draw", "mo_kinetic", "mo_subs", "mo_split")]
        cfg = {"files": files, "out": str(out), "ca": {k: v[0] for k, v in CA.items()}, "cau": [c for c, _ in CAU],
               "mau": BAI_MAU, "dong_dau": "dòng {tiền} một\ndòng hai\ndòng ba"}
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay mo_split.js loi: {proc.stderr}"
        return json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_bai_tho(r: dict[str, Any]) -> None:
    loi = []
    for ten, (kb, it_nhat, chua) in CA.items():
        c = r["ca"][ten]
        dung = {
            "loi doc giu nguyen tung chu": c["giu_loi"],
            "bam lan 2 khong doi": c["bam_lai"],
            f"it nhat {it_nhat} canh": c["canh"] >= it_nhat,
            f"chua lai {chua} cho va co canh bao": c["left"] == chua and len(c["sau"]) == chua and not any(nut for _d, nut in c["sau"]),
            "chia thi truoc do phai co canh bao chi vao nut": (c["made"] > 0) == any(nut for _d, nut in c["truoc"]) == c["doi"],
            "khong them canh bao la": c["khac"] <= 0,
            "the hinh con du, khong vo": c["hinh"][0] == c["hinh"][1] and not c["vo_the"],
            "khong qua 4 gach lien nhau": c["gach"] <= 4,
            "khong them canh chi co 1 gach": c["le"][1] <= c["le"][0],
            "bang giu nguyen so hang": c["bang"][0] == c["bang"][1],
        }
        loi += [f"{ten}: sai «{k}» {c}" for k, ok in dung.items() if not ok]
    assert not loi, "mo_split.js sai:\n" + "\n".join(loi)
    assert r["ca"]["mau"]["truoc"] == [] and not r["ca"]["mau"]["doi"], "kich ban mau phai giu nguyen"
    print(f"[OK] {len(CA)} kieu bai tho: giu du loi doc, hinh khong dung yen qua 15 giay")


def test_cat_cau(r: dict[str, Any]) -> None:
    bad = [f"{c!r}: {got} != {want}" for (c, want), got in zip(CAU, r["cau"]) if got != want]
    assert not bad, "\n".join(bad)
    assert r["mau"] == RA_MAU, "bai mau chia ra khac:\n" + r["mau"]
    for bai in r["liet_ke"]:
        muc = [d for d in bai.splitlines() if d.startswith("- ")]
        assert [m[2:].split(",")[0] for m in muc] == ["Trước hết", "Thứ hai", "Thứ ba"], "chuoi liet ke phai chung 1 canh:\n" + bai
    assert not any(("Cuối cùng" in k or "Thứ nhất" in k) and "Đầu tiên" in k for k in r["hai_chuoi"].split("\n\n")), "2 chuoi bi tron vao 1 canh:\n" + r["hai_chuoi"]
    for k in r["dai"].split("\n\n"):
        co = [sum(f"{a}{so} " in k for so in ("mot", "hai", "ba")) for a in "abcd"]
        assert sum(n > 0 for n in co) == 1 or all(n in (0, 3) for n in co), "khuc cau bi cat nam chung voi cau khac:\n" + r["dai"]
    assert "**aba" not in r["dai"] and "**bba" not in r["dai"], "chu chot la khuc duoi cua cau:\n" + r["dai"]
    truoc = r["co_san"].split("\n- một")[0].rstrip().splitlines()[-1]
    assert truoc.startswith("**"), "gach co san bi nhap voi cau vua chia:\n" + r["co_san"]
    assert "**" + CAU_2_Y + "**" in r["hai_y"] and "này,**" not in r["hai_y"], "cau 2 y bi cat sang 2 canh:\n" + r["hai_y"]
    assert r["dong_dau"] == [["dòng một", "dòng một dòng hai dòng ba"]], f"dong dau mat khoi loi doc: {r['dong_dau']}"
    print("[OK] cat cau dung cho so, viet tat, nam, dau ngoac; dong dau con trong loi doc")


def test_nap_sau_kho() -> None:
    nap = re.findall(r'<script src="motion/([^"]+)"', (ROOT / "static" / "video.html").read_text(encoding="utf-8"))
    assert nap.index("mo_lib.js") < nap.index("mo_split.js") and nap.index("mo_kho.js") < nap.index("mo_split.js") < nap.index("mo_page.js")
    print("[OK] mo_split.js nap sau kho, truoc trang")


if __name__ == "__main__":
    ket_qua = _chay()
    if ket_qua is None:
        print("[BO QUA] khong co V8 (Code.exe/node)")
    else:
        test_bai_tho(ket_qua)
        test_cat_cau(ket_qua)
    test_nap_sau_kho()
    print("ALL TESTS PASSED")
