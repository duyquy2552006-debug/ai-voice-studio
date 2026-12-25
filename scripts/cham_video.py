"""Cổng 4 sao: nhờ Gemini gói Pro (`agy`, 0đ) chấm lời đọc hoặc video, mỗi thứ 3 lần rồi lấy điểm giữa.

  cham_video.py loi <file.txt> [file2.txt …]   chấm lời (nhiều bản cùng lúc: xếp hạng); dòng «[tên đoạn]» bị bỏ qua
  cham_video.py video <file.mp4> [file2.mp4 …] chấm hình + so lời với file .srt cùng tên

Lời / video được gửi cho Google: chỉ chạy cho video thuộc kế hoạch đã duyệt (docs/DECISIONS.md, 25/12/2026).
Điểm AI chỉ để lọc, người dùng xem và cho ≥ 4 sao mới là đạt thật (docs/PRODUCT.md).
Mã thoát: 0 = có bản ĐẠT · 1 = chưa bản nào đạt · 2 = chưa chấm được.
Thêm tiêu chí: thêm 1 dòng ở LOI hoặc HINH và 1 dòng trong scripts/prompts/cham_*.txt.
"""

from __future__ import annotations

import argparse
import re
import shutil
import statistics
import sys
import tempfile
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import agy_cli  # noqa: E402
import dsp  # noqa: E402
import vi_text  # noqa: E402
from routes import motion_review, review_text  # noqa: E402

PROMPTS = ROOT / "scripts" / "prompts"
LOI = {"mo_dau": "Mở đầu", "to_mo": "Tò mò", "de_hieu": "Dễ hiểu", "y_rieng": "Ý riêng", "dang_nho": "Đáng nhớ"}
HINH = {"minh_hoa": "Minh họa", "bo_cuc": "Bố cục", "de_doc": "Dễ đọc", "nhip": "Nhịp", "khop_tieng": "Khớp tiếng"}
LAN, CAN = 3, 2  # chấm 3 lần, cần ít nhất 2 lần đủ mục
MUC_DAT, SAN = 4.0, 3  # trung bình tối thiểu, điểm thấp nhất cho 1 mục
CUNG_LUC = 9  # số lượt agy chạy cùng lúc (3 bản × 3 lần); chủ yếu là chờ mạng
MAX_LOI = 20_000  # ký tự

Luot = dict[str, Any]  # {"diem": {mục: 1–5}, "luat": [câu/đoạn phạm luật], "loi": [chỗ nên sửa]}


# ---------- phần tính (hàm thuần) ----------
def bo_ten_doan(text: str) -> str:
    """Chỉ giữ lời đọc: bỏ dòng «[tên đoạn]» và thẻ <short pause>…; gộp dấu rời (chữ chép từ Mac, PDF) cho khớp chữ AI chép lại."""
    text = vi_text.INLINE_TAG_PATTERN.sub(" ", unicodedata.normalize("NFC", text))
    return "\n".join(" ".join(ln.split()) for ln in text.splitlines() if ln.strip() and not re.fullmatch(r"\[[^\]]*\]", ln.strip()))


def _tieng(text: str) -> str:
    return " " + " ".join(re.findall(r"\w+", unicodedata.normalize("NFC", text).lower())) + " "


def doc_loi(raw: Any, bai: str) -> Luot:
    """Câu trả lời chấm lời → Luot. Điểm nào không kèm câu có thật trong bài thì bỏ: AI phải chỉ ra được bằng chứng."""
    raw = raw if isinstance(raw, dict) else {}
    diem, co = raw.get("diem") if isinstance(raw.get("diem"), dict) else {}, _tieng(bai)
    out: Luot = {"diem": {}, "luat": None, "loi": []}
    for k in LOI:
        o = diem.get(k) if isinstance(diem.get(k), dict) else {}
        cau = _tieng(o["cau"]) if isinstance(o.get("cau"), str) else " "
        if type(o.get("diem")) is int and 1 <= o["diem"] <= 5 and cau.strip() and cau in co:
            out["diem"][k] = o["diem"]
    if isinstance(khuyen := raw.get("khuyen"), list):
        cau = [c.get("cau") if isinstance(c, dict) else c for c in khuyen]
        cau = [c for c in cau if isinstance(c, str) and c.strip()]
        if cau or not khuyen:  # có mục mà đọc không ra thì không được hiểu là «không dính luật»
            out["luat"] = [f"khuyên như chuyên gia: «{c}»" for c in cau]
    for x in raw.get("loi") if isinstance(raw.get("loi"), list) else []:
        if isinstance(x, dict) and all(isinstance(x.get(k), str) for k in ("cau", "gi", "sua")):
            out["loi"].append(f"«{x['cau']}»: {x['gi']} → {x['sua']}")
    return out


def doc_hinh(raw: Any, giay: float) -> Luot:
    """Câu trả lời chấm hình → Luot. Thiếu câu nào về luật thì coi như chưa trả lời phần luật."""
    got = review_text.clean_view(raw if isinstance(raw, dict) else {}, giay)
    luat = got.get("luat") or {}
    pham = None
    if "advice" in luat and "still" in luat:
        pham = [f"khuyên như chuyên gia: «{a['what']}»" for a in luat["advice"]]
        pham += [f"hình đứng im giây {s['from']:g}–{s['to']:g}" for s in luat["still"]]
    loi = [(f"giây {i['sec']:g}: " if i["sec"] is not None else "") + f"{i['what']} → {i['fix']}" for i in got["issues"]]
    return {"diem": got["scores"], "luat": pham, "loi": loi}


def gop(luot: list[Luot | None], muc: dict[str, str]) -> dict[str, Any]:
    """3 lượt → kết luận. Lượt thiếu mục hoặc thiếu phần luật không được tính; dưới 2 lượt đủ thì không bao giờ là ĐẠT."""
    du = [x for x in luot if x and set(x["diem"]) == set(muc) and x["luat"] is not None]
    out: dict[str, Any] = {"ket": "CHƯA CHẤM ĐƯỢC", "so_luot": len(du), "diem": {}, "tb": None, "luat": [], "vi_sao": [], "loi": []}
    if len(du) < CAN:
        out["vi_sao"].append(f"chỉ {len(du)}/{len(luot)} lần trả lời đủ")
        return out
    out["diem"] = {k: statistics.median_low([x["diem"][k] for x in du]) for k in muc}  # 2 lượt thì lấy điểm thấp hơn
    out["tb"] = round(statistics.mean(out["diem"].values()), 2)
    out["loi"] = min(du, key=lambda x: sum(x["diem"].values()))["loi"]  # 3 lượt nêu gần giống nhau: chỉ giữ lượt khó tính nhất
    if out["tb"] < MUC_DAT:
        out["vi_sao"].append(f"trung bình {out['tb']:g} < {MUC_DAT:g}")
    out["vi_sao"] += [f"{muc[k]} {d} < {SAN}" for k, d in out["diem"].items() if d < SAN]
    neu = [x["luat"] for x in luot if x and x["luat"]]  # đếm cả lượt thiếu điểm: phần luật của nó vẫn trả lời đủ
    out["luat"] = [c for cac in neu for c in cac]
    if len(neu) >= CAN:
        out["vi_sao"].append("dính luật kiếm tiền")
    out["ket"] = "CHƯA ĐẠT" if out["vi_sao"] else "ĐẠT"
    return out


# ---------- phần gọi AI ----------
def _thu(viec: Callable[[], Any], loi: list[str]) -> Any:
    try:
        return viec()
    except (RuntimeError, ValueError, OSError) as exc:
        loi.append(str(exc)[:200])
        return None


def cham(files: list[Path], kieu: str, agy: str) -> list[dict[str, Any]]:
    """Chấm mọi file cùng lúc → kết quả theo thứ tự file."""
    lenh = (PROMPTS / f"cham_{'loi' if kieu == 'loi' else 'hinh'}.txt").read_text(encoding="utf-8").strip()
    root = Path(tempfile.mkdtemp(prefix="avs_cong4_"))
    try:
        # Tạo đủ mọi thư mục TRƯỚC khi gọi: rào của lượt này phải thấy (để cấm) thư mục của lượt kia.
        cho = [[root / f"{i}_{n}" for n in range(LAN)] for i in range(len(files))]
        nghe = [root / f"{i}_nghe" for i in range(len(files))] if kieu == "video" else []
        for d in [d for hang in cho for d in hang] + nghe:
            d.mkdir()
        hong: list[list[str]] = [[] for _ in files]
        with ThreadPoolExecutor(CUNG_LUC) as pool:
            if kieu == "loi":
                bai = [bo_ten_doan(f.read_text(encoding="utf-8-sig")) for f in files]
                for i, hang in enumerate(cho):
                    for d in hang:
                        (d / "loi.txt").write_text(bai[i], encoding="utf-8")

                def mot(i: int, n: int) -> Luot:
                    return doc_loi(motion_review._ask(agy, lenh, cho[i][n]), bai[i])
            else:
                giay = list(pool.map(lambda i: _thu(lambda: _thu_nho(files[i], cho[i]), hong[i]), range(len(files))))

                def mot(i: int, n: int) -> Luot:
                    if giay[i] is None:
                        raise RuntimeError("không gửi được video này")
                    return doc_hinh(motion_review._ask(agy, lenh, cho[i][n], giay[i]), giay[i])
            viec = [[pool.submit(_thu, lambda i=i, n=n: mot(i, n), hong[i]) for n in range(LAN)] for i in range(len(files))]
            tai = [pool.submit(_thu, lambda i=i: motion_review._hear(agy, files[i], nghe[i], giay[i]), hong[i]) if giay[i] is not None else None
                   for i in range(len(nghe))]
            ket = [gop([v.result() for v in hang], LOI if kieu == "loi" else HINH) for hang in viec]
            for k, t in zip(ket, tai):
                _them_doc_sai(k, t.result() if t else None)
        for k, h in zip(ket, hong):
            k["hong"] = sorted(set(h))
        return ket
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _thu_nho(video: Path, cho: list[Path]) -> float:
    """1 bản 720p nhẹ, chép cho từng lượt → số giây. File hỏng hoặc quá dài → lỗi, không gửi gì."""
    giay = float(dsp.probe_audio_info(video)["duration_sec"])
    if giay > motion_review.MAX_SECONDS:
        raise RuntimeError(f"video dài quá {motion_review.MAX_SECONDS // 60} phút, AI chấm chưa làm được")
    motion_review.shrink(video, cho[0] / "video.mp4", giay)
    for d in cho[1:]:
        shutil.copyfile(cho[0] / "video.mp4", d / "video.mp4")
    return giay


def _them_doc_sai(k: dict[str, Any], nghe: dict[str, Any] | None) -> None:
    """Chỗ nghi đọc sai không tự đánh trượt (tên riêng hay bị báo nhầm) nhưng phải nghe lại; không nghe được thì chưa kết luận."""
    if nghe is None:
        k["ket"] = "CHƯA CHẤM ĐƯỢC"
        k["vi_sao"].append("chưa so được lời với .srt")
        return
    k["nghe_lai"] = [f"giây {d['sec']:g}: phải là «{d['want']}», nghe thành «{d['got']}»" for d in nghe["diffs"]]


def in_ket(ten: str, k: dict[str, Any], muc: dict[str, str]) -> None:
    print(f"== {ten}: {k['ket']}" + (f" · {k['tb']:g}/5 ({k['so_luot']} lần)" if k["tb"] is not None else "")
          + (" · " + "; ".join(k["vi_sao"]) if k["vi_sao"] else ""))
    if k["diem"]:
        print("   " + " · ".join(f"{muc[x]} {d}" for x, d in k["diem"].items()))
    for nhan, khoa in (("luật", "luat"), ("nghe lại", "nghe_lai"), ("sửa", "loi"), ("lỗi chạy", "hong")):
        for c in dict.fromkeys(k.get(khoa) or []):
            print(f"   - {nhan}: {c}")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows qua ống: cp1258 không in được mọi chữ Việt
        stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kieu", choices=("loi", "video"))
    ap.add_argument("files", nargs="+", type=Path)
    a = ap.parse_args(argv)
    for f in a.files:
        if not f.is_file():
            ap.error(f"không thấy file: {f}")
        try:
            if a.kieu == "loi" and not 1 <= len(bo_ten_doan(f.read_text(encoding="utf-8-sig"))) <= MAX_LOI:
                ap.error(f"lời rỗng hoặc dài quá {MAX_LOI} ký tự: {f}")
        except UnicodeDecodeError:
            ap.error(f"file lời không phải kiểu chữ UTF-8, hãy lưu lại: {f}")
    agy = agy_cli.find_agy()
    if not agy:
        print("Không thấy agy: mở Antigravity và đăng nhập gói Google AI Pro.", file=sys.stderr)
        return 2
    t0, muc = time.time(), LOI if a.kieu == "loi" else HINH
    ket = cham(a.files, a.kieu, agy)
    for f, k in sorted(zip(a.files, ket), key=lambda x: -(x[1]["tb"] or 0)):
        in_ket(f.name, k, muc)
    print(f"[{time.time() - t0:.0f} giây, 0đ]")
    ds = {k["ket"] for k in ket}
    return 0 if "ĐẠT" in ds else 1 if "CHƯA ĐẠT" in ds else 2


if __name__ == "__main__":
    sys.exit(main())
