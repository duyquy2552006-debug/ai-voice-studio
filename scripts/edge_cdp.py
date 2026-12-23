"""Điều khiển Edge chạy ẩn qua DevTools (chỉ thư viện chuẩn) để thử trang thật: bấm nút, đọc chữ, chụp ảnh.

with Edge("http://127.0.0.1:8799/video.html", co=["--use-fake-ui-for-media-stream"]) as e:
    e.js("document.title")            # chạy 1 biểu thức trong trang, chờ promise, trả giá trị
    e.cho("window.xong === true", 20)  # chờ điều kiện đúng
    e.anh(Path("trang.png"))
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

EDGE_PATHS = [Path(d) / "Microsoft/Edge/Application/msedge.exe" for d in ("C:/Program Files (x86)", "C:/Program Files")]


def tim_edge() -> Path | None:
    return next((p for p in EDGE_PATHS if p.exists()), None)


class Edge:
    def __init__(self, url: str, co: list[str] | None = None, size: str = "1400,1000") -> None:
        exe = tim_edge()
        if not exe:
            raise FileNotFoundError("máy không có Edge")
        self.ho_so = Path(tempfile.mkdtemp(prefix="avs_edge_"))
        self.sock: socket.socket | None = None
        self.no = 0
        self.proc = subprocess.Popen(
            [str(exe), "--headless=new", "--disable-gpu", "--no-first-run", "--remote-debugging-port=0",
             # Hồ sơ thử không được tự đăng nhập: tiện ích đồng bộ về sẽ mở tab đè lên trang, trang bị ẩn là ngừng vẽ.
             "--disable-sync", "--disable-extensions", "--disable-features=msImplicitSignin",
             f"--user-data-dir={self.ho_so}", f"--window-size={size}", *(co or []), url],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self._noi(url)
        except BaseException:
            self.dong()
            raise

    def __enter__(self) -> "Edge":
        return self

    def __exit__(self, *_: Any) -> None:
        self.dong()

    def _noi(self, url: str) -> None:
        port_file, han = self.ho_so / "DevToolsActivePort", time.monotonic() + 20
        while time.monotonic() < han:
            try:
                port = int(port_file.read_text().splitlines()[0])
                tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=5).read())
                ws = next(t["webSocketDebuggerUrl"] for t in tabs if t["type"] == "page" and t["url"].startswith(url))
                break
            except (OSError, ValueError, IndexError, StopIteration):
                time.sleep(0.1)
        else:
            raise RuntimeError("Edge không mở được trang trong 20 giây")
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=60)
        path = ws.split(str(port), 1)[1]
        self.sock.sendall((f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           f"Sec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while not head.endswith(b"\r\n\r\n"):
            head += self._doc(1)
        if b" 101 " not in head:
            raise RuntimeError(f"DevTools từ chối: {head[:80]!r}")
        self.lenh("Emulation.setFocusEmulationEnabled", enabled=True)  # tab khác có đè lên thì trang vẫn vẽ
        # Lúc mới nối, tab có thể còn là trang trắng đang chờ chuyển sang url.
        if not self.cho(f'location.href.startsWith({json.dumps(url)}) && document.readyState === "complete"'):
            raise RuntimeError("trang không tải xong")

    def _doc(self, n: int) -> bytes:
        assert self.sock
        out = b""
        while len(out) < n:
            part = self.sock.recv(n - len(out))
            if not part:
                raise RuntimeError("Edge đã đóng kết nối")
            out += part
        return out

    def _gui(self, data: bytes) -> None:
        assert self.sock
        mask, n = os.urandom(4), len(data)
        size = bytes([0x80 | n]) if n < 126 else b"\xfe" + struct.pack(">H", n) if n < 65536 else b"\xff" + struct.pack(">Q", n)
        self.sock.sendall(b"\x81" + size + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _nhan(self) -> bytes:
        out = b""
        while True:
            a, b = self._doc(2)
            n = b & 127
            if n >= 126:
                n = struct.unpack(">H" if n == 126 else ">Q", self._doc(2 if n == 126 else 8))[0]
            data = self._doc(n)
            if a & 15 in (0, 1):  # khúc chữ; bỏ qua ping/pong
                out += data
                if a & 128:
                    return out

    def lenh(self, method: str, **params: Any) -> dict[str, Any]:
        self.no += 1
        self._gui(json.dumps({"id": self.no, "method": method, "params": params}).encode())
        while True:
            try:
                msg = json.loads(self._nhan())
            except TimeoutError as exc:
                raise RuntimeError(f"Edge không trả lời {method}: {str(params.get('expression', params))[:160]}") from exc
            if msg.get("id") == self.no:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg["result"]

    def js(self, expr: str) -> Any:
        res = self.lenh("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True, userGesture=True)
        if "exceptionDetails" in res:
            raise RuntimeError(f"JS lỗi: {res['exceptionDetails'].get('exception', {}).get('description', res)}"[:400])
        return res["result"].get("value")

    def cho(self, expr: str, giay: float = 15) -> bool:
        han = time.monotonic() + giay
        while time.monotonic() < han:
            if self.js(expr):
                return True
            time.sleep(0.1)
        return False

    def anh(self, path: Path) -> None:
        path.write_bytes(base64.b64decode(self.lenh("Page.captureScreenshot", format="png")["data"]))

    def dong(self) -> None:
        if self.sock:
            try:
                self._gui(b'{"id":0,"method":"Browser.close"}')
            except OSError:
                pass
            self.sock.close()
            self.sock = None
        for thu_lai in range(2):  # chờ Edge tự đóng; quá lâu thì tắt hẳn, không để lỗi dọn dẹp che mất kết quả thử
            try:
                self.proc.wait(timeout=10)
                break
            except subprocess.TimeoutExpired:
                if thu_lai == 0:
                    self.proc.kill()
        for _ in range(10):  # Edge nhả file hồ sơ chậm hơn tiến trình chính một chút
            shutil.rmtree(self.ho_so, ignore_errors=True)
            if not self.ho_so.exists():
                break
            time.sleep(0.2)
