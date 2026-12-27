"""Xuất 1 tập ra video dọc 1080x1920, 30 khung/giây, tiếng −14 LUFS, kèm phụ đề .srt cùng tên.

  xuat.py <tên tập>          → video/<ten>.mp4 + .srt (bản cũ cùng tên bị ghi đè)
  xuat.py <tên tập> --nhap   → video/<ten>-nhap.mp4 + .srt: tập 3D còn khung nháp, để chấm và sửa trước khi vẽ thật. Máy soát chỉ in lỗi

Máy soát (soat.py) chạy trước, còn lỗi thì không xuất. Lỗi cố ý thì ghi lý do vào bo_qua.json của tập.

Hình: chạy lại đúng static/motion/mo_export.js của app (cách mã hóa, bắt khung bị bỏ rồi thử cách kế tiếp), chỉ thay chỗ vẽ và
chỗ gửi khúc hình. Tiếng, ghép: gọi hàm của routes/motion_export.py và dsp.py.
"""

from __future__ import annotations

import base64
import json
import math
import os
import shutil
import sys
import tempfile
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from chung import ROOT, Loi, chay, doc_cau, doc_phim, doc_tap, js, mo_trang

import dsp
import soat
from routes import motion_export as mx
from routes.am_thanh import chuan_do_to, lech_do_to

FPS, HZ, RONG, CAO = mx.FPS, mx.TAKE_RATE, 1080, 1920

# Thay 2 phần mo_export.js cần: Scenes (vẽ) và Api (gửi). Khúc hình nằm chờ ở `cho` tới khi Python lấy xong mới vẽ tiếp.
CAU_NOI = """(() => {
  let cho = null, goi = null;
  const dua = (o) => new Promise((xong) => { cho = { ...o, xong }; if (goi) goi(); });
  window.MotionScenes = { choKhung: (t) => choKhung(t), renderFrame(g, model, t) { render(t); g.drawImage(cv, 0, 0); } };
  window.MotionApi = { async call(cach, path, body, blob) {
    if (cach === "POST" && blob) { const q = new URLSearchParams(path.split("?")[1]); await dua({ job: q.get("job"), no: +q.get("no"), codec: q.get("codec"), blob }); }
    return cach === "POST" && body ? { job: body.job, frames: body.frames } : {};
  } };
  const b64 = (blob) => new Promise((ok, hong) => { const r = new FileReader(); r.onload = () => ok(r.result.split(",")[1]); r.onerror = () => hong(r.error); r.readAsDataURL(blob); });
  window.XUAT = {
    phan: 0, tin: { cancelled: false },
    chay(giay) {
      MotionExport.run({ id: "x", title: "", model: { frame: { W, H }, timing: { total: giay } }, parts: [], signal: this.tin, onProgress: (p) => { this.phan = p; } })
        .then((r) => dua({ het: r }), (e) => dua({ loi: e.message }));
    },
    async lay() {   // 1 khúc hình, hoặc {phan} nếu 10 giây chưa có gì mới
      if (!cho) await new Promise((r) => { goi = r; setTimeout(r, 10000); });
      goi = null;
      if (!cho) return { phan: this.phan };
      const { blob, xong, ...o } = cho;
      if (blob) o.b64 = await b64(blob);
      cho = null;
      xong();
      return o;
    }
  };
})()"""


def lam_srt(du: dict[str, Any]) -> str:
    def gio(s: float) -> str:
        ms = round(s * 1000)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

    return "".join(f"{i}\n{gio(c['tu'])} --> {gio(c['den'])}\n{c['loi']}\n\n" for i, c in enumerate(du["cau"], 1))


def dung_tieng(goc: Path, khung: int, dich: Path) -> Path:
    """Tiếng −14 LUFS, dài đúng bằng hình (thiếu thì thêm im lặng ở cuối)."""
    tam = dich.with_suffix(".chuan.wav")
    chuan_do_to(goc, tam, mx.TARGET_LUFS, HZ)
    with wave.open(str(tam), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    can = 2 * round(khung / FPS * HZ)
    with wave.open(str(dich), "wb") as wf:
        wf.setparams((1, 2, HZ, 0, "NONE", ""))
        wf.writeframes(raw[:can].ljust(can, b"\0"))
    return dich


def ma_hoa(noi: Path, du: dict[str, Any], khung: int, tam: Path) -> mx._Job:
    """Vẽ + mã hóa trong 1 Edge riêng → phần hình thô. Edge đổi cách mã hóa thì bỏ phần cũ, nhận lại từ đầu."""
    with mo_trang(noi, du) as e:
        js(e, CAU_NOI)
        js(e, (ROOT / "static/motion/mo_export.js").read_text(encoding="utf-8") + "\n;0")
        js(e, f"XUAT.chay({khung}/{FPS}); 0")
        cur, job, muc, lan_cuoi = None, "", -1.0, time.monotonic()
        while True:
            r = e.js("XUAT.lay()")
            if "loi" in r:
                raise Loi(r["loi"])
            if "het" in r:
                if not cur or r["het"] != {"job": job, "frames": khung}:
                    raise Loi(f"Edge trả về {r['het']}, cần {khung} khung")
                return cur
            if "b64" not in r:
                if r["phan"] == muc and time.monotonic() - lan_cuoi > 90:
                    raise Loi(f"Edge đứng ở {muc:.0%} hơn 90 giây")
                if r["phan"] != muc:
                    muc, lan_cuoi = r["phan"], time.monotonic()
                continue
            data, lan_cuoi = base64.b64decode(r["b64"]), time.monotonic()
            if r["no"] == 0:
                if cur:
                    print(f"Edge bỏ khung hình, thử cách mã hóa kế tiếp ({r['codec']}).", flush=True)
                    cur.path.unlink()
                job = r["job"]
                cur = mx._Job(tam / f"{job}.{'h264' if r['codec'] == 'h264' else 'ivf'}", r["codec"])
            if not cur or r["job"] != job or r["no"] != cur.next:
                raise Loi(f"khúc hình sai thứ tự (chờ {cur.next if cur else 0}, nhận {r['no']})")
            with open(cur.path, "ab") as fh:
                fh.write(data)
            cur.next += 1
            cur.size += len(data)


def kiem(mp4: Path, khung: int) -> str:
    """Đúng cỡ, đủ khung, hình và tiếng dài bằng nhau (lệch ≤ 1 khung). Sai thì ném lỗi."""
    out = dsp._run_subprocess(["ffprobe", "-v", "error", "-count_packets", "-show_entries",
                               "stream=codec_type,codec_name,width,height,r_frame_rate,duration,nb_read_packets", "-of", "json", str(mp4)]).stdout
    s = {x["codec_type"]: x for x in json.loads(out)["streams"]}
    if set(s) != {"video", "audio"}:
        raise Loi(f"file phải có 1 hình + 1 tiếng, đang có {sorted(s)}")
    v, a = s["video"], s["audio"]
    if (v["width"], v["height"], v["r_frame_rate"]) != (RONG, CAO, f"{FPS}/1"):
        raise Loi(f"khung {v['width']}x{v['height']} {v['r_frame_rate']}, cần {RONG}x{CAO} {FPS}/1")
    if int(v["nb_read_packets"]) != khung:
        raise Loi(f"chỉ có {v['nb_read_packets']}/{khung} khung hình")
    if abs(float(v["duration"]) - float(a["duration"])) > 1 / FPS + 1e-3 or abs(float(v["duration"]) - khung / FPS) > 1e-2:
        raise Loi(f"hình {v['duration']} giây, tiếng {a['duration']} giây, cần {khung / FPS:.3f}")
    return f"{RONG}x{CAO} · {khung} khung · {khung / FPS:.1f} giây · {v['codec_name']}"


def lam(ds: list[str]) -> int:
    ten, *them = ds
    if la := [x for x in them if x != "--nhap"]:
        raise Loi(f"không hiểu «{la[0]}», chỉ nhận --nhap")
    noi, d = doc_tap(ten)
    bat_dau = time.time()
    du, ra, t0 = doc_cau(noi), noi / "video", time.monotonic()
    bang = noi / "khung" / "khung.json"
    dau = bang.read_bytes() if bang.is_file() else b""  # chụp trước khi đọc và soát: bảng khung đổi lúc nào sau đây cũng bị bắt

    def khung_con_nguyen() -> None:
        if p and (not bang.is_file() or bang.read_bytes() != dau):
            raise Loi("khung 3D bị vẽ lại trong lúc đang xuất, chờ blender.py xong rồi chạy lại xuat.py")

    if (p := doc_phim(noi)) and p["nhap"] and not them:
        raise Loi(f"khung đang là bản nháp, chạy lại: blender.py {noi.name} (không có --nhap), hoặc xuất nháp: xuat.py {noi.name} --nhap")
    if soat.soat(noi, du) and not them:
        print("KHÔNG XUẤT: sửa các lỗi trên trước, hoặc ghi lý do vào bo_qua.json")
        return 1
    khung_con_nguyen()
    khung, ra_mp4 = max(1, math.ceil(du["dai"] * FPS - 1e-6)), ra / f"{d['ten']}{'-nhap' if them else ''}.mp4"
    with tempfile.TemporaryDirectory(prefix="avs_xuat_", ignore_cleanup_errors=True) as thu, ThreadPoolExecutor(1) as pool:
        tam = Path(thu)
        tieng = pool.submit(dung_tieng, noi / "tron.wav", khung, tam / "tieng.wav")
        nguon, ghi = mx._video_args(ma_hoa(noi, du, khung, tam))
        khung_con_nguyen()
        mp4 = tam / "ra.mp4"
        mx._join(["-y", "-hide_banner", "-loglevel", "error", *nguon, "-i", str(tieng.result()), "-map", "0:v:0", "-map", "1:a:0", *ghi,
                  "-c:a", "aac", "-b:a", "128k", "-t", f"{khung / FPS:.3f}", "-movflags", "+faststart", str(mp4)], khung / FPS)
        tom = kiem(mp4, khung)
        if lech := lech_do_to(mp4, mx.TARGET_LUFS):
            print(f"  · CHÚ Ý: {lech}", flush=True)
        ra.mkdir(exist_ok=True)
        shutil.move(mp4, ra_mp4)
        os.utime(ra_mp4, (bat_dau, bat_dau))  # sửa canh.js lúc đang xuất thì file đó mới hơn video, lam_tap.py thấy ngay
        ra_mp4.with_suffix(".srt").write_text(lam_srt(du), encoding="utf-8")
    print(f"DAT {ra_mp4} · {tom} · {ra_mp4.stat().st_size / 2**20:.1f} MB · {time.monotonic() - t0:.0f} giây")
    return 0


if __name__ == "__main__":
    sys.exit(chay(lam, __doc__ or ""))
