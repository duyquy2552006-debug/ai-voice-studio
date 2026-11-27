"""Test prompt Claude Project / Đạo diễn trong static/presets.js (C2). Tự chạy được, chạy được trên Ubuntu CI."""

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
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import vi_text  # noqa: E402
from test_studio_e2e import _find_js_runtime  # noqa: E402

PRESETS = ROOT / "static" / "presets.js"
XML_TAGS = ("nhan_vat", "quy_tac", "the_hop_le", "vi_du", "dinh_dang")
STYLE_MAX = 300


def _js_string_array(src: str, name: str) -> tuple[str, ...]:
    m = re.search(rf"const {name} = \[(.*?)\];", src, re.S)
    assert m, f"khong thay mang {name} trong presets.js"
    return tuple(re.findall(r'"([^"]*)"', m.group(1)))


def test_danh_sach_the() -> None:
    src = PRESETS.read_text(encoding="utf-8")
    tags = _js_string_array(src, "GEMINI_TAGS")
    assert tags == vi_text.GEMINI_VOCAL_TAGS, "GEMINI_TAGS phai trung thu tu vi_text.GEMINI_VOCAL_TAGS"
    rec = _js_string_array(src, "RECOMMENDED_TAGS")
    assert len(rec) == 8 and set(rec) <= set(tags), rec
    print("[OK] danh sach the khop vi_text")


def _chay_presets() -> dict | None:
    runtime = _find_js_runtime()
    if not runtime:
        return None
    state = {
        "voiceName": "Kenh Thu", "gender": "female", "age": 28, "region": "south",
        "resonance": "warm_mid", "texture": "soft_breathy", "micStyle": "close_podcast",
        "pacing": "slow_measured", "emotion": "warm_calm",
        "extraNotes": "GHI_CHU_RIENG", "script": "KICH_BAN_THU 123",
    }
    tmp = Path(tempfile.mkdtemp(prefix="avs_prompt_"))
    try:
        out = tmp / "out.json"
        js = (
            "const fs=require('fs'),vm=require('vm');"
            "const ctx={window:{}};vm.createContext(ctx);"
            f"vm.runInContext(fs.readFileSync({json.dumps(str(PRESETS))},'utf8'),ctx);"
            f"const P=ctx.window.VoiceStudioPresets,s={json.dumps(state)};"
            "const bare=Object.assign({},s,{extraNotes:'',script:''});"
            f"fs.writeFileSync({json.dumps(str(out))},JSON.stringify({{"
            "project:P.buildClaudeProjectSetup(s),director:P.buildClaudeDirectorPrompt(s),"
            "directorBare:P.buildClaudeDirectorPrompt(bare),studio:P.buildGeminiStudioPrompt(s).fullCombined,"
            "examples:P.CLAUDE_EXAMPLES,rec:P.RECOMMENDED_TAGS}));"
        )
        env = {**os.environ, "ELECTRON_RUN_AS_NODE": "1"}
        proc = subprocess.run([runtime, "-e", js], env=env, capture_output=True, text=True, timeout=20, check=False)
        assert proc.returncode == 0 and out.exists(), f"chay presets.js loi: {proc.stderr}"
        return json.loads(out.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_noi_dung_prompt() -> None:
    r = _chay_presets()
    if r is None:
        print("[BO QUA] khong co V8 (Code.exe/node) — chi kiem tinh")
        return
    for name in ("project", "director"):
        p = r[name]
        for tag in XML_TAGS:
            # Lời dẫn được nhắc tên thẻ; khối thật = thẻ mở/đóng nằm riêng 1 dòng.
            opened = len(re.findall(rf"^<{tag}>$", p, re.M))
            assert opened == 1 and p.count(f"</{tag}>") == 1, f"{name}: thieu/lap khoi <{tag}>"
        assert p.count("<truoc>") == 2 and p.count("<sau>") == 2, f"{name}: phai co 2 vi du truoc/sau"
        for t in vi_text.GEMINI_VOCAL_TAGS:
            assert f"<{t}>" in p, f"{name}: thieu the <{t}>"
        assert f"tối đa {STYLE_MAX} ký tự" in p and "ĐÚNG 2 khối code" in p, name
        assert "Kenh Thu" in p and "GHI_CHU_RIENG" in p, f"{name}: thieu thong so nhan vat"
    assert "<kich_ban_goc>\nKICH_BAN_THU 123\n</kich_ban_goc>" in r["director"]
    assert "<kich_ban_goc>" not in r["project"]
    assert "Lưu ý riêng" not in r["directorBare"], "extraNotes rong thi khong in dong"
    assert "<kich_ban_goc>\n\n" not in r["directorBare"], "script rong thi dung kich ban mau"
    for ex in r["examples"]:
        assert len(ex["style"]) < STYLE_MAX, f"style vi du dai {len(ex['style'])}"
        assert "(" not in ex["script"] and "[" not in ex["script"], "vi du khong duoc co chi dan trong ngoac"
        found = re.findall(r"<([^<>]+)>", ex["script"])
        assert found and set(found) <= set(r["rec"]), f"vi du dung the ngoai danh sach uu tien: {found}"
        sentences = len(re.findall(r"[.!?…]", ex["script"]))
        assert len(found) <= max(1, sentences // 2), "vi du pham quy tac ~1 the / 2-3 cau"
    assert all(f"<{t}>" in r["studio"] for t in r["rec"]), "ghi chu Gemini Studio phai liet ke the uu tien"
    print("[OK] noi dung 2 prompt Claude + ghi chu Gemini Studio")


def main() -> None:
    test_danh_sach_the()
    test_noi_dung_prompt()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
