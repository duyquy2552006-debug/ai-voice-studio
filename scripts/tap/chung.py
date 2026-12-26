"""Phần dùng chung của bộ làm tập video: chỗ để dữ liệu, đọc tap.json, mở trang vẽ.

Mỗi tập 1 thư mục workspace_data/tap/<tên>/ (không vào git), viết tay 2 file:
  tap.json  lời, giọng lấy từ dự án nào, quãng nghỉ, tiếng động
  canh.js   const CANH = {khóa câu: (t, u) => vẽ}, t = giây của video, u = giây từ đầu câu
Máy tự sinh: giong.wav, tron.wav, cau.json (tieng.py) · soi.png (soi.py) · video/ (xuat.py).

tap.json: {"ten": "ten-file", "loi": [["K1", "lời câu 1"], …], "giong": [{"du_an": mã dự án phòng video, "cau": ["K1", null, …]}],
  "vai": {"cuc-lo": {"cau": ["K2"], "cao": nửa cung cao thêm (-12–12), "nhanh": 1.1}}, vai nào không khai thì đọc bằng giọng gốc,
  "bo_cum": {"K2": "cụm chữ cắt khỏi giọng đã đọc"}, "nghi": {"K1": giây nghỉ sau câu}, "nghi_thuong": .28, "dau": .25, "cuoi": 2,
  "tieng_dong": [{"cau": "K1", "tai": "cụm từ | để trống = đầu câu | $ = cuối câu", "them": -.1, "am": "vut", "to": .3, "lap": 3, "cach": .4}]}
«cau» của giọng xếp đúng thứ tự nhịp trong dự án, null = bỏ nhịp đó; câu có ở 2 dự án thì lấy dự án sau.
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

from edge_cdp import Edge  # noqa: E402

TAP = ROOT / "workspace_data" / "tap"
CO = {"ten", "loi", "giong", "bo_cum", "vai", "nghi", "nghi_thuong", "dau", "cuoi", "tieng_dong"}


class Loi(Exception):
    """Lỗi báo thẳng cho người dùng, không cần vết chương trình."""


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
    d = {"giong": [], "bo_cum": {}, "vai": {}, "nghi": {}, "nghi_thuong": .28, "dau": .25, "cuoi": 2.0, "tieng_dong": [], **d}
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
    return d


def kiem_vai(vai: Any, khoa: list[str]) -> None:
    so = lambda x, a, b: isinstance(x, (int, float)) and not isinstance(x, bool) and a <= x <= b  # noqa: E731
    da: set[str] = set()
    if not isinstance(vai, dict):
        raise Loi("tap.json: «vai» phải là {tên vai: {cau, cao, nhanh}}")
    for ten, v in vai.items():
        if not isinstance(v, dict) or not set(v) <= {"cau", "cao", "nhanh"} or not isinstance(v.get("cau"), list) or not so(v.get("cao", 0), -12, 12) or not so(v.get("nhanh", 1), .5, 2):
            raise Loi(f"tap.json: vai «{ten}» cần cau: [khóa câu], cao: -12 đến 12, nhanh: 0.5 đến 2")
        if la := [k for k in v["cau"] if k not in khoa or k in da]:
            raise Loi(f"tap.json: vai «{ten}» nhắc câu không có trong lời hoặc đã thuộc vai khác: {la}")
        da |= set(v["cau"])


def doc_tap(ten: str) -> tuple[Path, dict[str, Any]]:
    noi = thu_muc(ten)
    return noi, kiem_tap(_doc_json(noi / "tap.json"))


def dau_tap(noi: Path) -> str:
    """Dấu của tap.json lúc ghép tiếng: sửa lời, quãng nghỉ, tiếng động mà quên ghép lại thì bị chặn."""
    return hashlib.sha256((noi / "tap.json").read_bytes()).hexdigest()[:16]


def doc_cau(noi: Path) -> dict[str, Any]:
    """{"goc", "dai", "cau": [{"k", "tu", "den", "loi", "vai" (nếu có), "chu": [[chữ, giây]]}]} do tieng.py ghi."""
    if not (noi / "cau.json").is_file():
        raise Loi(f"chưa ghép tiếng, chạy: tieng.py {noi.name}")
    du = _doc_json(noi / "cau.json")
    if du.get("goc") != dau_tap(noi):
        raise Loi(f"tap.json đã đổi sau lần ghép tiếng cuối, chạy lại: tieng.py {noi.name}")
    return du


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
    e = Edge((DAY / "video.html").as_uri())
    try:
        if not e.cho("window.READY === true", 20):
            raise Loi("trang vẽ không tải xong trong 20 giây (thiếu phông chữ?)")
        js(e, (noi / "canh.js").read_text(encoding="utf-8") + "\n;0")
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
