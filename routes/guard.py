"""Chặn trang web lạ: app chỉ nhận yêu cầu tới 127.0.0.1/localhost và do chính trang của app gửi.

- Host lạ: chống tên miền giả trỏ về máy này (DNS rebinding).
- Origin lạ: chống trang khác đọc dữ liệu hoặc gửi lệnh ngầm. Không có Origin (mở trang, thẻ audio, Node, script) → cho qua.
- frame-ancestors: trang khác không nhúng được app vào khung. Trình duyệt xét MỌI khung cha, nên cần cả vscode-file:.
- sandbox cho /media: file người dùng nạp (vd âm thanh đội tên .html) mở thẳng cũng không chạy được mã với quyền của app.
"""

from __future__ import annotations

import re
from typing import Any

from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse


_LOCAL_HOST = re.compile(r"(127\.0\.0\.1|localhost)(:\d{1,5})?")
FRAME_POLICY = "frame-ancestors 'self' vscode-webview: vscode-file:"


def is_local_request(headers: list[tuple[bytes, bytes]]) -> bool:
    """headers thô của ASGI (tên viết thường). Giữ dạng danh sách để thấy được header bị lặp."""
    hosts = [v.decode("latin-1").lower() for k, v in headers if k == b"host"]
    origins = [v.decode("latin-1").lower() for k, v in headers if k == b"origin"]
    if len(hosts) != 1 or not _LOCAL_HOST.fullmatch(hosts[0]):
        return False
    return all(o == f"http://{hosts[0]}" for o in origins)


class LocalOnlyMiddleware:
    """ASGI thuần, không đọc thân request: tải video lớn vẫn chạy theo dòng như cũ."""

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        policy = FRAME_POLICY + ("; sandbox" if scope["path"].startswith("/media/") else "")

        async def send_with_policy(message: Any) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)["Content-Security-Policy"] = policy
            await send(message)

        if is_local_request(scope["headers"]):
            await self.app(scope, receive, send_with_policy)
        else:
            resp = JSONResponse({"detail": "Chỉ nhận yêu cầu từ chính app trên máy này."}, status_code=403)
            await resp(scope, receive, send_with_policy)
