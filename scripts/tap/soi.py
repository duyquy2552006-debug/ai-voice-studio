"""Tờ ảnh soi nhanh 1 tập, khỏi xuất video.

  soi.py <tên tập> [giây …]   → soi.png. Không ghi giây thì lấy 2 chỗ mỗi câu.
"""

from __future__ import annotations

import base64
import json
import sys

from chung import chay, doc_cau, js, mo_trang, thu_muc

VE = """(async () => {
  const G = %s, C = %d, R = %d, K = Math.round(R * H / W), b = document.createElement("canvas"), loi = [];
  b.width = C * (R + 6); b.height = Math.ceil(G.length / C) * (K + 6);
  const x = b.getContext("2d");
  for (const [i, t] of G.entries()) {
    try { await choKhung(t); render(t); } catch (e) { loi.push(t + ": " + e.message); }
    const px = (i %% C) * (R + 6), py = Math.floor(i / C) * (K + 6);
    x.drawImage(cv, px, py, R, K); x.fillStyle = "#f0f"; x.font = "bold 20px sans-serif"; x.fillText(t, px + 4, py + 20);
  }
  return JSON.stringify({ loi, png: b.toDataURL("image/png").split(",")[1] });
})()"""


def lam(ds: list[str]) -> int:
    noi, gi = thu_muc(ds[0]), [float(x) for x in ds[1:]]
    du = doc_cau(noi)
    if not gi:
        c = du["cau"]
        gi = [round(x["tu"] + f * ((c[i + 1]["tu"] if i + 1 < len(c) else du["dai"]) - x["tu"]), 2) for i, x in enumerate(c) for f in (.42, .88)]
    cot, rong = (9, 216) if len(gi) > 12 else (min(4, len(gi)), 480)
    with mo_trang(noi, du) as e:
        r = json.loads(js(e, VE % (json.dumps(gi), cot, rong)))
    (noi / "soi.png").write_bytes(base64.b64decode(r["png"]))
    print(f"{noi / 'soi.png'} · {len(gi)} khung · lỗi vẽ: {r['loi'][:6] or 'không'}")
    return 1 if r["loi"] else 0


if __name__ == "__main__":
    sys.exit(chay(lam, __doc__ or ""))
