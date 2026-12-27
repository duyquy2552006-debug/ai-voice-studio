"""Test "đọc bằng giọng của tôi" (routes/motion_read.py): Google được giả ở mức httpx, FFmpeg chạy thật.

Không gọi mạng, không đọc/ghi file cấu hình thật (mọi đường dẫn đổi sang thư mục tạm).
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import hashlib
import io
import os
import re
import shutil
import sys
import tempfile
import wave
from array import array
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import httpx  # noqa: E402
from fastapi import HTTPException  # noqa: E402

import dsp  # noqa: E402
import scan_secrets  # noqa: E402
from routes import abbr_store, common, motion_read, motion_store, motion_voice  # noqa: E402

# Ghép lúc chạy để bộ quét key không báo chính file này.
MA = "voice_" + "gia1234567" + "-khong_that"
KEY = "khoa-tra-phi-" + "gia-987654"
KEY_CHAT = "khoa-chat-" + "gia-123456"


def _wav24(seconds: float = 1.0) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(array("h", [8000, -8000] * int(seconds * 12000)).tobytes())
    return buf.getvalue()


def _ok() -> httpx.Response:
    data = base64.b64encode(_wav24()).decode("ascii")
    return httpx.Response(200, json={"steps": [{"type": "model_output", "content": [{"type": "audio", "data": data}]}]})


class _Google:
    """Thay httpx.AsyncClient.post: ghi lại mọi lượt gọi, trả theo `reply`."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.reply: Any = _ok

    async def post(self, _client: Any, url: str, headers: dict[str, str], json: dict[str, Any]) -> httpx.Response:
        self.calls.append({"url": url, "headers": headers, "json": json})
        out = self.reply()
        if isinstance(out, BaseException):
            raise out
        return out


@contextlib.contextmanager
def _sandbox() -> Any:
    tmp = Path(tempfile.mkdtemp(prefix="avs_test_read_"))
    google = _Google()

    async def _post(client: Any, url: str, **kw: Any) -> httpx.Response:
        return await google.post(client, url, **kw)

    async def _no_sleep(_sec: float) -> None:
        return None

    try:
        with patch.object(common, "CHAT_CONFIG_FILE", tmp / "cau_hinh.json"), \
                patch.object(motion_store, "MOTION_DIR", tmp / "motion"), \
                patch.object(abbr_store, "ABBR_FILE", tmp / "viet_tat.json"), \
                patch.object(httpx.AsyncClient, "post", _post), patch.object(asyncio, "sleep", _no_sleep):
            pid = motion_store.create_project(motion_store.ProjectIn())["id"]
            yield google, pid, tmp
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _key_cu(key: str) -> None:
    """Máy đã dùng khung chat trước đây vẫn còn key miễn phí trong file: phải giữ nguyên, không được mượn."""
    common._save_chat_config({**common._load_chat_config(), "gemini_api_key": key})


def _cai(key: str | None = KEY, voice: str | None = MA) -> dict[str, bool]:
    return motion_read.set_voice_config(motion_read.VoiceConfigRequest(gemini_paid_key=key, my_voice_id=voice))


def _doc(pid: str, scenes: list[list[str]], **them: str) -> dict[str, Any]:
    return asyncio.run(motion_read.read_scenes(pid, motion_read.ReadRequest(scenes=scenes, **them)))


def _loi(fn: Any) -> HTTPException:
    try:
        fn()
    except HTTPException as exc:
        return exc
    raise AssertionError("phai bao loi")


def _files(tmp: Path) -> list[str]:
    """Mọi file tiếng; dấu .may thì kiểm luôn: có đúng 1 dấu cho mỗi lượt máy đọc, không sót dấu của lượt đã dọn."""
    ten = {p.name for p in tmp.glob("motion/*/takes/*")}
    dau = {t for t in ten if t.endswith(".may")}
    assert dau == {t[:-4] + ".may" for t in ten if motion_voice.TAKE_RE.fullmatch(t) and not t.startswith("2020")}, ten
    return sorted(ten - dau)


def test_cau_hinh() -> None:
    with _sandbox():
        assert motion_read.get_voice_config() == {"has_paid_key": False, "has_my_voice": False}
        _key_cu(KEY_CHAT)
        assert _cai() == {"has_paid_key": True, "has_my_voice": True}
        got = str(motion_read.get_voice_config())
        assert KEY not in got and MA not in got and KEY[-4:] not in got and MA[-6:] not in got, got

        cfg = common._load_chat_config()
        assert (cfg["gemini_api_key"], cfg["gemini_paid_key"], cfg["my_voice_id"]) == (KEY_CHAT, KEY, MA)
        _key_cu(KEY_CHAT + "moi")
        cfg = common._load_chat_config()
        assert (cfg["gemini_paid_key"], cfg["my_voice_id"]) == (KEY, MA), "ghi key cu khong duoc xoa giong"

        assert _cai(None, None) == {"has_paid_key": True, "has_my_voice": True}, "null = giu nguyen"
        for key, voice in ((None, "Charon"), (None, "voice_"), (None, MA + " x"), ("moi", "sai_dang"), ("a b", None),
                           (KEY + "\nX: y", None), ("khóa", None)):
            exc = _loi(lambda: _cai(key, voice))
            assert exc.status_code == 400 and MA not in exc.detail and KEY not in exc.detail
        cfg = common._load_chat_config()
        assert (cfg["gemini_paid_key"], cfg["my_voice_id"]) == (KEY, MA), "ma sai thi khong luu gi"
        assert _cai(None, "  voicekey_abc-1  ")["has_my_voice"] is True

        assert _cai("", "") == {"has_paid_key": False, "has_my_voice": False}, "chuoi rong = xoa"
        assert common._load_chat_config()["gemini_api_key"] == KEY_CHAT + "moi"

        def _ket() -> bytes:
            raise PermissionError("bi giu")

        _cai()
        with patch.object(common, "_retry_locked", lambda fn, tries=6: _ket()):
            assert _loi(lambda: _cai("moi", None)).status_code == 503
        assert common._load_chat_config()["gemini_paid_key"] == KEY
    print("[OK] cau hinh: chi tra co/chua, hai noi luu khong xoa o cua nhau, sai dang thi khong luu")


def test_chan_truoc_khi_goi() -> None:
    with _sandbox() as (google, pid, tmp):
        _key_cu(KEY_CHAT)
        mot = [["Xin chào"]]
        assert _loi(lambda: _doc(pid, mot)).status_code == 400, "co key mien phi cu cung khong duoc muon"
        _cai(KEY, "")
        assert "mã giọng" in _loi(lambda: _doc(pid, mot)).detail
        common._save_chat_config({**common._load_chat_config(), "my_voice_id": "Charon"})  # sửa tay file
        assert motion_read.get_voice_config()["has_my_voice"] is False
        assert _loi(lambda: _doc(pid, mot)).status_code == 400
        _cai("", MA)
        assert "key trả phí" in _loi(lambda: _doc(pid, mot)).detail
        _cai()
        for rong in ([], [[]], [["", " \r\n "]], [["..."], ["<long pause>"]]):
            assert _loi(lambda: _doc(pid, rong)).status_code == 400, rong
        assert _loi(lambda: _doc("khong-co", mot)).status_code == 404
        assert _loi(lambda: _doc("../x", mot)).status_code == 400

        dai = [["chữ " * 100], ["chữ " * 100]]
        exc = _loi(lambda: _doc(pid, dai))
        assert exc.status_code == 413 and "✂ Tự chia cảnh" in exc.detail
        so = [["987.654.321 đồng và 123.456.789 đồng. " * 6]]  # thô < 250, đọc ra > 750 ký tự
        assert len(so[0][0]) < 250 and "✂ Tự chia cảnh" in _loi(lambda: _doc(pid, so)).detail
        abbr_store._save_abbreviations({"XYZ": "rất dài " * 14})
        assert "✂ Tự chia cảnh" in _loi(lambda: _doc(pid, [["XYZ " * 8]])).detail

        with patch.object(dsp, "resolve_media_bin", lambda _name: None):
            exc = _loi(lambda: _doc(pid, mot))
        assert exc.status_code == 400 and "FFmpeg" in exc.detail, "thieu FFmpeg thi khong duoc mua"
        assert google.calls == [] and _files(tmp) == [], "khong goi Google, khong de rac"
    print("[OK] thieu key/ma, sai dang, rong, qua dai (ca sau chuan hoa): 400 va khong goi Google")


def test_doc_that() -> None:
    with _sandbox() as (google, pid, tmp):
        _key_cu(KEY_CHAT)
        _cai()
        abbr_store._save_abbreviations({"GPU": "gi pi iu"})
        tho = [["  Mua GPU\r\nhết   2 triệu  ", "", "Rẻ\n\nthật."], [], [" \r\n"], ["Cảnh hai <short pause> đây"]]
        res = _doc(pid, tho)

        assert len(google.calls) == 1, "1 lan bam = 1 lan goi Google"
        call = google.calls[0]
        assert call["headers"]["x-goog-api-key"] == KEY
        body = call["json"]
        assert body["model"] == "gemini-3.8-flash-lite-tts"
        assert body["generation_config"]["speech_config"] == [{"voice": MA}]
        part = body["input"][0]["content"][0]
        assert part["text"] == ("Mua gi pi iu hết hai triệu <short pause> Rẻ thật. <long pause> "
                                "Cảnh hai <short pause> đây"), part["text"]
        style = part["annotations"][0]["style"]
        assert style == motion_read.STYLE and not re.search("central|northern|southern|accent", style, re.I), "khong dan vung mien"

        assert motion_voice.TAKE_RE.fullmatch(res["take"]) and _files(tmp) == [res["take"]], _files(tmp)
        path = tmp / "motion" / pid / "takes" / res["take"]
        with wave.open(str(path), "rb") as wf:
            assert (wf.getframerate(), wf.getnchannels(), wf.getsampwidth()) == (48000, 1, 2)
            pcm = array("h", wf.readframes(wf.getnframes()))
        assert abs(len(pcm) / 48000 - 1.8) < 0.01 and abs(res["duration_sec"] - 1.8) < 0.01, res
        assert max(map(abs, pcm[: int(0.29 * 48000)])) == 0, "dem dau 0,3 giay"
        assert max(map(abs, pcm[-int(0.49 * 48000):])) == 0, "dem cuoi 0,5 giay"
        assert max(map(abs, pcm[int(0.35 * 48000): int(1.25 * 48000)])) > 4000
        assert motion_voice.get_take(pid, res["take"]).path == path
    print("[OK] doc: 1 lan goi dung giong/model/key, the nghi dung cho, 48 kHz mono, dem 0,3 + 0,5 giay")


def test_loi_google_khong_lo_va_khong_de_rac() -> None:
    def _chu(code: int, text: str) -> Any:
        return lambda: httpx.Response(code, text=text)

    cases = [
        (_chu(400, f"Invalid voice {MA} for key {KEY}"), 502, "hết hạn"),
        (_chu(404, "x" * 290 + MA), 502, "mã giọng"),  # lõi cắt 320 ký tự: mã bị cụt nửa
        (_chu(401, MA[:14]), 502, "Key trả phí"),
        (_chu(403, f"{KEY} {MA}"), 502, "mã 403"),
        (_chu(429, MA), 429, "hết lượt"),
        (_chu(503, MA), 502, "mã 503"),
        (lambda: httpx.ConnectError(f"hỏng {MA} {KEY}"), 502, "mạng"),
        (lambda: httpx.ReadTimeout(MA), 502, "tính tiền"),
        (lambda: httpx.Response(200, json={"steps": [], "note": MA}), 502, "Không lấy được tiếng"),
        (lambda: httpx.Response(200, text=f"khong phai json {MA}"), 502, "Không lấy được tiếng"),
        (lambda: ValueError(f"Gemini TTS lỗi (999) {MA}"), 502, "Không lấy được tiếng"),
    ]
    with _sandbox() as (google, pid, tmp):
        _cai()
        for reply, status, chu in cases:
            google.reply = reply
            google.calls.clear()
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                exc = _loi(lambda: _doc(pid, [["Xin chào"]]))
            assert exc.status_code == status and chu in exc.detail, (status, chu, exc.status_code, exc.detail)
            seen = exc.detail + out.getvalue() + err.getvalue()
            assert MA[:10] not in seen and KEY[:10] not in seen, seen
            assert len(google.calls) == 1, "loi thi khong tu goi lai (moi luot co the mat tien)"
            assert exc.__suppress_context__ and _files(tmp) == [] and not motion_read._BUSY
    print("[OK] loi Google/mang: cau chung + ma HTTP, khong lo key/ma, khong de file rac")


def test_hong_sau_khi_mua_va_bi_huy() -> None:
    with _sandbox() as (google, pid, tmp):
        _cai()

        def _hong(cmd: list[str]) -> Any:
            Path(cmd[-1]).write_bytes(b"dang do")
            raise RuntimeError("FFmpeg failed")

        with patch.object(dsp, "_run_subprocess", _hong):
            exc = _loi(lambda: _doc(pid, [["Xin chào"]]))
        assert exc.status_code == 500 and "không mất tiền" in exc.detail and len(google.calls) == 1
        assert [f[:4] for f in _files(tmp)] == ["mua-"], "giu tieng da mua, bo file do dang"
        res = _doc(pid, [["Xin chào"]])
        assert len(google.calls) == 1 and _files(tmp) == [res["take"]], "bam lai dung tieng da mua"
        assert _doc(pid, [["Xin chào"]])["take"] != res["take"] and len(google.calls) == 2, "xong roi bam nua = doc lai"
        with patch.object(dsp, "_run_subprocess", _hong):
            assert "không mất tiền" in _loi(lambda: _doc(pid, [["Khác"]])).detail
            assert "không mất tiền" not in _loi(lambda: _doc(pid, [["Khác"]])).detail and len(google.calls) == 3
        assert not [f for f in _files(tmp) if f.startswith("mua-")], "file tho hong 2 lan thi bo"
        for f in tmp.glob("motion/*/takes/*"):
            f.unlink()

        def _huy(cmd: list[str]) -> Any:
            Path(cmd[-1]).write_bytes(b"dang do")
            raise asyncio.CancelledError

        with patch.object(dsp, "_run_subprocess", _huy):
            try:
                _doc(pid, [["Xin chào"]])
            except asyncio.CancelledError:
                pass
            else:
                raise AssertionError("phai huy")
        assert [f[:4] for f in _files(tmp)] == ["mua-"] and not motion_read._BUSY

        def _prune_hong(_pid: str, _keep: bool = False) -> None:
            raise OSError("o dia")

        with patch.object(motion_read, "_prune", _prune_hong):
            res = _doc(pid, [["Xin chào"]])
        assert _files(tmp) == [res["take"]], "don luot cu hong khong duoc mat ket qua"

        takes = tmp / "motion" / pid / "takes"
        thu = [f"20200101-00000{i}-aaaaaa" for i in range(3)]  # bản tự thu cũ, không cảnh nào còn dùng
        for name in thu:
            (takes / f"{name}.wav").write_bytes(b"x")
            (takes / f"{name}.goc.webm").write_bytes(b"x")
        for _ in range(motion_voice.KEEP_UNUSED + 2):
            _doc(pid, [["Xin chào"]])
        left = _files(tmp)
        assert len([f for f in left if f[:15] not in {n[:15] for n in thu}]) == motion_voice.KEEP_UNUSED, "co goi _prune"
        assert all(f"{n}.wav" in left and f"{n}.goc.webm" in left for n in thu), "may doc khong duoc day ban tu thu di"
    print("[OK] FFmpeg hong / bi huy: khong de rac; don luot cu hong van tra ket qua")


def test_file_bi_khoa_va_don_tieng_mua_do() -> None:
    with _sandbox() as (google, pid, tmp):
        _cai()
        that, lan = os.replace, {"n": 0}

        def _khoa(a: Any, b: Any) -> None:
            if str(a).endswith(".tam"):
                lan["n"] += 1
                if lan["n"] <= 3 or lan["n"] > 100:
                    raise PermissionError("dang quet virus")
            that(a, b)

        with patch.object(motion_read.os, "replace", _khoa), patch.object(common.time, "sleep", lambda _s: None):
            res = _doc(pid, [["Xin chào"]])
            assert len(google.calls) == 1 and _files(tmp) == [res["take"]], "khoa mot lat thi van giu duoc tieng"
            lan["n"] = 100
            exc = _loi(lambda: _doc(pid, [["Xin chào"]]))
            assert exc.status_code == 500 and "tốn tiền" in exc.detail and _files(tmp) == [res["take"]]
        takes = tmp / "motion" / pid / "takes"
        for i in range(9):
            (takes / f"mua-{i}.wav").write_bytes(b"x")
        _doc(pid, [["Xin chào"]])
        assert len(list(takes.glob("mua-*"))) == motion_voice.KEEP_UNUSED, "khong de tieng mua do chong len mai"
    print("[OK] file bi khoa mot lat: thu lai, khong mat tieng da mua; tieng mua do cu duoc don")


def test_bam_dup() -> None:
    with _sandbox() as (google, pid, tmp):
        _cai()

        async def _hai_lan() -> list[Any]:
            gate = asyncio.Event()

            async def _cham(*_a: Any, **_k: Any) -> httpx.Response:
                google.calls.append({})
                await gate.wait()
                return _ok()

            with patch.object(httpx.AsyncClient, "post", _cham):
                req = motion_read.ReadRequest(scenes=[["Xin chào"]])
                first = asyncio.ensure_future(motion_read.read_scenes(pid, req))
                while not google.calls and not first.done():
                    await asyncio.wait({first}, timeout=0.01)
                try:
                    await motion_read.read_scenes(pid, req)
                    second: Any = None
                except HTTPException as exc:
                    second = exc
                gate.set()
                return [await first, second]

        first, second = asyncio.run(_hai_lan())
        assert second is not None and second.status_code == 409 and len(google.calls) == 1
        assert _files(tmp) == [first["take"]] and not motion_read._BUSY
    print("[OK] bam dup: lan sau bi 409, chi tra tien 1 lan")


def test_kieu_doc() -> None:
    mot = [["Xin chào"]]
    assert motion_read.ReadRequest(scenes=mot).kieu == "nen" and motion_read.KIEU["nen"] == motion_read.STYLE
    assert motion_read.KIEU["hai"] == ("Direction: Quick comic timing, a tiny pause right before each punchline.\n"
                                       + motion_read.STYLE)
    for la in ("tram", "", "NEN"):
        try:
            motion_read.ReadRequest(scenes=mot, kieu=la)
        except ValueError:  # FastAPI đổi thành 422
            pass
        else:
            raise AssertionError(f"phai tu choi kieu {la!r}")

    def _hong(cmd: list[str]) -> Any:
        raise RuntimeError("FFmpeg failed")

    def _dan(call: dict[str, Any]) -> str:
        return call["json"]["input"][0]["content"][0]["annotations"][0]["style"]

    with _sandbox() as (google, pid, tmp):
        _cai()
        for kieu, style in motion_read.KIEU.items():
            google.calls.clear()
            _doc(pid, mot, kieu=kieu)
            assert len(google.calls) == 1 and _dan(google.calls[0]) == style and motion_read.STYLE in style, kieu

        def _mua_do() -> set[str]:
            return {f for f in _files(tmp) if f.startswith("mua-")}

        cu = "mua-" + hashlib.sha256(f"{MA}|Xin chào".encode()).hexdigest()[:24] + ".wav"
        google.calls.clear()
        with patch.object(dsp, "_run_subprocess", _hong):
            _loi(lambda: _doc(pid, mot))
        assert _mua_do() == {cu}, "kieu nen giu ten file nhu ban cu"
        with patch.object(dsp, "_run_subprocess", _hong):
            _loi(lambda: _doc(pid, mot, kieu="hai"))
        assert len(google.calls) == 2 and len(_mua_do()) == 2, "cung loi khac kieu khong dung chung tieng mua do"
        with patch.dict(motion_read.KIEU, {"hai": "Direction: khac.\n" + motion_read.STYLE}):
            _doc(pid, mot, kieu="hai")
        assert len(google.calls) == 3, "doi cau dan thi khong dung nham tieng cu"
        _doc(pid, mot, kieu="hai")
        assert len(google.calls) == 3, "cau dan cu quay lai thi tieng mua do cua no con dung duoc"
        _doc(pid, mot)
        assert len(google.calls) == 3 and not _mua_do(), "kieu nen dung lai tieng da mua"
    print("[OK] kieu doc: dung cau dan, kieu la bi tu choi, khac kieu khong dung chung tieng mua do")


def test_quet_ma_giong() -> None:
    pat = scan_secrets.PATTERNS["Mã giọng"]
    for ma in (MA, "voice_" + "a1b2c3d4e5f", "voicekey_" + "abcdefgh12345678", '"voice_' + 'AbC123def456GhI7"'):
        assert pat.search(ma), "phai bat ma giong"
    for thuong in ("ai_voice_" + "studio_profiles_v2", "voice_" + "sample_analysis_result", "voice_{token}.wav",
                   "voice_" + "0123456789.wav", "voice_synth_", "my_voice_id"):
        assert not pat.search(thuong), thuong
    print("[OK] bo quet key bat ma giong, khong bao nham ten bien")


if __name__ == "__main__":
    test_cau_hinh()
    test_chan_truoc_khi_goi()
    test_doc_that()
    test_loi_google_khong_lo_va_khong_de_rac()
    test_hong_sau_khi_mua_va_bi_huy()
    test_file_bi_khoa_va_don_tieng_mua_do()
    test_bam_dup()
    test_kieu_doc()
    test_quet_ma_giong()
    print("ALL TESTS PASSED")
