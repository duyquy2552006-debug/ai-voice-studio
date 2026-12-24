"""4 lỗ hổng soát 24/12 (file cấu hình, dự án hỏng, máy chủ tắt, trần upload). Chỉ dùng thư mục tạm."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from fastapi import HTTPException, Request  # noqa: E402

from routes import common, motion, motion_read, motion_store, polish, video_input  # noqa: E402
from test_studio_e2e import _drive_coro, _find_js_runtime, _inline_threadpool, _make_synthetic_voice_wav  # noqa: E402


@contextmanager
def _tam() -> Iterator[Path]:
    tmp = Path(tempfile.mkdtemp(prefix="avs_lo_hong_"))
    try:
        yield tmp
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _luu(key: str) -> dict[str, bool]:
    return motion_read.set_voice_config(motion_read.VoiceConfigRequest(gemini_paid_key=key))


def test_cau_hinh_hong_giu_ban_cu() -> None:
    for bad in (b'{"gemini_api_key": "khoa-gia", ', b'["khoa-gia"]', b'\xff\xfekhoa-gia'):
        with _tam() as tmp:
            cfg = tmp / "cau_hinh.json"
            cfg.write_bytes(bad)
            with patch.object(common, "CHAT_CONFIG_FILE", cfg):
                got = _luu("khoa-moi")
            backups = list(tmp.glob("cau_hinh.json.corrupt-*.json"))
            assert len(backups) == 1 and backups[0].read_bytes() == bad, backups
            assert got == {"has_paid_key": True, "has_my_voice": False}, got
            assert json.loads(cfg.read_text(encoding="utf-8"))["gemini_paid_key"] == "khoa-moi"
            assert not list(tmp.glob("*.tmp"))
    print("[OK] cau hinh hong duoc giu lai nguyen tung byte")


def test_cau_hinh_ghi_dut_va_bi_khoa() -> None:
    with _tam() as tmp:
        cfg = tmp / "cau_hinh.json"
        with patch.object(common, "CHAT_CONFIG_FILE", cfg):
            _luu("khoa-gia")
            truoc = cfg.read_bytes()
            that = Path.write_text

            def dut(self: Path, data: str, *a: Any, **k: Any) -> int:
                that(self, data[: len(data) // 2], *a, **k)
                raise OSError("dia day")

            with patch.object(Path, "write_text", dut):
                _no_loi(OSError, lambda: common._save_chat_config({"gemini_paid_key": ""}))
            assert cfg.read_bytes() == truoc and not list(tmp.glob("*.tmp"))

            def khoa(self: Path) -> bytes:
                raise PermissionError("dang bi khoa")

            with patch.object(Path, "read_bytes", khoa), patch.object(common.time, "sleep", lambda _s: None):
                assert common._load_chat_config()["gemini_paid_key"] == "", "chi doc thi van chay bang mac dinh"
                assert motion_read.get_voice_config()["has_paid_key"] is False
                _no_loi(PermissionError, lambda: common._load_chat_config(strict=True))
                try:
                    _luu("khoa-khac")
                    raise AssertionError("dang bi khoa ma van luu")
                except HTTPException as exc:
                    assert exc.status_code == 503 and "Đợi vài giây" in exc.detail, exc.detail
            assert cfg.read_bytes() == truoc and not list(tmp.glob("*.corrupt-*"))
            assert common._load_chat_config()["gemini_paid_key"] == "khoa-gia"
    print("[OK] ghi dut / dang bi khoa khong mat key")


def _no_loi(loai: type[BaseException], fn: Any) -> None:
    try:
        fn()
    except loai:
        return
    raise AssertionError(f"phai bao {loai.__name__}")


def test_du_an_hong_duoc_dem() -> None:
    with _tam() as tmp, patch.object(motion_store, "MOTION_DIR", tmp):
        pid = motion.create_motion_project(motion_store.ProjectIn())["project"]["id"]
        (tmp / "hong").mkdir()
        (tmp / "hong" / "project.json").write_text("{", encoding="utf-8")
        (tmp / "chua-co-gi").mkdir()  # không có project.json: không tính là dự án
        got = motion.list_motion_projects()
        assert [p["id"] for p in got["projects"]] == [pid] and got["broken"] == 1, got
        assert [p["id"] for p in motion_store.list_projects()] == [pid]
    print("[OK] du an hong duoc dem")


JS_MAY_CHU_TAT = r"""
const fs=require('fs'),vm=require('vm');
const [api,voice,app,out]=process.argv.slice(2);
let tra;
const ctx={window:{},fetch:()=>tra()};
ctx.window.fetch=ctx.fetch;
ctx.window.AudioContext=function(){};
vm.createContext(ctx);
for(const f of [api,voice]) vm.runInContext(fs.readFileSync(f,'utf8'),ctx);
const src=fs.readFileSync(app,'utf8');
vm.runInContext(src.match(/^  function fetchServer[\s\S]*?^  }/m)[0]+"\n"+src.match(/^  async function apiJson[\s\S]*?^  }/m)[0],ctx);
const loi=(p)=>p.then(()=>null,(e)=>[e.name,e.message,e.status===undefined?null:e.status]);
(async()=>{
  const r={}, goi=()=>ctx.window.MotionApi.call('GET','');
  tra=()=>Promise.reject(new TypeError('Failed to fetch'));
  r.call=await loi(goi());
  r.voice=await loi(ctx.window.MotionVoice.create(()=>'/x').setParts([{take:'t.wav'}]));
  r.app=await loi(ctx.apiJson('/x'));
  r.upload=await loi(ctx.fetchServer('/api/upload'));
  tra=()=>Promise.reject(Object.assign(new Error('huy'),{name:'AbortError'}));
  r.huy=[await loi(goi()),await loi(ctx.fetchServer('/x'))];
  tra=async()=>({ok:false,status:409,json:async()=>({detail:'vua luu o cua so khac'})});
  r.http=[await loi(goi()),await loi(ctx.apiJson('/x'))];
  fs.writeFileSync(out,JSON.stringify(r));
})();
"""


def test_may_chu_tat() -> None:
    runtime = _find_js_runtime()
    if not runtime:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    static = ROOT / "static"
    with _tam() as tmp:
        script, out = tmp / "run.js", tmp / "out.json"
        script.write_text(JS_MAY_CHU_TAT, encoding="utf-8")
        files = [static / "motion" / "mo_api.js", static / "motion" / "mo_voice.js", static / "app.js", out]
        proc = subprocess.run([runtime, str(script), *map(str, files)], env={**os.environ, "ELECTRON_RUN_AS_NODE": "1"},
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, check=False)
        assert proc.returncode == 0 and out.exists(), proc.stderr
        r = json.loads(out.read_text(encoding="utf-8"))
    cau = "Không nối được máy chủ. Mở lại chay_voice_studio.bat rồi thử lại."
    for ten in ("call", "voice", "app", "upload"):
        assert r[ten] == ["Error", cau, None], (ten, r[ten])
    assert r["huy"] == [["AbortError", "huy", None]] * 2, r["huy"]
    assert r["http"] == [["Error", "vua luu o cua so khac", 409], ["Error", "vua luu o cua so khac", None]], r["http"]
    app = (static / "app.js").read_text(encoding="utf-8")
    assert len(re.findall(r"(?<![\w.])fetch\(", app)) == 1, "app.js: moi request phai di qua fetchServer"
    print("[OK] may chu tat bao cau tieng Viet, loi HTTP giu nguyen")


def _request(chunks: list[bytes], length: int | None = None, dut: bool = False) -> tuple[Request, list[int]]:
    """Request thật của Starlette, body đến từng khúc; dut=True: máy khách ngắt sau khúc cuối."""
    headers = [(b"x-filename", b"a.wav")] + ([] if length is None else [(b"content-length", str(length).encode())])
    cho = [{"type": "http.request", "body": c, "more_body": True} for c in chunks]
    cho.append({"type": "http.disconnect"} if dut else {"type": "http.request", "body": b"", "more_body": False})
    da_doc: list[int] = []

    async def receive() -> dict[str, Any]:
        msg = cho.pop(0)
        da_doc.append(len(msg.get("body", b"")))
        return msg

    return Request({"type": "http", "method": "POST", "path": "/api/upload", "headers": headers}, receive), da_doc


def _ma_loi(request: Request) -> tuple[int, str]:
    try:
        _drive_coro(polish.upload_audio(request))
    except HTTPException as exc:
        return exc.status_code, str(exc.detail)
    return 200, ""


@_inline_threadpool()
def test_upload_am_thanh() -> None:
    with _tam() as tmp:
        up = tmp / "uploads"
        up.mkdir()
        with patch.object(polish, "UPLOADS_DIR", up):
            with patch.object(video_input, "MAX_UPLOAD_BYTES", 100):
                req, da_doc = _request([b"x" * 300], length=300)
                code, detail = _ma_loi(req)
                assert code == 413 and "quá lớn" in detail and not da_doc, (code, detail, da_doc)
                req, da_doc = _request([b"x" * 60] * 5)  # không có Content-Length
                assert _ma_loi(req)[0] == 413 and len(da_doc) == 2, da_doc  # dừng ngay khi vượt, không đọc hết
                assert list(up.iterdir()) == [], list(up.iterdir())
            assert _ma_loi(_request([])[0])[0] == 400
            try:
                _drive_coro(polish.upload_audio(_request([b"x" * 60], dut=True)[0]))
            except Exception as exc:  # starlette.ClientDisconnect
                assert type(exc).__name__ == "ClientDisconnect", exc
            else:
                raise AssertionError("ngat giua chung phai bao loi")
            assert list(up.iterdir()) == [], f"con rac: {list(up.iterdir())}"

            wav = _make_synthetic_voice_wav(tmp / "a.wav", duration_sec=1.0)
            res = _drive_coro(polish.upload_audio(_request([wav[:1000], wav[1000:]], length=len(wav))[0]))
            assert (up / res["file_id"]).read_bytes() == wav and 0.9 <= res["duration_sec"] <= 1.1, res
    print("[OK] upload am thanh: tran dung luong, rong, ngat giua chung, file thuong")


def main() -> None:
    test_cau_hinh_hong_giu_ban_cu()
    test_cau_hinh_ghi_dut_va_bi_khoa()
    test_du_an_hong_duoc_dem()
    test_may_chu_tat()
    test_upload_am_thanh()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
