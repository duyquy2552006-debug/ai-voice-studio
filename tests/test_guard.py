"""Test chặn trang web lạ: Host/Origin lạ → 403, /media chỉ phát uploads + outputs, hồ sơ giọng không chèn được HTML.

Gọi thẳng app theo chuẩn ASGI (không cần mở cổng, không thêm thư viện).
"""

from __future__ import annotations

import asyncio
import re
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import server  # noqa: E402
from routes.common import DATA_DIR, OUTPUTS_DIR, UPLOADS_DIR  # noqa: E402

APP_HOST = "127.0.0.1:8765"
LA = "https://trang-la.example"


def _goi(method: str, path: str, headers: list[tuple[str, str]], body: bytes = b"") -> tuple[int, dict[str, str]]:
    """1 request ASGI → (mã, header). path là đường dẫn ĐÃ giải mã, như uvicorn đưa vào."""
    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method, "scheme": "http",
        "path": path, "raw_path": path.encode(), "query_string": b"", "root_path": "",
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers],
        "client": ("127.0.0.1", 5), "server": ("127.0.0.1", 8765),
    }
    sent: list[dict] = []
    inbox = [{"type": "http.request", "body": body, "more_body": False}]

    async def receive() -> dict:
        return inbox.pop(0) if inbox else {"type": "http.disconnect"}

    async def send(msg: dict) -> None:
        sent.append(msg)

    asyncio.run(server.app(scope, receive, send))
    start = next(m for m in sent if m["type"] == "http.response.start")
    return start["status"], {k.decode().lower(): v.decode() for k, v in start["headers"]}


def _kiem(name: str, want: int, method: str, path: str, headers: list[tuple[str, str]], body: bytes = b"") -> None:
    code, hdrs = _goi(method, path, headers, body)
    assert code == want, f"{name}: {code} != {want}"
    assert "access-control-allow-origin" not in hdrs, f"{name}: khong duoc cho phep nguon khac"
    assert "frame-ancestors 'self'" in hdrs.get("content-security-policy", ""), f"{name}: thieu chan nhung khung"
    assert ("sandbox" in hdrs["content-security-policy"]) == path.startswith("/media/"), f"{name}: sandbox chi cho /media"


def test_chan_trang_la() -> None:
    host = ("Host", APP_HOST)
    json_ct, text_ct = ("Content-Type", "application/json"), ("Content-Type", "text/plain")
    chan = [
        ("doc file du lieu", "GET", "/media/profiles.json", [host, ("Origin", LA)]),
        ("xin phep (preflight)", "OPTIONS", "/api/chat/config",
         [host, ("Origin", LA), ("Access-Control-Request-Method", "POST")]),
        ("gui lenh ngam", "POST", "/api/profiles/import", [host, ("Origin", LA), text_ct]),
        ("Origin null", "POST", "/api/profiles/import", [host, ("Origin", "null"), json_ct]),
        ("Origin https", "GET", "/api/health", [host, ("Origin", f"https://{APP_HOST}")]),
        ("Origin sai cong", "GET", "/api/health", [host, ("Origin", "http://127.0.0.1:3000")]),
        ("Origin khac ten", "GET", "/api/health", [host, ("Origin", "http://localhost:8765")]),
        ("lap Origin", "GET", "/api/health", [host, ("Origin", f"http://{APP_HOST}"), ("Origin", LA)]),
        ("ten mien gia", "GET", "/api/profiles", [("Host", "trang-la.example:8765")]),
        ("ten mien gia, Origin khop", "GET", "/api/profiles",
         [("Host", "trang-la.example:8765"), ("Origin", "http://trang-la.example:8765")]),
        ("ten mien nhai", "GET", "/", [("Host", "127.0.0.1.trang-la.example")]),
        ("ten mien nhai 2", "GET", "/", [("Host", "localhost.trang-la.example:8765")]),
        ("cong rac", "GET", "/", [("Host", "127.0.0.1:abc")]),
        ("thieu Host", "GET", "/", []),
        ("lap Host", "GET", "/", [host, ("Host", "trang-la.example")]),
    ]
    for name, method, path, headers in chan:
        _kiem(name, 403, method, path, headers, b"{}")

    # 400 = đã qua cửa và tới code thật ("File JSON phải là danh sách"), không ghi gì.
    _kiem("app tu goi", 400, "POST", "/api/profiles/import", [host, ("Origin", f"http://{APP_HOST}"), json_ct], b"{}")
    _kiem("khong Origin (Node, script)", 400, "POST", "/api/profiles/import", [host, json_ct], b"{}")
    _kiem("localhost viet hoa", 200, "GET", "/", [("Host", "Localhost:8765")])
    _kiem("cong khac", 200, "GET", "/video.html", [("Host", "127.0.0.1:8799")])
    print(f"[OK] chan {len(chan)} kieu trang la, app tu goi van chay")


def test_media_chi_hai_thu_muc() -> None:
    host = [("Host", APP_HOST)]
    ten = f"guard_{uuid.uuid4().hex}.html"  # ca xấu nhất: file nạp vào được phát như trang web
    files = [UPLOADS_DIR / ten, OUTPUTS_DIR / ten, DATA_DIR / ten]
    try:
        for f in files:
            f.write_text("x", encoding="utf-8")
        _kiem("uploads", 200, "GET", f"/media/uploads/{ten}", host)
        _kiem("outputs", 200, "GET", f"/media/outputs/{ten}", host)
        for path in (f"/media/{ten}", f"/media/outputs/../{ten}", f"/media/uploads/../{ten}",
                     f"/media/outputs/..\\{ten}", f"/media/motion/{ten}"):
            _kiem(path, 404, "GET", path, host)
    finally:
        for f in files:
            f.unlink(missing_ok=True)
    print("[OK] /media chi phat uploads + outputs")


def test_ho_so_khong_chen_html() -> None:
    """Hồ sơ giọng có thể nhập từ file người khác gửi: mọi giá trị đưa vào innerHTML phải được lọc."""
    src = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    khoi = re.findall(r"innerHTML\s*=\s*\n(.*?);\n", src, re.S)
    gia_tri = [v for k in khoi for v in re.findall(r"\$\{([^}]*)\}", k) if re.search(r"\b(prof|d)\.", v)]
    assert len(gia_tri) >= 6, f"khong tim thay the ho so trong app.js ({len(gia_tri)})"
    loc = r'(escapeHtml|numText)\((prof|d)\.\w+( \|\| "[^"]*")?\)|prof\.gender === "female" \? "Nữ" : "Nam"'
    ho = [v for v in gia_tri if not re.fullmatch(loc, v)]
    assert not ho, f"gia tri ho so chua loc: {ho}"
    assert re.search(r"function numText\(v\)\s*\{\s*return String\(Number\(v\) \|\| 0\);", src), "numText phai ep ve so"
    print(f"[OK] {len(gia_tri)} gia tri ho so deu duoc loc")


def main() -> None:
    test_chan_trang_la()
    test_media_chi_hai_thu_muc()
    test_ho_so_khong_chen_html()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
