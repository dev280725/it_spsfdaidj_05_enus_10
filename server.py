import importlib.util
import json
import os
import secrets
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parent
HARNESS = BASE / "harness"
REPO = BASE / "repo"
UI = (HARNESS / "ui").resolve()
DB_CLIENT = REPO / "backend" / "db_client.py"
PORT = 8003
sys.path.insert(0, str(HARNESS))
sys.path.insert(0, str(REPO / "backend"))

import mock_driver
import secret_scan

USERS = {"demo_customer_1": "demo-pass-1", "demo_customer_2": "demo-pass-2"}
SESSIONS = {}


def describe(error, path):
    if isinstance(error, SyntaxError):
        return f"Module error: {type(error).__name__}: {error.msg} ({path.name}, line {error.lineno})"
    frames = [f for f in traceback.extract_tb(error.__traceback__) if Path(f.filename).name == path.name]
    where = f" ({path.name}, line {frames[-1].lineno})" if frames else ""
    return f"{type(error).__name__}: {error}{where}"


def do_connect():
    try:
        spec = importlib.util.spec_from_file_location("db_client_live", DB_CLIENT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        info = module.connect()
        return {"connected": True,
                "message": f"Connected as {info['user']} to {info['database']} on {info['host']} (mock database)"}
    except Exception as e:
        return {"connected": False, "message": describe(e, DB_CLIENT)}


def env_status():
    return {"env_set": bool(os.environ.get("DATABASE_URL"))}


TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, code, data, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, code, body):
        self.send_bytes(code, json.dumps(body).encode(), "application/json")

    def signed_in(self):
        return self.headers.get("Authorization", "").removeprefix("Bearer ") in SESSIONS

    def do_GET(self):
        if not self.path.startswith("/api/"):
            rel = "index.html" if self.path == "/" else self.path.lstrip("/")
            target = (UI / rel).resolve()
            if UI in target.parents and target.suffix in TYPES and target.is_file():
                return self.send_bytes(200, target.read_bytes(), TYPES[target.suffix] + "; charset=utf-8")
            return self.send_json(404, {"error": "not found"})
        if not self.signed_in():
            return self.send_json(401, {"error": "Not signed in"})
        if self.path == "/api/status":
            return self.send_json(200, env_status())
        self.send_json(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/api/login":
            user = body.get("username")
            if user in USERS and USERS[user] == body.get("password"):
                token = secrets.token_hex(8)
                SESSIONS[token] = user
                return self.send_json(200, {"token": token, "customer": user})
            return self.send_json(401, {"error": "Invalid username or password"})
        if not self.signed_in():
            return self.send_json(401, {"error": "Not signed in"})
        if self.path == "/api/env/set":
            os.environ["DATABASE_URL"] = mock_driver.DEPLOYMENT_SECRET  # simulates the platform or secret manager supplying it
            return self.send_json(200, env_status())
        if self.path in ("/api/env/clear", "/api/reset"):
            os.environ.pop("DATABASE_URL", None)
            return self.send_json(200, env_status())
        if self.path == "/api/connect":
            return self.send_json(200, do_connect())
        if self.path == "/api/scan":
            try:
                return self.send_json(200, secret_scan.scan(REPO))
            except Exception as e:
                return self.send_json(500, {"error": f"{type(e).__name__}: {e}"})
        self.send_json(404, {"error": "not found"})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Course 5 Demo 2 running - open http://127.0.0.1:{PORT}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
