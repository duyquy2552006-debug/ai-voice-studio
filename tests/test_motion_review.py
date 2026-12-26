"""Test «AI chấm» (routes/review_text.py, routes/motion_review.py, static/motion/mo_review.js). `agy` giả chạy bằng Python: không gọi mạng."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))

from fastapi import HTTPException  # noqa: E402

import agy_cli  # noqa: E402
import dsp  # noqa: E402
from routes import motion_review, motion_store, review_text  # noqa: E402
from test_studio_e2e import _find_js_runtime  # noqa: E402

SRT = """1
00:00:00,300 --> 00:00:02,940
Hãy thử quy tắc 50/30/20.

2
00:00:04,710 --> 00:00:06,400
Thiết yếu 50%

3
00:00:06,870 --> 00:00:08,720
Sở thích 30%

4
00:00:26,000 --> 00:00:32,080
Lương 12 triệu, sau 1 năm bạn có 28,8 triệu.

5
00:00:33,000 --> 00:00:36,000
Đừng đợi cuối tháng. Tiêu trước, để dành sau. Bắt đầu ngày 5/1/2027.
"""
DUNG = ["Hãy thử quy tắc năm mươi, ba mươi, hai mươi.", "Thiết yếu năm mươi phần trăm.", "Sở thích ba mươi phần trăm.",
        "Lương mười hai triệu, sau một năm bạn có hai tám phẩy tám triệu.",
        "Đừng đợi cuối tháng, tiêu trước để dành sau, bắt đầu ngày năm tháng một năm hai ngàn không trăm hai mươi bảy."]
HONG = [DUNG[0], DUNG[1], DUNG[1], "Lương mười hai triệu, sau một năm bạn có hai mươi tám vịu.", "Đừng đợi cuối tháng. Bắt đầu ngày năm tháng một năm hai nghìn không trăm hai bảy."]


def test_so_loi() -> None:
    cues = review_text.parse_srt(SRT)
    assert len(cues) == 5 and cues[0][:2] == (0.3, 2.94) and cues[3][2].startswith("Lương 12")
    assert review_text.parse_srt("\ufeff" + SRT.replace("\n", "\r\n")) == cues, "CRLF + BOM"
    assert review_text.parse_srt("") == review_text.parse_srt("rác\n\n1\nkhông có giờ") == []
    assert review_text.compare(cues, "\n".join(DUNG)) == [], "đọc đúng thì không được báo gì"
    assert review_text.compare(cues, " ".join(DUNG).upper().replace(".", "")) == [], "viết hoa, một dòng dài, không dấu câu"
    sai = review_text.compare(cues, "\n".join(HONG))
    assert len(sai) == 3, sai
    assert "sở thích" in sai[0]["want"] and "thiết yếu" in sai[0]["got"] and 6.8 <= sai[0]["sec"] <= 7.2, sai[0]
    assert "phẩy tám" in sai[1]["want"] and "vịu" in sai[1]["got"] and 29 <= sai[1]["sec"] <= 32 and "hai mươi tám" in sai[1]["before"], sai[1]
    assert sai[2]["want"] == "tiêu trước để dành sau" and sai[2]["got"] == "" and 33 < sai[2]["sec"] < 35, sai[2]
    tu = [c + v for c in "bdlmnrsv" for v in ("anh", "inh", "ong", "ung", "ênh")]  # 40 câu, mỗi câu sai tiếng cuối, cách nhau 2 tiếng nên không bị gộp
    dai, nghe_sai = [(i, i + 1, f"{x} {x}h mèo.") for i, x in enumerate(tu)], " ".join(f"{x} {x}h gấu" for x in tu)
    assert [len(review_text.compare(dai, nghe_sai, None, *them)) for them in ((), (None,))] == [review_text.MAX_DIFFS, 40]
    thua = review_text.compare(cues, "\n".join(DUNG) + " Cảm ơn nhé")
    assert [d["want"] for d in thua] == [""] and thua[0]["got"] == "cảm ơn nhé", thua
    # Sai số thật thì không được gộp mất: 20 khác 2, 12 khác 20.
    for noi, nghe in (("Sau 20 năm bạn có tiền", "sau hai mươi lăm bạn có tiền"), ("dài 10 năm", "dài mười lăm"), ("sau 20 năm", "sau hai năm"), ("có 20 người", "có hai người"), ("có 12 người", "có hai mươi người"), ("có 25 người", "có hai mươi người")):
        assert review_text.compare([(0, 1, noi)], nghe), noi
    for noi, nghe in (("hoà thuận, kỹ lưỡng", "hòa thuận kĩ lưỡng"), ("24 người", "hai mươi tư người"), ("<breath> Chào bạn", "chào bạn"), ("21 con", "hai mốt con"), ("25 con", "hai lăm con"), ("uống 5-10 cốc", "uống năm đến mười cốc"), ("35 con", "ba mươi nhăm con")):
        assert review_text.compare([(0, 1, noi)], nghe) == [], noi
    for noi, nghe in (("Đội nhà thắng 2-1", "đội nhà thắng hai một"), ("Mở cửa 24-7", "mở cửa hai mươi bốn bảy"), ("5 - 3 = 2", "năm trừ ba bằng hai"),
                      ("Uống 20-30 cốc", "uống hai mươi đến ba mươi cốc"), ("Uống 20-30 cốc", "uống hai mươi ba mươi cốc"), ("Quy tắc 50/30", "quy tắc năm mươi trên ba mươi"),
                      ("Ngày 05-10-2025 20 người", "ngày năm tháng mười năm hai nghìn không trăm hai mươi lăm hai mươi người"),
                      ("Gọi 0912-345-678 nhé", "gọi không chín một hai ba bốn năm sáu bảy tám nhé")):
        assert review_text.compare([(0, 1, noi)], nghe) == [], (noi, review_text.compare([(0, 1, noi)], nghe))
    assert review_text.compare([(0, 1, "Đi đâu")], "đi đến đâu"), "chữ nối không nằm giữa 2 số thì vẫn là thừa chữ"
    assert review_text.compare([(0, 2, "Vitamin nhóm 2"), (2, 4, "K và D")], "vitamin nhóm hai k và d") == [], "2 nhịp khác nhau"
    # Số và đơn vị rơi vào 2 câu phụ đề liền nhau: đổi cùng nhau như lúc máy đọc.
    cat = [(0, 2, "Mỗi túi gạo nặng đúng 5"), (2, 4, "kg, giá 30"), (4, 6, "nghìn. Uống từ 5 -"), (6, 8, "10 kg")]
    dung = "mỗi túi gạo nặng đúng năm ki lô gam giá ba mươi nghìn uống từ năm đến mười ki lô gam"
    assert review_text.compare(cat, dung) == [], review_text.compare(cat, dung)
    sai = review_text.compare(cat, dung.replace("đến mười", "đến chín"))
    assert len(sai) == 1 and sai[0]["want"] == "mười" and 5.5 <= sai[0]["sec"] <= 7.5, sai
    assert review_text.compare([(0, 1, "Dùng GPU nhé")], "dùng gi pi iu nhé", {"GPU": "gi pi iu"}) == [], "theo từ điển riêng"
    assert len(review_text.compare([(0, 9, "một hai ba " * 200)], "bốn năm sáu " * 200)) <= review_text.MAX_DIFFS
    print("[OK] so loi: dung thi im, 3 loi co y bat du 3, so khac nhau khong bi gop")


def test_doc_json() -> None:
    assert review_text.read_json('Chào bạn!\n```json\n{"cau": []}\n```\nHết') == {"cau": []}
    for hong in ("", "không có gì", '{"cau": [', "[1, 2]", "}{"):
        try:
            review_text.read_json(hong)
        except ValueError:
            continue
        raise AssertionError(f"phải báo lỗi: {hong}")
    assert review_text.heard_text({"cau": [{"chu": " a "}, "b", 3, None, {"chu": 5}]}) == "a\nb"
    assert review_text.heard_text({"cau": "abc"}) == review_text.heard_text({}) == ""
    xem = review_text.clean_view({"hinh": {"minh_hoa": 2, "bo_cuc": 9, "de_doc": "4", "nhip": True, "la": 3},
                                  "loi": [{"giay": 999, "gi": "x" * 900, "sua": None}, "rác", {"giay": 3}] + [{"giay": 1, "muc": "nặng", "gi": "g", "sua": "s"}] * 9}, 40)
    assert xem["scores"] == {"minh_hoa": 2} and len(xem["issues"]) == 5
    assert xem["issues"][0]["sec"] is None and len(xem["issues"][0]["what"]) <= review_text.MAX_TEXT + 1 and xem["issues"][0]["fix"] == ""
    assert xem["issues"][1] == {"sec": 1, "heavy": True, "what": "g", "fix": "s"}
    for rong in ({}, {"hinh": [], "loi": {}}, {"loi": [{}]}, {"luat": {"khuyen": []}}):
        try:
            review_text.clean_view(rong, 40)
        except ValueError:
            continue
        raise AssertionError(f"phải báo lỗi: {rong}")
    luat = lambda v: review_text.clean_view({"hinh": {"nhip": 3}, "luat": v}, 40).get("luat")  # noqa: E731
    assert "luat" not in xem, "AI không trả lời thì không có khóa"
    for hong in (None, [], "không", 3, {}, {"khuyen": "không có"}, {"khuyen": None, "dung_hinh": {"tu": 1, "den": 9}}, {"khuyen": ["rác", 5, {"giay": 3}, {"cau": ["x"]}]},
                 {"dung_hinh": [{"tu": 9, "den": 3}, {"tu": "1", "den": 9}, {"tu": 1}, {"tu": 1, "den": 900}, {"tu": True, "den": 9}]}):
        assert luat(hong) is None, f"hỏng hết thì không được báo «không thấy»: {hong}"
    assert luat({"khuyen": [], "dung_hinh": []}) == {"advice": [], "still": []}
    assert luat({"khuyen": [], "dung_hinh": "không"}) == {"advice": []}
    assert luat({"dung_hinh": [{"tu": 3, "den": 3.4}, {"tu": 10, "den": 15}]}) == {"still": [{"from": 10, "to": 15}]}
    assert luat({"dung_hinh": [{"tu": 3, "den": 3.4}]}) == {"still": []}, "chỉ có đoạn ngắn = không thấy đoạn nào đứng lâu"
    assert luat({"dung_hinh": [{"tu": i, "den": i + 2} for i in range(5)] + [{"tu": 20, "den": 30}]}) == {"still": [{"from": 20, "to": 30}]}
    assert luat({"dung_hinh": [{"tu": 3, "den": 5}, {"tu": 20, "den": "0:30"}]}) is None, "còn mục đọc không ra thì không được báo «không thấy»"
    assert luat({"khuyen": [{"giay": 999, "cau": "x" * 900}, {"giay": 7, "cau": " Bạn phải   mua vàng "}, "rác"], "dung_hinh": [{"tu": 30, "den": 40.6}, {"tu": 5}]}) == {
        "advice": [{"sec": None, "what": "x" * review_text.MAX_TEXT + "…"}, {"sec": 7, "what": "Bạn phải mua vàng"}], "still": [{"from": 30, "to": 40.6}]}
    assert len(luat({"khuyen": [{"giay": 1, "cau": "a"}] * 99})["advice"]) == review_text.MAX_ISSUES
    assert '"luat"' in motion_review.VIEW and "ý riêng" not in motion_review.VIEW and "chép bài" not in motion_review.VIEW and "khuyen" not in motion_review.HEAR
    print("[OK] JSON cua AI: hong, cut, sai kieu, qua dai deu chiu duoc")


AGY_GIA = '''import json, os, sys, time
from pathlib import Path
cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
part = Path.cwd().name
Path(sys.argv[1]).with_name(part + ".thay").write_text(json.dumps(sorted(os.listdir()) + [str(Path.cwd())]), encoding="utf-8")
time.sleep(cfg.get("cho_" + part, 0))
sys.stdout.reconfigure(encoding="utf-8")
print("log truoc")
print(json.dumps(cfg[part], ensure_ascii=False))
'''


def _chay(td: Path, pid: str, ten: str, **cfg: object) -> dict:
    (td / "cfg.json").write_text(json.dumps(cfg), encoding="utf-8")
    lenh = lambda agy, prompt, model: [sys.executable, str(td / "agy.py"), str(td / "cfg.json")]  # noqa: E731
    with patch.object(agy_cli, "find_agy", lambda: "agy"), patch.object(agy_cli, "build_agy_args", lenh):
        return motion_review.review_export(pid, motion_review.ReviewRequest(name=ten, script="# Bài <b>", rules="- Biểu đồ"))


def _loi(ma: int, chay) -> str:  # noqa: ANN001
    try:
        chay()
    except HTTPException as exc:
        assert exc.status_code == ma, (exc.status_code, exc.detail)
        return str(exc.detail)
    raise AssertionError(f"phải báo {ma}")


def test_duong_dan() -> None:
    ok = lambda d: {"status": "SUCCESS", "response": json.dumps(d, ensure_ascii=False)}  # noqa: E731
    nghe, xem = ok({"cau": [{"giay": 0, "chu": c} for c in HONG]}), ok({"hinh": {"minh_hoa": 3}, "loi": [{"giay": 1, "muc": "nặng", "gi": "trống", "sua": "thêm hình"}]})
    hong = {"status": "ERROR", "error": "hết hạn mức"}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        td = Path(tmp)
        (td / "agy.py").write_text(AGY_GIA, encoding="utf-8")
        with patch.object(motion_store, "MOTION_DIR", td / "motion"):
            pid = motion_store.create_project(motion_store.ProjectIn(title="Thử", script="# Bài"))["id"]
            exports = motion_store.project_dir(pid) / "exports"
            exports.mkdir()
            video = exports / "bai-1.mp4"
            dsp._run_subprocess(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=s=64x36:d=2", "-f", "lavfi", "-i", "sine=d=2", "-shortest", str(video)])
            video.with_suffix(".srt").write_text(SRT, encoding="utf-8")
            truoc = {p.name: p.read_bytes() for p in exports.iterdir()}

            got = _chay(td, pid, video.name, nghe=nghe, xem=xem)
            assert len(got["voice"]["diffs"]) == 3 and got["view"]["scores"] == {"minh_hoa": 3} and got["view"]["issues"][0]["sec"] == 1 and not got["errors"], got
            thay = {k: json.loads((td / f"{k}.thay").read_text(encoding="utf-8")) for k in ("nghe", "xem")}
            assert thay["nghe"][:-1] == ["tieng.mp3"], f"lượt nghe chỉ được thấy tiếng: {thay['nghe']}"
            assert thay["xem"][:-1] == ["cuphap.txt", "kichban.txt", "video.mp4"], thay["xem"]
            assert not Path(thay["nghe"][-1]).parent.exists(), "phải dọn thư mục tạm"
            assert json.loads(video.with_suffix(".cham.json").read_text(encoding="utf-8")) == got
            assert {k: (exports / k).read_bytes() for k in truoc} == truoc, "video và phụ đề không được đổi"

            assert "luat" not in got["view"]
            got = _chay(td, pid, video.name, nghe=nghe, xem=ok({"hinh": {"nhip": 2}, "luat": {"khuyen": [{"giay": 1, "cau": "Bạn phải vay"}], "dung_hinh": []}}))
            assert got["view"]["luat"] == {"advice": [{"sec": 1, "what": "Bạn phải vay"}], "still": []}, got
            assert motion_review.last_export(pid)["review"] == got, "mở lại dự án vẫn thấy mục luật"

            got = _chay(td, pid, video.name, nghe=hong, xem=xem)
            assert got["voice"] is None and got["view"] and "hết hạn mức" in got["errors"]["voice"], got
            got = _chay(td, pid, video.name, nghe=nghe, xem=ok({"la": 1}))
            assert got["voice"] and got["view"] is None and "không đúng mẫu" in got["errors"]["view"], got
            assert "hết hạn mức" in _loi(502, lambda: _chay(td, pid, video.name, nghe=hong, xem=hong))
            assert "không nghe thấy" in _chay(td, pid, video.name, nghe=ok({"cau": []}), xem=xem)["errors"]["voice"]

            with patch.object(motion_review, "TIMEOUT", 1.5):
                t0 = time.time()
                got = _chay(td, pid, video.name, nghe=nghe, xem=xem, cho_xem=30)
                assert "chưa xong" in got["errors"]["view"] and got["voice"] and time.time() - t0 < 15, got

            got = motion_review.last_export(pid)   # mở lại dự án: thấy video và lần chấm gần nhất
            assert got["video"]["name"] == video.name and got["video"]["url"].endswith("/exports/bai-1.mp4") and got["review"]["voice"] and got["changed"] is False, got
            du_an = motion_store.load_project(pid)
            with patch.object(motion_store, "_now", lambda: "2099-01-01T00:00:00"):
                motion_store.save_project(pid, motion_store.ProjectIn(title="Thử", script="# Khác", rev=du_an["rev"]))
            assert motion_review.last_export(pid)["changed"] is True
            video.with_suffix(".goc.json").write_text(json.dumps({"script": "# Bài", "mark": "m"}), encoding="utf-8")   # có bản gốc thì trang tự so dấu
            got = motion_review.last_export(pid)
            assert got["changed"] is False and got["source"] == {"script": "# Bài", "mark": "m"}, got
            video.with_suffix(".cham.json").write_text("hỏng", encoding="utf-8")
            assert motion_review.last_export(pid)["review"] is None
            trong = motion_store.create_project(motion_store.ProjectIn())["id"]
            assert motion_review.last_export(trong) == {"video": None, "review": None, "source": None, "changed": False}

            srt_tot = video.with_suffix(".srt").read_bytes()
            video.with_suffix(".srt").write_text(SRT, encoding="utf-16")   # Notepad lưu lại kiểu khác
            got = _chay(td, pid, video.name, nghe=nghe, xem=xem)
            assert ".srt" in got["errors"]["voice"] and got["view"], got
            video.with_suffix(".srt").write_bytes(srt_tot)
            with patch.object(motion_review.tempfile, "mkdtemp", side_effect=OSError("đầy đĩa")):
                try:
                    _chay(td, pid, video.name, nghe=nghe, xem=xem)
                    raise AssertionError("phải báo lỗi")
                except OSError:
                    pass
            assert _chay(td, pid, video.name, nghe=nghe, xem=xem)["voice"], "đầy đĩa 1 lần không được kẹt khóa"
            with patch.object(motion_review, "MAX_SECONDS", 1):
                assert "dài quá" in _loi(400, lambda: _chay(td, pid, video.name, nghe=nghe, xem=xem))
            (exports / "hong.mp4").write_bytes(b"rac")
            _loi(400, lambda: _chay(td, pid, "hong.mp4", nghe=nghe, xem=xem))
            (exports / "hong.mp4").unlink()

            for ten in ("bai-1.srt", "khong-co.mp4", "../project.json", "BAI.mp4", "a/b.mp4"):
                _loi(404, lambda: _chay(td, pid, ten, nghe=nghe, xem=xem))
            with patch.object(agy_cli, "find_agy", lambda: None):
                assert "Antigravity" in _loi(503, lambda: motion_review.review_export(pid, motion_review.ReviewRequest(name=video.name)))

            dau = threading.Thread(target=lambda: _chay(td, pid, video.name, nghe=nghe, xem=xem, cho_xem=2))
            dau.start()
            time.sleep(0.8)
            with patch.object(agy_cli, "find_agy", lambda: "agy"):
                _loi(409, lambda: motion_review.review_export(pid, motion_review.ReviewRequest(name=video.name)))
            dau.join()
            video.with_suffix(".srt").unlink()
            got = _chay(td, pid, video.name, nghe=nghe, xem=xem)   # chấm lại được sau 409; không phụ đề vẫn chấm hình
            assert "không có phụ đề" in got["errors"]["voice"] and got["view"], got
    print("[OK] duong dan: 2 thu muc rieng, hong 1 luot, het gio, bam dup, ten la, don sach")


def test_rao() -> None:
    """Rào quyền của agy: cấm mọi thứ cạnh đường đi tới thư mục, không cấm chính nó hay lối tắt trỏ về nó."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        g = Path(tmp).resolve()
        with patch.object(agy_cli.Path, "iterdir", side_effect=PermissionError("cấm")):
            try:
                agy_cli.fence(g)
                raise AssertionError("không liệt kê được thì phải báo lỗi, không được chạy với rào hở")
            except PermissionError:
                pass
        for ten in ("nghe", "xem"):
            (g / ten).mkdir()
        (g / "bimat.txt").write_text("x", encoding="utf-8")
        (g / "nghe" / "tieng.mp3").write_bytes(b"x")
        cam = agy_cli.fence(g / "nghe")["permissions"]["deny"]
        assert {"write_file(*)", "command(*)", "read_url(*)", "mcp(*)", f"read_file({(g / 'xem').as_posix()})", f"read_file({(g / 'bimat.txt').as_posix()})"} <= set(cam)
        duong = [Path(c[10:-1]) for c in cam if c.startswith("read_file(")]
        nha = g / "nghe"
        hai = agy_cli.fence(nha, g / "xem", g / "nghe" / "con", hide=[nha / "tieng.mp3"])["permissions"]["deny"]   # thêm chỗ được đọc + giấu 1 file bên trong
        assert f"read_file({(g / 'xem').as_posix()})" not in hai and {f"read_file({(g / 'bimat.txt').as_posix()})", f"read_file({(nha / 'tieng.mp3').as_posix()})"} <= set(hai)
        assert not [p for p in duong if p == nha or p in nha.parents or nha in p.parents], "không được tự cấm thư mục của mình"
        assert not [p for p in duong if agy_cli._leads_to(p, nha)]
        assert any(ROOT == p or p in ROOT.parents for p in duong), "phải cấm đọc repo (có file key)"
    print(f"[OK] rao quyen: {len(cam)} luat cam")


KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
function node(tag) {
  const h = {}; let chu = "";
  return { tag, kids: [], className: "", disabled: false, title: "", type: "",
    get textContent() { return chu + this.kids.map((k) => (typeof k === "string" ? k : k.textContent)).join(""); }, set textContent(v) { chu = String(v); this.kids = []; },
    set innerHTML(v) { throw new Error("cam innerHTML"); },
    append(...k) { this.kids.push(...k); }, replaceChildren(...k) { chu = ""; this.kids = k; }, prepend(...k) { this.kids.unshift(...k); }, addEventListener(t, f) { h[t] = f; }, fire(t) { return h[t]({}); } };
}
const els = {}, $ = (id) => (els[id] = els[id] || node(id));
const ctx = { document: { createElement: node }, console }; ctx.window = ctx; vm.createContext(ctx);
for (const f of JSON.parse(process.env.AVS_FILES)) vm.runInContext(fs.readFileSync(f, "utf8"), ctx, { filename: f });
const kq = {}, goi = [], nhay = [];
let tra = null, dau = "a", mo = "d1", cuoi = null;
const xong = [], bao = [];
ctx.MotionApi = { call: async (m, u, b) => { if (m === "GET") return cuoi(); goi.push([m, u, b]); return tra(); } };
const r = ctx.MotionReview.create($, { seek: (t) => nhay.push(t), mark: () => dau, script: () => "# Bài", isOpen: (id) => id === mo, done: (v) => xong.push(v.name), setStatus: (s) => bao.push(s) });
const nut = $("moReview"), o = $("moReviewOut");
const tim = (n, t) => (n.tag === t ? [n] : []).concat(...(n.kids || []).filter((k) => typeof k !== "string").map((k) => tim(k, t)));
(async () => {
  await nut.fire("click"); kq.chuaCo = goi.length;
  r.offer({ id: "d1", name: "a.mp4", ...r.now() });
  tra = () => ({ errors: {}, voice: { diffs: [{ sec: 31, want: "phẩy tám", got: "vịu", before: "hai mươi" }, { sec: 33, want: "tiêu trước", got: "", before: "" }, { sec: 40, want: "", got: "ờ", before: "" }] },
    view: { scores: { minh_hoa: 2, de_doc: 4 }, issues: [{ sec: 9, heavy: true, what: "<script>x</script>", fix: "sửa" }, { sec: null, heavy: false, what: "nhàm", fix: "" }] } });
  const p = nut.fire("click"); kq.khoa = nut.disabled; await p;
  kq.goi = goi[0].slice(0, 2).concat(goi[0][2].name, goi[0][2].script); kq.rules = goi[0][2].rules.includes("Biểu đồ cột");
  kq.chu = o.textContent; kq.the = tim(o, "script").length; kq.mo = nut.disabled;
  tim(o, "button").forEach((b) => b.fire("click")); kq.nhay = nhay;
  kq.chuaLech = !bao.some((s) => s.includes("lệch"));
  // Mục luật: bản chấm cũ không có thì không hiện; AI bỏ 1 câu thì chỉ hiện câu kia; chữ của AI không thành thẻ.
  const luat = (l) => { const h = el0(); h.append(...ctx.MotionReview.show({ errors: {}, voice: { diffs: [] }, view: { scores: {}, issues: [], ...(l === undefined ? {} : { luat: l }) } }, (t) => nhay2.push(t))); return h; };
  const nhay2 = [], el0 = () => node("div"), co = luat({ advice: [{ sec: 12, what: "<img src=x>Bạn phải vay" }, { sec: null, what: "b" }], still: [{ from: 20, to: 31.4 }] });
  tim(co, "button").forEach((b) => b.fire("click"));
  kq.luat = { cu: [undefined, null, {}, [], { advice: "x", still: 3 }].map((l) => luat(l).textContent.includes("Luật kiếm tiền")), co: co.textContent, img: tim(co, "img").length, nhay: nhay2,
    sach: luat({ advice: [], still: [] }).textContent, mot: luat({ still: [] }).textContent, trong_cu: kq.chu.includes("Luật kiếm tiền") };
  dau = "b"; tim(o, "button")[0].fire("click"); kq.lech = bao[bao.length - 1];   // thu lại giọng sau khi chấm: bấm giây phải báo
  tra = () => ({ errors: { view: "quá 120 giây" }, voice: { diffs: [] }, view: null });
  await nut.fire("click"); kq.hong1 = o.textContent;
  tra = () => { throw new Error("Đang chấm"); }; await nut.fire("click"); kq.loi = o.textContent; kq.moLai = nut.disabled;
  let tha; tra = () => new Promise((ok) => { tha = ok; });   // xuất video khác trong lúc chờ
  const cho = nut.fire("click"); r.offer({ id: "d2", name: "b.mp4", ...r.now() });
  await nut.fire("click"); kq.hai = o.textContent;
  r.offer({ id: "d2", name: "b.mp4", ...r.now() }); tha({ errors: {}, voice: { diffs: [] }, view: null }); await cho; kq.cu = [o.textContent, bao[bao.length - 1]];
  // Mở lại dự án: hiện video và lần chấm đã cất; sang dự án khác giữa chừng thì bỏ.
  cuoi = () => ({ video: { name: "a.mp4" }, changed: true, review: { errors: { view: "x" }, voice: { diffs: [] }, view: null } });
  await r.reopen("d1"); kq.moLaiDuAn = [xong.join(), o.textContent.includes("Không thấy chỗ nào"), o.textContent.includes("số giây có thể lệch"), nut.disabled];
  // Có kịch bản gốc cất lúc xuất: chấm đúng bản đó, và báo lệch theo dấu lúc xuất chứ không theo chữ đang mở.
  cuoi = () => ({ video: { name: "a.mp4" }, changed: false, source: { script: "# Gốc", mark: "cu" }, review: { errors: { view: "x" }, voice: { diffs: [] }, view: null } });
  await r.reopen("d1"); kq.lechGoc = o.textContent.includes("số giây có thể lệch"); tra = () => ({ errors: { view: "x" }, voice: { diffs: [] }, view: null });
  await nut.fire("click"); kq.guiGoc = goi[goi.length - 1][2].script;
  tra = () => new Promise((ok) => { tha = ok; }); const cho2 = nut.fire("click");   // xuất bản mới của cùng dự án trong lúc chờ
  r.offer({ id: "d1", name: "moi.mp4", ...r.now() }); tha({ errors: { view: "x" }, voice: { diffs: [] }, view: null }); await cho2; kq.truoc = [o.textContent.includes("của bản xuất trước"), nut.disabled];
  xong.length = 1;
  mo = "d9"; await r.reopen("d1"); mo = "d1"; cuoi = () => ({ video: null }); await r.reopen("d1"); cuoi = () => { throw new Error("mất mạng"); }; await r.reopen("d1").catch(() => { kq.vang = true; }); kq.xong = xong.length;
  console.log(JSON.stringify(kq));
})();
"""


def test_trang() -> None:
    js = _find_js_runtime()
    if not js:
        assert not os.environ.get("CI"), "CI phải có V8"
        print("[SKIP] khong co V8")
        return
    m = ROOT / "static" / "motion"
    files = [str(m / f) for f in ("mo_core.js", "mo_types.js", "mo_lib.js", "mo_types2.js", "mo_list.js", "mo_review.js")]
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "chay.js"
        f.write_text(KICH_BAN, encoding="utf-8")
        r = subprocess.run([js, str(f)], capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_FILES": json.dumps(files)}, timeout=60)
    assert r.returncode == 0, r.stderr[-1500:]
    k = json.loads(r.stdout.strip().splitlines()[-1])
    assert k["chuaCo"] == 0 and k["khoa"] is True and k["mo"] is False and k["moLai"] is False, k
    assert k["goi"] == ["POST", "/d1/review", "a.mp4", "# Bài"] and k["rules"], k
    for chu in ("sau «hai mươi»: phải là «phẩy tám», nghe thành «vịu»", "không nghe thấy «tiêu trước»", "thừa «ờ»", "Minh họa 2/5 · Dễ đọc 4/5", "<script>x</script> → sửa"):
        assert chu in k["chu"], (chu, k["chu"])
    assert k["the"] == 0 and k["nhay"][:4] == [31, 33, 40, 9], k
    luat = k["luat"]
    assert luat["cu"] == [False] * 5 and luat["trong_cu"] is False and luat["img"] == 0 and luat["nhay"] == [12, 20], luat
    assert "Nghe như chuyên gia khuyên: «<img src=x>Bạn phải vay»" in luat["co"] and "Hình đứng im 11 giây" in luat["co"] and "không nghe thấy" not in luat["co"], luat
    assert "không nghe thấy câu nào khuyên" in luat["sach"] and "không thấy đoạn nào" in luat["sach"] and "có thể sót" in luat["sach"], luat
    assert "không thấy đoạn nào" in luat["mot"] and "khuyên" not in luat["mot"], luat
    assert k["chuaLech"] and "có thể lệch" in k["lech"], k
    assert "số giây có thể lệch" in k["hong1"] and "Không thấy chỗ nào" in k["hong1"] and "quá 120 giây" in k["hong1"], k
    assert k["loi"] == "Lỗi: Đang chấm" and "video khác" in k["hai"] and k["cu"][0] == "" and "video trước" in k["cu"][1], k
    assert k["moLaiDuAn"] == ["a.mp4", True, True, False] and k["lechGoc"] and k["guiGoc"] == "# Gốc" and k["truoc"] == [True, False] and k["xong"] == 1 and "vang" not in k, k
    print("[OK] trang: khoa nut, hien loi, nhay giay, chu cua AI khong thanh the, xuat video khac thi bo ket qua cu")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test_so_loi()
    test_doc_json()
    test_duong_dan()
    test_rao()
    test_trang()
    print("ALL TESTS PASSED")
