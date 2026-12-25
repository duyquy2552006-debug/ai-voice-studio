"""Cổng 4 sao: nhờ Gemini gói Pro (`agy`, 0đ) chấm lời đọc hoặc video, mỗi thứ 3 lần rồi lấy điểm giữa.

  cham_video.py loi <file.txt> [file2.txt …]   chấm lời (nhiều bản cùng lúc: xếp hạng); dòng «[tên đoạn]» bị bỏ qua.
                                               Bản nào qua thì soát tiếp TỪNG CÂU: chấm cả bài hay che mất câu dở
  cham_video.py video <file.mp4> [file2.mp4 …] chấm hình + so lời với file .srt cùng tên

Lời / video được gửi cho Google: chỉ chạy cho video thuộc kế hoạch đã duyệt (docs/DECISIONS.md, 25/12/2026).
Điểm AI chỉ để lọc, người dùng xem và cho ≥ 4 sao mới là đạt thật (docs/PRODUCT.md).
Mã thoát: 0 = có bản ĐẠT · 1 = chưa bản nào đạt · 2 = chưa chấm được.
Mỗi nhóm tiêu chí (nền, hồn) phải đạt riêng, để bài đúng mà khô không qua được; «hài» chỉ in ra vì AI chấm hài kém
(docs/specs/kenh_cam_xuc.md). Cờ (sến, giảng đạo, chế giễu, xin tim…) bị nêu ≥ 2 lần là trượt.
Thêm tiêu chí: thêm 1 mục ở LOI hoặc HINH và 1 dòng trong scripts/prompts/cham_*.txt.
"""

from __future__ import annotations

import argparse
import re
import shutil
import statistics
import sys
import tempfile
import threading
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
Nhom = dict[str, dict[str, str]]  # {tên nhóm: {khóa: tên mục}}
LOI: Nhom = {
    "Nền": {"mo_dau": "Mở đầu", "to_mo": "Tò mò", "de_hieu": "Dễ hiểu", "y_rieng": "Ý riêng"},
    "Hồn": {"dong_cam": "Đồng cảm", "cam_xuc": "Cảm xúc", "nhe_long": "Nhẹ lòng", "muon_gui": "Muốn gửi"},
    "Hài": {"hai": "Hài"},
}
HINH: Nhom = {
    "Nền": {"minh_hoa": "Minh họa", "bo_cuc": "Bố cục", "de_doc": "Dễ đọc", "nhip": "Nhịp", "khop_tieng": "Khớp tiếng"},
    "Hồn": {"nhan_vat": "Nhân vật", "khoang_nghi": "Khoảng nghỉ"},
}
CHI_BAO = {"Hài"}  # nhóm chỉ in ra, không dùng để đậu hay trượt
CO = {"giang_dao": "giảng đạo", "bi_luy": "bi lụy", "sao_rong": "sáo rỗng", "che_gieu": "chế giễu", "tri_lieu": "khuyên như chuyên gia", "moi": "mồi tương tác"}
LAN, CAN = 3, 2  # chấm 3 lần, cần ít nhất 2 lần đủ mục
MUC_DAT, SAN = 4.0, 3  # trung bình tối thiểu của mỗi nhóm, điểm thấp nhất cho 1 mục
CUNG_LUC = 9  # số lượt agy chạy cùng lúc (3 bản × 3 lần); chủ yếu là chờ mạng
MAX_LOI = 20_000  # ký tự
DONG_DAI = 160  # dòng dài hơn thì tách theo dấu câu; ngắn hơn thì giữ cả dòng («Xong. Dọn đồ. Đổi tên.» là 1 nhịp)
MANH = 12  # mảnh ngắn hơn («Xong.»), hoặc mở bằng chữ thường, thì nhập vào câu trước

Luot = dict[str, Any]  # {"diem": {mục: 1–5}, "luat": [cờ trượt: câu/đoạn phạm] | None = chưa trả lời, "loi": [chỗ nên sửa]}


# ---------- phần tính (hàm thuần) ----------
def cac_muc(nhom: Nhom) -> dict[str, str]:
    return {k: ten for muc in nhom.values() for k, ten in muc.items()}


def doc_co(raw: Any, bai: str | None = None) -> list[str] | None:
    """[{"loai", "cau"}] → ["giảng đạo: «câu»"]. Có mục mà đọc không ra mục nào → None, không được hiểu là «không phạm».
    Bỏ mục điền cho có («không có») và, khi có `bai`, câu không nằm trong bài: không đánh trượt vì câu AI bịa."""
    if not isinstance(raw, list):
        return None
    tot = [x for x in raw if isinstance(x, dict) and isinstance(x.get("cau"), str) and x["cau"].strip()]
    if raw and not tot:
        return None
    that = [x for x in tot if _tieng(x["cau"]) not in ("  ", " không ", " không có ") and (bai is None or _tieng(x["cau"]) in _tieng(bai))]
    return [f"{CO.get(str(x.get('loai')), 'cờ khác')}: «{x['cau'].strip()}»" for x in that]


def bo_ten_doan(text: str) -> str:
    """Chỉ giữ lời đọc: bỏ dòng «[tên đoạn]» và thẻ <short pause>…; gộp dấu rời (chữ chép từ Mac, PDF) cho khớp chữ AI chép lại."""
    text = vi_text.INLINE_TAG_PATTERN.sub(" ", unicodedata.normalize("NFC", text))
    return "\n".join(" ".join(ln.split()) for ln in text.splitlines() if ln.strip() and not re.fullmatch(r"\[[^\]]*\]", ln.strip()))


def _tieng(text: str) -> str:
    return " " + " ".join(re.findall(r"\w+", unicodedata.normalize("NFC", text).lower())) + " "


def doc_loi(raw: Any, bai: str) -> Luot:
    """Câu trả lời chấm lời → Luot. Điểm nào không kèm câu có thật trong bài thì bỏ: AI phải chỉ ra được bằng chứng.
    Riêng điểm 1 (= không có) thì không có gì để chép nên nhận luôn."""
    raw = raw if isinstance(raw, dict) else {}
    diem, co = raw.get("diem") if isinstance(raw.get("diem"), dict) else {}, _tieng(bai)
    out: Luot = {"diem": {}, "luat": doc_co(raw.get("co"), bai), "loi": []}
    for k in cac_muc(LOI):
        o = diem.get(k) if isinstance(diem.get(k), dict) else {}
        cau = _tieng(o["cau"]) if isinstance(o.get("cau"), str) else " "
        if type(o.get("diem")) is int and 1 <= o["diem"] <= 5 and (o["diem"] == 1 or (cau.strip() and cau in co)):
            out["diem"][k] = o["diem"]
    for x in raw.get("loi") if isinstance(raw.get("loi"), list) else []:
        if isinstance(x, dict) and all(isinstance(x.get(k), str) for k in ("cau", "gi", "sua")):
            out["loi"].append(f"«{x['cau']}»: {x['gi']} → {x['sua']}")
    return out


def doc_hinh(raw: Any, giay: float) -> Luot:
    """Câu trả lời chấm hình → Luot. Nhóm nền và 2 câu về luật dùng chung cách đọc với app; nhóm hồn và cờ đọc ở đây.
    Điểm hồn phải kèm giây có thật trong video, trừ điểm 1 (= không có). Thiếu câu nào về luật hay cờ thì coi như chưa trả lời phần đó."""
    raw = raw if isinstance(raw, dict) else {}
    got = review_text.clean_view(raw, giay)
    diem, hon = dict(got["scores"]), raw.get("hon") if isinstance(raw.get("hon"), dict) else {}
    for k in HINH["Hồn"]:
        o = hon.get(k) if isinstance(hon.get(k), dict) else {}
        co_giay = type(o.get("giay")) in (int, float) and 0 <= o["giay"] <= giay + 1
        if type(o.get("diem")) is int and 1 <= o["diem"] <= 5 and (o["diem"] == 1 or co_giay):
            diem[k] = o["diem"]
    luat, pham = got.get("luat") or {}, doc_co(raw.get("co"))
    if pham is not None and "advice" in luat and "still" in luat:
        pham += [f"khuyên như chuyên gia: «{a['what']}»" for a in luat["advice"]]
        pham += [f"hình đứng im giây {s['from']:g}–{s['to']:g}" for s in luat["still"]]
    else:
        pham = None
    loi = [(f"giây {i['sec']:g}: " if i["sec"] is not None else "") + f"{i['what']} → {i['fix']}" for i in got["issues"]]
    return {"diem": diem, "luat": pham, "loi": loi}


def gop(luot: list[Luot | None], nhom: Nhom) -> dict[str, Any]:
    """3 lượt → kết luận. Lượt thiếu mục (trừ nhóm chỉ báo) hoặc thiếu phần cờ không được tính; dưới 2 lượt đủ thì không bao giờ là ĐẠT."""
    can = set(cac_muc({ten: cac for ten, cac in nhom.items() if ten not in CHI_BAO}))
    du = [x for x in luot if x and can <= set(x["diem"]) and x["luat"] is not None]
    out: dict[str, Any] = {"ket": "CHƯA CHẤM ĐƯỢC", "so_luot": len(du), "diem": {}, "tb": {}, "luat": [], "vi_sao": [], "loi": []}
    if len(du) < CAN:
        out["vi_sao"].append(f"chỉ {len(du)}/{len(luot)} lần trả lời đủ")
        return out
    out["diem"] = {k: statistics.median_low(d) for k in cac_muc(nhom) if (d := [x["diem"][k] for x in du if k in x["diem"]])}  # 2 lượt thì lấy điểm thấp hơn
    out["loi"] = min(du, key=lambda x: sum(x["diem"].values()))["loi"]  # 3 lượt nêu gần giống nhau: chỉ giữ lượt khó tính nhất
    for ten, cac in nhom.items():
        if not set(cac) <= set(out["diem"]):  # chỉ xảy ra với nhóm chỉ báo
            continue
        tb = out["tb"][ten] = round(statistics.mean(out["diem"][k] for k in cac), 2)
        if ten in CHI_BAO:
            continue
        if tb < MUC_DAT:
            out["vi_sao"].append(f"nhóm {ten.lower()} {tb:g} < {MUC_DAT:g}")
        out["vi_sao"] += [f"{cac[k]} {out['diem'][k]} < {SAN}" for k in cac if out["diem"][k] < SAN]
    neu = [x["luat"] for x in luot if x and x["luat"]]  # đếm cả lượt thiếu điểm: phần cờ của nó vẫn trả lời đủ
    out["luat"] = [c for cac in neu for c in cac]
    if len(neu) >= CAN:
        out["vi_sao"].append("dính cờ: " + ", ".join(dict.fromkeys(re.split(r":| giây", c)[0] for c in out["luat"])))
    out["ket"] = "CHƯA ĐẠT" if out["vi_sao"] else "ĐẠT"
    return out


def tach_cau(bai: str) -> list[str]:
    """Lời (đã bỏ tên đoạn) → danh sách câu để đánh số. Mỗi dòng 1 câu; bài dán liền 1 dòng dài thì tách theo dấu câu + khoảng trắng («3.5» không bị cắt)."""
    out: list[str] = []
    for dong in bai.splitlines():
        manh = re.split(r"(?<=[.!?…])\s+|(?<=[.!?…][\"”»])\s+", dong) if len(dong) > DONG_DAI else [dong]
        dau = len(out)
        for m in filter(None, (x.strip() for x in manh)):
            if len(out) > dau and (len(m) < MANH or m[0].islower()):
                out[-1] += " " + m
            else:
                out.append(m)
    return out


def doc_tung_cau(raw: Any, so_cau: int) -> dict[str, Any] | None:
    """Câu trả lời soát từng câu → {"diem": [điểm từng câu], "tut": {số câu: vì sao}}. Thiếu câu, trùng câu, số câu lạ → None: có thể AI đã đếm lệch."""
    if not isinstance(raw, dict) or not all(isinstance(raw.get(k), list) for k in ("cau", "tut")):
        return None
    diem: dict[int, int] = {}
    for x in raw["cau"]:
        so, cuon = (x.get("so"), x.get("cuon")) if isinstance(x, dict) else (None, None)
        if type(so) is not int or type(cuon) is not int or not 1 <= cuon <= 5 or so in diem:
            return None
        diem[so] = cuon
    if not all(isinstance(x, dict) and type(x.get("so")) is int for x in raw["tut"]):
        return None  # có nêu mà đọc không ra câu nào: bỏ lượt, không được hiểu là «không tụt»
    tut = {x["so"]: str(x.get("vi_sao") or "").strip() for x in raw["tut"]}
    if set(diem) != set(range(1, so_cau + 1)) or not set(tut) <= set(diem):
        return None
    return {"diem": [diem[i] for i in range(1, so_cau + 1)], "tut": tut}


def gop_tung_cau(luot: list[dict[str, Any] | None], cau: list[str]) -> dict[str, Any]:
    """Các lượt soát → {"so_luot", "chan": {số câu: lý do in ra}, "nhac": […]}. Chặn: điểm giữa < 3, hoặc bị nêu tụt nhịp ≥ 2 lần."""
    du = [x for x in luot if x]
    out: dict[str, Any] = {"so_luot": len(du), "chan": {}, "nhac": []}
    if len(du) < CAN:
        return out
    giua = [statistics.median_low([x["diem"][i] for x in du]) for i in range(len(cau))]
    for i, c in enumerate(cau):
        neu = [x["tut"][i + 1] for x in du if i + 1 in x["tut"]]
        if giua[i] < SAN or len(neu) >= CAN:
            out["chan"][i + 1] = f"câu {i + 1} (điểm {giua[i]}, bị nêu tụt {len(neu)}/{len(du)} lần) «{c}»" + (f": {neu[0]}" if neu and neu[0] else "")
    i = 0
    while i < len(giua):  # nhiều câu «bình thường» đi liền: từng câu không dở nhưng cả đoạn đều đều
        j = i
        while j < len(giua) and giua[j] == SAN:
            j += 1
        if j - i >= 3:
            out["nhac"].append(f"câu {i + 1}–{j} đều đều (toàn 3 điểm), nên có 1 câu bất ngờ")
        i = max(j, i + 1)
    return out


def diem_xep(k: dict[str, Any]) -> float:
    """Xếp hạng theo trung bình các nhóm có tính điểm; chưa chấm được thì đứng cuối."""
    tb = [v for ten, v in k["tb"].items() if ten not in CHI_BAO]
    return statistics.mean(tb) if tb else 0.0


# ---------- phần gọi AI ----------
def _thu(viec: Callable[[], Any], loi: list[str], het: threading.Event) -> Any:
    """Chạy 1 lượt, lỗi thì ghi lại. Gemini báo hết lượt dùng → bật `het`, các lượt chưa chạy thì bỏ luôn (lượt đang chạy vẫn chạy nốt)."""
    if het.is_set():
        return None
    try:
        return viec()
    except (RuntimeError, ValueError, OSError) as exc:
        if "quota" in str(exc).lower():
            het.set()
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
        het = threading.Event()
        with ThreadPoolExecutor(CUNG_LUC) as pool:
            if kieu == "loi":
                bai = [bo_ten_doan(f.read_text(encoding="utf-8-sig")) for f in files]
                for i, hang in enumerate(cho):
                    for d in hang:
                        (d / "loi.txt").write_text(bai[i], encoding="utf-8")

                def mot(i: int, n: int) -> Luot:
                    return doc_loi(motion_review._ask(agy, lenh, cho[i][n]), bai[i])
            else:
                giay = list(pool.map(lambda i: _thu(lambda: _thu_nho(files[i], cho[i]), hong[i], het), range(len(files))))

                def mot(i: int, n: int) -> Luot:
                    if giay[i] is None:
                        raise RuntimeError("không gửi được video này")
                    return doc_hinh(motion_review._ask(agy, lenh, cho[i][n], giay[i]), giay[i])
            viec = [[pool.submit(_thu, lambda i=i, n=n: mot(i, n), hong[i], het) for n in range(LAN)] for i in range(len(files))]
            tai = [pool.submit(_thu, lambda i=i: motion_review._hear(agy, files[i], nghe[i], giay[i]), hong[i], het) if giay[i] is not None else None
                   for i in range(len(nghe))]
            ket = [gop([v.result() for v in hang], LOI if kieu == "loi" else HINH) for hang in viec]
            for k, t in zip(ket, tai):
                _them_doc_sai(k, t.result() if t else None)
        if kieu == "loi":
            _them_tung_cau(ket, bai, agy, hong, het)
        for k, h in zip(ket, hong):
            k["hong"] = sorted(set(h))
        return ket
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _them_tung_cau(ket: list[dict[str, Any]], bai: list[str], agy: str, hong: list[list[str]], het: threading.Event) -> None:
    """Bản nào đã qua vòng chấm cả bài thì soát từng câu. Không soát được thì chưa kết luận, không cho qua im lặng."""
    lenh = (PROMPTS / "cham_tung_cau.txt").read_text(encoding="utf-8").strip()
    qua = [i for i, k in enumerate(ket) if k["ket"] == "ĐẠT"]
    cau = {i: tach_cau(bai[i]) for i in qua}
    root = Path(tempfile.mkdtemp(prefix="avs_tungcau_"))
    try:
        cho = {i: [root / f"{i}_{n}" for n in range(LAN)] for i in qua}
        for i, hang in cho.items():  # tạo đủ trước khi gọi, như ở cham()
            for d in hang:
                d.mkdir()
                (d / "loi.txt").write_text("\n".join(f"{so}. {c}" for so, c in enumerate(cau[i], 1)), encoding="utf-8")
        with ThreadPoolExecutor(CUNG_LUC) as pool:
            viec = {i: [pool.submit(_thu, lambda i=i, d=d: doc_tung_cau(motion_review._ask(agy, lenh, d), len(cau[i])), hong[i], het) for d in hang]
                    for i, hang in cho.items()}
            for i, hang in viec.items():
                k, soat = ket[i], gop_tung_cau([v.result() for v in hang], cau[i])
                k["cau"], k["nhac"] = list(soat["chan"].values()), soat["nhac"]
                if soat["so_luot"] < CAN:
                    k["ket"] = "CHƯA CHẤM ĐƯỢC"
                    k["vi_sao"].append(f"soát từng câu chỉ {soat['so_luot']}/{LAN} lần trả lời đủ")
                elif soat["chan"]:
                    k["ket"] = "CHƯA ĐẠT"
                    k["vi_sao"].append("tụt nhịp ở câu " + ", ".join(map(str, soat["chan"])))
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


def in_ket(ten: str, k: dict[str, Any], nhom: Nhom) -> None:
    print(f"== {ten}: {k['ket']}" + (f" ({k['so_luot']} lần)" if k["tb"] else "") + (" · " + "; ".join(k["vi_sao"]) if k["vi_sao"] else ""))
    for n, cac in nhom.items():
        if n in k["tb"]:
            print(f"   {n} {k['tb'][n]:g}/5{' (chỉ báo)' if n in CHI_BAO else ''}: " + " · ".join(f"{cac[x]} {k['diem'][x]}" for x in cac))
    for nhan, khoa in (("cờ", "luat"), ("viết lại", "cau"), ("nhắc", "nhac"), ("nghe lại", "nghe_lai"), ("sửa", "loi"), ("lỗi chạy", "hong")):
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
    t0, nhom = time.time(), LOI if a.kieu == "loi" else HINH
    ket = cham(a.files, a.kieu, agy)
    for f, k in sorted(zip(a.files, ket), key=lambda x: -diem_xep(x[1])):
        in_ket(f.name, k, nhom)
    print(f"[{time.time() - t0:.0f} giây, 0đ]")
    ds = {k["ket"] for k in ket}
    return 0 if "ĐẠT" in ds else 1 if "CHƯA ĐẠT" in ds else 2


if __name__ == "__main__":
    sys.exit(main())
