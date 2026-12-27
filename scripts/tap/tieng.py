"""Ghép tiếng 1 tập: cắt giọng đã đọc theo câu, đặt quãng nghỉ có chủ ý, trộn tiếng động và nhạc. Không gọi Google, không tốn tiền.

  tieng.py <tên tập>   → giong.wav (chỉ giọng) + tron.wav (giọng + tiếng động + nhạc) + cau.json (giây từng câu, từng chữ)
  tap.json có «toi_da» thì câu người kể đọc vội được tự hãm lại (không bao giờ tăng tốc).
"""

from __future__ import annotations

import base64
import json
import subprocess
import sys
import tempfile
import wave
from array import array
from pathlib import Path
from typing import Any

import dong
import nhac
from chung import ROOT, Loi, chay, dau_file, dau_giong, dau_tap, doc_tap, nhan_vat, toc_do

import dsp
import vi_text
from edge_cdp import Edge
from routes import motion_export as mx
from routes import motion_store

HZ = mx.TAKE_RATE
HAM_TOI_DA = .84  # hãm nhiều nhất còn ngần này lần tốc độ: chậm hơn nữa giọng bị kéo, nghe giả
Clip = tuple[Any, list[list[Any]]]  # (pcm 16 bit đã gọt lặng 2 đầu, [[chữ, giây tính từ đầu đoạn]])

# Giờ từng nhịp, từng chữ của dự án: đúng hàm của trang phòng video.
DOC_DU_AN = """(() => {
  const p = %s, info = window.NGHE, timing = MotionAlign.voiceTiming(p.scenes, p.segments), nghe = (t) => info[t] || null, nhip = [];
  p.scenes.forEach((sc, i) => sc.beats.forEach((b, j) => {
    const tm = timing.scenes[i], v = tm.voice, { start, dur } = tm.beats[j], { words, at } = MotionSubs.beatWords(b, tm, j, nghe);
    nhip.push({ tu: start, dai: dur, chu: words.map((w, k) => [w, start + at[k][0]]), co: !!v, cu: !!(v && v.stale), ngo: !!(v && v.weak.includes(j)) });
  }));
  return JSON.stringify({ giay: timing.total, parts: MotionAlign.audioParts(timing), nhip });
})()"""


def doc_wav(path: Path) -> array[int]:
    with wave.open(str(path), "rb") as wf:
        if (wf.getnchannels(), wf.getsampwidth(), wf.getframerate()) != (1, 2, HZ):
            raise Loi(f"{path.name} phải là WAV 1 kênh, 16 bit, {HZ} Hz")
        return array("h", wf.readframes(wf.getnframes()))


def ghi_wav(path: Path, pcm: array[int]) -> None:
    with wave.open(str(path), "wb") as wf:
        wf.setparams((1, 2, HZ, 0, "NONE", ""))
        wf.writeframes(pcm.tobytes())


def doc_du_an(ma: str, tam: Path) -> tuple[array[int], list[dict[str, Any]]]:
    """Dự án phòng video đã đọc giọng → (tiếng cả bài, giờ từng nhịp). Chỉ đọc, không ghi gì vào dự án."""
    p = motion_store.load_project(ma)
    with Edge("about:blank") as e:
        for f in ("mo_core.js", "mo_subs.js", "mo_align.js"):
            e.js((ROOT / "static/motion" / f).read_text(encoding="utf-8") + "\n;0")
        e.js("window.NGHE = {}")
        for take in sorted({s["take"] for s in p["segments"]}):
            path = mx._takes_dir(ma) / take
            if not mx.TAKE_RE.fullmatch(take) or not path.is_file():
                raise Loi(f"dự án thiếu bản thu {take}")
            raw = base64.b64encode(doc_wav(path).tobytes()).decode()
            e.js(f"NGHE[{json.dumps(take)}] = MotionAlign.analyse(Float32Array.from(new Int16Array(Uint8Array.from(atob('{raw}'), (c) => c.charCodeAt(0)).buffer), (x) => x / 32768), {HZ}); 0")
        d = json.loads(e.js(DOC_DU_AN % json.dumps({"scenes": p["scenes"], "segments": p["segments"]})))
    goc = tam / f"{ma}.wav"
    mx._voice_track(ma, [mx.Part.model_validate(x) for x in d["parts"]], d["giay"], goc)
    return doc_wav(goc), d["nhip"]


# ---------- phần tính (hàm thuần) ----------
def bo_the(chu: list[list[Any]]) -> list[list[Any]]:
    """Bỏ thẻ đọc («<laugh>», «<short pause>» nằm ở 2 chữ) để không hiện lên phụ đề."""
    ra, bai = [], " ".join(c for c, _ in chu)
    the, i = [m.span() for m in vi_text.INLINE_TAG_PATTERN.finditer(bai)], 0
    for c, t in chu:
        con = "".join(ch for n, ch in enumerate(c, i) if not any(a <= n < b for a, b in the))
        if any(x.isalnum() for x in con) or con == c:
            ra.append([con, t])
        i += len(c) + 1
    return ra


def cat_cau(pcm: array[int], nhip: list[dict[str, Any]], khoa: list[str | None]) -> dict[str, Clip]:
    """Cắt từng nhịp, gọt lặng 2 đầu (chừa 0,05 giây trước, 0,12 giây sau)."""
    if len(nhip) != len(khoa):
        raise Loi(f"dự án có {len(nhip)} nhịp mà tap.json ghi {len(khoa)} câu")
    b, ra = int(HZ * .01), {}
    for k, n in zip(khoa, nhip):
        if k is None:
            continue
        s, e = int(n["tu"] * HZ), int((n["tu"] + n["dai"]) * HZ)
        muc = [max((abs(x) for x in pcm[j:j + b]), default=0) for j in range(s, e, b)]
        nguong = max(260, max(muc, default=0) * .025)
        keu = [j for j, m in enumerate(muc) if m > nguong]
        if not n["co"] or n["cu"] or not keu:
            raise Loi(f"câu {k} " + ("đã sửa lời sau khi đọc" if n["cu"] else "chưa có giọng"))
        x, z = max(s, s + keu[0] * b - int(.05 * HZ)), min(e, s + (keu[-1] + 1) * b + int(.12 * HZ))
        ra[k] = (pcm[x:z], [[c, t - x / HZ] for c, t in bo_the(n["chu"])])
    return ra


def do_to(pcm: array[int]) -> float:
    """Độ to trung bình của phần có tiếng."""
    v = [x * x for x in pcm[::7] if abs(x) > 400]
    return (sum(v) / max(1, len(v))) ** .5


def chinh_to(clip: dict[str, Clip], chuan: float) -> dict[str, Clip]:
    """Giọng đọc ở lần khác hay to nhỏ khác nhau: nhân cả lô với 1 số cho bằng lô đầu, không để vỡ tiếng."""
    he_so = min(chuan / max(1, do_to(array("h", [x for p, _ in clip.values() for x in p]))), 32000 / max(1, *(max(map(abs, p)) for p, _ in clip.values())))
    return {k: (array("h", [round(x * he_so) for x in p]), chu) for k, (p, chu) in clip.items()}


def bo_cum(clip: Clip, cum: str) -> Clip:
    """Cắt 1 cụm từ ở giữa câu, dao đặt ở chỗ lặng nhất trước mỗi mốc: bớt chữ mà không phải đọc lại."""
    (pcm, chu), can, b = clip, [dong._sach(x) for x in cum.split()], int(HZ * .01)
    dau = next((i for i in range(1, len(chu) - len(can)) if [dong._sach(c) for c, _ in chu[i:i + len(can)]] == can), None)
    if dau is None:
        raise Loi(f"bo_cum: «{cum}» phải nằm giữa câu «{' '.join(c for c, _ in chu)}»")

    def lang(i: int) -> int:
        x, y = int(chu[i - 1][1] * HZ) + int(.12 * HZ), int(chu[i][1] * HZ) + int(.05 * HZ)
        return min(range(x, max(y, x + b), b), key=lambda j: max(map(abs, pcm[max(0, j - 3 * b):j + 3 * b])))

    cuoi = dau + len(can)
    p, q = lang(dau), lang(cuoi)
    return pcm[:p] + pcm[q:], chu[:dau] + [[c, t - (q - p) / HZ] for c, t in chu[cuoi:]]


def doi_vai(clip: Clip, cao: float = 0, nhanh: float = 1) -> Clip:
    """Giọng gốc → giọng của vai: cao thêm mấy nửa cung, nhanh mấy lần. Giờ từng chữ co theo cho khớp tiếng."""
    pcm, chu = clip
    if not cao and nhanh == 1:
        return clip
    loc = f"rubberband=pitch={2 ** (cao / 12):.6f}:tempo={nhanh:.4f}:transients=crisp"
    p = subprocess.run([dsp._require_bin("ffmpeg"), "-v", "error", "-f", "s16le", "-ar", str(HZ), "-ac", "1", "-i", "-", "-af", loc, "-f", "s16le", "-ar", str(HZ), "-ac", "1", "-"], input=pcm.tobytes(), capture_output=True)
    if p.returncode or not p.stdout:
        thieu = b"No such filter" in p.stderr
        raise Loi("ffmpeg máy này thiếu bộ lọc rubberband nên không đổi được giọng vai" if thieu else f"không đổi được giọng vai: {p.stderr.decode(errors='replace')[-200:]}")
    ra, dai = array("h", p.stdout), round(len(pcm) / nhanh)
    ra = ra[:dai] + array("h", [0] * (dai - len(ra)))
    return ra, [[c, t / nhanh] for c, t in chu]


def ham_voi(clip: dict[str, Clip], d: dict[str, Any]) -> tuple[dict[str, Clip], dict[str, float]]:
    """Câu người kể nhanh hơn «toi_da» thì đọc chậm lại → (clip, {khóa câu đã hãm: còn mấy lần tốc độ}). Câu khác giữ nguyên."""
    ra, ham = dict(clip), {}
    if d["toi_da"] is None:
        return ra, ham
    mien = nhan_vat(d["vai"])
    da_cham = {k: min(1, v.get("nhanh", 1)) for v in d["vai"].values() for k in v["cau"]}  # vai đã chỉnh chậm thì tính gộp vào mức tối đa
    for k, (pcm, chu) in clip.items():
        v = toc_do(" ".join(c for c, _ in chu), len(pcm) / HZ)
        x = max(HAM_TOI_DA / da_cham.get(k, 1), d["toi_da"] / v)
        if k not in mien and x < 1:
            ham[k], ra[k] = x, doi_vai(clip[k], 0, x)
    return ra, ham


def ghep(clip: dict[str, Clip], d: dict[str, Any]) -> tuple[array[int], dict[str, Any]]:
    """Xếp các câu theo thứ tự của lời, nghỉ sau từng câu → (giọng cả bài, cau.json)."""
    out, cau = array("h", [0] * int(d["dau"] * HZ)), []
    cua = {k: ten for ten, v in d["vai"].items() for k in v["cau"]}
    for k, loi in d["loi"]:
        if k not in clip:
            raise Loi(f"câu {k} chưa có trong «giong»")
        p, chu = clip[k]
        noi = " ".join(c for c, _ in chu)
        if noi.split() != " ".join(c for c, _ in bo_the([[w, 0] for w in loi.split()])).split():
            raise Loi(f"câu {k}: giọng đọc «{noi}» khác lời «{loi}»")
        t = len(out) / HZ
        cau.append({"k": k, "tu": round(t, 3), "den": round(t + len(p) / HZ, 3), "loi": noi, **({"vai": cua[k]} if k in cua else {}), "chu": [[c, round(max(t, t + x), 3)] for c, x in chu]})
        out.frombytes(dsp._apply_linear_fade_pcm16(p.tobytes(), HZ, fade_ms=10))
        out.extend([0] * int(d["nghi"].get(k, d["nghi_thuong"]) * HZ))
    out.extend([0] * int(d["cuoi"] * HZ))
    return out, {"dai": round(len(out) / HZ, 3), "cau": cau}


def lam(ds: list[str]) -> None:
    noi, d = doc_tap(ds[0])
    giong_goc = dau_giong(noi)  # lấy trước khi đọc: giọng đổi giữa chừng thì lần sau vẫn biết
    clip: dict[str, Clip] = {}
    chuan, ngo = 0.0, []
    with tempfile.TemporaryDirectory(prefix="avs_tieng_", ignore_cleanup_errors=True) as tam:
        for nguon in d["giong"]:
            pcm, nhip = doc_du_an(nguon["du_an"], Path(tam))
            moi = cat_cau(pcm, nhip, nguon["cau"])
            ngo = [k for k in ngo if k not in moi] + [k for k, n in zip(nguon["cau"], nhip) if k and n["ngo"]]
            if clip:
                moi = chinh_to(moi, chuan)
            else:
                chuan = do_to(array("h", [x for p, _ in moi.values() for x in p]))
            clip |= moi
    for k, cum in d["bo_cum"].items():
        if k in clip:
            clip[k] = bo_cum(clip[k], cum)
    for v in d["vai"].values():
        for k in v["cau"]:
            if k in clip:
                clip[k] = doi_vai(clip[k], v.get("cao", 0), v.get("nhanh", 1))
    clip, ham = ham_voi(clip, d)
    if ham:
        print("HÃM câu vội (còn mấy lần tốc độ): " + " · ".join(f"{k} {x:.2f}" for k, x in ham.items()))
    giong, du = ghep(clip, d)
    tron = nhac.tron(dong.tron(giong, HZ, dong.su_kien(d["tieng_dong"], du)), giong, HZ, d["nhac"], du)
    (noi / "cau.json").unlink(missing_ok=True)  # ghi sau cùng: dừng giữa chừng thì không ai dùng nhầm tiếng cũ
    ghi_wav(noi / "giong.wav", giong)
    ghi_wav(noi / "tron.wav", tron)
    (noi / "cau.json").write_text(json.dumps({"goc": dau_tap(noi), "giong_goc": giong_goc, "nhac": len(d["nhac"]), "tron": dau_file((noi / "tron.wav").read_bytes()), **du}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"DAT tiếng {noi.name}: {du['dai']:.1f} giây · " + " ".join(f"{c['k']}@{c['tu']:.1f}" for c in du["cau"]))
    if ngo := [k for k, _ in d["loi"] if k in ngo]:
        print(f"NGHE LẠI câu {', '.join(ngo)}: máy không chắc chỗ cắt giữa 2 câu, có thể đứt chữ")


if __name__ == "__main__":
    sys.exit(chay(lam, __doc__ or ""))
