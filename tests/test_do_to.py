"""Độ to của tiếng khi xuất (routes/am_thanh.py): giọng có đỉnh cao vẫn phải ra đúng −14 LUFS, không vỡ tiếng, không xê dịch giờ."""

from __future__ import annotations

import math
import random
import sys
import tempfile
import wave
from array import array
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "tap")]

import dsp  # noqa: E402
from routes import am_thanh  # noqa: E402

HZ = 48000


def giong_gia(f: Path, giay: float = 12, to: float = .03, dinh: float = 1.5) -> None:
    """Giống giọng thật thu gần micro: từng tiếng một, giữa các tiếng im, thỉnh thoảng có đỉnh nhọn cao hơn mức giữa khoảng 20 dB."""
    r = random.Random(1)
    a = array("h")
    for i in range(int(giay * HZ)):
        t = i / HZ
        trong = t % .28
        x = math.sin(math.pi * trong / .2) * sum(math.sin(2 * math.pi * 140 * k * t) / k for k in (1, 2, 3, 5)) * to if trong < .2 else 0
        if trong < .012 and int(t / .28) % 3 == 0:  # tiếng bật «p», «t», «k»
            x += dinh * math.exp(-trong * 300) * math.sin(2 * math.pi * 900 * t)
        a.append(max(-32767, min(32767, round((x + r.uniform(-1, 1) * .0004) * 32767))))
    with wave.open(str(f), "wb") as w:
        w.setparams((1, 2, HZ, 0, "NONE", ""))
        w.writeframes(a.tobytes())


def _do(f: Path) -> tuple[float, float]:
    s = dsp._measure_loudnorm_stats(f, target_lufs=-14.0)
    assert s
    return s["input_i"], s["input_tp"]


def _dai(f: Path) -> int:
    with wave.open(str(f), "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, HZ)
        return w.getnframes()


def test_dinh_cao_van_dung_muc() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        goc, ra = Path(tmp) / "goc.wav", Path(tmp) / "ra.wav"
        giong_gia(goc)
        am_thanh.chuan_do_to(goc, ra, -14.0, HZ)
        i, tp = _do(ra)
        assert abs(i + 14) <= .5 and tp <= -1, f"đo {i} LUFS, đỉnh {tp}"
        assert abs(_dai(ra) - _dai(goc)) <= HZ // 50, "không được dài ra hay ngắn đi"
        assert sorted(x.name for x in Path(tmp).iterdir()) == ["goc.wav", "ra.wav"], "dọn file tạm"
        assert abs(am_thanh.do_lufs(ra) - i) < .3 and am_thanh.lech_do_to(ra, -14.0) == ""
        bao = am_thanh.lech_do_to(goc, -14.0)
        assert "LUFS" in bao and "−14" in bao, bao


def test_tieng_deu_va_tieng_cam() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        goc, ra = Path(tmp) / "goc.wav", Path(tmp) / "ra.wav"
        giong_gia(goc, dinh=0, to=.3)  # không có đỉnh nhọn: vẫn đúng mức
        am_thanh.chuan_do_to(goc, ra, -14.0, HZ)
        assert abs(_do(ra)[0] + 14) <= .5
        giong_gia(goc, giay=.3)  # quá ngắn để đo: vẫn ra file
        am_thanh.chuan_do_to(goc, ra, -14.0, HZ)
        assert _dai(ra) > 0
        with wave.open(str(goc), "wb") as w:
            w.setparams((1, 2, HZ, 0, "NONE", ""))
            w.writeframes(bytes(2 * HZ * 3))
        am_thanh.chuan_do_to(goc, ra, -14.0, HZ)
        assert _dai(ra) == 3 * HZ and am_thanh.do_lufs(ra) is None and am_thanh.lech_do_to(ra, -14.0) == "", "bài câm: không có gì để báo"


def test_do_hong_thi_chi_bao() -> None:
    """Đo chỉ để báo: đo hỏng thì nói không đo được, không ném lỗi làm mất video đã xuất xong."""
    for loi in (RuntimeError("hết bộ nhớ"), OSError("bị khóa")):
        with patch.object(am_thanh, "_do", side_effect=loi):
            assert "không đo được" in am_thanh.lech_do_to(Path("x.mp4"), -14.0)


def test_hai_noi_xuat_dung_chung() -> None:
    """App và bộ làm tập phải gọi hàm chung, không gọi thẳng hàm riêng của lõi."""
    for f in ("routes/motion_export.py", "scripts/tap/xuat.py"):
        chu = (ROOT / f).read_text(encoding="utf-8")
        assert "chuan_do_to(" in chu and "lech_do_to(" in chu and "_apply_two_pass_loudnorm" not in chu, f


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("OK", name)
    print("ALL TESTS PASSED")
