import json
import os
import shutil
import socket
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def make_home(notes=None):
    """A throwaway GALAXYHUB_HOME with the real scripts linked in."""
    home = tempfile.mkdtemp(prefix="ghub_")
    for name in ("modules", "core", "backend", "dashboard"):
        shutil.copytree(os.path.join(ROOT, name), os.path.join(home, name))
    shutil.copy(os.path.join(ROOT, "start.sh"), home)
    os.makedirs(os.path.join(home, "config"))
    os.makedirs(os.path.join(home, "data", "memory"))
    os.makedirs(os.path.join(home, "projects", "demo"))
    with open(os.path.join(home, "config", "config.conf"), "w") as fh:
        fh.write("VERSION=9.9\n")
    with open(os.path.join(home, "projects", "demo", "README.md"), "w") as fh:
        fh.write("# Demo Project\n")
    if notes:
        with open(os.path.join(home, "data", "memory", "notes.txt"), "w") as fh:
            fh.write(notes)
        with open(os.path.join(home, "data", "memory", "ai_context.md"), "w") as fh:
            fh.write("# GalaxyHub AI memory\n\nNotes the user asked to keep.\n\n")
            for line in notes.splitlines():
                ts, _, text = line.partition("|")
                fh.write("- [%s] %s\n" % (ts, text))
    return home


class MockOllama:
    """Records requests and answers like Ollama's /api/chat."""

    def __init__(self):
        self.requests = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.requests.append(body)
                last = body["messages"][-1]["content"]
                data = json.dumps({"message": {"role": "assistant", "content": "echo: " + last}}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *a):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
