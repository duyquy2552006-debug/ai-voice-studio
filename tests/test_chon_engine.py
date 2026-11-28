"""Test logic tự chọn engine Gemini/Edge (static/presets.js: decideEngine, restoreEngineFlags). Tự chạy được, chạy được trên Ubuntu CI."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from test_studio_e2e import _find_js_runtime  # noqa: E402

PRESETS = ROOT / "static" / "presets.js"
APP = ROOT / "static" / "app.js"

# (tên ca, đầu vào decideEngine, kết quả mong đợi)
DECIDE_CASES = [
    ("co key + edge -> gemini", {"engine": "edge", "hasKey": True, "manual": False, "auto": False},
     {"engine": "gemini", "auto": True, "changed": True}),
    ("co key + edge chon tay -> giu", {"engine": "edge", "hasKey": True, "manual": True, "auto": False},
     {"engine": "edge", "auto": False, "changed": False}),
    ("khong key + gemini tu chon -> edge", {"engine": "gemini", "hasKey": False, "manual": False, "auto": True},
     {"engine": "edge", "auto": False, "changed": True}),
    ("khong key + gemini chon tay -> giu", {"engine": "gemini", "hasKey": False, "manual": True, "auto": False},
     {"engine": "gemini", "auto": False, "changed": False}),
    ("co key + gemini tu chon -> khong doi", {"engine": "gemini", "hasKey": True, "manual": False, "auto": True},
     {"engine": "gemini", "auto": True, "changed": False}),
    ("khong key + edge -> khong doi", {"engine": "edge", "hasKey": False, "manual": False, "auto": False},
     {"engine": "edge", "auto": False, "changed": False}),
]

# (tên ca, snapshot, manualNow, cờ mong đợi, hasKey sau đó, engine cuối cùng mong đợi)
RESTORE_CASES = [
    ("reload: edge chon tay + co key -> giu edge (loi 1)", {"engine": "edge", "engineManual": True}, False,
     {"engine": "edge", "manual": True, "auto": False}, True, "edge"),
    ("reload: gemini tu chon + khong key -> edge (loi 2)", {"engine": "gemini", "engineManual": False}, False,
     {"engine": "gemini", "manual": False, "auto": True}, False, "edge"),
    ("sync: cua so dang chon tay nhan gemini tu chon -> theo co cua snapshot (loi 3)",
     {"engine": "gemini", "engineManual": False}, True,
     {"engine": "gemini", "manual": False, "auto": True}, False, "edge"),
    ("snapshot thieu co + dang chon tay -> van chon tay", {"engine": "gemini"}, True,
     {"engine": "gemini", "manual": True, "auto": False}, False, "gemini"),
    ("snapshot cu edge thieu co + co key -> gemini 1 lan", {"engine": "edge"}, False,
     {"engine": "edge", "manual": False, "auto": False}, True, "gemini"),
    ("engine la -> edge", {"engine": "xyz", "engineManual": False}, False,
     {"engine": "edge", "manual": False, "auto": False}, False, "edge"),
]


def _chay_js() -> dict | None:
    runtime = _find_js_runtime()
    if not runtime:
        return None
    tmp = Path(tempfile.mkdtemp(prefix="avs_engine_"))
    try:
        out = tmp / "out.json"
        js = (
            "const fs=require('fs'),vm=require('vm');"
            "const ctx={window:{}};vm.createContext(ctx);"
            f"vm.runInContext(fs.readFileSync({json.dumps(str(PRESETS))},'utf8'),ctx);"
            "const P=ctx.window.VoiceStudioPresets;"
            f"const dc={json.dumps([c[1] for c in DECIDE_CASES])};"
            f"const rc={json.dumps([[c[1], c[2], c[4]] for c in RESTORE_CASES])};"
            "const decide=dc.map(f=>P.decideEngine(f));"
            # Đi đúng thứ tự app: applyFormState (restore) rồi updateChatKeyStatus (decide).
            "const restore=rc.map(([s,m,k])=>{const r=P.restoreEngineFlags(s,m);"
            "const d=P.decideEngine({engine:r.engine,hasKey:k,manual:r.manual,auto:r.auto});return {flags:r,final:d.engine};});"
            f"fs.writeFileSync({json.dumps(str(out))},JSON.stringify({{decide,restore}}));"
        )
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1"}
        proc = subprocess.run([runtime, "-e", js], env=env, capture_output=True, text=True, timeout=20, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay presets.js loi: {proc.stderr}"
        return json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_logic_chon_engine() -> None:
    r = _chay_js()
    if r is None:
        print("[BO QUA] khong co V8 (Code.exe/node)")
        return
    for (name, _inp, want), got in zip(DECIDE_CASES, r["decide"]):
        assert got == want, f"decideEngine '{name}': {got} != {want}"
    for (name, _s, _m, want_flags, _k, want_final), got in zip(RESTORE_CASES, r["restore"]):
        assert got["flags"] == want_flags, f"restoreEngineFlags '{name}': {got['flags']} != {want_flags}"
        assert got["final"] == want_final, f"'{name}': engine cuoi {got['final']} != {want_final}"
    print(f"[OK] {len(DECIDE_CASES)} ca decideEngine + {len(RESTORE_CASES)} ca khoi phuc snapshot")


def test_app_noi_dung() -> None:
    src = APP.read_text(encoding="utf-8")
    assert "engineManual: state.engineTouched" in src, "readFormState phai luu co engineManual"
    assert "Presets.decideEngine(" in src and "Presets.restoreEngineFlags(" in src, "app.js phai dung ham thuan"
    m = re.search(r'addEventListener\("DOMContentLoaded".*', src, re.S)
    assert m, "khong tim thay DOMContentLoaded trong app.js"
    boot = m.group(0)
    i_sync, i_chat = boot.find("initCrossViewSync();"), boot.find("await initChatDrawer();")
    assert 0 <= i_sync < i_chat, "phai khoi phuc state (initCrossViewSync) truoc khi xet key lan cuoi (initChatDrawer)"
    print("[OK] app.js luu co + thu tu khoi dong")


def main() -> None:
    test_logic_chon_engine()
    test_app_noi_dung()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
