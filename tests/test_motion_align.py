"""Test giọng tự đọc: chia nhịp bằng chỗ lặng, ghép giọng ↔ cảnh (V8) và API nhận bản thu (routes/motion_voice.py)."""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from fastapi import HTTPException  # noqa: E402

from routes import motion_store, motion_voice  # noqa: E402
from test_studio_e2e import _find_js_runtime, _make_synthetic_voice_wav  # noqa: E402

KICH_BAN = r"""
const fs = require("fs"), vm = require("vm");
const cfg = JSON.parse(process.env.AVS_CFG);
const ctx = { window: {} };
vm.createContext(ctx);
cfg.files.forEach((f) => vm.runInContext(fs.readFileSync(f, "utf8"), ctx));
const { MotionCore: M, MotionAlign: A } = ctx.window;
const SR = 48000, r = {};
const rng = M.makeRng("tieng");
// parts: số dương = giây có tiếng, số âm = giây lặng. nen: độ to tiếng nền.
function pcm(parts, nen, to) {
  const out = [];
  for (const p of parts) {
    const n = Math.round(Math.abs(p) * SR);
    for (let i = 0; i < n; i++) out.push((p > 0 ? (to || 0.3) * Math.sin(i * 0.02) * (0.7 + 0.3 * Math.sin(i / SR * 25)) : 0) + (rng() - 0.5) * (nen || 0.002));
  }
  return Float32Array.from(out);
}
// Đọc 1 bài: syl âm tiết/nhịp, rate âm tiết/giây (mỗi nhịp lệch ±lech), nghỉ gap giữa nhịp, dấu phẩy nghỉ 0,2 s giữa nhịp dài.
function doc(syl, rate, gap, lech, boGap) {
  const parts = [-0.8], moc = [];
  let t = 0.8;
  syl.forEach((s, i) => {
    const d = s / rate * (1 + (i % 2 ? 1 : -1) * lech);
    moc.push(t);
    if (s > 8) { parts.push(d * 0.4, -0.2, d * 0.6); t += d + 0.2; } else { parts.push(d); t += d; }
    if (i + 1 < syl.length && i !== boGap) { parts.push(-gap); t += gap; }
  });
  parts.push(-1);
  return { a: A.analyse(pcm(parts), SR), moc };
}
const lechMoc = (syl, ...o) => {
  const { a, moc } = doc(syl, ...o), g = A.alignBeats(syl, a);
  // Ranh giới đặt sớm hơn tiếng 0,15 s; nhịp đầu chừa 0,3 s.
  return { sai: moc.map((m, i) => Math.abs(g.starts[i] + (i ? 0.15 : 0.3) - m)).filter((d) => d > 0.1).length, weak: g.weak };
};
const nam = [6, 12, 4, 15, 7];
r.dung_toc_do = lechMoc(nam, 4, 0.45, 0);
r.doc_nhanh_30 = lechMoc(nam, 5.2, 0.45, 0.1);
r.doc_cham_30 = lechMoc(nam, 2.8, 0.45, 0.15);
r.nghi_rat_lau = lechMoc(nam, 4, 2.5, 0.1);
r.bai_dai = lechMoc(Array.from({ length: 60 }, (_, i) => 4 + (i * 7) % 13), 4.3, 0.4, 0.12);
const mat = lechMoc(nam, 4, 0.45, 0, 2);
r.mat_1_cho_lang = mat.weak;
r.khong_co_cho_lang = A.alignBeats([4, 4, 4], A.analyse(pcm([-0.5, 3, -0.5]), SR)).starts.map((x) => Math.round(x * 10) / 10);
r.mot_nhip = A.alignBeats([5], A.analyse(pcm([-0.5, 1, -0.3, 1, -0.5]), SR));
r.im_lang = [A.analyse(pcm([-2]), SR), A.analyse(new Float32Array(0), SR)];
const cach = A.analyse(pcm([-0.5, 0.03, -0.5, 1, -0.6, 0.02, -0.3]), SR);
r.bo_tieng_lach_cach = [Math.round(cach.start * 10) / 10, Math.round(cach.end * 10) / 10];
r.nen_on = [A.analyse(pcm([-1, 1, -0.5, 1, -1], 0.4), SR).noisy, A.analyse(pcm([-1, 1, -0.5, 1, -1]), SR).noisy];
const nho = A.analyse(pcm([-0.5, 1, -0.5], 0.0005, 0.03), SR), to = A.analyse(pcm([-0.5, 1, -0.5], 0.002, 0.6), SR);
r.bu_to_nho = Math.abs(nho.rms * A.speechGain(nho) - to.rms * A.speechGain(to)) < 0.01;

const S = (s) => M.parseScript(s).scenes;
const seg = (sc, take, x) => ({ take, in: 0, out: 3, gain: 1, key: A.sceneKey(sc), beats: sc.beats.map((_, i) => i), weak: [], ...x });
const goc = S("# Mở bài hôm nay\n> Một câu nói hay\n**Chốt lại nhé**");
const ds = goc.map((sc, i) => seg(sc, "t" + i));
const khop = (script, list) => A.matchSegments(S(script), list || ds).map((m) => (m ? m.seg.take + (m.stale ? "?" : "") : "-"));
r.khop = {
  y_nguyen: khop("# Mở bài hôm nay\n> Một câu nói hay\n**Chốt lại nhé**"),
  doi_cho: khop("**Chốt lại nhé**\n# Mở bài hôm nay\n> Một câu nói hay"),
  chen_canh: khop("# Mở bài hôm nay\n[số] 5 | mới thêm\n> Một câu nói hay\n**Chốt lại nhé**"),
  sua_dau_cau: khop("# Mở bài, hôm nay!\n> một câu nói hay.\n**Chốt lại nhé**"),
  sua_1_tu: khop("# Mở bài hôm nay\n> Một câu nói rất hay\n**Chốt lại nhé**"),
  viet_moi: khop("# Mở bài hôm nay\n> Hoàn toàn khác hẳn trước\n**Chốt lại nhé**"),
  doi_dau_am: khop("- Nhiệt độ -5°C", [seg(S("- Nhiệt độ 5°C")[0], "x")]),
  phay_dinh_chu: khop("- một, hai, ba. bốn 3,5", [seg(S("- một,hai,ba.bốn 3,5")[0], "x")]),
  doi_so_le: khop("- tăng 3,5 lần nhé", [seg(S("- tăng 35 lần nhé")[0], "x")]),
  chi_ky_hieu: khop("**→**\n# 🎉", [seg(S("**→**")[0], "x"), seg(S("# 🎉")[0], "y")]),
  trung_loi_thu_1: khop("**Làm ngay**\n> giữa\n**Làm ngay**", A.putSegments(S("**Làm ngay**\n> giữa\n**Làm ngay**"), [], 2, [seg(S("**Làm ngay**")[0], "x")])),
  trung_loi_thu_2: khop("**Làm ngay**\n**Làm ngay**", A.putSegments(S("**Làm ngay**\n**Làm ngay**"), [seg(S("**Làm ngay**")[0], "x"), seg(S("**Làm ngay**")[0], "y")], 1, [seg(S("**Làm ngay**")[0], "z")])),
  du_an_cu: khop("# Mở bài hôm nay", [{ take: "a", in: 0, out: 1, gain: 1, key: "", beats: [], weak: [] }]),
};
r.thu_lai = {
  giua: A.putSegments(goc, ds, 1, [seg(goc[1], "moi")]).map((s) => s.take),
  canh_dau: A.putSegments(goc, ds, 0, [seg(goc[0], "moi")]).map((s) => s.take),
  canh_cuoi: A.putSegments(goc, ds, 2, [seg(goc[2], "moi")]).map((s) => s.take),
  ca_bai: A.putSegments(goc, ds, 0, goc.map((c) => seg(c, "moi"))).map((s) => s.take),
  canh_da_doi_cho: A.putSegments([goc[1], goc[0]], [], 0, [seg(goc[0], "moi")]).map((s) => s.take),
  giu_doan_thua: A.putSegments([goc[0]], ds, 0, [seg(goc[0], "moi")]).map((s) => s.take),
};
const tm = A.voiceTiming(goc, [seg(goc[0], "a", { in: 1, out: 4 }), seg(goc[1], "a", { in: 4, out: 6 })], {});
r.gio = [tm.scenes.map((s) => s.start), tm.scenes[0].dur, tm.scenes.map((s) => !!s.voice), Math.abs(tm.total - 5 - tm.scenes[2].dur) < 0.01];
r.noi_lien = A.audioParts(tm);
r.khong_giong_nhu_uoc_tinh = JSON.stringify(A.voiceTiming(S(M.SAMPLE_SCRIPT), [], {}).scenes.map((s) => [s.start, s.dur, s.beats])) === JSON.stringify(M.estimateTiming(S(M.SAMPLE_SCRIPT)).scenes.map((s) => [s.start, s.dur, s.beats]));

const bai = S("# Mở bài hôm nay nhé\n- mèo con ngủ\n- chó con chạy ra sân\n> Kết thúc ở đây thôi");
const sylBai = bai.flatMap((c) => c.beats.map((b) => M.countSyllables(M.spokenText(b))));
const parts = [-1];
sylBai.forEach((s) => parts.push(s / 4, -0.5));
const cat = A.splitTake(pcm(parts), SR, bai, "t.wav");
r.cat = [cat.segments.length, cat.segments.map((s) => s.beats.length), cat.segments.every((s, i) => i === 0 || s.in === cat.segments[i - 1].out), cat.segments[0].beats[0], cat.warn, Math.abs(cat.rate - 4) < 0.8];
r.doc_thieu = A.splitTake(pcm([-0.5, 0.6, -0.5]), SR, S(M.SAMPLE_SCRIPT), "t.wav").warn.includes("thiếu");
try { A.splitTake(pcm([-2]), SR, bai, "t"); r.bao_im_lang = false; } catch (e) { r.bao_im_lang = e.message.includes("không nghe thấy"); }
const w = Buffer.from(A.encodeWav([Float32Array.from([0, 1, -1]), Float32Array.from([2])], SR));
r.wav = [w.length, w.toString("latin1", 0, 4), w.toString("latin1", 8, 16), w.readUInt32LE(24), w.readUInt16LE(22), w.readUInt32LE(40), [0, 1, 2, 3].map((i) => w.readInt16LE(44 + i * 2))];
const p2 = Date.now();
A.alignBeats(Array.from({ length: 200 }, (_, i) => 5 + i % 9), { start: 0.5, end: 700, pauses: Array.from({ length: 700 }, (_, i) => [1 + i * 0.99, 1.2 + i * 0.99]) });
r.giay = (Date.now() - p2) / 1000; r.nhanh = r.giay < 3;
fs.writeFileSync(cfg.wav, Buffer.from(A.encodeWav([pcm(parts)], SR)));
fs.writeFileSync(cfg.out, JSON.stringify(r));
"""

DUNG = {"sai": 0, "weak": []}
MONG_DOI: dict[str, Any] = {
    "dung_toc_do": DUNG, "doc_nhanh_30": DUNG, "doc_cham_30": DUNG, "nghi_rat_lau": DUNG, "bai_dai": DUNG,
    "mat_1_cho_lang": [2, 3],
    "khong_co_cho_lang": [0.2, 1.5, 2.5],
    "mot_nhip": {"starts": [0.2], "weak": []},
    "im_lang": [None, None],
    "bo_tieng_lach_cach": [1.0, 2.0],
    "nen_on": [True, False],
    "bu_to_nho": True,
    "khop": {"y_nguyen": ["t0", "t1", "t2"], "doi_cho": ["t2", "t0", "t1"], "chen_canh": ["t0", "-", "t1", "t2"],
             "sua_dau_cau": ["t0", "t1", "t2"], "sua_1_tu": ["t0", "t1?", "t2"], "viet_moi": ["t0", "-", "t2"], "du_an_cu": ["-"],
             "doi_dau_am": ["x?"], "phay_dinh_chu": ["x"], "doi_so_le": ["x?"], "chi_ky_hieu": ["x", "y"], "trung_loi_thu_1": ["x", "-", "x"], "trung_loi_thu_2": ["x", "z"]},
    "thu_lai": {"giua": ["t0", "moi", "t2"], "canh_dau": ["moi", "t1", "t2"], "canh_cuoi": ["t0", "t1", "moi"],
                "ca_bai": ["moi", "moi", "moi"], "canh_da_doi_cho": ["moi"], "giu_doan_thua": ["moi", "t1", "t2"]},
    "gio": [[0, 3, 5], 2.7, [True, True, False], True],
    "noi_lien": [{"take": "a", "in": 1, "out": 6, "gain": 1, "at": 0}],
    "khong_giong_nhu_uoc_tinh": True,
    "cat": [3, [1, 2, 1], True, 0, "", True],
    "doc_thieu": True, "bao_im_lang": True, "nhanh": True,
    "wav": [52, "RIFF", "WAVEfmt ", 48000, 1, 8, [0, 32767, -32767, 32767]],
}


def _tron(x: Any) -> Any:
    if isinstance(x, float):
        return round(x, 2)
    if isinstance(x, list):
        return [_tron(v) for v in x]
    return {k: _tron(v) for k, v in x.items()} if isinstance(x, dict) else x


def test_chia_nhip() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_align_"))
    try:
        js, out, wav = tmp / "run.js", tmp / "out.json", tmp / "a.wav"
        js.write_text(KICH_BAN, encoding="utf-8")
        cfg = {"files": [str(ROOT / "static" / "motion" / n) for n in ("mo_core.js", "mo_align.js")], "out": str(out), "wav": str(wav)}
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1", "AVS_CFG": json.dumps(cfg)}
        proc = subprocess.run([runtime, str(js)], env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay mo_align.js loi: {proc.stderr[-800:]}"
        got = json.loads(out.read_text(encoding="utf-8"))
        with wave.open(str(wav), "rb") as wf:
            assert (wf.getnchannels(), wf.getframerate(), wf.getsampwidth()) == (1, 48000, 2), "WAV phai doc duoc"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [f"{k}: {got.get(k)} != {want}" for k, want in MONG_DOI.items() if _tron(got.get(k)) != want]
    assert not bad, "mo_align.js sai:\n" + "\n".join(bad)
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", (ROOT / "static/motion/mo_align.js").read_text(encoding="utf-8"), flags=re.S)
    assert not re.search(r"Math\.random|Date\.now|new Date", code)
    print(f"[OK] {len(MONG_DOI)} ca chia nhip + ghep giong (bai 12 phut: {got['giay']:.1f} s)")


class _Req:
    def __init__(self, data: bytes, size: int = 65536) -> None:
        self.data, self.size = data, size

    async def stream(self) -> Any:
        for i in range(0, len(self.data), self.size):
            yield self.data[i:i + self.size]


def _gui(pid: str, data: bytes, ext: str = "wav") -> Any:
    try:
        return asyncio.run(motion_voice.add_take(pid, _Req(data), ext))  # type: ignore[arg-type]
    except HTTPException as exc:
        return exc.status_code


def test_nhan_ban_thu() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="avs_mo_take_"))
    try:
        with patch.object(motion_store, "MOTION_DIR", tmp / "motion"):
            pid = motion_store.create_project(motion_store.ProjectIn())["id"]
            takes = tmp / "motion" / pid / "takes"
            data = _make_synthetic_voice_wav(tmp / "a.wav", duration_sec=1.5)
            got = _gui(pid, data)
            name = got["take"]
            assert motion_voice.TAKE_RE.fullmatch(name) and abs(got["duration_sec"] - 1.5) < 0.05, got
            with wave.open(str(takes / name), "rb") as wf:
                assert (wf.getnchannels(), wf.getframerate()) == (1, 48000), "ban sach phai la 48 kHz mono"
            assert (takes / name.replace(".wav", ".goc.wav")).read_bytes() == data, "phai giu ban goc"
            assert Path(motion_voice.get_take(pid, name).path) == takes / name

            truoc = sorted(p.name for p in takes.iterdir())
            assert _gui(pid, b"") == 400 and _gui(pid, b"khong phai am thanh" * 50) == 400
            assert _gui(pid, data, "exe") == 400 and _gui(pid, data, "../x") == 400
            assert _gui("khong-co", data) == 404 and _gui("../x", data) == 400
            with patch.object(motion_voice, "MAX_TAKE_BYTES", 1000):
                assert _gui(pid, data) == 413
            with patch.object(motion_voice, "MAX_TAKE_SEC", 1):
                assert _gui(pid, data) == 400
                with patch.object(motion_voice.dsp, "probe_audio_info", return_value={"duration_sec": 0}):
                    assert _gui(pid, data) == 400, "file khong ghi do dai van phai bi chan khi qua dai"
            assert sorted(p.name for p in takes.iterdir()) == truoc, "ban thu hong khong duoc de rac"
            for bad in ("../project.json", "project.json", name.replace(".wav", ".goc.wav"), "..", name + "\n"):
                try:
                    motion_voice.get_take(pid, bad)
                except HTTPException as exc:
                    assert exc.status_code == 404
                else:
                    raise AssertionError(f"'{bad}' phai bi chan")

            # Dọn: lượt đang dùng giữ mãi, lượt thừa chỉ giữ 5 bản mới nhất.
            seg = {"take": name, "in": 0, "out": 1, "key": "a", "beats": [0, 0.5], "weak": [1]}
            saved = motion_store.save_project(pid, motion_store.ProjectIn.model_validate({"segments": [seg]}))
            assert saved["segments"] == [{**seg, "gain": 1.0}], saved["segments"]
            for i in range(8):
                for duoi in (".wav", ".goc.m4a"):
                    (takes / f"20300101-00000{i}-abcdef{duoi}").write_bytes(b"x")
            motion_voice._prune(pid)
            con = sorted(p.name for p in takes.glob("*.wav") if ".goc" not in p.name)
            assert con == [name] + [f"20300101-00000{i}-abcdef.wav" for i in range(3, 8)], con
            assert len(list(takes.glob("*.goc.m4a"))) == 5
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("[OK] nhan ban thu: lam sach, giu ban goc, chan file la, don luot thua")


if __name__ == "__main__":
    test_chia_nhip()
    test_nhan_ban_thu()
    print("ALL TESTS PASSED")
