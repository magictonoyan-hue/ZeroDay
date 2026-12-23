import json
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse


def init_db():
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.execute("CREATE TABLE users (name TEXT PRIMARY KEY, role TEXT)")
    con.executemany("INSERT INTO users VALUES (?, ?)", [("alice", "admin"), ("bob", "user")])
    return con


def create_server(port: int = 0) -> HTTPServer:
    db = init_db()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _send_json(self, code: int, payload: dict):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            # TODO: добавь заголовок X-Content-Type-Options: nosniff
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            p = urlparse(self.path)
            if p.path == "/health":
                return self._send_json(200, {"status": "ok"})
            if p.path == "/user":
                # TODO: безопасно получи параметр name и найди роль в SQLite через '?'
                return self._send_json(404, {"error": "not implemented"})
            return self._send_json(404, {"error": "not found"})

    return HTTPServer(("127.0.0.1", port), Handler)
