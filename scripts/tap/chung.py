"""Phần dùng chung của bộ làm tập video: chỗ để dữ liệu, đọc tap.json, mở trang vẽ.

Mỗi tập 1 thư mục workspace_data/tap/<tên>/ (không vào git), viết tay 2 file:
  tap.json  lời, giọng lấy từ dự án nào, quãng nghỉ, tiếng động
  canh.js   const CANH = {khóa câu: (t, u) => vẽ}, t = giây của video, u = giây từ đầu câu
Máy tự sinh: giong.wav, tron.wav, cau.json (tieng.py) · soi.png (soi.py) · video/ (xuat.py).
Tập 3D thêm canh.json (viết tay, mẫu ở blender.py) → khung/ (blender.py); canh.js gọi phim() để lót khung đó.

tap.json: {"ten": "ten-file", "loi": [["K1", "lời câu 1"], …], "giong": [{"du_an": mã dự án phòng video, "cau": ["K1", null, …]}],
  "vai": {"cuc-lo": {"cau": ["K2"], "cao": nửa cung cao thêm (-12–12), "nhanh": 1.1}}, vai nào không khai thì đọc bằng giọng gốc,
  "bo_cum": {"K2": "cụm chữ cắt khỏi giọng đã đọc"}, "nghi": {"K1": giây nghỉ sau câu}, "nghi_thuong": .28, "dau": .25, "cuoi": 2,
  "toi_da": 3.6 (tiếng/giây, 2–6; câu người kể nhanh hơn thì tieng.py tự hãm; không ghi = giữ nguyên),
  "video_dai": true (bản dài: soat.py cho tới 1 giờ thay vì 3 phút),
  "luot": [{"cau": ["K1", "K2"], "kieu": "hai"}] (câu nào chung 1 lượt đọc; kieu không ghi = "nen"; khai thì phải đủ mọi câu, đúng thứ tự),
  "tieng_dong": [{"cau": "K1", "tai": "cụm từ | để trống = đầu câu | $ = cuối câu", "them": -.1, "am": "vut", "to": .3, "lap": 3, "cach": .4}],
  "nhac": [nhạc và tiếng nền, mẫu ở đầu nhac.py]}
«cau» của giọng xếp đúng thứ tự nhịp trong dự án, null = bỏ nhịp đó; câu có ở 2 dự án thì lấy dự án sau.
Không ghi «giong» mà thư mục tập có du_an.txt (mã dự án do doc.py ghi) thì lấy dự án đó, mỗi câu 1 nhịp theo đúng thứ tự lời.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

DAY = Path(__file__).resolve().parent
ROOT = DAY.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from fastapi import HTTPException  # noqa: E402

import vi_text  # noqa: E402
from edge_cdp import Edge  # noqa: E402

TAP = ROOT / "workspace_data" / "tap"
CO = {"ten", "loi", "giong", "bo_cum", "vai", "nghi", "nghi_thuong", "dau", "cuoi", "tieng_dong", "nhac", "toi_da", "luot", "video_dai"}
TOI_DA = (2, 6)  # khoảng hợp lệ của «toi_da»: ngoài khoảng này tiếng Việt nghe lê thê hoặc hãm không còn tác dụng
NHAN_VAT_CAO = 2  # nửa cung: đổi giọng từ mức này là nhân vật (đọc nhanh tùy ý); thấp hơn vẫn là người kể


class Loi(Exception):
    """Lỗi báo thẳng cho người dùng, không cần vết chương trình."""


def _so(x: Any, a: float, b: float) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and a <= x <= b


def thu_muc(ten: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", ten) or not (TAP / ten / "tap.json").is_file():
        raise Loi(f"không thấy tập «{ten}» (cần {TAP / ten / 'tap.json'})")
    return TAP / ten


def _doc_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise Loi(f"không đọc được {path.name}: {exc}") from exc


def kiem_tap(d: Any) -> dict[str, Any]:
    """tap.json đúng mẫu → trả lại kèm giá trị mặc định. Sai thì nói rõ sai chỗ nào."""
    if not isinstance(d, dict) or not set(d) <= CO:
        raise Loi(f"tap.json có mục lạ: {sorted(set(d) - CO) if isinstance(d, dict) else d}")
    d = {"giong": [], "bo_cum": {}, "vai": {}, "nghi": {}, "nghi_thuong": .28, "dau": .25, "cuoi": 2.0, "tieng_dong": [], "nhac": [], "toi_da": None, "luot": [], "video_dai": False, **d}
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", str(d.get("ten") or "")):
        raise Loi("tap.json: «ten» chỉ gồm chữ không dấu, số, gạch ngang (thành tên file video)")
    loi = d.get("loi")
    if not isinstance(loi, list) or not loi or not all(isinstance(x, list) and len(x) == 2 and all(isinstance(s, str) and s.strip() for s in x) for x in loi):
        raise Loi("tap.json: «loi» phải là danh sách [khóa câu, lời]")
    khoa = [k for k, _ in loi]
    if len(set(khoa)) < len(khoa):
        raise Loi("tap.json: «loi» có 2 câu trùng khóa")
    for muc in ("bo_cum", "nghi"):
        if la := set(d[muc]) - set(khoa):
            raise Loi(f"tap.json: «{muc}» nhắc câu không có trong lời: {sorted(la)}")
    kiem_vai(d["vai"], khoa)
    if d["toi_da"] is not None and not _so(d["toi_da"], *TOI_DA):
        raise Loi(f"tap.json: «toi_da» là số tiếng/giây từ {TOI_DA[0]} đến {TOI_DA[1]}")
    if not isinstance(d["video_dai"], bool):
        raise Loi("tap.json: «video_dai» chỉ nhận true hoặc false")
    d["luot"] = kiem_luot(d["luot"], khoa)
    if d["nhac"] != []:
        import nhac  # nạp muộn: nhac.py cần chung.py
        nhac.kiem(d["nhac"])
    return d


def kieu_dan() -> set[str]:
    """Các kiểu dặn đọc, nguồn duy nhất là KIEU của routes/motion_read.py. Nạp muộn: chỉ tập có khai «luot» mới cần."""
    from routes import motion_read
    return set(motion_read.KIEU)


def kiem_luot(luot: Any, khoa: list[str]) -> list[dict[str, Any]]:
    """Bảng lượt đọc đúng mẫu → trả lại, lượt nào cũng có «kieu»."""
    if not isinstance(luot, list) or not all(isinstance(x, dict) and set(x) <= {"cau", "kieu"} and isinstance(x.get("cau"), list) and x["cau"]
                                             and all(isinstance(k, str) for k in x["cau"]) for x in luot):
        raise Loi("tap.json: «luot» phải là [{cau: [khóa câu, ít nhất 1], kieu}]")
    if not luot:
        return []
    hop_le = kieu_dan()
    if la := [x["kieu"] for x in luot if "kieu" in x and not (isinstance(x["kieu"], str) and x["kieu"] in hop_le)]:
        raise Loi(f"tap.json: «luot» có kieu lạ {la}, chỉ nhận {sorted(hop_le)}")
    noi = [k for x in luot for k in x["cau"]]
    if noi != khoa:
        thieu = [k for k in khoa if k not in noi]
        thua = [k for i, k in enumerate(noi) if k not in khoa or k in noi[:i]]
        sai = [f"thiếu câu {', '.join(thieu)}"] if thieu else []
        sai += [f"thừa câu {', '.join(thua)}"] if thua else []
        if not sai:
            a, b = next((a, b) for a, b in zip(noi, khoa) if a != b)
            sai = [f"sai thứ tự: gặp {a} ở chỗ của {b}"]
        raise Loi("tap.json: «luot» phải đủ mọi câu, đúng thứ tự như «loi»; " + "; ".join(sai))
    return [{"kieu": "nen", **x} for x in luot]


def nhan_vat(vai: dict[str, Any]) -> set[str]:
    """Khóa các câu của nhân vật (vai đổi cao rõ rệt). Vai chỉ chỉnh nhẹ cho chính câu người kể thì không tính."""
    return {k for v in vai.values() if abs(v.get("cao", 0)) >= NHAN_VAT_CAO for k in v["cau"]}


def so_tieng(chu: str) -> int:
    """Số tiếng khi đọc: số và đơn vị đổi ra chữ, dấu đứng riêng không tính. Số còn sót (năm 2024) ước mỗi chữ số 1 tiếng."""
    return sum(max(1, sum(c.isdigit() for c in x)) for x in vi_text.normalize_vietnamese_for_tts(chu).split() if any(c.isalnum() for c in x))


def toc_do(chu: str, giay: float) -> float:
    """Tiếng/giây khi đọc thành lời."""
    return so_tieng(chu) / giay


def kiem_vai(vai: Any, khoa: list[str]) -> None:
    da: set[str] = set()
    if not isinstance(vai, dict):
        raise Loi("tap.json: «vai» phải là {tên vai: {cau, cao, nhanh}}")
    for ten, v in vai.items():
        if not isinstance(v, dict) or not set(v) <= {"cau", "cao", "nhanh"} or not isinstance(v.get("cau"), list) or not _so(v.get("cao", 0), -12, 12) or not _so(v.get("nhanh", 1), .5, 2):
            raise Loi(f"tap.json: vai «{ten}» cần cau: [khóa câu], cao: -12 đến 12, nhanh: 0.5 đến 2")
        if la := [k for i, k in enumerate(v["cau"]) if k not in khoa or k in da or k in v["cau"][:i]]:
            raise Loi(f"tap.json: vai «{ten}» nhắc câu không có trong lời, ghi 2 lần hoặc đã thuộc vai khác: {la}")
        da |= set(v["cau"])


def ma_du_an(noi: Path) -> str:
    f = noi / "du_an.txt"
    return f.read_text(encoding="utf-8-sig").strip() if f.is_file() else ""


def doc_tap_tai(noi: Path) -> dict[str, Any]:
    """tap.json của thư mục tập, đã kiểm; «giong» trống thì lấy dự án ghi ở du_an.txt."""
    d = kiem_tap(_doc_json(noi / "tap.json"))
    if not d["giong"] and (ma := ma_du_an(noi)):
        d["giong"] = [{"du_an": ma, "cau": [k for k, _ in d["loi"]]}]
    return d


def doc_tap(ten: str) -> tuple[Path, dict[str, Any]]:
    noi = thu_muc(ten)
    return noi, doc_tap_tai(noi)


def dau_tap(noi: Path) -> str:
    """Dấu của tap.json lúc ghép tiếng: sửa lời, quãng nghỉ, tiếng động mà quên ghép lại thì bị chặn.
    Giọng lấy theo du_an.txt thì đổi dự án cũng phải ghép lại; tập tự ghi «giong» giữ dấu như cũ."""
    them = "" if _doc_json(noi / "tap.json").get("giong") else ma_du_an(noi)
    return hashlib.sha256((noi / "tap.json").read_bytes() + them.encode()).hexdigest()[:16]


def dau_giong(noi: Path) -> str:
    """Dấu của giọng trong các dự án phòng video mà tập lấy: đọc lại, kéo mốc, sửa lời là đổi. Dự án đã xóa thì rỗng."""
    from routes import motion_store
    ra = []
    for ma in dict.fromkeys(x["du_an"] for x in doc_tap_tai(noi)["giong"]):
        try:
            p = motion_store.load_project(ma)
        except HTTPException as exc:
            if exc.status_code not in (400, 404):
                raise
            return ""
        ra.append([ma, [[s[k] for k in ("take", "in", "out", "gain", "key", "beats")] for s in p["segments"]], [[[b["text"], b["say"]] for b in c["beats"]] for c in p["scenes"]]])
    return hashlib.sha256(json.dumps(ra, ensure_ascii=False).encode()).hexdigest()[:16]


def nhac_dau_giong(noi: Path, du: dict[str, Any]) -> str:
    """Tập ghép từ trước khi có dấu giọng: không biết giọng có đổi không, chỉ nhắc."""
    return "" if "giong_goc" in du else f"tiếng ghép bằng bản cũ, không biết có đúng giọng mới nhất không; chắc ăn thì chạy lại: tieng.py {noi.name}"


def doc_cau(noi: Path) -> dict[str, Any]:
    """{"goc", "dai", "cau": [{"k", "tu", "den", "loi", "vai" (nếu có), "chu": [[chữ, giây]]}]} do tieng.py ghi."""
    if not (noi / "cau.json").is_file():
        raise Loi(f"chưa ghép tiếng, chạy: tieng.py {noi.name}")
    du = _doc_json(noi / "cau.json")
    if du.get("goc") != dau_tap(noi):
        raise Loi(f"tap.json đã đổi sau lần ghép tiếng cuối, chạy lại: tieng.py {noi.name}")
    if du.get("giong_goc") and (nay := dau_giong(noi)) and nay != du["giong_goc"]:
        raise Loi(f"giọng đã đọc lại hoặc sửa mốc sau lần ghép tiếng cuối, chạy lại: tieng.py {noi.name}")
    return du


def dau_phim(noi: Path) -> str:
    """Dấu của mọi thứ quyết định khung 3D khớp giờ nào: cau.json, canh.json, giong.wav."""
    h = hashlib.sha256()
    for f in ("cau.json", "canh.json", "giong.wav"):
        if not (noi / f).is_file():
            raise Loi(f"thiếu {f} của tập «{noi.name}»")
        h.update((noi / f).read_bytes() + b"\0")
    return h.hexdigest()[:16]


def dau_file(x: bytes) -> str:
    return hashlib.sha256(x).hexdigest()[:16]


def doc_mat(thu: Path) -> list[Any]:
    """mat.json của 1 cảnh: ô mặt từng khung. Chưa có hoặc ghi dở thì coi như rỗng."""
    try:
        ra = json.loads((thu / "mat.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    return ra if isinstance(ra, list) else []


def doc_phim(noi: Path) -> dict[str, Any] | None:
    """khung.json của tập 3D, kèm ô mặt và đường dẫn ảnh cho trang vẽ. Tập không có canh.json → None."""
    if not (noi / "canh.json").is_file():
        return None
    lai = f"chạy lại: blender.py {noi.name}"
    if not (noi / "khung" / "khung.json").is_file():
        raise Loi(f"chưa vẽ đủ khung 3D, {lai}")
    p = _doc_json(noi / "khung" / "khung.json")
    if p.get("goc") != dau_phim(noi):
        raise Loi(f"lời, giọng hoặc canh.json đã đổi sau lần vẽ khung cuối, {lai}")
    if lech := [f for f, dau in p.get("kho", {"(bảng khung bản cũ)": ""}).items() if not (TAP / f).is_file() or dau_file((TAP / f).read_bytes()) != dau]:
        raise Loi(f"kho 3D đã đổi sau lần vẽ khung cuối ({', '.join(lech[:3])}), {lai}")
    for c in p["canh"]:
        mat = doc_mat(noi / "khung" / c["thu_muc"])
        if len(mat) < c["khung"]:
            raise Loi(f"cảnh {c['ten']} thiếu khung hoặc mat.json, {lai}")
        c["mat"] = mat[:c["khung"]]
    return {**p, "goc_anh": (noi / "khung").resolve().as_uri() + "/"}


def js(e: Edge, expr: str) -> Any:
    """Như e.js, nhưng lỗi của trang chỉ còn 1 câu."""
    try:
        return e.js(expr)
    except RuntimeError as exc:
        raise Loi(str(exc).removeprefix("JS lỗi: ").splitlines()[0]) from exc


def mo_trang(noi: Path, du: dict[str, Any]) -> Edge:
    """Edge chạy ẩn đã nạp cảnh + giờ đọc của tập, sẵn sàng render(t)."""
    if not (noi / "canh.js").is_file():
        raise Loi(f"tập «{noi.name}» chưa có canh.js")
    phim = doc_phim(noi)
    # Trang mở bằng file://: không có cờ này thì ảnh khung làm canvas bị «bẩn», máy soát không đọc được điểm ảnh.
    e = Edge((DAY / "video.html").as_uri(), co=["--allow-file-access-from-files"] if phim else None)
    try:
        if not e.cho("window.READY === true", 20):
            raise Loi("trang vẽ không tải xong trong 20 giây (thiếu phông chữ?)")
        js(e, (noi / "canh.js").read_text(encoding="utf-8") + "\n;0")
        if phim:
            js(e, f"datPhim({json.dumps(phim)}); 0")
        js(e, f"datMoc({json.dumps(du)}); 0")
    except BaseException:
        e.dong()
        raise
    return e


def chay(viec: Callable[[list[str]], Any], cach_dung: str) -> int:
    """Vỏ của mỗi lệnh: in được chữ Việt, lỗi quen thuộc chỉ in 1 dòng."""
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        print(cach_dung.strip())
        return 2
    try:
        return int(viec(sys.argv[1:]) or 0)
    except (Loi, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"LOI: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        if (chi_tiet := getattr(exc, "detail", None)) is None:  # HTTPException của routes/
            raise
        print(f"LOI: {chi_tiet}", file=sys.stderr)
        return 1
