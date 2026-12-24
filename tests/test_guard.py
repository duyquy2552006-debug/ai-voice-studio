"""Test chặn trang web lạ: Host/Origin lạ → 403, /media chỉ phát uploads + outputs, tên file không chèn được HTML.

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
        ("xin phep (preflight)", "OPTIONS", "/api/motion/voice-config",
         [host, ("Origin", LA), ("Access-Control-Request-Method", "POST")]),
        ("gui lenh ngam", "POST", "/api/open-pro-window", [host, ("Origin", LA), text_ct]),
        ("Origin null", "POST", "/api/open-pro-window", [host, ("Origin", "null"), json_ct]),
        ("Origin https", "GET", "/api/health", [host, ("Origin", f"https://{APP_HOST}")]),
        ("Origin sai cong", "GET", "/api/health", [host, ("Origin", "http://127.0.0.1:3000")]),
        ("Origin khac ten", "GET", "/api/health", [host, ("Origin", "http://localhost:8765")]),
        ("lap Origin", "GET", "/api/health", [host, ("Origin", f"http://{APP_HOST}"), ("Origin", LA)]),
        ("ten mien gia", "GET", "/api/abbreviations", [("Host", "trang-la.example:8765")]),
        ("ten mien gia, Origin khop", "GET", "/api/abbreviations",
         [("Host", "trang-la.example:8765"), ("Origin", "http://trang-la.example:8765")]),
        ("ten mien nhai", "GET", "/", [("Host", "127.0.0.1.trang-la.example")]),
        ("ten mien nhai 2", "GET", "/", [("Host", "localhost.trang-la.example:8765")]),
        ("cong rac", "GET", "/", [("Host", "127.0.0.1:abc")]),
        ("thieu Host", "GET", "/", []),
        ("lap Host", "GET", "/", [host, ("Host", "trang-la.example")]),
    ]
    for name, method, path, headers in chan:
        _kiem(name, 403, method, path, headers, b'{"target": "la"}')

    # 400 = đã qua cửa và tới code thật (đích cửa sổ lạ), không mở gì.
    _kiem("app tu goi", 400, "POST", "/api/open-pro-window", [host, ("Origin", f"http://{APP_HOST}"), json_ct], b'{"target": "la"}')
    _kiem("khong Origin (Node, script)", 400, "POST", "/api/open-pro-window", [host, json_ct], b'{"target": "la"}')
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


def test_khong_chen_html() -> None:
    """Tên file do người khác gửi có thể chứa mã HTML: mọi giá trị đưa vào innerHTML ở trang làm đẹp giọng phải được lọc."""
    src = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    khoi = [k for k in re.findall(r"innerHTML\s*=\s*(.*?);\n", src, re.S) if k != '""']
    gia_tri = [v for k in khoi for v in re.findall(r"\$\{([^}]*)\}", k)]
    assert len(khoi) == 2 and len(gia_tri) >= 7, (len(khoi), gia_tri)
    ho = [v for v in gia_tri if not re.fullmatch(r"escapeHtml\(item\.\w+\)|idx \+ 1", v)]
    assert not ho, f"gia tri chua loc: {ho}"
    print(f"[OK] {len(gia_tri)} gia tri dua vao trang deu duoc loc")


def main() -> None:
    test_chan_trang_la()
    test_media_chi_hai_thu_muc()
    test_khong_chen_html()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
