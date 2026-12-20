import json
import os
import shutil
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request

from tests.helpers import ROOT, MockOllama, free_port, make_home


class BackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mock = MockOllama()
        cls.home = make_home("2026-01-01_10:00|remember me\n")
        cls.port = free_port()
        env = dict(os.environ, GALAXYHUB_HOME=cls.home, GALAXYHUB_PORT=str(cls.port),
                   OLLAMA_URL=cls.mock.url)
        cls.proc = subprocess.Popen(
            [sys.executable, os.path.join(cls.home, "backend", "python_backend.py")],
            env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        cls.base = "http://127.0.0.1:%d" % cls.port
        for _ in range(50):
            try:
                urllib.request.urlopen(cls.base + "/health", timeout=1)
                break
            except OSError:
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(5)
        cls.proc.stdout.close()
        cls.proc.stderr.close()
        cls.mock.close()
        shutil.rmtree(cls.home, ignore_errors=True)

    def get(self, path, headers=None):
        req = urllib.request.Request(self.base + path, headers=headers or {})
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.load(r), r

    def post(self, body, raw=False):
        data = body if raw else json.dumps(body).encode()
        req = urllib.request.Request(self.base + "/chat", data=data, method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def test_version_comes_from_config(self):
        self.assertEqual(self.get("/version")[0]["version"], "9.9")
        self.assertEqual(self.get("/")[0]["version"], "9.9")

    def test_modules_are_listed_from_disk(self):
        mods = self.get("/modules")[0]["modules"]
        self.assertIn("ai_hub", mods)
        self.assertIn("ai_memory", mods)

    def test_projects_use_readme_title(self):
        self.assertEqual(self.get("/projects")[0]["projects"],
                         [{"name": "demo", "title": "Demo Project"}])

    def test_memory_notes(self):
        notes = self.get("/memory")[0]["notes"]
        self.assertEqual(notes[0]["text"], "remember me")

    def test_unknown_path_is_404(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.get("/nope")
        self.assertEqual(cm.exception.code, 404)

    def test_cors_only_for_allowed_origins(self):
        _, r = self.get("/health", {"Origin": "http://localhost:8080"})
        self.assertEqual(r.headers["Access-Control-Allow-Origin"], "http://localhost:8080")
        _, r = self.get("/health", {"Origin": "http://evil.example"})
        self.assertIsNone(r.headers["Access-Control-Allow-Origin"])

    def test_chat_round_trip_includes_memory(self):
        status, body = self.post({"provider": "ollama",
                                  "messages": [{"role": "user", "content": "ping"}]})
        self.assertEqual(status, 200)
        self.assertEqual(body["answer"], "echo: ping")
        self.assertEqual(self.mock.requests[-1]["messages"][0]["role"], "system")

    def test_chat_rejects_bad_input(self):
        self.assertEqual(self.post({"provider": "x", "messages": []})[0], 400)
        self.assertEqual(self.post({"messages": [{"role": "system", "content": "hi"}]})[0], 400)
        self.assertEqual(self.post(b"not json", raw=True)[0], 400)
        self.assertEqual(self.post(b"x" * (70 * 1024), raw=True)[0], 413)


if __name__ == "__main__":
    unittest.main()


class BackendMemoryWriteTests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        self.port = free_port()
        env = dict(os.environ, GALAXYHUB_HOME=self.home, GALAXYHUB_PORT=str(self.port))
        self.proc = subprocess.Popen(
            [sys.executable, os.path.join(self.home, "backend", "python_backend.py")],
            env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.base = "http://127.0.0.1:%d" % self.port
        for _ in range(50):
            try:
                urllib.request.urlopen(self.base + "/health", timeout=1)
                break
            except OSError:
                time.sleep(0.1)

    def tearDown(self):
        self.proc.terminate()
        self.proc.wait(5)
        self.proc.stdout.close()
        self.proc.stderr.close()
        shutil.rmtree(self.home, ignore_errors=True)

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def test_add_then_delete_note_keeps_ai_context_in_sync(self):
        status, body = self.call("POST", "/memory", {"text": "likes | tea"})
        self.assertEqual(status, 201)
        self.assertEqual(body["notes"][0]["text"], "likes tea")  # '|' removed like the shell module
        ctx = os.path.join(self.home, "data", "memory", "ai_context.md")
        with open(ctx) as fh:
            self.assertIn("likes tea", fh.read())
        self.call("POST", "/memory", {"text": "second"})
        status, body = self.call("DELETE", "/memory/1")
        self.assertEqual([n["text"] for n in body["notes"]], ["second"])
        with open(ctx) as fh:
            self.assertNotIn("likes tea", fh.read())

    def test_bad_note_requests(self):
        self.assertEqual(self.call("POST", "/memory", {"text": "   "})[0], 400)
        self.assertEqual(self.call("POST", "/memory", {"text": 5})[0], 400)
        self.assertEqual(self.call("POST", "/memory", [1])[0], 400)
        self.assertEqual(self.call("POST", "/memory", {"text": "x" * 501})[0], 400)
        self.assertEqual(self.call("DELETE", "/memory/3")[0], 404)
        self.assertEqual(self.call("DELETE", "/memory/abc")[0], 404)


class BackendVaultPromptTests(BackendMemoryWriteTests):
    def setUp(self):
        super().setUp()
        vault = os.path.join(self.home, "data", "vault")
        prompts = os.path.join(self.home, "data", "prompts")
        os.makedirs(vault)
        os.makedirs(prompts)
        with open(os.path.join(vault, "20260101-000000-Tea.md"), "w") as fh:
            fh.write("# Tea notes\nDate: 2026-01-01\n\nOolong is great.\n")
        with open(os.path.join(vault, "20260102-000000-Site.md"), "w") as fh:
            fh.write("# A site\nDate: 2026-01-02\nLink: https://example.com\n")
        with open(os.path.join(prompts, "Summarize.md"), "w") as fh:
            fh.write("Summarize the text below.\n")
        with open(os.path.join(self.home, "data", "secret.md"), "w") as fh:
            fh.write("top secret")

    def test_vault_lists_and_searches(self):
        titles = [n["title"] for n in self.call("GET", "/vault")[1]["notes"]]
        self.assertCountEqual(titles, ["Tea notes", "A site"])
        hits = self.call("GET", "/vault?q=OOLONG")[1]["notes"]
        self.assertEqual([h["title"] for h in hits], ["Tea notes"])
        self.assertEqual(self.call("GET", "/vault?q=nomatch")[1]["notes"], [])

    def test_vault_does_not_leak_note_bodies_in_listing(self):
        note = self.call("GET", "/vault")[1]["notes"][0]
        self.assertNotIn("text", note)

    def test_prompts_list_and_read(self):
        self.assertEqual(self.call("GET", "/prompts")[1]["prompts"], ["Summarize"])
        self.assertIn("Summarize the text", self.call("GET", "/prompts/Summarize")[1]["text"])

    def test_prompt_path_traversal_is_refused(self):
        for bad in ("../secret", "..%2Fsecret", "%2e%2e/secret", "nope", ".hidden"):
            self.assertEqual(self.call("GET", "/prompts/" + bad)[0], 404, bad)


class BackendChatsTests(BackendMemoryWriteTests):
    def setUp(self):
        super().setUp()
        folder = os.path.join(self.home, "data", "chats")
        os.makedirs(folder)
        for name, text in (("20260101_100000_ollama.md", "# Chat A\n"), ("20260102_100000_openrouter.md", "# Chat B\n")):
            with open(os.path.join(folder, name), "w") as fh:
                fh.write(text)
        with open(os.path.join(self.home, "data", "secret.md"), "w") as fh:
            fh.write("secret")

    def test_chats_listed_newest_first_and_readable(self):
        names = self.call("GET", "/chats")[1]["chats"]
        self.assertEqual(names, ["20260102_100000_openrouter.md", "20260101_100000_ollama.md"])
        self.assertIn("Chat B", self.call("GET", "/chats/" + names[0])[1]["text"])

    def test_chat_names_cannot_escape(self):
        for bad in ("../secret.md", "..%2Fsecret.md", "%2e%2e%2fsecret.md", "secret.md", "20260101_100000_ollama.md.x"):
            self.assertEqual(self.call("GET", "/chats/" + bad)[0], 404, bad)
