"""Luồng --edge của smoke_studio: trang video thật trong Edge thật, micro giả phát 1 file WAV. Mỗi hàm trả (đạt, chi tiết)."""

from __future__ import annotations

import json
import math
import re
import struct
import tempfile
import time
import urllib.parse
import wave
from pathlib import Path
from typing import Any, Callable, Iterator

from edge_cdp import Edge

ROOT = Path(__file__).resolve().parent.parent
Http = Callable[..., tuple[int, bytes]]
# Đếm điểm ảnh gần 3 màu của chủ đề "bang" (mo_draw.js) ngay trên khung xem trước.
DEM_MAU = """(() => { const c = document.getElementById("moCanvas"), d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
  const mau = { nen: [0x18, 0x40, 0x35], chu: [0xf6, 0xf2, 0xe3], nhan: [0xff, 0xd3, 0x4e] }, n = { nen: 0, chu: 0, nhan: 0 };
  for (let i = 0; i < d.length; i += 16) for (const k in mau) if (mau[k].every((v, j) => Math.abs(v - d[i + j]) < 26)) n[k]++;
  return n; })()"""


def du_an_mau(http: Http) -> str:
    """Tạo dự án từ kịch bản mẫu, trả mã dự án."""
    core = (ROOT / "static" / "motion" / "mo_core.js").read_text(encoding="utf-8")
    sample = re.search(r"SAMPLE_SCRIPT = (\[.*?\])\.join", core, re.S)
    assert sample, "không đọc được SAMPLE_SCRIPT trong mo_core.js"
    code, raw = http("POST", "/api/motion/projects", {"title": "smoke edge", "script": "\n".join(json.loads(sample.group(1)))})
    assert code == 200, f"POST /api/motion/projects → {code}"
    return str(json.loads(raw)["project"]["id"])


def mo_trang(base: str, wav: Path) -> Edge:
    return Edge(f"{base}/video.html", co=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
                                          "--autoplay-policy=no-user-gesture-required", f"--use-file-for-fake-audio-capture={wav}%noloop"])


def giong_gia(path: Path, giay: list[float], cho: float = 4.2, nghi: float = 0.5) -> None:
    """WAV 48 kHz: im lặng (lúc đếm 3-2-1) rồi mỗi nhịp 1 tiếng vang dài giay[i] giây, cách nhau nghi giây."""
    rate, out = 48000, bytearray()
    for s in [-cho] + [x for g in giay for x in (g, -nghi)] + [-1.5]:
        n = int(abs(s) * rate)
        out += b"".join(struct.pack("<h", int(9000 * math.sin(i * 0.021) * (0.6 + 0.4 * math.sin(i * 0.0021)))) for i in range(n)) if s > 0 else bytes(2 * n)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(bytes(out))


def hinh(e: Edge) -> tuple[bool, str]:
    if not e.cho('document.getElementById("moCanvas").dataset.font && document.querySelectorAll(".mo-scene").length'):
        return False, "trang không hiện cảnh nào"
    font, scenes, near = e.js('document.getElementById("moCanvas").dataset.font'), e.js('document.querySelectorAll(".mo-scene").length'), e.js(DEM_MAU)
    ok = font == "ok" and scenes == 7 and near["nen"] > 50_000 and near["chu"] > 1_000 and near["nhan"] > 200
    return ok, f"font={font} {scenes} cảnh, điểm ảnh {near}"


def thu(e: Edge, http: Http, pid: str, wav: Path) -> tuple[bool, str]:
    """Bấm «Thu cảnh này» ở cảnh 2, micro giả đọc 4 nhịp, bấm Xong → giọng được làm sạch, chia đúng nhịp, phát lại được."""
    status = 'document.getElementById("moStatus").textContent'
    if not e.cho('!document.getElementById("moSave").disabled'):
        return False, "trang chưa nạp xong dự án"
    syl: list[int] = e.js('MotionCore.parseScript(document.getElementById("moScript").value).scenes[1].beats.map((b) => MotionCore.countSyllables(MotionCore.spokenText(b)))')
    giay = [s / 4 for s in syl]
    giong_gia(wav, giay)
    e.js('document.querySelectorAll(".mo-scene")[1].querySelector(".mo-thu").click()')
    if not e.cho('!document.getElementById("moRec").hidden && document.getElementById("moRecCount").textContent === "" && !document.getElementById("moRecStop").disabled', 15):
        return False, f"không thu được: {e.js(status)}"
    nhac = e.js('document.getElementById("moRecNow").textContent')
    time.sleep(4.2 - 3 + sum(giay) + 0.5 * len(giay) + 1)
    if e.js('document.getElementById("moRec").hidden'):
        return False, "lượt thu tự dừng giữa chừng"
    e.js('document.getElementById("moRecStop").click()')
    if not e.cho(f'{status}.startsWith("Đã lưu giọng")', 30):
        return False, f"sau khi thu: {e.js(status)}"
    got: dict[str, Any] = json.loads(http("GET", f"/api/motion/projects/{pid}")[1])["project"]
    seg = got["segments"][0] if got["segments"] else {}
    beats = seg.get("beats", [])
    want = [sum(giay[:i]) + 0.5 * i for i in range(len(giay))]
    lech = max((abs((b - beats[1]) - (w - want[1])) for b, w in zip(beats[1:], want[1:])), default=9)
    e.js('document.querySelectorAll(".mo-scene-head")[1].click()')
    chay = e.cho('document.getElementById("moPlay").textContent.includes("Dừng")', 3)
    bat_dau = float(e.js('document.getElementById("moSeek").value'))
    e.cho(f'Number(document.getElementById("moSeek").value) > {bat_dau}', 10)  # máy bận thì loa khởi động chậm
    t0 = float(e.js('document.getElementById("moSeek").value'))
    time.sleep(1)
    di = float(e.js('document.getElementById("moSeek").value')) - t0
    nut = e.js('document.getElementById("moPlay").textContent + " " + document.getElementById("moSeek").value + " " + document.getElementById("moStatus").textContent')
    ok = len(beats) == len(giay) and not seg.get("weak") and lech < 0.12 and chay and 0.6 < di < 1.6 and bool(nhac)
    return ok, f"{len(beats)} nhịp, lệch mốc {lech:.2f}s, nghi ngờ {seg.get('weak')}, phát lại 1 s → đi {di:.2f}s ({bat_dau}→{t0}, {nut})"


def moc(e: Edge) -> tuple[bool, str]:
    """Kéo vạch nhịp 2 của cảnh 2 sang trái bằng chuột thật → giờ nhịp đổi theo; «↩» trả lại như cũ. Sóng âm phải có hình."""
    gio = """(() => { const w = document.getElementById("moTlWide").getBoundingClientRect(), c = document.getElementById("moTlCanvas"), r = c.getBoundingClientRect();
      const d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data; let song = 0;
      for (let i = 3; i < d.length; i += 4) if (d[i] > 200) song++;
      return { pps: w.width / Number(document.getElementById("moSeek").max), trai: w.left, y: r.top + r.height / 2, song, giay: [...document.querySelectorAll(".mo-scene")[1].querySelectorAll(".mo-beat .mo-time")].map((x) => parseFloat(x.textContent)) }; })()"""
    e.js('document.getElementById("moPlay").textContent.includes("Dừng") && document.getElementById("moPlay").click(); document.querySelectorAll(".mo-scene-head")[1].click(); document.getElementById("moPlay").click(); document.getElementById("moTimeline").scrollIntoView({ block: "center" }); null')
    e.js('document.getElementById("moTlScroll").scrollLeft = 0; null')
    dau: dict[str, Any] = e.js(gio)
    canh = float(e.js('MotionAlign.voiceTiming(MotionCore.parseScript(document.getElementById("moScript").value).scenes, [], { rate: MotionApi.readingRate() }).scenes[1].start'))
    e.js(f'document.getElementById("moTlScroll").scrollLeft = {canh * dau["pps"] - 100}; null')
    time.sleep(0.3)  # chờ trang vẽ lại sau khi cuộn
    dau = e.js(gio)
    x = dau["trai"] + (canh + dau["giay"][0]) * dau["pps"]
    for kind, dx in (("mouseMoved", 0), ("mousePressed", 0), ("mouseMoved", -10), ("mouseMoved", -24), ("mouseReleased", -24)):
        e.lenh("Input.dispatchMouseEvent", type=kind, x=x + dx, y=dau["y"], button="left" if kind != "mouseMoved" or dx else "none", buttons=int(kind != "mouseReleased" and (dx != 0 or kind == "mousePressed")), clickCount=1)
    sau = e.js(gio)
    e.js('document.getElementById("moUndo").click()')
    lai = e.js(gio)
    doi = dau["giay"][0] - sau["giay"][0]
    ok = dau["song"] > 2000 and abs(doi - 24 / dau["pps"]) < 0.16 and lai["giay"] == dau["giay"]
    return ok, f"sóng âm {dau['song']} điểm ảnh, kéo 24 px ({24 / dau['pps']:.2f}s) → nhịp 1 ngắn đi {doi:.1f}s, hoàn tác {'đúng' if lai['giay'] == dau['giay'] else 'SAI'}"


def kho(e: Edge) -> tuple[bool, str]:
    """Mở kho đồ họa: mọi ô đều có hình; tìm rồi bấm chèn; tự ghép; kéo nhãn hình trên sóng âm; Ctrl+Z trả lại kịch bản cũ."""
    chu = 'document.getElementById("moScript").value'
    goc = e.js(chu)
    e.js('document.getElementById("moKhoOpen").click()')
    # Cuộn hết danh sách để ô nào cũng được vẽ, rồi đếm ô trống (chỉ có đúng 1 màu).
    trong = e.js("""(async () => { const l = document.getElementById("moKhoList"), o = [...l.querySelectorAll(".mo-kho-o")];
      for (let y = 0; y < l.scrollHeight; y += l.clientHeight * 0.8) { l.scrollTop = y; await new Promise((r) => setTimeout(r, 900)); }
      const mot = (b) => { const c = b.querySelector("canvas"), d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data, m = new Set(); for (let i = 0; i < d.length; i += 4) m.add(d[i] >> 4); return m.size < 3; };
      return [o.length, o.filter(mot).map((b) => b.textContent)]; })()""")
    e.js("""(() => { const s = document.getElementById("moScript"), f = document.getElementById("moKhoFind");
      s.selectionStart = s.selectionEnd = s.value.indexOf("kém hiệu quả"); f.value = "tien"; f.dispatchEvent(new Event("input"));
      [...document.querySelectorAll(".mo-kho-o:not([hidden])")].find((b) => b.textContent === "tiền").click(); })()""")
    chen = "cách {tiền} kém hiệu quả" in e.js(chu) and not e.js('document.getElementById("moKho").open')
    nhan = """(() => { const m = MotionCore.parseScript(document.getElementById("moScript").value).scenes[1]; return m.beats.flatMap((b) => b.cues || []).find((c) => c.pic === "circle-dollar-sign"); })()"""
    # Nhãn màu xanh (accent) ngay dưới số cảnh: tìm chỗ bắt đầu, kéo sang phải 60 điểm ảnh.
    e.cho('!document.getElementById("moTimeline").hidden', 5)
    e.js("new Promise((r) => setTimeout(r, 400))")
    keo = e.js("""(() => { const c = document.getElementById("moTlCanvas"), k = devicePixelRatio, d = c.getContext("2d").getImageData(0, Math.round(22 * k), c.width, 1).data;
      const a = getComputedStyle(c).getPropertyValue("--accent").trim(), m = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
      let x = -1; for (let i = 0; i < c.width && x < 0; i++) if (m.every((v, j) => Math.abs(v - d[i * 4 + j]) < 8)) x = i / k;
      if (x < 0) return false; const r = c.getBoundingClientRect(); c.setPointerCapture = () => {};
      for (const [t, dx] of [["pointerdown", 4], ["pointermove", 30], ["pointermove", 64], ["pointerup", 64]]) c.dispatchEvent(new PointerEvent(t, { clientX: r.left + x + dx, clientY: r.top + 24, pointerId: 1, bubbles: true }));
      return true; })()""")
    tre = (e.js(nhan) or {}).get("delay")
    e.js("document.getElementById('moScript').focus(); for (let i = 0; i < 9; i++) document.execCommand('undo'); null")
    ve_cu = e.js(chu) == goc
    e.js("""(() => { const s = document.getElementById("moScript"); s.value = "- Đọc sách mỗi ngày\\nlời"; s.dispatchEvent(new Event("input")); document.getElementById("moAuto").click(); })()""")
    ghep = e.js(chu)
    e.js(f"(() => {{ const s = document.getElementById('moScript'); s.value = {json.dumps(goc)}; s.dispatchEvent(new Event('input')); }})()")
    e.cho('document.querySelectorAll(".mo-scene").length === 7', 5)
    ok = trong[0] > 120 and not trong[1] and chen and keo and (tre or 0) > 0 and ve_cu and ghep.startswith("- {sách} Đọc sách")
    return ok, f"{trong[0]} ô, trống {trong[1]}, chèn {chen}, kéo nhãn → trễ {tre}, Ctrl+Z {ve_cu}, tự ghép {ghep.splitlines()[0]!r}"


def chia(e: Edge) -> tuple[bool, str]:
    """Dán bài chữ thường → có cảnh báo hình đứng yên → «✂ Tự chia cảnh» ra nhiều cảnh, hết cảnh báo; Ctrl+Z về đúng bài đã dán."""
    chu, canh, nhac = 'document.getElementById("moScript").value', 'document.querySelectorAll(".mo-scene").length', 'document.querySelectorAll("#moWarnings .mo-warn").length'
    goc, bai = e.js(chu), "\n".join(["Mỗi ngày ta tiêu tiền mà không để ý, và cuối tháng thì ví trống rỗng. Bạn có tự hỏi tiền đi đâu không?"] * 4)
    dan = "(() => {{ const s = document.getElementById('moScript'); s.focus(); s.select(); document.execCommand('insertText', false, {}); }})()"
    e.js(dan.format(json.dumps(bai)))
    truoc = e.cho(f"{canh} === 1 && {nhac} === 2", 5)
    e.js('document.getElementById("moSplit").click()')
    sau = e.cho(f"{canh} >= 4 && {nhac} === 0", 5)
    so, ra = e.js(canh), e.js(chu)
    e.js("document.getElementById('moScript').focus(); document.execCommand('undo'); null")
    ve_cu = e.js(chu) == bai
    e.js(dan.format(json.dumps(goc)))
    e.cho(f"{canh} === 7", 5)
    return truoc and sau and ve_cu and ra.startswith("**Mỗi ngày"), f"1 → {so} cảnh, cảnh báo trước {truoc}, hết sau khi chia {sau}, Ctrl+Z {ve_cu}"


def kieu(e: Edge) -> tuple[bool, str]:
    """3 kiểu hình mới: đổi kiểu trên trang thì khung xem trước đổi màu; đủ hình màu; vẽ lại ra y hệt; không chậm hơn kiểu cũ đo cùng lúc."""
    doi = """(() => { const s = document.getElementById("moTheme"); s.value = %s; s.dispatchEvent(new Event("input")); return s.value; })()"""
    goc = """(() => { const c = document.getElementById("moCanvas"), d = c.getContext("2d").getImageData(c.width - 1920 + 12, 540, 1, 1).data; return [d[0], d[1], d[2]].join(); })()"""
    cu, so = e.js('document.getElementById("moTheme").value'), e.js('document.getElementById("moTheme").options.length')
    e.js(doi % '"sang"')
    sang = e.cho(f'{goc} === "255,248,236"', 5)
    e.js(doi % json.dumps(cu))
    ve_cu = e.cho(f'{goc} !== "255,248,236"', 5)
    r: dict[str, Any] = e.js("""(async () => { const S = MotionScenes, src = MotionCore.parseScript(document.getElementById("moScript").value).scenes, ms = {}, lech = [];
      const dem = async (x) => Array.from(new Uint8Array(await crypto.subtle.digest("SHA-1", x.getImageData(0, 0, 1920, 1080).data))).join();
      for (const theme of ["bang", "sang", "toi", "khoi"]) {
        const m = S.buildModel(src, { theme }), x = new OffscreenCanvas(1920, 1080).getContext("2d"), giay = m.timing.scenes.flatMap((s) => [0.3, 0.6, 0.95].map((k) => s.start + s.dur * k));
        const chay = () => giay.forEach((t) => { S.renderFrame(x, m, t); x.getImageData(0, 0, 1, 1); });   // đọc 1 điểm để máy vẽ thật từng khung
        chay(); const t0 = performance.now(); chay(); ms[theme] = Math.round((performance.now() - t0) / giay.length * 10) / 10;
        S.renderFrame(x, m, giay[4]); const a = await dem(x); MotionDraw.clearCache(); S.renderFrame(x, m, giay[4]); if (a !== await dem(x)) lech.push(theme);
      }
      const kho = Object.values(MotionLib.BY_ICON), mau = kho.filter((p) => p.emo && MotionLook.glyph(p.icon));
      return { ms, lech, thieu: kho.filter((p) => p.emo && !mau.includes(p)).map((p) => p.name), mau: mau.length }; })()""")
    cham = [k for k, v in r["ms"].items() if v > max(14, r["ms"]["bang"])]
    ok = so == 5 and sang and ve_cu and not r["lech"] and not r["thieu"] and r["mau"] > 110 and not cham
    return ok, f"{so} kiểu, đổi sang Sáng {sang}, trả lại {ve_cu}, {r['mau']} hình màu, thiếu {r['thieu']}, vẽ lại lệch {r['lech']}, ms/khung {r['ms']}"


def anh(e: Edge) -> tuple[bool, str]:
    """Chọn 1 ảnh màu tím qua nút «Thêm ảnh» → kịch bản có dòng [ảnh], khung xem trước vẽ đúng màu ảnh."""
    e.js("""(async () => { const c = new OffscreenCanvas(800, 600), x = c.getContext("2d"); x.fillStyle = "#c020c0"; x.fillRect(0, 0, 800, 600);
      const t = new DataTransfer(), i = document.getElementById("moPic"), s = document.getElementById("moScript"); s.selectionStart = s.selectionEnd = s.value.length;
      t.items.add(new File([await c.convertToBlob()], "Ảnh thử.png")); i.files = t.files; i.dispatchEvent(new Event("change")); })(); null""")
    tim = """(() => { const c = document.getElementById("moCanvas"), d = c.getContext("2d").getImageData(c.width / 2, c.height / 2, 1, 1).data; return d[0] > 150 && d[1] < 80 && d[2] > 150; })()"""
    ok = e.cho('document.getElementById("moScript").value.includes("[ảnh] anh-thu.png | ")') and e.cho(tim, 5)
    return ok, str(e.js('document.getElementById("moStatus").textContent'))


def xuat(e: Edge, http: Http) -> tuple[bool, str]:
    """Kịch bản 3 cảnh ngắn (1 cảnh có ảnh), xuất thật qua WebCodecs → MP4 đủ hình + tiếng, đúng độ dài, đúng màu nền."""
    import dsp

    status = 'document.getElementById("moStatus").textContent'
    e.js("window.confirm = () => true; null")
    # Giữ cảnh 2 (vừa thu giọng) + 1 cảnh ảnh, 1 cảnh chữ chốt, đều câm.
    e.js("""(() => { const s = document.getElementById("moScript"), d = s.value.split("\\n");
      s.value = d.slice(d.findIndex((x) => x.startsWith("## ")), d.findIndex((x) => x.startsWith("[số]"))).join("\\n") + "\\n[ảnh] anh-thu.png | Ảnh thử\\n**Hết rồi**";
      s.dispatchEvent(new Event("input")); })()""")
    if not e.cho('document.querySelectorAll(".mo-scene").length === 3 && !document.getElementById("moExport").disabled'):
        return False, "không đổi được kịch bản"
    e.js('document.getElementById("moSubs").click()')
    e.js('document.getElementById("moExport").click()')
    if not e.cho(f'/^(Đã xuất|Lỗi)/.test({status})', 120) or not e.js(status).startswith("Đã xuất"):
        return False, str(e.js(status + ' + " · " + document.getElementById("moExportNote").textContent'))
    url, total = e.js('new URL(document.getElementById("moLink").href).pathname'), float(e.js('document.getElementById("moSeek").max'))
    code, mp4 = http("GET", url)
    if code != 200:
        return False, f"GET {url} → {code}"
    ma_srt, srt = http("GET", e.js('new URL(document.getElementById("moSrt").href).pathname'))
    cau = srt.decode("utf-8").replace("\r", "").strip().split("\n\n")
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "ra.mp4"
        f.write_bytes(mp4)
        info = json.loads(dsp._run_subprocess(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(f)]).stdout)
        lufs = (dsp._measure_loudnorm_stats(f) or {}).get("input_i", 0.0)
        # 1 điểm ở góc trên trái của khung giữa bài: phải là màu nền bảng, lệch nhiều = sai hệ màu.
        dsp._run_subprocess(["ffmpeg", "-y", "-v", "error", "-ss", "2", "-i", str(f), "-frames:v", "1", "-vf", "crop=8:8:16:16,scale=1:1",
                             "-pix_fmt", "rgb24", "-f", "rawvideo", str(f.with_suffix(".rgb"))])
        mau = tuple(f.with_suffix(".rgb").read_bytes()[:3])
        # Giữa khung lúc cảnh ảnh đang hiện: phải là màu tím của ảnh.
        luc = e.js('(() => { const s = MotionCore.parseScript(document.getElementById("moScript").value).scenes; return MotionCore.estimateTiming(s.slice(1), { rate: MotionApi.readingRate() }).total; })()')
        dsp._run_subprocess(["ffmpeg", "-y", "-v", "error", "-ss", f"{total - luc + 0.9:.2f}", "-i", str(f), "-frames:v", "1", "-vf", "crop=8:8:956:500,scale=1:1",
                             "-pix_fmt", "rgb24", "-f", "rawvideo", str(f.with_suffix(".anh"))])
        tim = tuple(f.with_suffix(".anh").read_bytes()[:3])
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    kinds = sorted(s["codec_type"] for s in info["streams"])
    dai = float(info["format"]["duration"])
    goc = e.js("""(() => { const m = MotionScenes.buildModel(MotionCore.parseScript(document.getElementById("moScript").value).scenes, {}), c = new OffscreenCanvas(1920, 1080), x = c.getContext("2d");
      MotionScenes.renderFrame(x, m, 2); return Array.from(x.getImageData(20, 20, 1, 1).data).slice(0, 3); })()""")
    lech = max(abs(a - b) for a, b in zip(mau, goc))
    ok = (kinds == ["audio", "video"] and v["r_frame_rate"] == "30/1" and (v["width"], v["height"]) == (1920, 1080)
          and v.get("color_range") == "tv" and int(v["nb_frames"]) == round(dai * 30)
          and ma_srt == 200 and len(cau) >= 5 and "-->" in cau[0] and cau[-1].endswith("Hết rồi") and abs(dai - total) < 0.1
          and abs(lufs + 14) < 1 and lech <= 6 and max(abs(a - b) for a, b in zip(tim, (0xc0, 0x20, 0xc0))) < 12)
    return ok, f"{v['codec_name']} {v['width']}x{v['height']} {v['r_frame_rate']}, {dai:.2f}/{total:.2f}s, {lufs:.1f} LUFS, màu lệch {lech}, màu ảnh {tim}, phụ đề {len(cau)} câu, {e.js(status)}"


def giong(e: Edge) -> tuple[bool, str]:
    """Chưa cài key/mã → bấm «🔊» mở ô cài, không gọi /read. fetch bị thay: máy đã cài key thật cũng không gọi Google."""
    e.js("""(() => { window.__fetch = window.fetch; window.__doc = [];
      window.fetch = async (u, o) => {
        if (String(u).endsWith("/voice-config")) return new Response(JSON.stringify({ has_paid_key: false, has_my_voice: false }), { status: 200 });
        if (String(u).endsWith("/read")) { window.__doc.push(u); throw new TypeError("smoke chặn /read"); }
        return window.__fetch(u, o);
      }; })()""")
    try:
        e.js('document.querySelector(".mo-scene .mo-doc").click()')
        mo = e.cho('document.getElementById("moGiong").open', 5)
        kieu = e.js('[...document.querySelectorAll("#moGiong input")].map((i) => i.type + ":" + i.value.length).join()')
        goi = e.js("window.__doc.length")
        tu_dien = e.cho('!document.getElementById("moDict").disabled', 5)  # chỉ tải, không lưu: từ điển này là của người dùng
    finally:
        e.js('window.fetch = window.__fetch; document.getElementById("moGiongClose").click(); null')
    dong = e.cho('!document.getElementById("moGiong").open', 5)
    ok = mo and dong and tu_dien and goi == 0 and kieu == "password:0,password:0"
    return ok, f"ô cài mở {mo}, đóng {dong}, ô nhập {kieu}, từ điển tải được {tu_dien}, gọi /read {goi} lần"


def cham(e: Edge) -> tuple[bool, str]:
    """Video vừa xuất → «🔎 AI chấm»: gửi đúng video, hiện lỗi, bấm giây là nhảy tới. /review bị thay: smoke không gửi gì cho Gemini."""
    e.js("""(() => { window.__fetch = window.fetch; window.__cham = [];
      window.fetch = async (u, o) => {
        if (!String(u).endsWith("/review")) return window.__fetch(u, o);
        window.__cham.push(JSON.parse(o.body));
        return new Response(JSON.stringify({ errors: {}, voice: { diffs: [{ sec: 1.5, want: "hai", got: "ba", before: "" }] },
          view: { scores: { minh_hoa: 3 }, issues: [{ sec: null, heavy: true, what: "<b>trống</b>", fix: "thêm hình" }] } }), { status: 200 });
      }; })()""")
    try:
        e.js('document.getElementById("moReview").click(); null')
        hien = e.cho('document.querySelectorAll("#moReviewOut .mo-rv").length === 2', 5)
        e.js('document.querySelector("#moReviewOut button").click(); null')
        nhay = float(e.js('document.getElementById("moSeek").value'))
        gui = e.js('window.__cham.length === 1 && document.getElementById("moLink").href.endsWith("/" + window.__cham[0].name) && window.__cham[0].rules.length > 200 && window.__cham[0].script === document.getElementById("moScript").value')
        chen = e.js('document.querySelectorAll("#moReviewOut b").length')
    finally:
        e.js("window.fetch = window.__fetch; null")
    return bool(hien and gui and chen == 0 and abs(nhay - 1.5) < 0.1), f"hiện {hien}, gửi đúng {gui}, nhảy tới {nhay}s, chèn HTML {chen}"


def luat(e: Edge, pid: str) -> tuple[bool, str]:
    """Video vừa xuất dùng giọng tự thu → bảng báo khỏi nhãn AI. Đổi lượt đó thành máy đọc (sửa file dấu, không gọi Google), thêm câu về tiền rồi xuất lại
    → bảng đòi nhãn Facebook, TikTok, Việt Nam và cảnh báo chủ đề; ô mô tả có câu «tạo bằng AI»."""
    bang, status = 'document.getElementById("moLuatOut").textContent', 'document.getElementById("moStatus").textContent'
    mic = e.cho(f'{bang}.includes("Giọng tự thu:")', 5)
    dau = list((ROOT / "workspace_data" / "motion" / pid / "takes").glob("*.mic"))
    for p in dau:
        p.rename(p.with_suffix(".may"))
    e.js("""(() => { const s = document.getElementById("moScript"); s.value += "\\n- Gửi tiết kiệm lấy lãi suất cao"; s.dispatchEvent(new Event("input")); })()""")
    viet = e.cho('!document.getElementById("moChuDe").hidden && document.getElementById("moChuDe").textContent.includes("tiền bạc")', 5)
    e.js("""(() => { const o = document.getElementById("moMoTa"); o.value = "Tên\\n\\nNguồn:\\n- https://nguon-thu"; o.dispatchEvent(new Event("input")); })()""")
    e.js('document.getElementById("moStatus").textContent = ""; document.getElementById("moExport").click()')
    if not e.cho(f'/^(Đã xuất|Lỗi)/.test({status})', 120):
        return False, "không xuất lại được"
    e.cho(f'{bang}.includes("máy đọc")', 5)
    chu, mo_ta = str(e.js(bang)), str(e.js('document.getElementById("moMoTa").value'))
    thieu = [x for x in ("Facebook: Phải khai báo", "TikTok: Phải bật nhãn", "Việt Nam: Đăng để kiếm tiền", "YouTube: Có nhắc tới tiền bạc") if x not in chu]
    hien = e.js('document.getElementById("moLuat").offsetHeight > 100')
    giu = "nguon-thu" in mo_ta
    return bool(mic and len(dau) == 1 and viet and hien and not thieu and "tạo bằng AI" in mo_ta and giu), f"tự thu {mic}, dấu micro {len(dau)}, cảnh báo lúc viết {viet}, giữ mô tả đã sửa {giu}, bảng hiện {hien}, thiếu {thieu}, {e.js(status)}"


def lam_dep(base: str) -> tuple[bool, str]:
    """Trang làm đẹp giọng: thả 1 file → nghe bản đã xử lý; thả thêm 1 file → làm cả hai, có .zip. Xóa hết file vừa tạo."""
    tha = """((ten) => { const n = 48000, b = new DataView(new ArrayBuffer(44 + n * 2)), chu = (i, s) => [...s].forEach((c, k) => b.setUint8(i + k, c.charCodeAt(0)));
      chu(0, "RIFF"); b.setUint32(4, 36 + n * 2, true); chu(8, "WAVEfmt "); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true);
      b.setUint32(24, 24000, true); b.setUint32(28, 48000, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true); chu(36, "data"); b.setUint32(40, n * 2, true);
      for (let i = 0; i < n; i++) b.setInt16(44 + i * 2, 9000 * Math.sin(i * 0.035), true);
      const t = new DataTransfer(); t.items.add(new File([b.buffer], ten)); document.getElementById("polishDropzone").dispatchEvent(new DragEvent("drop", { dataTransfer: t })); })"""
    # Ghi mọi tên file máy chủ trả về để dọn, kể cả file ở hàng đợi chưa phát lần nào.
    theo_doi = """window.__ten = []; { const goc = window.fetch; window.fetch = async (...a) => { const r = await goc(...a);
      for (const m of (await r.clone().text()).matchAll(/\\/media\\/((?:uploads|outputs)\\/[^"?]+)/g)) window.__ten.push(m[1]); return r; }; } null"""
    with Edge(base + "/", co=["--autoplay-policy=no-user-gesture-required"]) as e:
        try:
            san_sang = e.cho('document.getElementById("serverStatusChip").textContent.includes("Sẵn sàng")')
            e.js(theo_doi)
            e.js(tha + '("Giọng <b>1</b>.wav"); null')
            nap = e.cho('!document.getElementById("runPolishBtn").disabled')
            e.js('document.getElementById("runPolishBtn").click(); null')
            nghe = e.cho('document.getElementById("polishFinalPlayer").duration > 1.5', 30)
            e.js(tha + '("hai.wav"); null')
            hai = e.cho('document.querySelectorAll("#polishBatchQueue .batch-item").length === 2')
            e.js('document.getElementById("runBatchPolishBtn").click(); null')
            zip_ = e.cho('document.getElementById("downloadBatchZipLink").getAttribute("href").includes("/media/outputs/")', 40)
            chen = e.js('document.querySelectorAll("#polishBatchQueue b").length')
            loi = e.js('document.getElementById("toast").textContent')
        finally:
            for tep in e.js("window.__ten") or []:
                thu_muc, ten = urllib.parse.unquote(tep).split("/", 1)
                (ROOT / "workspace_data" / thu_muc / Path(ten).name).unlink(missing_ok=True)
    ok = san_sang and nap and nghe and hai and zip_ and chen == 0
    return ok, f"nạp {nap}, nghe bản đã làm {nghe}, 2 file {hai}, zip {zip_}, chèn HTML {chen}, báo «{loi}»"


def chay(base: str, http: Http, pid: str) -> Iterator[tuple[str, tuple[bool, str]]]:
    """Trả từng bước ngay khi xong: bước sau treo thì vẫn còn kết quả bước trước."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        wav = Path(td) / "micro.wav"
        with mo_trang(base, wav) as e:
            yield "edge-hinh", hinh(e)
            yield "edge-giong", giong(e)
            yield "edge-thu", thu(e, http, pid, wav)
            yield "edge-moc", moc(e)
            yield "edge-kho", kho(e)
            yield "edge-chia", chia(e)
            yield "edge-kieu", kieu(e)
            yield "edge-anh", anh(e)
            yield "edge-xuat", xuat(e, http)
            yield "edge-cham", cham(e)
            yield "edge-luat", luat(e, pid)
    yield "edge-lamdep", lam_dep(base)
