"""在未安装 Node 的环境中托管已构建的前端（dist），并把 /api 代理到 FastAPI。

启动：python backend/serve_web.py
访问：http://localhost:5173
"""

from __future__ import annotations

import http.client
import mimetypes
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
API_HOST = "127.0.0.1"
API_PORT = int(os.getenv("API_PORT") or 8000)
FRONT_PORT = int(os.getenv("FRONT_PORT") or 5173)
HOP_HEADERS = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers", "transfer-encoding", "upgrade"}


class WebHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIST), **kwargs)

    def log_message(self, fmt: str, *args) -> None:
        sys.stdout.write("[web] %s\n" % (fmt % args))

    def _is_api(self) -> bool:
        return self.path == "/api" or self.path.startswith("/api/")

    def _proxy(self) -> None:
        length = int(self.headers.get("content-length") or 0)
        connection = http.client.HTTPConnection(API_HOST, API_PORT, timeout=600)
        try:
            connection.putrequest(self.command, self.path, skip_host=True, skip_accept_encoding=True)
            connection.putheader("Host", f"{API_HOST}:{API_PORT}")
            for key, value in self.headers.items():
                if key.lower() in HOP_HEADERS or key.lower() == "host":
                    continue
                connection.putheader(key, value)
            connection.endheaders()
            remaining = length
            while remaining > 0:
                chunk = self.rfile.read(min(65536, remaining))
                if not chunk:
                    break
                connection.send(chunk)
                remaining -= len(chunk)
            response = connection.getresponse()
            payload = response.read()
            self.send_response(response.status)
            for key, value in response.getheaders():
                if key.lower() in HOP_HEADERS or key.lower() == "content-length":
                    continue
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(payload)
        except Exception as error:  # noqa: BLE001
            message = f'{{"error":{{"code":"PROXY_ERROR","message":"后端未启动或连接失败：{error}"}}}}'.encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(message)))
            self.end_headers()
            self.wfile.write(message)
        finally:
            connection.close()

    def do_GET(self) -> None:
        if self._is_api():
            self._proxy()
            return
        super().do_GET()

    def do_HEAD(self) -> None:
        if self._is_api():
            self._proxy()
            return
        super().do_HEAD()

    def do_POST(self) -> None:
        if self._is_api():
            self._proxy()
            return
        self.send_error(405)

    do_PUT = do_POST
    do_PATCH = do_POST
    do_DELETE = do_POST

    def do_OPTIONS(self) -> None:
        if self._is_api():
            self._proxy()
            return
        self.send_response(204)
        self.end_headers()

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store" if self._is_api() else "no-cache")
        super().end_headers()


def main() -> None:
    if not DIST.exists():
        raise SystemExit("未找到 dist 目录，请先执行 npm run build，或改用 npm run dev")
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("text/css", ".css")
    server = ThreadingHTTPServer(("0.0.0.0", FRONT_PORT), WebHandler)
    print(f"[web] http://localhost:{FRONT_PORT}  ->  dist={DIST}")
    print(f"[web] /api 代理 -> http://{API_HOST}:{API_PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
