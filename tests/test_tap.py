"""Test bộ làm tập video (scripts/tap/). Không mạng; phần cần Edge tự bỏ qua khi máy không có (CI)."""

from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from array import array
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "scripts" / "tap")]

import chung  # noqa: E402
import dong  # noqa: E402
import tieng  # noqa: E402
import xuat  # noqa: E402
from edge_cdp import tim_edge  # noqa: E402
from test_studio_e2e import _find_js_runtime  # noqa: E402

HZ = tieng.HZ
LOI = [["K1", "Bạn vẫy nhầm người."], ["K2", "Con vịt cũng quê, thật đấy."]]
CANH = """const CANH = {
  K1(t, u) { pho(t); nguoi({ ...BAN, x: 540, y: 1300, tay: ["vay", "gai"], mat: "to", mieng: "run", ho: 1 }, t); chuVien("QUÊ", 540, 400, 120, "#fff"); },
  K2(t, u) { san(t); vanPhong(t); phongNgu(t); giuong(500, 1300, 1, t, { chum: u }); vit(500, 900, 1, t, 1); bong(300, 500, 300, 200, 1, 500, 800, () => chu("?", 0, 0, 90)); thoai(700, 500, 300, 160, 1, "Ủa|gì"); if (t > Wd("K2", "thật đấy")) cam(540, 840, 1.2, () => nguoi({ ...ONGVIT, x: 540, y: 1300 }, t)); },
};"""


def _loi(ham: Any, *a: Any) -> str:
    try:
        ham(*a)
    except chung.Loi as exc:
        return str(exc)
    raise AssertionError("phải báo lỗi")


def _keu(giay: float, to: int = 8000) -> list[int]:
    return [round(to * math.sin(i * .06)) for i in range(int(giay * HZ))]


def _clip() -> dict[str, Any]:
    """2 nhịp, mỗi nhịp 2 giây; trong nhịp: lặng 0,3 · các chữ 0,3 giây cách nhau 0,1 lặng."""
    pcm, nhip = array("h"), []
    for _, loi in LOI:
        dau, chu = len(pcm) / HZ, []
        pcm.extend([0] * int(.3 * HZ))
        for w in loi.split():
            chu.append([w, len(pcm) / HZ])
            pcm.extend(_keu(.2))
            pcm.extend([0] * int(.1 * HZ))
        pcm.extend([0] * int(.3 * HZ))
        nhip.append({"tu": dau, "dai": len(pcm) / HZ - dau, "chu": chu, "co": True, "cu": False})
    return {"pcm": pcm, "nhip": nhip}


def test_kiem_tap() -> None:
    d = chung.kiem_tap({"ten": "Vay-nham", "loi": LOI})
    assert d["nghi_thuong"] == .28 and d["tieng_dong"] == [] and d["loi"] == LOI
    assert "mục lạ" in _loi(chung.kiem_tap, {"ten": "a", "loi": LOI, "nghỉ": {}})
    assert "ten" in _loi(chung.kiem_tap, {"ten": "../a", "loi": LOI})
    assert "trùng" in _loi(chung.kiem_tap, {"ten": "a", "loi": [LOI[0], LOI[0]]})
    assert "K9" in _loi(chung.kiem_tap, {"ten": "a", "loi": LOI, "nghi": {"K9": 1}})
    for loi in (None, [], [["K1"]], [["K1", " "]], "x"):
        assert "loi" in _loi(chung.kiem_tap, {"ten": "a", "loi": loi})
    assert d["video_dai"] is False and "video_dai" in _loi(chung.kiem_tap, {"ten": "a", "loi": LOI, "video_dai": "co"})
    for ten in ("../motion", "khong-co", "", "A b"):
        assert "không thấy tập" in _loi(chung.thu_muc, ten)


def test_cat_va_ghep() -> None:
    x = _clip()
    clip = tieng.cat_cau(x["pcm"], x["nhip"], ["K1", "K2"])
    d = chung.kiem_tap({"ten": "a", "loi": LOI, "nghi": {"K1": 1.0}, "cuoi": 1})
    giong, du = tieng.ghep(clip, d)
    a, b = du["cau"]
    assert a["tu"] == .25 and abs(b["tu"] - a["den"] - 1) < .002 and abs(du["dai"] - b["den"] - 1.28) < .002, du  # nghỉ .28 + đuôi 1 giây
    # chữ đầu nằm đúng 0,05 giây sau mép cắt, và đúng chỗ có tiếng trong bản ghép
    assert abs(a["chu"][0][1] - a["tu"] - .05) < .011, a
    t = int((b["chu"][2][1] + .05) * HZ)
    assert max(map(abs, giong[t:t + 200])) > 5000 and max(map(abs, giong[int((a["den"] + .3) * HZ):int((a["den"] + .6) * HZ)])) == 0
    # đảo thứ tự lời thì đảo tiếng; thiếu câu, lệch lời, lệch số nhịp thì dừng
    assert [c["k"] for c in tieng.ghep(clip, {**d, "loi": LOI[::-1]})[1]["cau"]] == ["K2", "K1"]
    assert "chưa có" in _loi(tieng.ghep, {"K1": clip["K1"]}, d)
    assert "khác lời" in _loi(tieng.ghep, clip, {**d, "loi": [["K1", "Bạn vẫy đúng người."]]})
    assert "2 nhịp" in _loi(tieng.cat_cau, x["pcm"], x["nhip"], ["K1"])
    assert list(tieng.cat_cau(x["pcm"], x["nhip"], [None, "K2"])) == ["K2"]
    for sua, cau in (({"co": False}, "chưa có giọng"), ({"cu": True}, "sửa lời")):
        assert cau in _loi(tieng.cat_cau, x["pcm"], [{**x["nhip"][0], **sua}, x["nhip"][1]], ["K1", "K2"])
    assert "chưa có giọng" in _loi(tieng.cat_cau, array("h", [0] * len(x["pcm"])), x["nhip"], ["K1", "K2"])


def test_the_doc_khong_len_phu_de() -> None:
    chu = [[c, i] for i, c in enumerate("Thấy <short pause> rồi hả? <laugh> Mắt <breath>, tinh – thật.".split())]
    assert tieng.bo_the(chu) == [["Thấy", 0], ["rồi", 3], ["hả?", 4], ["Mắt", 6], ["tinh", 8], ["–", 9], ["thật.", 10]], tieng.bo_the(chu)
    x = _clip()
    x["nhip"][0]["chu"].insert(1, ["<laugh>", .6])
    clip = tieng.cat_cau(x["pcm"], x["nhip"], ["K1", "K2"])
    for loi in ("Bạn vẫy nhầm người.", "Bạn <laugh> vẫy nhầm người."):
        assert tieng.ghep(clip, chung.kiem_tap({"ten": "a", "loi": [["K1", loi]]}))[1]["cau"][0]["loi"] == "Bạn vẫy nhầm người."


def test_sua_loi_ma_chua_ghep_lai() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        noi = Path(tmp)
        assert "chưa ghép tiếng" in _loi(chung.doc_cau, noi)
        (noi / "tap.json").write_text('{"ten": "a"}', encoding="utf-8")
        (noi / "cau.json").write_text(json.dumps({"goc": chung.dau_tap(noi), "dai": 1, "cau": []}), encoding="utf-8")
        assert chung.doc_cau(noi)["dai"] == 1
        (noi / "tap.json").write_text('{"ten": "b"}', encoding="utf-8")
        assert "chạy lại" in _loi(chung.doc_cau, noi)
        cu = chung.dau_tap(noi)
        (noi / "du_an.txt").write_text("abc", encoding="utf-8")
        assert chung.dau_tap(noi) != cu, "giọng lấy theo du_an.txt thì đổi dự án phải ghép lại"
        (noi / "tap.json").write_text('{"giong": [{}]}', encoding="utf-8")
        assert chung.dau_tap(noi) == hashlib.sha256(b'{"giong": [{}]}').hexdigest()[:16], "tập tự ghi giọng giữ dấu như cũ"


def test_so_tieng() -> None:
    for chu, n in (("Bạn vẫy nhầm người.", 4), ("nợ 1.500.000 đồng", 7), ("a – b … c", 3), ("Năm 2024", 5), ("«Ê.»", 1)):
        assert chung.so_tieng(chu) == n, (chu, chung.so_tieng(chu))


def test_bo_cum_va_chinh_to() -> None:
    x = _clip()
    clip = tieng.cat_cau(x["pcm"], x["nhip"], ["K1", "K2"])
    pcm, chu = tieng.bo_cum(clip["K2"], "cũng quê")
    assert [c for c, _ in chu] == ["Con", "vịt", "thật", "đấy."] and abs((len(clip["K2"][0]) - len(pcm)) / HZ - .6) < .05
    t = int((chu[2][1] + .05) * HZ)
    assert max(map(abs, pcm[t:t + 200])) > 5000, "giờ của chữ sau chỗ cắt phải khớp tiếng"
    for cum in ("Con vịt", "thật đấy", "không có"):
        assert "giữa câu" in _loi(tieng.bo_cum, clip["K2"], cum), cum
    nho = {"K1": (array("h", [v // 2 for v in clip["K1"][0]]), clip["K1"][1])}
    to = tieng.do_to(tieng.chinh_to(nho, tieng.do_to(clip["K1"][0]))["K1"][0])
    assert abs(to / tieng.do_to(clip["K1"][0]) - 1) < .03, to
    assert max(map(abs, tieng.chinh_to(clip, 1e9)["K1"][0])) <= 32000, "không được vỡ tiếng"


def test_doi_vai() -> None:
    x = _clip()
    clip = tieng.cat_cau(x["pcm"], x["nhip"], ["K1", "K2"])
    assert tieng.doi_vai(clip["K1"]) is clip["K1"], "không khai vai thì giữ nguyên từng mẫu"
    pcm, chu = tieng.doi_vai(clip["K2"], cao=5, nhanh=1.25)
    assert abs(len(pcm) * 1.25 - len(clip["K2"][0])) < 3 and [c for c, _ in chu] == [c for c, _ in clip["K2"][1]]
    for (c, t), sau in zip(chu, [*(t for _, t in chu[1:]), None]):  # tiếng .16 giây rồi lặng .08 giây, đúng theo giờ mới
        giua, lang = int((t + .08) * HZ), int((t + .20) * HZ)
        assert max(map(abs, pcm[giua:giua + 400])) > 3000, f"«{c}» phải có tiếng ở giờ mới"
        assert sau is None or max(map(abs, pcm[lang - 100:lang + 100])) < 2500, f"sau «{c}» phải lặng"
    qua = lambda p, a: sum((p[i] < 0) != (p[i + 1] < 0) for i in range(a, a + int(.1 * HZ)))  # noqa: E731
    tang = qua(pcm, int((chu[1][1] + .03) * HZ)) / qua(clip["K2"][0], int((clip["K2"][1][1][1] + .05) * HZ))
    assert abs(tang - 2 ** (5 / 12)) < .12, f"cao thêm 5 nửa cung phải là 1,33 lần, đo {tang:.2f}"
    d = {"ten": "a", "loi": LOI, "vai": {"cuc-lo": {"cau": ["K2"], "cao": 5, "nhanh": 1.25}}}
    a, b = tieng.ghep(clip, chung.kiem_tap(d))[1]["cau"]
    assert "vai" not in a and b["vai"] == "cuc-lo"
    for vai in ([], {"x": {}}, {"x": {"cau": ["K9"]}}, {"x": {"cau": ["K1"], "cao": 20}}, {"x": {"cau": ["K1"], "nhanh": 0}}, {"x": {"cau": ["K1"], "la": 1}}, {"x": {"cau": ["K1", "K1"]}}, {"x": {"cau": ["K1"]}, "y": {"cau": ["K1"]}}):
        assert "vai" in _loi(chung.kiem_tap, {**d, "vai": vai}), vai


def test_kiem_toi_da_va_luot() -> None:
    d = {"ten": "a", "loi": LOI}
    assert chung.kiem_tap(d)["toi_da"] is None and chung.kiem_tap(d)["luot"] == []
    assert all(chung.kiem_tap({**d, "toi_da": x})["toi_da"] == x for x in (2, 3.6, 6))
    for x in (True, "3.6", 1.9, 6.1, [3]):
        assert "toi_da" in _loi(chung.kiem_tap, {**d, "toi_da": x}), x
    assert [x["kieu"] for x in chung.kiem_tap({**d, "luot": [{"cau": ["K1"]}, {"cau": ["K2"], "kieu": "hai"}]})["luot"]] == ["nen", "hai"]
    for luot, can in (([{"cau": ["K1"]}], "thiếu câu K2"), ([{"cau": ["K1", "K2", "K9"]}], "thừa câu K9"), ([{"cau": ["K1", "K2"]}, {"cau": ["K2"]}], "thừa câu K2"),
                      ([{"cau": ["K2", "K1"]}], "sai thứ tự: gặp K2"), ([{"cau": ["K1", "K2"], "kieu": "gào"}], "kieu lạ"), ([{"cau": ["K1", "K2"], "kieu": ["hai"]}], "kieu lạ"),
                      ([{"cau": ["K1", "K2"]}, {"cau": []}], "ít nhất 1"), ([{"cau": ["K1", "K2"], "la": 1}], "phải là"), ("K1", "phải là"), (None, "phải là")):
        loi = _loi(chung.kiem_tap, {**d, "luot": luot})
        assert "luot" in loi and can in loi, (luot, loi)


def test_du_an_tu_dien_giong() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        noi = Path(tmp)
        (noi / "tap.json").write_text(json.dumps({"ten": "a", "loi": LOI}), encoding="utf-8")
        assert chung.doc_tap_tai(noi)["giong"] == []
        (noi / "du_an.txt").write_text("abc123\r\n", encoding="utf-8-sig")
        assert chung.doc_tap_tai(noi)["giong"] == [{"du_an": "abc123", "cau": ["K1", "K2"]}]
        co = [{"du_an": "khac", "cau": ["K1", "K2"]}]
        (noi / "tap.json").write_text(json.dumps({"ten": "a", "loi": LOI, "giong": co}), encoding="utf-8")
        assert chung.doc_tap_tai(noi)["giong"] == co, "đã ghi giong thì không đụng"


def test_ham_voi() -> None:
    x = _clip()  # K1: 4 tiếng, K2: 6 tiếng, mỗi câu dài chừng 1,6–2 giây
    goc = tieng.cat_cau(x["pcm"], x["nhip"], ["K1", "K2"])
    goc["K1"] = (goc["K1"][0], goc["K1"][1][:2])  # bớt mốc chữ để K1 thành câu chậm
    v = {k: len(chu) / (len(p) / HZ) for k, (p, chu) in goc.items()}
    d = chung.kiem_tap({"ten": "a", "loi": LOI})
    ra, ham = tieng.ham_voi(goc, d)
    assert ham == {} and all(ra[k] is goc[k] for k in goc), "không khai toi_da thì không đổi gì"
    muc = round(v["K2"] * .9, 3)
    assert v["K1"] < muc, v
    ra, ham = tieng.ham_voi(goc, {**d, "toi_da": muc})
    assert list(ham) == ["K2"] and abs(ham["K2"] - muc / v["K2"]) < 1e-9 and ra["K1"] is goc["K1"], (ham, v)
    assert abs(len(ra["K2"][0]) - len(goc["K2"][0]) / ham["K2"]) <= 1
    assert all(abs(sau[1] - truoc[1] / ham["K2"]) < 1e-9 for truoc, sau in zip(goc["K2"][1], ra["K2"][1])), "mốc chữ phải co theo tiếng"
    assert tieng.ham_voi(goc, {**d, "toi_da": 2})[1]["K2"] == tieng.HAM_TOI_DA == .84
    nv = {**d, "toi_da": 2, "vai": {"cuc-lo": {"cau": ["K2"], "cao": 5}}}
    ra, ham = tieng.ham_voi(goc, nv)
    assert "K2" not in ham and ra["K2"] is goc["K2"], "nhân vật không bị hãm"
    assert "K2" in tieng.ham_voi(goc, {**nv, "vai": {"chot": {"cau": ["K2"], "cao": -1.2}}})[1], "vai chỉnh nhẹ vẫn là người kể"
    cham = lambda nhanh: tieng.ham_voi(goc, {**nv, "vai": {"chot": {"cau": ["K2"], "nhanh": nhanh}}})[1]  # noqa: E731
    assert "K2" not in cham(.82) and abs(cham(.9)["K2"] * .9 - tieng.HAM_TOI_DA) < 1e-9, "vai đã chỉnh chậm: hai lần hãm cộng lại không quá mức"


def test_tieng_dong() -> None:
    x = _clip()
    giong, du = tieng.ghep(tieng.cat_cau(x["pcm"], x["nhip"], ["K1", "K2"]), chung.kiem_tap({"ten": "a", "loi": LOI}))
    c = {q["k"]: q for q in du["cau"]}
    ds = dong.su_kien([{"cau": "K1", "am": "bop", "to": .3}, {"cau": "K2", "tai": "THẬT đấy", "them": -.1, "am": "vut", "to": .2},
                       {"cau": "K1", "tai": "$", "them": .1, "lap": 3, "cach": .4, "am": "tich", "to": .5}, {"giay": 999, "am": "bop", "to": 1}], du)
    assert [round(t, 3) for t, _, _ in ds] == [round(v, 3) for v in (c["K1"]["tu"], c["K2"]["chu"][4][1] - .1, *(c["K1"]["den"] + .1 + i * .4 for i in range(3)))], ds
    ra = dong.tron(giong, HZ, [(.02, "ting", .5)])
    assert len(ra) == len(giong) and ra[:900] == giong[:900] and ra[1000:5000] != giong[1000:5000] and ra[-200:] == giong[-200:]
    assert "không thấy" in _loi(dong.su_kien, [{"cau": "K1", "tai": "con mèo", "am": "bop", "to": 1}], du)
    assert "không có" in _loi(dong.su_kien, [{"cau": "K9", "am": "bop", "to": 1}], du)
    assert "không có tiếng động" in _loi(dong.tron, giong, HZ, [(0, "bùm", 1)])
    assert all(any(v) for v in dong.tao(8000).values())


def test_srt() -> None:
    from routes import review_text
    s = xuat.lam_srt({"cau": [{"tu": .25, "den": 59.9996, "loi": "Một."}, {"tu": 3661.5, "den": 3662, "loi": "Hai."}]})
    assert "00:00:00,250 --> 00:01:00,000" in s and "01:01:01,500" in s, s
    assert [c[2] for c in review_text.parse_srt(s)] == ["Một.", "Hai."]


def _du() -> dict[str, Any]:
    x = _clip()
    return tieng.ghep(tieng.cat_cau(x["pcm"], x["nhip"], ["K1", "K2"]), chung.kiem_tap({"ten": "a", "loi": LOI}))[1]


def test_ve_trong_v8() -> None:
    """Chạy thật bộ vẽ + trang + 1 tập tí hon với canvas giả: bắt lỗi cú pháp, tên sai mà không cần trình duyệt."""
    js = _find_js_runtime()
    if not js:
        print("BO QUA: máy không có V8")
        return
    html = (chung.DAY / "video.html").read_text(encoding="utf-8")
    trang = html[html.rindex("<script>") + 8:html.rindex("</script>")]
    gia = """const so = [], g2 = new Proxy({}, { get: (o, k) => k in o ? o[k] : k === "measureText" ? (s) => ({ width: s.length * 30 }) : k === "getTransform" ? () => ({ a: 1, b: 0, c: 0, d: 1, e: 0, f: 0 })
      : (...a) => { if (k === "fillText") so.push(a[0]); a.forEach((v) => { if (typeof v === "number" && !Number.isFinite(v)) throw new Error(k + " nhận số hỏng"); }); }, set: (o, k, v) => { o[k] = v; return true; } });
    globalThis.OffscreenCanvas = class { getContext() { return g2; } }; globalThis.window = globalThis;
    globalThis.document = { getElementById: () => ({ getContext: () => g2 }), fonts: { load: async () => [1] } };"""
    chay = """datMoc(DU0); for (let t = 0; t < DU0.dai; t += .05) render(t);
    if (!so.includes("QUÊ") || !so.includes("Bạn") || !so.includes("đấy.")) throw new Error("thiếu chữ: " + [...new Set(so)]);
    let sai = ""; try { datMoc({ ...DU0, cau: [{ ...DU0.cau[0], k: "K7" }] }); } catch (e) { sai = e.message; } if (!sai.includes("K7")) throw new Error("câu chưa vẽ phải báo");
    require("fs").writeFileSync(RA, "VE_OK");"""
    with tempfile.TemporaryDirectory() as tmp:
        f, ra = Path(tmp) / "thu.js", Path(tmp) / "ra.txt"
        f.write_text("\n".join([gia, (chung.DAY / "ve.js").read_text(encoding="utf-8"), trang, CANH, f"const DU0 = {json.dumps(_du())}, RA = {json.dumps(str(ra))};", chay]), encoding="utf-8")
        p = subprocess.run([js, str(f)], env={**os.environ, "ELECTRON_RUN_AS_NODE": "1"}, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=False)
        assert ra.is_file(), (p.stdout + p.stderr)[-1500:].encode("ascii", "replace").decode()


def test_ve_trong_edge() -> None:
    """Phông chữ của app nạp được và khung hình có nội dung thật."""
    if not tim_edge():
        print("BO QUA: máy không có Edge")
        return
    with tempfile.TemporaryDirectory() as tmp:
        noi = Path(tmp)
        (noi / "canh.js").write_text(CANH, encoding="utf-8")
        with chung.mo_trang(noi, _du()) as e:
            mau = e.js("render(1); new Set(new Uint32Array(ctx.getImageData(0, 0, 1080, 1920).data.buffer)).size")
            assert mau > 50, mau
            # cảnh để hở nền: khung trước không được hằn lại
            assert e.js("CANH.K1 = (t) => { if (t < 1) o(0, 0, 1080, 1920, 0, '#f00'); }; render(.5); render(1.1); [...ctx.getImageData(5, 5, 1, 1).data].join()") == "0,0,0,255"
        (noi / "canh.js").write_text("const CANH = {};", encoding="utf-8")
        assert "chưa vẽ câu K1" in _loi(chung.mo_trang, noi, _du())


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
