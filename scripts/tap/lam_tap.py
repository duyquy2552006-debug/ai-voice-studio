"""Làm 1 tập bằng 1 lệnh: tự biết bước nào đã cũ, chỉ làm lại bước đó. Mọi bước 0đ, chỉ «giong» tốn tiền và luôn hỏi.

  lam_tap.py <tập>               xem tập đang tới đâu, bước kế là gì (không làm gì)
  lam_tap.py <tập> phac [ô …]    phim phác: tranh đứng yên, phụ đề (phac.py)
  lam_tap.py <tập> gia           xem giá đọc giọng, không mua
  lam_tap.py <tập> giong         xem giá, hỏi, gõ số tiền tối đa thì mới mua. Không có người gõ thì chỉ in giá;
                                 người dùng đã đồng ý trong chat: giong --dong-y <số đồng tối đa>
  lam_tap.py <tập> nhap          ghép tiếng → vẽ 3D nháp → video/<tên>-nhap.mp4 để xem và chê
  lam_tap.py <tập> that          ghép tiếng → soát tiếng → vẽ 3D thật → soát hết → video/<tên>.mp4 + .srt

Bước nào hỏng thì dừng ở đó; sửa xong chạy lại đúng lệnh này, phần đã xong không làm lại.
Cần làm lẻ 1 bước (vẽ 1 cảnh, soi ảnh) thì vẫn gọi blender.py, soi.py, soi_phim.py… như cũ.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path


def _dung_python() -> None:
    """Gõ bằng Python nào cũng được: chuyển sang Python của dự án, đọc chữ Việt bằng UTF-8 (cả ffmpeg và lệnh con)."""
    goc = Path(__file__).resolve().parents[2]
    py = goc / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv_unix/bin/python")
    if sys.flags.utf8_mode and (not py.is_file() or Path(sys.prefix).resolve() == py.parents[1].resolve()) or os.environ.get("AVS_LAM_TAP"):
        return
    env = {**os.environ, "PYTHONUTF8": "1", "AVS_LAM_TAP": "1"}
    sys.exit(subprocess.call([str(py) if py.is_file() else sys.executable, __file__, *sys.argv[1:]], env=env))


if __name__ == "__main__":
    _dung_python()

from chung import HTTPException, Loi, chay, doc_cau, doc_phim, doc_tap, ma_du_an, nhac_dau_giong  # noqa: E402

import blender  # noqa: E402
import doc  # noqa: E402
import phac  # noqa: E402
import soat  # noqa: E402
import tieng  # noqa: E402
import xuat  # noqa: E402
from routes import motion_store  # noqa: E402

BUOC = ("phac", "gia", "giong", "nhap", "that")


# ---------- bước nào đã cũ ----------
def _tieng_cu(noi: Path) -> str:
    """Vì sao phải ghép lại tiếng, "" = còn mới."""
    if thieu := [f for f in ("giong.wav", "tron.wav") if not (noi / f).is_file()]:
        return f"thiếu {', '.join(thieu)}"
    try:
        doc_cau(noi)
    except Loi as exc:
        return str(exc).split(", chạy")[0]
    return ""


def _giong_cu(noi: Path, d: dict) -> tuple[list[str], list[str]]:
    """(câu đổi lời mà dự án giọng còn lời cũ, câu có vẻ chưa đọc). Tập tự khai «giong» từ nhiều dự án thì không so."""
    ma = ma_du_an(noi)
    if not ma or [x["du_an"] for x in d["giong"]] != [ma] or d["giong"][0]["cau"] != [k for k, _ in d["loi"]]:
        return [], []
    try:
        p = motion_store.load_project(ma)
    except HTTPException:  # dự án đã xóa: để bước ghép tiếng báo
        return [], []
    nhip = [(b["say"] or b["text"]).split() for c in p["scenes"] for b in c["beats"]]
    if len(nhip) != len(d["loi"]):
        return ["(số câu đã đổi)"], []
    chu = lambda x: re.findall(r"[^\W_]+", x.lower())  # noqa: E731
    da_doc = [chu(s["key"]) for s in p["segments"]]
    so = [(k, t, n) for (k, t), n in zip(d["loi"], nhip) if k not in d["bo_cum"]]  # câu bỏ cụm thì vốn khác lời đã đọc, tieng.py tự kiểm
    return [k for k, t, n in so if t.split() != n], [k for k, t, _ in so if chu(t) not in da_doc]


def _nhac_giong(noi: Path) -> str:
    """Tập ghép từ trước khi có dấu giọng: chỉ nhắc. Không tự ghép lại, vì tập cũ có khi trộn nhạc bằng script riêng."""
    try:
        return nhac_dau_giong(noi, doc_cau(noi))
    except Loi:
        return ""


def _khung_cu(noi: Path, that: bool) -> str:
    """Vì sao phải vẽ lại 3D, "" = còn mới hoặc tập 2D."""
    try:
        p = doc_phim(noi)
    except Loi as exc:
        return str(exc).split(", chạy")[0]
    return "khung đang là bản nháp" if that and p and p["nhap"] else ""


def _video_cu(noi: Path, f: Path) -> str:
    if not f.is_file():
        return "chưa xuất"
    moi = [x for x in ("tap.json", "cau.json", "canh.json", "canh.js", "khung/khung.json") if (noi / x).is_file() and (noi / x).stat().st_mtime > f.stat().st_mtime]
    return f"cũ hơn {', '.join(moi)}" if moi else ""


def tinh_trang(noi: Path, d: dict) -> int:
    lenh, muc = f"lam_tap.py {noi.name}", []
    if not d["giong"]:
        print(f"TẬP {noi.name}\n  · giọng: chưa có\nBƯỚC KẾ: {lenh} phac (xem trước, 0đ), rồi {lenh} gia")
        return 0
    cu_tieng = _tieng_cu(noi)
    doi, thieu = _giong_cu(noi, d)
    if doi or thieu and cu_tieng:
        print(f"TẬP {noi.name}\n  · giọng: CŨ, " + (f"đã đổi lời câu {', '.join(doi)}" if doi else f"chưa có giọng câu {', '.join(thieu)}") + f"\nBƯỚC KẾ: {lenh} gia")
        return 0
    cu_khung = "chờ ghép tiếng" if cu_tieng and (noi / "canh.json").is_file() else "" if cu_tieng else _khung_cu(noi, False)
    muc.append(f"tiếng: {f'CŨ ({cu_tieng})' if cu_tieng else _nhac_giong(noi) or 'mới'}")
    if (noi / "canh.json").is_file():
        muc.append(f"khung 3D: {f'CŨ ({cu_khung})' if cu_khung else 'bản nháp' if _khung_cu(noi, True) else 'bản thật'}")
    video = {b: _video_cu(noi, noi / "video" / f"{d['ten']}{duoi}.mp4") for b, duoi in (("nhap", "-nhap"), ("that", ""))}
    muc += [f"video {'nháp' if b == 'nhap' else 'thật'}: {v or 'mới'}" for b, v in video.items()]
    print(f"TẬP {noi.name}\n" + "\n".join(f"  · {x}" for x in muc))
    khung_that = (noi / "canh.json").is_file() and not cu_tieng and not _khung_cu(noi, True)  # đã qua bước nháp rồi
    if not (cu_tieng or cu_khung or video["that"]):
        print("BƯỚC KẾ: người dùng xem và đăng")
    else:
        print(f"BƯỚC KẾ: {lenh} " + ("nhap" if cu_tieng or cu_khung or video["nhap"] and not khung_that else "that"))
    return 0


# ---------- các bước ----------
def lam_video(noi: Path, d: dict, that: bool) -> int:
    ten, nhap = noi.name, [] if that else ["--nhap"]
    if not d["giong"]:
        raise Loi(f"tập «{ten}» chưa có giọng, xem giá trước: lam_tap.py {ten} gia")
    if doi := _giong_cu(noi, d)[0]:
        raise Loi(f"câu {', '.join(doi)} đã đổi lời mà giọng còn của lời cũ, xem giá đọc lại: lam_tap.py {ten} gia")
    if vi_sao := _tieng_cu(noi):
        print(f"GHÉP TIẾNG: {vi_sao}", flush=True)
        try:
            tieng.lam([ten])
        except Loi as exc:
            raise Loi(f"{exc}. Thiếu giọng thì xem giá: lam_tap.py {ten} gia") from exc
    elif nhac := _nhac_giong(noi):
        print(f"  · {nhac}", flush=True)
    if vi_sao := _khung_cu(noi, that):
        if that and soat.soat(noi, doc_cau(noi), chi_tieng=True):  # sửa tiếng là phải vẽ lại: soát trước khi tốn giờ vẽ
            print("DỪNG, chưa vẽ: sửa các lỗi tiếng trên trước, hoặc ghi lý do vào bo_qua.json")
            return 1
        print(f"VẼ 3D: {vi_sao}", flush=True)
        if blender.lam([ten, *nhap]):
            return 1
    if xuat.lam([ten, *nhap]):
        return 1
    if not that:
        print(f"XONG BẢN NHÁP. Bước kế: xem và chê, rồi chấm: cham_video.py video {noi / 'video' / (d['ten'] + '-nhap.mp4')}\n"
              f"Sửa hết lời chê đúng thì: lam_tap.py {ten} that")
    else:
        print("XONG BẢN THẬT. Bước kế: người dùng xem và đăng")
    return 0


def _hoi(cau: str) -> str | None:
    """Câu trả lời gõ tay; None khi không có người ngồi gõ (lệnh do Claude chạy)."""
    if not sys.stdin or not sys.stdin.isatty():
        return None
    try:
        return input(cau)
    except EOFError:
        return None


def mua_giong(ten: str, them: list[str]) -> int:
    if them:
        if len(them) != 2 or them[0] != "--dong-y" or not them[1].isdigit() or not int(them[1]):
            raise Loi("mua giọng: «giong» rồi gõ số tiền, hoặc «giong --dong-y <số đồng tối đa>» khi người dùng đã đồng ý")
        return doc.lam([ten, "--tran", them[1], "--bam"])
    if not doc.lam([ten, "--tran", "0"]):  # 0đ: chỉ đổi thứ tự câu, xóa câu… thì lưu luôn, trần 0 nên không mất tiền
        return doc.lam([ten, "--tran", "0", "--bam"])
    tra = _hoi("Mua thật? Gõ số đồng tối đa rồi Enter; chỉ Enter là không mua: ")
    so = (tra or "").strip().replace(".", "").replace(",", "")
    if not so.isdigit() or not int(so):
        print("CHƯA MUA." + (f" Hỏi người dùng; đồng ý thì: lam_tap.py {ten} giong --dong-y <số đồng tối đa>" if tra is None else ""))
        return 1
    return doc.lam([ten, "--tran", so, "--bam"])


def lam(ds: list[str]) -> int:
    ten, buoc, them = ds[0], ds[1] if len(ds) > 1 else "", ds[2:]
    if buoc and buoc not in BUOC:
        raise Loi(f"không có bước «{buoc}», chỉ có: {', '.join(BUOC)}")
    if buoc == "phac":
        return phac.lam([ten, *them])
    if them and buoc != "giong":
        raise Loi(f"không hiểu «{' '.join(them)}», bước «{buoc}» không cần gì thêm")
    noi, d = doc_tap(ten)
    if buoc == "gia":
        if not doc.lam([ten, "--tran", "0"]):
            print(f"0đ. Vừa đổi lời hay thứ tự câu thì lưu vào dự án giọng: lam_tap.py {ten} giong")
        return 0
    if buoc == "giong":
        return mua_giong(ten, them)
    return lam_video(noi, d, buoc == "that") if buoc else tinh_trang(noi, d)


if __name__ == "__main__":
    sys.exit(chay(lam, __doc__ or ""))
