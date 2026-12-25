"""Test bảng «📋 Trước khi đăng»: dò chủ đề nhạy cảm, so giống nhau, soát luật (mo_luat.js) và số liệu máy chủ (routes/motion_luat.py)."""

from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from fastapi import HTTPException  # noqa: E402

from routes import motion_luat, motion_store, motion_voice  # noqa: E402
from test_studio_e2e import _find_js_runtime  # noqa: E402

MOTION = ROOT / "static" / "motion"
MA = (MOTION / "mo_luat.js").read_text(encoding="utf-8")
LUAT_MD = (ROOT / "docs" / "KIEM_TIEN.md").read_text(encoding="utf-8")

# (kịch bản, các nhóm phải thấy). Rỗng = không được báo nhầm.
CHU_DE: list[tuple[str, list[str]]] = [
    ("ban dang phai hoc bai rat nhieu", []), ("di chuc tet ong ba", []), ("phat tu di chua", []), ("trong no xau lam", []), ("nguon tin dung va tin sai", []),
    ("- Liệt kê đơn giản các việc cần làm", []), ("- Thống kê đơn hàng", []), ("- Nhà trường sa thải giáo viên", []), ("- Môi trường sa sút dần", []),
    ("- Mỗi cá nhân quyền lựa chọn khác nhau", []), ("- Buổi đầu tư vấn miễn phí", []),
    ("- Viết di chúc sớm", ["pháp luật"]), ("- Trả hết nợ xấu", ["tiền bạc"]), ("- Bác sĩ kê đơn", ["sức khỏe"]), ("- Quần đảo Trường Sa", ["chính trị"]),
    ("- Gửi tiết kiệm lấy lãi suất cao", ["tiền bạc"]),
    ("Mỗi ngày ta tiêu tiền mà không để ý.", ["tiền bạc"]),
    ("- Tiền đi đâu?\n- Đếm tiền\n- Giữ tiền", ["tiền bạc"]),
    ("- Đầu tư chứng khoán", ["tiền bạc"]),
    ("- Người bị tiểu đường nên ăn gì", ["sức khỏe"]),
    ("- Cải thiện sức khoẻ tinh thần", ["sức khỏe"]),  # «khoẻ» và «khỏe» là một
    ("- UỐNG THUỐC đúng giờ", ["sức khỏe"]),
    ("- Rối loạn tiền đình là gì", ["sức khỏe"]),
    ("- Hỏi luật sư trước khi ký hợp đồng", ["pháp luật"]),
    ("- Bầu cử tổng thống", ["chính trị"]),
    ("- Người bệnh kiện tụng đòi trả nợ xấu", ["pháp luật", "tiền bạc"]),
    # Gõ không dấu
    ("cach kiem tien online va dau tu vao chung khoan", ["tiền bạc"]),
    ("bi mat ngu thi co nen uong thuoc khong", ["sức khỏe"]),
    ("hoi luat su ve phap luat", ["pháp luật"]),
    ("bat dau tu hom nay, nhu vay tien bo tung ngay, tien lai gan nhau", []),
    ("lich su the gioi, tien su va tien de cua khoa hoc", []),
    ("tat ca hoc sinh thuoc bai, chi tieu dat ra la 5 trang moi ngay", []),
    ("tai chinh noi nay, cho vay thoi", []),
    # Không được báo nhầm
    ("- Thời tiền sử, người tiền sử, công cụ tiền sử", []),
    ("- Tiền đề của khoa học\n- Hai tiền đề khác\n- Bậc tiền bối\n- Tiền tố và hậu tố", []),
    ("- Luật chơi cờ vua\n- Theo luật chơi thì ai đi trước?\n- Luật bóng đá có 17 điều", []),
    ("- Trọng tài chính và luật bóng đá", []),
    ("- Đề tài chính của video là thói quen", []),
    ("- Tiền đạo, tiền vệ phối hợp đồng đội", []),
    ("- Bắt đầu tư duy lại từ đầu\n- Cái đầu tư duy", []),
    ("- Đầu tư thời gian cho việc học", []),
    ("- Kỷ luật sư phạm\n- Định luật Newton\n- Quy luật tự nhiên\n- Luật hấp dẫn", []),
    ("- Kết hợp đồng thời hai cách\n- Tập hợp đồng dạng", []),
    ("- Lập trình: tính thừa kế, lớp thừa kế, lớp thừa kế thứ hai", []),
    ("- Bệnh lười và thuốc nổ", []),
    ("- Chỉ mất tiền một lần", []),
    ("- Chúc sức khỏe cả nhà", []),
    ("- Bờ biển đông người, hòn đảo chính", []),
    ("- Đội mũ bảo hiểm\n- Đội mũ bảo hiểm\n- Đội mũ bảo hiểm", []),
    ("- {tiền} Đọc sách\n- {tiền} Viết\n- {tiền} Ngủ\n[ảnh] tiền.png | Ảnh", []),
    ("- Vui. Vì làm việc tốt cho sức\n- Khỏe re. Tôi gửi, tiền gì đâu", []),  # cụm từ không nối qua dấu câu, qua dòng
    ("", []),
]

JS = r"""
const fs = require("fs"), vm = require("vm"), cfg = JSON.parse(process.env.AVS_CFG);
const window = {}, ctx = { window, document: { createElement: () => ({}) } };
vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const L = window.MotionLuat, r = {}, may = { may: 10, mic: 0, khong_ro: 0 };
r.nhom = cfg.chu_de.map((s) => L.chuDe(s).map((n) => n.nhom));
r.mau = L.chuDe(window.MotionCore.SAMPLE_SCRIPT).map((n) => n.nhom);
r.dong = L.chuDe("# Bài\r\n\r\n- Lãi suất\r\n- mèo\r\n- Cổ phiếu, cổ phiếu").map((n) => n.dong);
const dai = "hôm nay trời đẹp nên mèo con ra sân nằm. ".repeat(2000) + "Lãi suất ngân hàng tăng.";
let t = performance.now(); r.dai = [L.chuDe(dai)[0].dong, performance.now() - t < 1000];

const A = "# Học\n- Đọc sách mỗi ngày mười trang\n> Đi chậm mà chắc hơn nhiều người\n**Học ít nhớ lâu**\n[số] 75% | người bỏ cuộc sau một tháng\n## Kết\n- Bắt đầu từ hôm nay";
const B = "# Mèo\n- Con mèo nhà bên thích phơi nắng\n> Mèo ngủ mười sáu tiếng\n**Mèo biết nhiều thứ**\n[số] 32 | cơ ở mỗi chiếc tai\n## Hết\n- Hẹn gặp lại lần sau";
const C = "[số] 5 | đại dương\n[sơ đồ] Mưa -> Sông -> Biển\n**Nước đi vòng quanh**\n[so sánh] Mặn | Ngọt\n- biển | sông\n> Nước là sự sống\n[số] 3 | phần trăm nước ngọt";
const v = (script, theme, title) => ({ script, theme, title }), g = (x, ...t) => { const k = L.giong(x, t); return [k.loi.map((l) => [l.title, Math.round(l.phan * 100)]), k.hinh]; };
r.y_het = g(v(A, "bang"), v(A, "vo", "cũ"));
r.y_het_crlf = g(v(A.replace(/\n/g, "\r\n"), "bang"), v(A, "vo", "cũ"));
r.khac_han = g(v(A, "bang"), v(C, "bang", "x"), v(C, "bang", "y"), v(C, "bang", "z"));
r.cung_khuon = g(v(A, "bang"), v(B, "bang", "x"), v(B, "bang", "y"), v(B, "bang", "z"));
r.moi_2_video = g(v(A, "bang"), v(B, "bang", "x"), v(B, "bang", "y"), v(B, "vo", "z"));
r.kieu_la = g(v(A, "khoi"), v(B, "khoi", "x"), v(B, "khoi", "y"), v(B, "khoi", "z"));
r.khong_ro_kieu = g(v(A, ""), v(B, "", "x"), v(B, "", "y"), v(B, "", "z"));
r.it_canh = g(v("- a\n> b", "bang"), v("- c\n> d", "bang", "x"), v("- c\n> d", "bang", "y"), v("- c\n> d", "bang", "z"));
r.khong_video_nao = [g(v(A, "bang")), g(v("", "bang"), v("", "bang", "x"))];

const soat = (them, truoc) => L.soat({ script: "- mèo", theme: "bang", aspect: "16:9", giay: 90, giong: may, ...them }, truoc || []).map((l) => l.noi + (l.phai ? "!" : ""));
r.may = soat({});
r.mic = soat({ giong: { may: 0, mic: 9, khong_ro: 0 } });
r.file = soat({ giong: { may: 0, mic: 9, khong_ro: 2 } });
r.lan = soat({ giong: { may: 4, mic: 9, khong_ro: 2 } });
r.cam = soat({ giong: { may: 0, mic: 0, khong_ro: 0 } });
r.anh = soat({ script: "[ảnh] a.png | x", giong: {} });
r.doc = [[60, "9:16"], [61, "9:16"], [30, "16:9"], [null, "9:16"]].map(([giay, aspect]) => soat({ giay, aspect, giong: {} }).filter((n) => n === "TikTok").length);
const het = L.soat({ script: A + "\n- Lãi suất $& $1", theme: "bang", aspect: "9:16", giay: 30, giong: may }, [v(A, "bang", "Tên $& <b>")]);
r.toi_da_3 = Math.max(...["YouTube", "Facebook", "TikTok"].map((n) => het.filter((l) => l.noi === n && (!l.phai || n !== "Facebook")).length));
r.fb_chu_de = ["- Bầu cử tổng thống\n- {sách} a", "- Người bị ung thư", "- Lãi suất ngân hàng"].map((s) => L.soat({ script: s, giong: may, theme: "bang" }).filter((l) => l.noi === "Facebook" && l.chu.startsWith("Có nhắc")).map((l) => l.chu.split(" (")[0]));
r.fb_du = L.soat({ script: A + "\n- Người bị ung thư", giong: may, theme: "bang" }, [v(A, "bang", "cũ")]).filter((l) => l.noi === "Facebook" && l.phai).length;
const AI = "Giọng đọc trong video được tạo bằng AI từ giọng của chính tôi.", mic = { giong: { may: 0, mic: 3, khong_ro: 0 } }, coMay = { giong: may };
r.giu = [L.giuMoTa("Tên\n\n" + AI + "\n\nNguồn:\n- https://a", coMay), L.giuMoTa("Tên\n\n" + AI + "\n\nNguồn:\n- https://a", mic), L.giuMoTa("Tên\n\nNguồn:\n- https://a", coMay), L.giuMoTa("Tên\nNguồn", coMay), L.giuMoTa("Tên", mic)];
r.chu = het.filter((l) => l.noi === "YouTube").map((l) => l.chu);
r.fb = [A, "- a\n> b", "- {sách} a\n> b", "- {sách} a\n> b\n**c**", "# T\n[số] 5 | a\n[biểu đồ] A 1 | B 2\n- c", "# Chỉ tiêu đề", "- a\n[hình] tiền | b\n> {khoanh tròn} c"].map((s) =>
  L.soat({ script: s, giong: {}, theme: "bang" }).filter((l) => l.noi === "Facebook").map((l) => (l.phai ? l.chu.split(".")[0] : l.link === L.LUAT.find((x) => x.khi === "du_hinh").link ? "nhắc" : "gốc")));
r.fb_giong = het.filter((l) => l.noi === "Facebook").map((l) => l.chu.split(".")[0]);
r.con_ngoac = het.filter((l) => /\{|\}/.test(l.chu)).length;
r.mo_ta = [L.moTa(" Tên ", { script: "- a", giong: may }), L.moTa("", { script: "[ảnh] a.png | x", giong: { may: 0, mic: 3, khong_ro: 3 } })];

const [d, m, y] = L.NGAY_TRA.split("/").map(Number), sau = (n) => L.hanLuat(new Date(y, m - 1, d + n, 23, 59));
r.han = [sau(-3), sau(0), sau(30), sau(31) === "Luật tra lần cuối ngày " + L.NGAY_TRA + ", đã quá 1 tháng, mở Claude gõ /cap-nhat-luat", sau(400) !== ""];
r.link = L.LUAT.map((l) => l.link);
fs.writeFileSync(cfg.out, JSON.stringify(r));
"""

MONG_DOI: dict[str, Any] = {
    "mau": [], "dong": [[3, 5]], "dai": [[1], True],
    "y_het": [[["cũ", 100]], []], "y_het_crlf": [[["cũ", 100]], []], "khac_han": [[], []],
    "cung_khuon": [[], ["x", "y", "z"]], "moi_2_video": [[], []], "kieu_la": [[], ["x", "y", "z"]], "khong_ro_kieu": [[], []],
    "it_canh": [[], []], "khong_video_nao": [[[], []], [[], []]],
    "may": ["YouTube", "YouTube", "Facebook!", "Facebook!", "Facebook", "TikTok!", "TikTok", "Việt Nam!"],
    "mic": ["YouTube", "Facebook!", "Facebook", "TikTok", "Giọng tự thu"],
    "file": ["YouTube", "Facebook!", "Facebook", "TikTok", "Giọng không rõ nguồn!"],
    "lan": ["YouTube", "YouTube", "Facebook!", "Facebook!", "Facebook", "TikTok!", "TikTok", "Việt Nam!", "Giọng không rõ nguồn!"],
    "cam": ["YouTube", "Facebook!", "Facebook", "TikTok"], "anh": ["YouTube", "Facebook", "Facebook", "TikTok", "Ảnh"],
    "doc": [2, 1, 1, 1], "toi_da_3": 3, "con_ngoac": 0,
    "fb": [["4/5 cảnh chỉ có chữ", "gốc"], ["2/2 cảnh chỉ có chữ", "gốc"], ["nhắc", "gốc"], ["2/3 cảnh chỉ có chữ", "gốc"], ["nhắc", "gốc"], ["nhắc", "gốc"], ["2/3 cảnh chỉ có chữ", "gốc"]],
    "fb_giong": ["Phải khai báo nội dung AI khi đăng, vì giọng máy đọc nghe như thật", "Video này giống các video trước", "4/5 cảnh chỉ có chữ"],
    "mo_ta": ["Tên\n\nGiọng đọc trong video được tạo bằng AI từ giọng của chính tôi.\n\nNguồn tham khảo:\n- ",
              "Tên video\n\nNguồn tham khảo:\n- \n\nNguồn ảnh:\n- "],
    "han": ["", "", "", True, True],
    "fb_chu_de": [["Có nhắc tới chính trị"], ["Có nhắc tới sức khỏe"], []], "fb_du": 4,
    "giu": ["Tên\n\nGiọng đọc trong video được tạo bằng AI từ giọng của chính tôi.\n\nNguồn:\n- https://a", "Tên\n\nNguồn:\n- https://a",
            "Tên\n\nGiọng đọc trong video được tạo bằng AI từ giọng của chính tôi.\n\nNguồn:\n- https://a",
            "Tên\n\nGiọng đọc trong video được tạo bằng AI từ giọng của chính tôi.\n\nNguồn", "Tên"],
}


def test_ngay_va_link() -> None:
    """Một ngày duy nhất, và app không được trỏ tới luật nào ngoài docs/KIEM_TIEN.md."""
    ngay = re.search(r'NGAY_TRA = "(\d{2}/\d{2}/\d{4})"', MA)
    md = re.search(r"Tra ngày (\d{1,2}/\d{1,2}/\d{4})", LUAT_MD)
    assert ngay and md and ngay.group(1) == md.group(1), "NGAY_TRA (mo_luat.js) phai trung «Tra ngay» (KIEM_TIEN.md)"
    link = set(re.findall(r'https://[^"\s]+', MA))
    la = sorted(u for u in link if f"({u})" not in LUAT_MD)
    assert len(link) >= 6 and not la, f"link khong co trong KIEM_TIEN.md: {la}"
    assert "innerHTML" not in MA, "chu nguoi dung chi di qua textContent"
    print(f"[OK] ngay tra trung KIEM_TIEN.md, {len(link)} link deu co nguon")


def test_ham_thuan() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    html = (ROOT / "static" / "video.html").read_text(encoding="utf-8")
    nap = re.findall(r'<script src="motion/([^"]+)"', html)
    can = {"mo_core.js", "mo_types.js", "mo_lib.js", "mo_types2.js", "mo_align.js", "mo_list.js", "mo_luat.js"}
    with tempfile.TemporaryDirectory(prefix="avs_luat_") as td:
        js, out = Path(td) / "run.js", Path(td) / "out.json"
        js.write_text(JS, encoding="utf-8")
        cfg = {"files": [str(MOTION / n) for n in nap if n in can], "out": str(out), "chu_de": [s for s, _ in CHU_DE]}
        proc = subprocess.run([runtime, str(js)], env={**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)},
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay mo_luat.js loi: {proc.stderr}"
        got = json.loads(out.read_text(encoding="utf-8"))
    sai = [f"{s!r}: {n} != {w}" for (s, w), n in zip(CHU_DE, got["nhom"]) if n != w]
    assert not sai, "do chu de sai:\n" + "\n".join(sai)
    bad = [f"{k}: {got.get(k)} != {want}" for k, want in MONG_DOI.items() if got.get(k) != want]
    assert not bad, "mo_luat.js sai:\n" + "\n".join(bad)
    assert got["chu"][0].startswith("Có nhắc tới tiền bạc (dòng 8). ") and "với video «Tên $& <b>»." in got["chu"][1], got["chu"]
    assert all(got["link"]), "dong luat nao cung phai co nguon"
    print(f"[OK] {len(CHU_DE)} ca do chu de (ca bao nham, khong dau, CRLF), so giong nhau, soat, han 30 ngay")


class _Req:
    async def stream(self) -> Any:
        yield b"RIFF"


def test_nguon_giong() -> None:
    with tempfile.TemporaryDirectory(prefix="avs_luat_") as td, patch.object(motion_store, "MOTION_DIR", Path(td)):
        pid = motion_store.create_project(motion_store.ProjectIn())["id"]
        takes = Path(td) / pid / "takes"

        def nhan(**hoi: str) -> str:
            return asyncio.run(motion_voice.add_take(pid, _Req(), "wav", **hoi))["take"]  # type: ignore[arg-type]

        def sach(_raw: Path, dest: Path) -> float:
            dest.write_bytes(b"x")
            return 1.0

        with patch.object(motion_voice, "_clean", sach):
            mic, tep, la = nhan(nguon="mic"), nhan(), nhan(nguon="../../x")
        assert [motion_voice.take_source(pid, t) for t in (mic, tep, la)] == ["mic", "khong_ro", "khong_ro"]
        assert sorted(p.suffix for p in takes.iterdir()) == [".mic"] + [".wav"] * 6, "khong tao file la"

        cu_may, cu_thu, moi_may = "20260101-000000-aaaaaa.wav", "20260101-000001-bbbbbb.wav", "20260101-000002-cccccc.wav"
        for t in (cu_may, cu_thu, moi_may):
            (takes / t).write_bytes(b"x")
        (takes / cu_thu).with_suffix(".goc.webm").write_bytes(b"x")
        motion_voice.mark_source(takes / moi_may, "may")
        assert [motion_voice.take_source(pid, t) for t in (cu_may, cu_thu, moi_may, "20260101-000009-ffffff.wav", "../project.json")] == [
            "may", "khong_ro", "may", "khong_ro", "khong_ro"]
        assert motion_voice.voice_seconds(pid, [(mic, 1.5), (cu_may, 2), (moi_may, 0.25), (tep, 3), (tep, -9)]) == {"may": 2.25, "mic": 1.5, "khong_ro": 3.0}

        # Dọn lượt thừa: dấu đi cùng lượt, không thành lượt lạ.
        with patch.object(motion_voice, "_clean", sach):
            for _ in range(motion_voice.KEEP_UNUSED):
                nhan(nguon="mic")
        con, dau = {p.stem for p in takes.glob("*.wav") if motion_voice.TAKE_RE.fullmatch(p.name)}, {p.stem for p in takes.glob("*.m[ai][yc]")}
        assert len(con) == motion_voice.KEEP_UNUSED and dau and dau <= con and not list(takes.glob("20260101*")), (con, dau)
    print("[OK] nguon giong: micro, nap file, may doc, luot cu, dau don theo luot")


def test_api() -> None:
    with tempfile.TemporaryDirectory(prefix="avs_luat_") as td, patch.object(motion_store, "MOTION_DIR", Path(td)):
        def du_an(**them: Any) -> str:
            return motion_store.create_project(motion_store.ProjectIn.model_validate(them))["id"]

        def video(pid: str, ten: str, luc: int, goc: Any = None) -> str:
            folder = Path(td) / pid / "exports"
            folder.mkdir(exist_ok=True)
            (folder / f"{ten}.mp4").write_bytes(b"x")
            os.utime(folder / f"{ten}.mp4", (luc, luc))
            if goc is not None:
                (folder / f"{ten}.goc.json").write_text(goc if isinstance(goc, str) else json.dumps(goc), encoding="utf-8")
            return f"{ten}.mp4"

        may = "20260101-000000-aaaaaa.wav"
        pid = du_an(title="Bài này", script="- dự án", aspect="9:16", segments=[{"take": may, "in": 0.5, "out": 4}])
        (Path(td) / pid / "takes").mkdir()
        (Path(td) / pid / "takes" / may).write_bytes(b"x")
        assert motion_luat.get_luat(pid) == {"video": None, "truoc": []}

        giong = {"may": 1.5, "mic": 2.0, "khong_ro": 0.0}
        dau = lambda *doan: json.dumps(["- dự án", list(doan)])  # noqa: E731  dấu lời + giọng lúc xuất, bản cũ cũng có
        video(pid, "cu", 1000, {"mark": dau([may, 0.5, 4, []], None)})
        video(pid, "moi", 2000, {"script": "- lúc xuất", "mark": "m", "theme": "khoi", "aspect": "16:9", "giay": 5, "giong": giong})
        assert motion_luat.get_luat(pid)["video"] == {"name": "moi.mp4", "script": "- lúc xuất", "theme": "khoi", "aspect": "16:9", "giay": 5.0, "giong": giong, "uoc": False}
        theo_du_an = {"name": "cu.mp4", "script": "- dự án", "theme": "bang", "aspect": "9:16", "giay": None, "giong": {"may": 3.5, "mic": 0.0, "khong_ro": 0.0}, "uoc": True}
        assert motion_luat.get_luat(pid, "cu.mp4")["video"] == theo_du_an, "video cu: uoc theo giong luc xuat"
        hong: list[Any] = ["{dở", "[1]", "null", "\ufeff", '{"giong": {"may": NaN, "mic": 1, "khong_ro": 1}, "giay": Infinity}', {"script": 5, "theme": [], "giong": "x", "giay": "9"},
                           {"giong": {"may": 1}}, "[" * 200_000]
        for goc in hong:
            video(pid, "cu", 1000, goc)
            got = motion_luat.get_luat(pid, "cu.mp4")
            assert got["video"] == {**theo_du_an, "giong": {"may": 0.0, "mic": 0.0, "khong_ro": 1.0}}, (str(goc)[:60], got["video"])
        # xuất bằng giọng máy rồi mới thu lại bằng micro: video cũ vẫn là giọng máy
        mic, mat = "20260102-000000-bbbbbb.wav", "20260103-000000-cccccc.wav"
        for duoi in (".wav", ".goc.wav", ".mic"):
            (Path(td) / pid / "takes" / (mic[:-4] + duoi)).write_bytes(b"x")
        for doan, mong in (([[may, 0.5, 4, []]], (3.5, 0, 0)), ([[mic, 0, 2, []]], (0, 2, 0)), ([[mic, 0, 2, []], [mat, 0, 3, []]], (0, 2, 3)), ([], (0, 0, 0)),
                           ([["../x.wav", 0, 3]], (0, 0, 3)), ([[mic, 0, "x"]], (0, 0, 1)), ([[mic]], (0, 0, 1)), ([[mic, 0, float("nan")]], (0, 0, 1))):
            video(pid, "cu", 1000, {"mark": dau(*doan)})
            got = motion_luat.get_luat(pid, "cu.mp4")["video"]["giong"]
            assert got == dict(zip(("may", "mic", "khong_ro"), map(float, mong))), (doan, got)
            json.dumps(got, allow_nan=False)
        for la in ("khong-co.mp4", "../project.json", "_tmp-a.mp4"):
            try:
                motion_luat.get_luat(pid, la)
            except HTTPException as exc:
                assert exc.status_code == 404
            else:
                raise AssertionError(f"{la} phai 404")

        # Video của dự án khác: mỗi dự án lấy bản mới nhất, tối đa 10, hỏng thì bỏ qua.
        assert motion_luat.get_luat(pid)["truoc"] == [], "khong so voi chinh no"
        khac = [du_an(title=f"Khác {i}", script=f"- bài {i}", theme="vo") for i in range(13)]
        for i, k in enumerate(khac):
            video(k, "a", 100 + i, {"script": "- bản xuất trước", "theme": "bang"})
            video(k, "b", 5000 + i, {"script": f"- xuất {i}", "theme": "bang", "giong": giong})
        video(khac[12], "_tmp-dang-xuat", 9999)
        video(khac[12], "b", 5012, "{hỏng")                                       # bản gốc hỏng → lấy theo dự án
        (Path(td) / khac[11] / "project.json").write_text("{hỏng", encoding="utf-8")  # dự án hỏng → vẫn có kịch bản lúc xuất
        (Path(td) / khac[10] / "project.json").write_text("{hỏng", encoding="utf-8")
        video(khac[10], "b", 5010, "[]")                                          # hỏng cả hai → bỏ qua
        assert {t["script"] for t in motion_luat.get_luat(pid)["truoc"]} == {"- bản xuất trước"}, "video lam SAU khong duoc tinh la video truoc"
        video(pid, "moi", 6000)
        truoc = motion_luat.get_luat(pid)["truoc"]
        assert truoc[:3] == [{"title": "Khác 12", "script": "- bài 12", "theme": "vo"}, {"title": "b.mp4", "script": "- xuất 11", "theme": "bang"},
                             {"title": "Khác 9", "script": "- xuất 9", "theme": "bang"}], truoc[:3]
        assert len(truoc) == motion_luat.COMPARE - 1, "chi doc 10 video gan nhat"
    print("[OK] /luat: khop ban xuat, uoc cho video cu, file hong khong lam chet bang, 10 video khac du an")


if __name__ == "__main__":
    test_ngay_va_link()
    test_ham_thuan()
    test_nguon_giong()
    test_api()
    print("ALL TESTS PASSED")
