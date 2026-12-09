"""Serve the latest AnyLogic mobile snapshot without external dependencies."""

import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree.ElementTree import ParseError

from cabin_scene import cabin_scene


SNAPSHOT = Path(__file__).resolve().parents[1] / ".lift_mobile" / "live.json"
STALE_AFTER_MS = 6000


class SnapshotHandler(BaseHTTPRequestHandler):
    def respond(self, status, data):
        body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/cabin-scene":
            try:
                scene = cabin_scene()
            except (OSError, ParseError, ValueError, TypeError, KeyError, AttributeError):
                self.respond(503, {"error": "暂时无法提供轿厢画面"})
                return
            self.respond(200, scene)
            return
        if path != "/api/state":
            self.respond(404, {"error": "没有这个接口"})
            return
        try:
            snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
            if snapshot["version"] != 1:
                raise ValueError("Unknown snapshot version")
            age = max(0, int(time.time() * 1000) - int(snapshot["generatedAtMs"]))
        except (OSError, ValueError, TypeError, KeyError):
            self.respond(503, {"error": "等待 AnyLogic 生成实时数据"})
            return
        snapshot["stale"] = age > STALE_AFTER_MS
        self.respond(200, snapshot)

    def log_message(self, fmt, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    options = parser.parse_args()
    with ThreadingHTTPServer((options.host, options.port), SnapshotHandler) as server:
        print(f"手机数据接口 http://{options.host}:{options.port}/api/state", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
