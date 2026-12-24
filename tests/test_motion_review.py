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
    thua = review_text.compare(cues, "\n".join(DUNG) + " Cảm ơn nhé")
    assert [d["want"] for d in thua] == [""] and thua[0]["got"] == "cảm ơn nhé", thua
    # Sai số thật thì không được gộp mất: 20 khác 2, 12 khác 20.
    for noi, nghe in (("có 20 người", "có hai người"), ("có 12 người", "có hai mươi người"), ("có 25 người", "có hai mươi người")):
        assert review_text.compare([(0, 1, noi)], nghe), noi
    for noi, nghe in (("hoà thuận, kỹ lưỡng", "hòa thuận kĩ lưỡng"), ("24 người", "hai mươi tư người"), ("<breath> Chào bạn", "chào bạn"), ("21 con", "hai mốt con")):
        assert review_text.compare([(0, 1, noi)], nghe) == [], noi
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
    for rong in ({}, {"hinh": [], "loi": {}}, {"loi": [{}]}):
        try:
            review_text.clean_view(rong, 40)
        except ValueError:
            continue
        raise AssertionError(f"phải báo lỗi: {rong}")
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


KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
function node(tag) {
  const h = {}; let chu = "";
  return { tag, kids: [], className: "", disabled: false, title: "", type: "",
    get textContent() { return chu + this.kids.map((k) => (typeof k === "string" ? k : k.textContent)).join(""); }, set textContent(v) { chu = String(v); this.kids = []; },
    set innerHTML(v) { throw new Error("cam innerHTML"); },
    append(...k) { this.kids.push(...k); }, replaceChildren(...k) { chu = ""; this.kids = k; }, addEventListener(t, f) { h[t] = f; }, fire(t) { return h[t]({}); } };
}
const els = {}, $ = (id) => (els[id] = els[id] || node(id));
const ctx = { document: { createElement: node }, console }; ctx.window = ctx; vm.createContext(ctx);
for (const f of JSON.parse(process.env.AVS_FILES)) vm.runInContext(fs.readFileSync(f, "utf8"), ctx, { filename: f });
const kq = {}, goi = [], nhay = [];
let tra = null, doi = false;
ctx.MotionApi = { call: async (m, u, b) => { goi.push([m, u, b]); return tra(); } };
const r = ctx.MotionReview.create($, { seek: (t, id) => nhay.push([t, id]), changed: () => doi });
const nut = $("moReview"), o = $("moReviewOut");
const tim = (n, t) => (n.tag === t ? [n] : []).concat(...(n.kids || []).filter((k) => typeof k !== "string").map((k) => tim(k, t)));
(async () => {
  await nut.fire("click"); kq.chuaCo = goi.length;
  r.offer({ id: "d1", name: "a.mp4", script: "# Bài" });
  tra = () => ({ errors: {}, voice: { diffs: [{ sec: 31, want: "phẩy tám", got: "vịu", before: "hai mươi" }, { sec: 33, want: "tiêu trước", got: "", before: "" }, { sec: 40, want: "", got: "ờ", before: "" }] },
    view: { scores: { minh_hoa: 2, de_doc: 4 }, issues: [{ sec: 9, heavy: true, what: "<script>x</script>", fix: "sửa" }, { sec: null, heavy: false, what: "nhàm", fix: "" }] } });
  const p = nut.fire("click"); kq.khoa = nut.disabled; await p;
  kq.goi = goi[0].slice(0, 2).concat(goi[0][2].name, goi[0][2].script); kq.rules = goi[0][2].rules.includes("Biểu đồ cột");
  kq.chu = o.textContent; kq.the = tim(o, "script").length; kq.mo = nut.disabled;
  tim(o, "button").forEach((b) => b.fire("click")); kq.nhay = nhay;
  doi = true; tra = () => ({ errors: { view: "quá 120 giây" }, voice: { diffs: [] }, view: null });
  await nut.fire("click"); kq.hong1 = o.textContent;
  tra = () => { throw new Error("Đang chấm"); }; await nut.fire("click"); kq.loi = o.textContent; kq.moLai = nut.disabled;
  let tha; tra = () => new Promise((ok) => { tha = ok; });   // xuất video khác trong lúc chờ
  const cho = nut.fire("click"); r.offer({ id: "d2", name: "b.mp4", script: "" }); tha({ errors: {}, voice: { diffs: [] }, view: null }); await cho; kq.cu = o.textContent;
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
    assert k["the"] == 0 and k["nhay"] == [[31, "d1"], [33, "d1"], [40, "d1"], [9, "d1"]], k
    assert "số giây có thể lệch" in k["hong1"] and "Không thấy chỗ nào" in k["hong1"] and "quá 120 giây" in k["hong1"], k
    assert k["loi"] == "Lỗi: Đang chấm" and k["cu"] == "", k
    print("[OK] trang: khoa nut, hien loi, nhay giay, chu cua AI khong thanh the, xuat video khac thi bo ket qua cu")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test_so_loi()
    test_doc_json()
    test_duong_dan()
    test_trang()
    print("ALL TESTS PASSED")
