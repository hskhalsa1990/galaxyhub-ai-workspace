import http.client
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
import unittest

from tests.helpers import ROOT, free_port, make_home


class Round74Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = make_home("2026-01-01_10:00|first note\n")
        cls.port = free_port()
        env = dict(os.environ, GALAXYHUB_HOME=cls.home, GALAXYHUB_PORT=str(cls.port))
        cls.proc = subprocess.Popen(
            [sys.executable, os.path.join(cls.home, "backend", "python_backend.py")],
            env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for _ in range(50):
            try:
                cls.call("GET", "/health")
                break
            except OSError:
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(5)
        cls.proc.stdout.close()
        cls.proc.stderr.close()
        shutil.rmtree(cls.home, ignore_errors=True)

    @classmethod
    def call(cls, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            r = conn.getresponse()
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
        finally:
            conn.close()

    def notes(self):
        return self.call("GET", "/memory")[1]["notes"]

    JSON = {"Content-Type": "application/json"}

    def test_rebinding_host_header_is_refused(self):
        status, data = self.call("GET", "/health", headers={"Host": "attacker.example:%d" % self.port})
        self.assertEqual(status, 403)
        self.assertIn("Host", data["error"])

    def test_loopback_host_names_are_accepted(self):
        for host in ("127.0.0.1:%d" % self.port, "localhost:%d" % self.port, "[::1]:%d" % self.port):
            self.assertEqual(self.call("GET", "/health", headers={"Host": host})[0], 200, host)

    def test_post_from_other_site_is_refused_and_changes_nothing(self):
        before = self.notes()
        h = dict(self.JSON, Origin="http://evil.example")
        status, _ = self.call("POST", "/memory", json.dumps({"text": "planted"}), h)
        self.assertEqual(status, 403)
        self.assertEqual(self.notes(), before)

    def test_delete_from_other_site_is_refused(self):
        before = self.notes()
        status, _ = self.call("DELETE", "/memory/1", headers={"Origin": "http://evil.example"})
        self.assertEqual(status, 403)
        self.assertEqual(self.notes(), before)

    def test_plain_text_body_is_refused(self):
        before = self.notes()
        status, data = self.call("POST", "/memory", json.dumps({"text": "planted"}),
                                 {"Content-Type": "text/plain"})
        self.assertEqual(status, 415)
        self.assertEqual(self.notes(), before)

    def test_dashboard_origin_and_curl_still_work(self):
        h = dict(self.JSON, Origin="http://localhost:8080")
        self.assertEqual(self.call("POST", "/memory", json.dumps({"text": "from dashboard"}), h)[0], 201)
        self.assertEqual(self.call("POST", "/memory", json.dumps({"text": "from curl"}), self.JSON)[0], 201)
        self.assertEqual(self.call("DELETE", "/memory/3")[0], 200)
        self.assertEqual(self.call("DELETE", "/memory/2")[0], 200)

    def test_json_with_charset_is_accepted(self):
        h = {"Content-Type": "application/json; charset=utf-8"}
        self.assertEqual(self.call("POST", "/memory", json.dumps({"text": "utf8"}), h)[0], 201)
        self.call("DELETE", "/memory/%d" % len(self.notes()))

    def test_host_name_parsing(self):
        env = dict(os.environ, GALAXYHUB_HOME=self.home)
        old = dict(os.environ)
        os.environ.update(env)
        try:
            spec = importlib.util.spec_from_file_location(
                "pb74", os.path.join(self.home, "backend", "python_backend.py"))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        finally:
            os.environ.clear()
            os.environ.update(old)
        self.assertEqual(mod.host_name("localhost:8000"), "localhost")
        self.assertEqual(mod.host_name("[::1]:8000"), "::1")
        self.assertEqual(mod.host_name("127.0.0.1"), "127.0.0.1")
        self.assertEqual(mod.host_name(None), "")


if __name__ == "__main__":
    unittest.main()
