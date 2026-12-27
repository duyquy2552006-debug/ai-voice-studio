"""Chạy TRONG Blender, do phac.py gọi: vẽ từng tranh phác theo phac_viec.json. Không chứa mô hình nào, mọi thứ dựng hình lấy ở kho riêng."""

import json
import sys
from pathlib import Path

VIEC = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
sys.path.insert(0, VIEC["kho"])
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")

import truong_quay as tq  # noqa: E402
from quay_phim import Phim, kiem_canh  # noqa: E402

phim, loi = Phim(VIEC["rong"], VIEC["cao"]), []
for k, o in enumerate(VIEC["o"], 1):
    anh, c = Path(o["anh"]), o["canh"]
    if not anh.is_file():
        try:
            noi = phim.vao(c["noi"])
            den = kiem_canh(noi, c)
            phim.den(noi.DEN[den])
            if hasattr(noi, "vao_canh"):
                noi.vao_canh(phim, c, den)
            phim.dat(c, noi, o["t"])
            tam = anh.with_suffix(".tam.jpg")
            tq.chup(tam)
            tam.replace(anh)
        except Exception as e:  # vẽ tiếp các ô sau, báo hết 1 lần
            loi.append(f"ô {o['so']}: {type(e).__name__}: {e}".replace("\n", " "))
    print(f"KHUNG phac {k}/{len(VIEC['o'])}", flush=True)
if loi:
    print("LOI: " + " · ".join(loi), flush=True)
    sys.exit(1)
