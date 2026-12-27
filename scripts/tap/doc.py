"""Đọc giọng cho 1 tập bằng phòng video: chia lượt theo bảng «luot» của tap.json. TỐN TIỀN khi có --bam, phải được người dùng cho phép trước.

  doc.py <tên tập> --tran <đồng>          xem giá, xem lượt, 0đ
  doc.py <tên tập> --tran <đồng> --bam    giá ≤ trần thì bấm 🔊 đúng 1 lần

Lần đầu tự tạo dự án phòng video, mã ghi ở du_an.txt; tap.json để trống «giong» thì tieng.py tự lấy dự án đó.
Chạy lại thì dùng đúng dự án đó và chỉ mua câu chưa có giọng: câu bị đứt lần trước, câu đã sửa lời.
«luot» để trống thì phòng video tự chia lượt ngắn, dặn kiểu «nen».
"""

from __future__ import annotations

import argparse
import contextlib
import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Iterator

from chung import ROOT, Loi, ma_du_an, chay, doc_tap, js

from edge_cdp import Edge

CONG = 8798  # không bao giờ dùng 8765 (app người dùng đang mở)
CHO_MOI_LUOT = 150  # giây không có tin gì mới; tắt máy chủ giữa lúc Google đang đọc là mất tiền lượt đó nên chờ rộng tay
THU_LAI = 2  # số lần bấm «Thử lại, không tốn tiền»
CON_TIENG_CHO = "!document.getElementById('moRetry').hidden"
CHU = "document.getElementById('%s').textContent"


# ---------- phần tính (hàm thuần) ----------
def kich_ban(loi: list[list[str]]) -> str:
    """Mỗi câu 1 cảnh, 1 nhịp: tên cảnh là khóa câu, dòng dưới là lời đọc."""
    return "".join(f"**Câu {k}**\n{t}\n" for k, t in loi)


def bang_lo(d: dict[str, Any]) -> list[dict[str, Any]] | None:
    """Bảng «luot» → mỗi cảnh 1 mục {lo, kieu} cho MotionGiong.lo; None = để phòng video tự chia."""
    return [{"lo": i, "kieu": x.get("kieu", "nen")} for i, x in enumerate(d["luot"]) for _ in x["cau"]] or None


def gia_nut(nhan: str) -> int:
    """Số tiền ghi trên nút 🔊; 0 = mọi câu đã có giọng."""
    if "≈" not in nhan:
        return 0
    so = "".join(c for c in nhan.split("≈")[1] if c.isdigit())
    if not so:
        raise Loi(f"không đọc được giá trên nút «{nhan}»")
    return int(so)


# ---------- máy chủ, trang ----------
@contextlib.contextmanager
def may_chu() -> Iterator[str]:
    """Phòng video chạy riêng cho lệnh này, tắt khi xong."""
    with socket.socket() as s:
        s.settimeout(.5)
        if s.connect_ex(("127.0.0.1", CONG)) == 0:
            raise Loi(f"cổng {CONG} đang bận: một lệnh doc.py khác chưa xong?")
    goc = f"http://127.0.0.1:{CONG}"
    may = subprocess.Popen([sys.executable, "-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", str(CONG)],
                           cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(120):
            with contextlib.suppress(OSError):
                urllib.request.urlopen(goc + "/api/health", timeout=2).close()
                break
            if may.poll() is not None:
                break
            time.sleep(.25)
        else:
            raise Loi("phòng video không khởi động được trong 30 giây")
        if may.poll() is not None:
            raise Loi("phòng video tắt ngay lúc khởi động, thử: python -m uvicorn server:app")
        yield goc
    finally:
        may.terminate()
        may.wait(10)


def _kiem_loi(e: Edge, d: dict[str, Any], bai: str) -> None:
    """Phòng video phải hiểu đúng mỗi câu là 1 cảnh 1 nhịp, đọc đúng từng chữ: sai thì dừng trước khi mua."""
    canh = json.loads(js(e, f"JSON.stringify(MotionCore.parseScript({json.dumps(bai)}).scenes.map((s) => s.beats.map((b) => MotionCore.spokenText(b))))"))
    if len(canh) != len(d["loi"]):
        raise Loi(f"lời có {len(d['loi'])} câu mà phòng video chia thành {len(canh)} cảnh: có câu mang ký hiệu dựng cảnh")
    for (k, t), nhip in zip(d["loi"], canh):
        if len(nhip) != 1 or nhip[0].split() != t.split():
            raise Loi(f"câu {k}: phòng video sẽ đọc «{' / '.join(nhip)}», khác lời «{t}»")


def _mo_du_an(e: Edge, noi: Path, bai: str) -> str:
    """Tạo (lần đầu) hoặc mở lại dự án của tập, đưa lời mới nhất vào ô kịch bản → mã dự án."""
    f = noi / "du_an.txt"
    if not f.is_file():
        f.write_text(js(e, """(async () => {
          const script = %s, scenes = MotionCore.parseScript(script).scenes;
          const r = await fetch('/api/motion/projects', { method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: %s, aspect: '9:16', script, scenes }) });
          const d = await r.json();
          if (!r.ok) throw new Error('không tạo được dự án: ' + JSON.stringify(d).slice(0, 300));
          return d.project.id;
        })()""" % (json.dumps(bai), json.dumps(f"Tập {noi.name}, máy đọc"))), encoding="utf-8")
        js(e, "location.reload(); 0")
        time.sleep(1)
    ma = ma_du_an(noi)
    if not e.cho(f"[...document.querySelectorAll('#moProject option')].some((o) => o.value === {json.dumps(ma)})", 20):
        raise Loi(f"không thấy dự án {ma} (du_an.txt) trong phòng video; dự án đã bị xóa thì xóa du_an.txt để tạo lại")
    # Trang hỏi xác nhận gì thì trả lời «không»: lệnh này không được ghi đè thứ người dùng chưa đồng ý.
    js(e, "window.confirm = () => false; 0")
    da_luu = f"fetch('/api/motion/projects/{ma}').then((r) => r.json()).then((d) => d.project.script)"
    cu = js(e, da_luu)
    # Trang vừa mở còn tự nạp dự án gần nhất và bỏ qua lần chọn lúc đó: chọn lại tới khi đúng dự án của tập đã hiện.
    for _ in range(5):
        js(e, """(() => { const s = document.getElementById('moProject');
          document.getElementById('moScript').value = ''; s.value = %s; s.dispatchEvent(new Event('change')); })(); 0""" % json.dumps(ma))
        if e.cho(f"document.getElementById('moProject').value === {json.dumps(ma)} && document.getElementById('moScript').value === {json.dumps(cu)}", 4):
            break
    else:
        raise Loi("phòng video không mở được dự án: " + js(e, CHU % "moStatus"))
    js(e, """(() => { const o = document.getElementById('moScript'), bai = %s;
      if (o.value !== bai) { o.value = bai; o.dispatchEvent(new Event('input')); } })(); 0""" % json.dumps(bai))
    time.sleep(1.5)  # trang chờ ngừng gõ rồi mới tính lại giá
    if cu != bai:  # lưu ngay: xóa câu, đổi thứ tự thì không phải mua gì, mà tieng.py đọc lời ở dự án đã lưu
        js(e, "document.getElementById('moSave').click(); 0")
        if not e.cho(f"{da_luu}.then((s) => s === {json.dumps(bai)})", 20):
            raise Loi("không lưu được lời mới vào dự án: " + js(e, CHU % "moStatus"))
    return ma


def _cho_xong(e: Edge) -> None:
    """Chờ trang làm xong việc vừa bấm, in các câu báo của trang."""
    cu, dang, han = "", True, time.monotonic() + CHO_MOI_LUOT
    while time.monotonic() < han:
        time.sleep(.5)
        # Nút «Mới» khóa suốt lúc trang bận. Không dựa vào câu báo: cảnh báo «⚠» hiện cả khi còn lượt sau đang mua.
        truoc, dang = dang, js(e, "document.getElementById('moNew').disabled")
        bao = js(e, CHU % "moStatus")
        if bao != cu:  # sang lượt mới thì tính giờ lại: trang có thể chẻ 1 lượt thành nhiều lần gọi
            print("  " + bao, flush=True)
            cu, han = bao, time.monotonic() + CHO_MOI_LUOT
        if not dang and not truoc:  # thấy xong 2 lần liền: kịp in câu báo cuối
            return
    raise Loi(f"quá lâu không xong, dừng ở «{cu}». Chạy lại không có --bam để xem còn thiếu bao nhiêu")


def _bam(e: Edge, ma: str) -> None:
    """Bấm 🔊 đúng 1 lần. Tiếng mua rồi mà trang nạp hay lưu hỏng thì bấm «Thử lại, không tốn tiền» trước khi đóng trang."""
    # Lời mới vừa tới máy chủ thì trang vẫn còn khóa nút thêm một lúc: bấm lúc đó là bấm hụt, không mua gì.
    if not e.cho("!document.getElementById('moNew').disabled && !document.getElementById('moDocHet').disabled", 20):
        raise Loi("phòng video bận quá lâu, chưa bấm mua: " + js(e, CHU % "moStatus"))
    js(e, "document.getElementById('moDocHet').click(); 0")
    _cho_xong(e)
    for _ in range(THU_LAI):
        if js(e, CON_TIENG_CHO):
            js(e, "document.getElementById('moRetry').click(); 0")
            _cho_xong(e)
    if js(e, CON_TIENG_CHO):
        raise Loi(f"tiếng đã mua nhưng chưa ghép được vào dự án; file mới nhất trong workspace_data/motion/{ma}/takes/ là tiếng đó, "
                  "đừng chạy lại --bam (sẽ mua lần nữa) trước khi xử lý")


def doc(noi: Path, d: dict[str, Any], goc: str, tran: int, bam: bool) -> int:
    """Làm trên phòng video đang chạy ở goc → 0 khi đủ giọng hoặc chỉ xem giá, 1 khi còn thiếu hay quá trần."""
    if d["giong"] and ma_du_an(noi) not in [x["du_an"] for x in d["giong"]]:
        raise Loi("tap.json đã ghi «giong» lấy từ dự án khác, mua ở đây tieng.py sẽ không dùng: bỏ mục «giong» rồi chạy lại")
    bai, lo = kich_ban(d["loi"]), bang_lo(d)
    with Edge(goc + "/video.html") as e:
        if not e.cho("!!(window.MotionCore && window.MotionGiong)", 20):
            raise Loi("phòng video không tải xong trong 20 giây")
        _kiem_loi(e, d, bai)
        ma = _mo_du_an(e, noi, bai)
        js(e, f"window.MotionGiong.lo = {json.dumps(lo)}; 0")
        nhan = js(e, CHU % "moDocHet")
        gia = gia_nut(nhan)
        print(f"dự án {ma} · {len(d['loi'])} câu · " + (f"{len(d['luot'])} lượt theo bảng «luot»" if lo else "phòng video tự chia lượt") + f" · {nhan}")
        if not gia:
            print("mọi câu đã có giọng, không mua gì")
            return 0
        if gia > tran:
            print(f"KHÔNG BẤM: giá {gia}đ, trần {tran}đ")
            return 1
        if not bam:
            print(f"GIÁ {gia}đ, chưa bấm (thêm --bam sau khi người dùng cho phép)")
            return 0
        _bam(e, ma)
        con = gia_nut(js(e, CHU % "moDocHet"))
    print(f"CÒN THIẾU giọng (≈ {con}đ): chạy lại lệnh này chỉ mua phần thiếu" if con else f"ĐỦ GIỌNG, làm tiếp: tieng.py {noi.name}")
    return 1 if con else 0


def lam(ds: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="doc.py")
    ap.add_argument("tap")
    ap.add_argument("--tran", type=int, required=True, help="số đồng tối đa cho lần bấm này")
    ap.add_argument("--bam", action="store_true", help="mua thật")
    a = ap.parse_args(ds)
    noi, d = doc_tap(a.tap)
    with may_chu() as goc:
        return doc(noi, d, goc, a.tran, a.bam)


if __name__ == "__main__":
    sys.exit(chay(lam, __doc__ or ""))
