"""Test logic routes/: lỗi cũ review PR #11 phát hiện + từ điển viết tắt (G4). Tự chạy được, chạy được trên Ubuntu CI."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from fastapi import HTTPException  # noqa: E402

from routes import abbr_store, chat, common, polish, synthesize, system  # noqa: E402
from routes.voice_dna import _normalize_voice_dna, _parse_tuning_intent  # noqa: E402
from test_studio_e2e import _drive_coro, _inline_threadpool, _make_synthetic_voice_wav  # noqa: E402

BASE_DSP = {"formant_semitones": 0.0, "pitch_semitones": 0.0, "bass_db": 1.0, "presence_db": 1.0, "speed": 1.0}


def _tune(message: str) -> tuple[dict[str, Any], list[str], str | None]:
    return _parse_tuning_intent(message, {"dsp": dict(BASE_DSP)})


def test_tu_khoa_khop_nguyen_cum() -> None:
    state, changes, _ = _tune("cham hon")
    assert state["dsp"]["speed"] == 0.94 and state["dsp"]["bass_db"] == 1.0, (state, changes)
    state, changes, _ = _tune("tram hon")
    assert state["dsp"]["bass_db"] == 2.5 and len(changes) == 1, (state, changes)
    for msg in ("am hon", "ấm hơn nữa"):
        state, changes, _ = _tune(msg)
        assert state["dsp"]["bass_db"] == 2.5 and changes == ["Bass +2.5dB"], (msg, changes)


def test_doc_thu_khong_doi_thong_so() -> None:
    state, changes, preview = _tune("đọc thử: Hôm nay ở Hà Nội trời chậm lại")
    assert changes == [] and "region" not in state and state["dsp"]["speed"] == 1.0, (state, changes)
    assert preview == "Hôm nay ở Hà Nội trời chậm lại"
    state, changes, preview = _tune("chậm lại, đọc thử: Xin chào")
    assert state["dsp"]["speed"] == 0.94 and preview == "Xin chào", (state, preview)
    _, changes, preview = _tune("nhanh hơn rồi đọc thử")
    assert changes and preview and "Xin chào" in preview
    state, changes, preview = _tune("Yêu cầu: trầm hơn rồi đọc thử")
    assert changes and state["dsp"]["bass_db"] > BASE_DSP["bass_db"] and "trầm hơn" not in (preview or ""), (changes, preview)


def test_dna_bool_chuoi() -> None:
    raw = {"dsp": {"denoise": "false", "deess": "true", "low_cut": 0, "normalize_lufs": "abc"}}
    out = _normalize_voice_dna(raw)["dsp"]
    assert (out["denoise"], out["deess"], out["low_cut"], out["normalize_lufs"]) == (False, True, False, True), out
    out = _normalize_voice_dna({"dsp": {"denoise": True, "low_cut": "Tắt"}})["dsp"]
    assert out["denoise"] is True and out["low_cut"] is False and out["normalize_lufs"] is True, out


def test_profiles_hong_duoc_sao_luu() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="avs_test_prof_"))
    try:
        prof = tmp / "profiles.json"
        for bad in ("{hỏng", '{"khong": "phai list"}', '[1, "x"]'):
            prof.write_text(bad, encoding="utf-8")
            with patch.object(common, "PROFILES_FILE", prof):
                left = system.delete_profile("khong_ton_tai")["profiles"]
            backups = list(tmp.glob("profiles.corrupt-*.json"))
            assert len(backups) == 1 and backups[0].read_text(encoding="utf-8") == bad, backups
            assert len(left) >= 3 and json.loads(prof.read_text(encoding="utf-8")) == left
            assert not list(tmp.glob("*.tmp"))
            backups[0].unlink()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@_inline_threadpool()
def test_chat_bao_loi_gemini() -> None:
    fid = "test_routes_logic_gemini.wav"
    _make_synthetic_voice_wav(common.UPLOADS_DIR / fid, duration_sec=1.6)
    cfg = {"gemini_api_key": "khong-phai-key", "model": "m", "tts_model": "t"}

    async def _fail(**_: Any) -> str:
        raise RuntimeError("Gemini API lỗi (403): denied")

    async def _no_json(**_: Any) -> str:
        return "không có khối JSON nào"

    try:
        for fake, expect in ((_fail, "403"), (_no_json, "không trả JSON DNA")):
            with patch.object(chat, "_load_chat_config", return_value=cfg), patch.object(chat, "_call_gemini_api", fake):
                res = _drive_coro(chat.chat_message(chat.ChatMessageRequest(message="", file_id=fid, state={})))
            assert expect in res["reply"] and res["action"]["type"] == "apply_dna", res["reply"]
            assert "khong-phai-key" not in res["reply"]
    finally:
        (common.UPLOADS_DIR / fid).unlink(missing_ok=True)


def test_polish_batch_loi_khong_de_rac() -> None:
    fid = "test_routes_logic_batch.wav"
    _make_synthetic_voice_wav(common.UPLOADS_DIR / fid, duration_sec=1.0)
    before = set(p.name for p in common.OUTPUTS_DIR.iterdir())
    calls = {"n": 0}

    def _dsp(src: Path, out: Path, params: dict[str, Any]) -> dict[str, Any]:
        calls["n"] += 1
        out.write_bytes(src.read_bytes())
        if calls["n"] == 2:
            raise RuntimeError("ffmpeg hỏng giả lập")
        return {"duration_sec": 1.0}

    try:
        for file_ids, patched, code in (([fid, "khong_co.wav"], False, 404), ([fid, fid], True, 500)):
            with patch.object(polish.dsp, "apply_vocal_dsp", _dsp if patched else polish.dsp.apply_vocal_dsp):
                try:
                    polish.polish_batch(polish.PolishBatchRequest(file_ids=file_ids, dsp={}))
                    raise AssertionError("phải lỗi")
                except HTTPException as exc:
                    assert exc.status_code == code, exc.detail
            assert set(p.name for p in common.OUTPUTS_DIR.iterdir()) == before
        assert calls["n"] == 2
    finally:
        (common.UPLOADS_DIR / fid).unlink(missing_ok=True)


def test_tu_dien_viet_tat_luu_doc() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="avs_test_abbr_"))
    try:
        with patch.object(abbr_store, "ABBR_FILE", tmp / "abbreviations.json"):
            assert system.get_abbreviations()["abbreviations"] == {}
            assert system.get_abbreviations()["defaults"]["UBND"] == "ủy ban nhân dân"
            saved = system.put_abbreviations(system.AbbreviationsRequest(abbreviations={" GPU ": " gi pi iu ", "": "x", "KOL": "", "N": None}))
            assert saved["abbreviations"] == {"GPU": "gi pi iu"}, saved
            assert system.get_abbreviations()["abbreviations"] == {"GPU": "gi pi iu"}
            for bad in ({"K" * 41: "x"}, {"K": "x" * 121}, {f"K{i}": "x" for i in range(301)}):
                try:
                    system.put_abbreviations(system.AbbreviationsRequest(abbreviations=bad))
                    raise AssertionError("phải lỗi 400")
                except HTTPException as exc:
                    assert exc.status_code == 400, exc.detail
            assert system.get_abbreviations()["abbreviations"] == {"GPU": "gi pi iu"}  # lỗi không ghi đè file
            # Sửa tay vượt giới hạn: bỏ mục sai, giữ mục đúng, cắt ở 300 (không mất cả từ điển).
            big = {"OK": "ô kê", "K" * 41: "x", **{f"K{i}": "y" for i in range(400)}}
            (tmp / "abbreviations.json").write_text(json.dumps(big), encoding="utf-8")
            loaded = abbr_store._load_abbreviations()
            assert len(loaded) == 300 and loaded["OK"] == "ô kê" and "K" * 41 not in loaded
            # Không phải object JSON: sao lưu rồi mới trả {} (lần lưu sau không xóa được bản gốc).
            for bad in ("{hỏng", "[1, 2]"):
                (tmp / "abbreviations.json").write_text(bad, encoding="utf-8")
                assert abbr_store._load_abbreviations() == {}
                backups = list(tmp.glob("abbreviations.corrupt-*.json"))
                assert len(backups) == 1 and backups[0].read_text(encoding="utf-8") == bad, backups
                backups[0].unlink()
            # Lỗi đọc (OSError): TTS vẫn chạy với {}, GET báo lỗi để UI không lưu đè.
            (tmp / "abbreviations.json").mkdir()
            assert abbr_store._load_abbreviations(for_tts=True) == {}
            try:
                system.get_abbreviations()
                raise AssertionError("GET phải báo lỗi")
            except OSError:
                pass
            assert not list(tmp.glob("*.tmp"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_tu_dien_truyen_vao_tts() -> None:
    seen: list[Any] = []

    async def _fake(**kw: Any) -> dict[str, Any]:
        seen.append(kw.get("abbreviations"))
        return {"filename": "x.wav", "duration_sec": 1.0, "base_voice": "v"}

    abbr = {"KOL": "cây ô eo"}
    cfg = {"gemini_api_key": "", "model": "m", "tts_model": "t"}
    with (
        patch.object(synthesize, "_load_abbreviations", return_value=abbr),
        patch.object(chat, "_load_abbreviations", return_value=abbr),
        patch.object(synthesize, "_load_chat_config", return_value=cfg),
        patch.object(chat, "_load_chat_config", return_value=cfg),
        patch.object(synthesize.tts_engine, "synthesize_with_dsp", _fake),
    ):
        _drive_coro(synthesize.synthesize(synthesize.SynthesizeRequest(text="KOL nói")))
        res = _drive_coro(chat.chat_message(chat.ChatMessageRequest(message="đọc thử: KOL nói", state={})))
    assert seen == [abbr, abbr], (seen, res)


def main() -> None:
    test_tu_khoa_khop_nguyen_cum()
    test_doc_thu_khong_doi_thong_so()
    test_dna_bool_chuoi()
    test_profiles_hong_duoc_sao_luu()
    test_chat_bao_loi_gemini()
    test_polish_batch_loi_khong_de_rac()
    test_tu_dien_viet_tat_luu_doc()
    test_tu_dien_truyen_vao_tts()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
