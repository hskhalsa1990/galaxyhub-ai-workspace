import json
import os
import shutil
import stat
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from tests.helpers import ROOT, make_home

CLIENT = os.path.join(ROOT, "core", "chat_client.py")


class MockRouter:
    """Stands in for OpenRouter: records the Authorization header, answers with `content`."""

    def __init__(self, content="routed answer"):
        self.auth = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                outer.auth.append(self.headers.get("Authorization"))
                data = json.dumps({"choices": [{"message": {"content": content}}]}).encode()
                self.send_response(200)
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


class Round73Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def run_client(self, url, *args, stdin=None):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, OPENROUTER_URL=url, OPENROUTER_KEY="sk-test-1234")
        return subprocess.run([sys.executable, CLIENT, "openrouter", *args], input=stdin, env=env,
                              capture_output=True, text=True, timeout=30)

    def test_key_is_never_sent_over_plain_http_to_other_hosts(self):
        r = self.run_client("http://example.invalid/api", "--once", "hi")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Refusing to send the OpenRouter key", r.stderr)
        self.assertNotIn("sk-test-1234", r.stdout + r.stderr)

    def test_key_goes_to_loopback_over_http(self):
        mock = MockRouter()
        try:
            r = self.run_client(mock.url, "--once", "hi")
        finally:
            mock.close()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "routed answer")
        self.assertEqual(mock.auth, ["Bearer sk-test-1234"])

    def test_empty_answer_is_reported_not_printed_blank(self):
        mock = MockRouter(content="")
        try:
            r = self.run_client(mock.url, "--once", "hi")
        finally:
            mock.close()
        self.assertEqual(r.returncode, 1)
        self.assertIn("empty answer", r.stderr)

    def test_empty_answer_is_not_added_to_history(self):
        mock = MockRouter(content="")
        try:
            r = self.run_client(mock.url, stdin="hello\n/quit\n")
        finally:
            mock.close()
        self.assertIn("empty answer", r.stderr)
        self.assertNotIn("Saved transcript", r.stdout)

    def test_transcript_is_private(self):
        mock = MockRouter()
        try:
            r = self.run_client(mock.url, stdin="hello\n/quit\n")
        finally:
            mock.close()
        folder = os.path.join(self.home, "data", "chats")
        files = os.listdir(folder)
        self.assertEqual(len(files), 1, r.stdout + r.stderr)
        mode = stat.S_IMODE(os.stat(os.path.join(folder, files[0])).st_mode)
        self.assertEqual(mode & 0o077, 0)


if __name__ == "__main__":
    unittest.main()
