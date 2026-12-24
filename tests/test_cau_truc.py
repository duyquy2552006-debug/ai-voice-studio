"""Test canh cấu trúc: file không phình quá trần, script nạp đủ và đúng thứ tự, id có thật, dự án bản cũ luôn mở được."""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from routes import motion_store  # noqa: E402

MOTION = ROOT / "static" / "motion"
TRAN = {"static/motion/*.js": 400, "routes/*.py": 300}   # quá trần → tách file, không nâng số này
JS = {p.name: p.read_text(encoding="utf-8") for p in sorted(MOTION.glob("mo_*.js"))}
HTML = (ROOT / "static" / "video.html").read_text(encoding="utf-8")
NAP = re.findall(r'<script src="motion/([^"]+)"', HTML)

# Dự án lưu bằng bản 3.0.0. KHÔNG sửa khi đổi định dạng: phải viết code để bản mới vẫn mở được nó.
DU_AN_3_0 = {
    "title": "3 mẹo học nhanh", "aspect": "9:16", "theme": "vo", "subs": True,
    "script": "# 3 mẹo\nChào bạn.\n- {sách} Đọc lại",
    "scenes": [
        {"type": "title", "title": "", "line": 1, "beats": [{"say": "Chào bạn.", "line": 1, "kind": "title", "text": "3 mẹo", "level": 1}]},
        {"type": "bullets", "title": "", "line": 3, "beats": [{"say": "", "line": 3, "kind": "bullet", "text": "Đọc lại", "pic": "book"}]},
    ],
    "segments": [{"take": "20261224-080000-0a1b2c.wav", "in": 0.4, "out": 1.9, "gain": 1.1, "key": "chào bạn", "beats": [0.0], "weak": []}],
    "rev": 7, "id": "20261224-080000-abc123", "created": "2026-12-24T08:00:00", "updated": "2026-12-24T08:05:00",
}


def test_tran_so_dong() -> None:
    qua = []
    for mau, tran in TRAN.items():
        for p in sorted(ROOT.glob(mau)):
            n = len(p.read_text(encoding="utf-8").splitlines())
            if n > tran:
                qua.append(f"{p.relative_to(ROOT).as_posix()}: {n} > {tran}")
    assert not qua, "file qua tran, hay tach ra: " + "; ".join(qua)
    print("[OK] khong file nao qua tran so dong")


def test_nap_script() -> None:
    can = {n for n in JS if not n.endswith("_worklet.js")}   # worklet do mo_record.js tự nạp
    assert len(NAP) == len(set(NAP)) and set(NAP) == can, f"video.html nap lech: {set(NAP) ^ can}"
    tao: dict[str, str] = {}
    for ten in NAP:
        # Module đọc ngay lúc nạp file (dòng thụt 2 dấu cách) phải do file đứng trước tạo ra.
        for dong in re.findall(r"^  (?:const|let) .*$", JS[ten], flags=re.M):
            dung = re.findall(r"(?:global|window)\.(Motion\w+)", dong)
            if re.search(r"= (?:global|window);", dong):
                dung += re.findall(r"\b(Motion\w+)", dong)
            thieu = [m for m in dung if m not in tao]
            assert not thieu, f"{ten} dung {thieu} truoc khi file tao ra no duoc nap"
        for m in re.findall(r"^  global\.(Motion\w+) = ", JS[ten], flags=re.M):
            assert m not in tao, f"{m} bi tao 2 lan: {tao[m]} va {ten}"
            tao[m] = ten
    assert {"MotionCore", "MotionScenes", "MotionProject", "MotionTake"} <= set(tao)
    print(f"[OK] {len(NAP)} script nap dung thu tu, {len(tao)} module")


def test_id_co_that() -> None:
    ids = re.findall(r'<\w[^>]*?\sid="([^"]+)"', HTML)   # chỉ thẻ HTML, không tính [id="…"] trong CSS
    assert len(ids) == len(set(ids)), f"video.html trung id: {sorted({i for i in ids if ids.count(i) > 1})}"
    dung = {(ten, i) for ten, ma in JS.items() for i in re.findall(r'\$\("([^"]+)"\)', ma)}
    la = sorted(f"{ten}: {i}" for ten, i in dung if i not in ids)
    assert len(dung) > 50 and not la, f"video.html thieu id: {la}"
    print("[OK] moi id trong code deu co tren trang")


def test_mo_du_an_cu() -> None:
    cu = motion_store.MOTION_DIR
    with tempfile.TemporaryDirectory(prefix="avs_cau_truc_") as td:
        motion_store.MOTION_DIR = Path(td)
        try:
            pid = str(DU_AN_3_0["id"])
            (Path(td) / pid).mkdir()
            (Path(td) / pid / "project.json").write_text(json.dumps(DU_AN_3_0, ensure_ascii=False), encoding="utf-8")
            doc = motion_store.load_project(pid)
            lech = {k: doc.get(k) for k, v in DU_AN_3_0.items() if doc.get(k) != v}
            assert not lech, f"du an 3.0 doc ra bi lech: {lech}"
            assert [p["id"] for p in motion_store.list_projects()] == [pid]
        finally:
            motion_store.MOTION_DIR = cu
    print("[OK] du an luu bang ban 3.0 van mo duoc nguyen ven")


if __name__ == "__main__":
    test_tran_so_dong()
    test_nap_script()
    test_id_co_that()
    test_mo_du_an_cu()
    print("ALL TESTS PASSED")
