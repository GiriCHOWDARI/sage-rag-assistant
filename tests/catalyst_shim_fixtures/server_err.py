"""A tiny local HTTP server that always returns a Catalyst-shaped error
response, for exercising the shim's error path (used by test_catalyst_shim.py).
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer


class ErrHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        data = json.dumps(
            {"data": {"error_code": "ROW_NOT_FOUND", "message": "No such row"}}
        ).encode("utf-8")
        self.send_response(404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        pass


def start():
    server = HTTPServer(("127.0.0.1", 0), ErrHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server, port
