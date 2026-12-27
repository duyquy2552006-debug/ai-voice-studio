"""Độ to của tiếng khi xuất video: đưa về đúng mức nền tảng cần rồi đo lại. App (motion_export.py) và bộ làm tập (xuat.py) dùng chung.

Giọng thu gần micro có đỉnh nhọn (tiếng bật «p», «t») cao hơn mức giữa hơn 20 dB. Bước chuẩn 2 lượt của lõi không cho đỉnh vượt −1,5
nên dừng ở khoảng −15,5 LUFS. Vì vậy hãm riêng các đỉnh nhọn trước, phần còn lại của giọng gần như giữ nguyên.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import dsp

DINH_DB = -2.0      # trần đỉnh khi hãm, thấp hơn trần −1,5 của bước chuẩn để bước đó chỉ còn chỉnh thẳng
BU_TOI_DA = 40.0    # dB: tiếng nhỏ hơn mức này coi như im
SAI_SO = .2         # LUFS
LUOT = 4            # hãm đỉnh làm tiếng nhỏ đi một ít nên phải bù lại vài lượt


def _do(vao: Path, loc: str, ra: Path | None) -> float | None:
    """Chạy bộ lọc, ghi ra file (nếu cần) và đo độ to trong cùng 1 lượt. None: im lặng hoặc quá ngắn để đo."""
    dich = ["-ac", "1", "-c:a", "pcm_s16le", str(ra)] if ra else ["-f", "null", "-"]
    p = subprocess.run([dsp._require_bin("ffmpeg"), "-y", "-hide_banner", "-nostats", "-i", str(vao), "-map", "0:a:0", "-af", loc + "ebur128", *dich],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if p.returncode:
        raise RuntimeError(p.stderr.strip()[-300:])
    m = re.findall(r"\bI:\s*(-?[\d.]+) LUFS", p.stderr)
    return float(m[-1]) if m and float(m[-1]) > -69 else None


def do_lufs(f: Path) -> float | None:
    """Độ to cả bài (LUFS). None: im lặng hoặc quá ngắn để đo."""
    return _do(f, "", None)


def lech_do_to(f: Path, dich: float) -> str:
    """Câu báo khi tiếng trong file lệch đích hơn 1 LUFS, "" khi đạt hoặc bài câm. Đo hỏng cũng chỉ báo: video đã xuất xong rồi."""
    try:
        i = do_lufs(f)
    except (RuntimeError, OSError):
        return "không đo được độ to của tiếng, hãy nghe thử trước khi đăng"
    return "" if i is None or abs(i - dich) <= 1 else f"tiếng {i:.1f} LUFS, đích là {dich:.0f} LUFS".replace("-", "−").replace(".", ",")


def chuan_do_to(vao: Path, ra: Path, dich: float, hz: int) -> None:
    """Tiếng về đúng dich LUFS → ra (WAV 1 kênh, hz). Hãm đỉnh nhọn đúng mức cần bù, rồi chuẩn 2 lượt bằng lõi dsp.py."""
    i = do_lufs(vao)
    if i is None or dich - i > BU_TOI_DA:
        dsp._apply_two_pass_loudnorm(vao, ra, dich, hz)
        return
    tam, bu, truoc = ra.with_name(ra.stem + ".ham.wav"), dich - i, None
    try:
        for _ in range(LUOT):
            # Hãm ở 192 kHz để thấy cả đỉnh nằm giữa 2 mẫu; tính bằng số thực nên bù to bao nhiêu cũng không vỡ trước khi hãm.
            i = _do(vao, f"aformat=sample_fmts=dbl,volume={bu:.3f}dB:precision=double,aresample=192000,"
                         f"alimiter=limit={10 ** (DINH_DB / 20):.4f}:attack=5:release=80:level=false,aresample=48000,", tam)
            if i is None or abs(dich - i) <= SAI_SO:
                break
            doc = (i - truoc[1]) / (bu - truoc[0]) if truoc else .6  # bù thêm 1 dB thì to thêm bao nhiêu
            truoc = (bu, i)
            bu += (dich - i) / max(.2, min(1., doc))
        dsp._apply_two_pass_loudnorm(tam, ra, dich, hz)
    finally:
        tam.unlink(missing_ok=True)
