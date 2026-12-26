import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

received = {}

class Handler(BaseHTTPRequestHandler):
    def _respond(self, method):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b""
        received["method"] = method
        received["path"] = self.path
        received["headers"] = dict(self.headers)
        received["body"] = body.decode("utf-8") if body else None
        payload = {"ok": True, "method": method, "path": self.path}
        if body:
            payload["echo"] = json.loads(body)
        data = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._respond("GET")

    def do_POST(self):
        self._respond("POST")

    def do_PATCH(self):
        self._respond("PATCH")

    def do_DELETE(self):
        self._respond("DELETE")

    def log_message(self, fmt, *args):
        pass


def start():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server, port
