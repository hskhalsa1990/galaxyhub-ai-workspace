import os
import shutil
import subprocess
import sys
import unittest

from tests.helpers import ROOT, MockOllama, make_home

CLIENT = os.path.join(ROOT, "core", "chat_client.py")


def run(home, url, *args, stdin=None):
    env = dict(os.environ, GALAXYHUB_HOME=home, OLLAMA_URL=url)
    return subprocess.run([sys.executable, CLIENT, *args], input=stdin, env=env,
                          capture_output=True, text=True, timeout=30)


class ChatClientTests(unittest.TestCase):
    def setUp(self):
        self.mock = MockOllama()
        self.home = make_home("2026-01-01_10:00|I prefer short answers\n")

    def tearDown(self):
        self.mock.close()
        shutil.rmtree(self.home, ignore_errors=True)

    def test_once_sends_memory_as_system_prompt(self):
        r = run(self.home, self.mock.url, "ollama", "--once", "hello")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "echo: hello")
        msgs = self.mock.requests[0]["messages"]
        self.assertEqual(msgs[0]["role"], "system")
        self.assertIn("I prefer short answers", msgs[0]["content"])

    def test_no_memory_flag_omits_system_prompt(self):
        run(self.home, self.mock.url, "ollama", "--no-memory", "--once", "hi")
        self.assertEqual(self.mock.requests[0]["messages"][0]["role"], "user")

    def test_header_only_memory_is_not_sent(self):
        with open(os.path.join(self.home, "data", "memory", "ai_context.md"), "w") as fh:
            fh.write("# GalaxyHub AI memory\n\nNotes the user asked to keep.\n\n")
        run(self.home, self.mock.url, "ollama", "--once", "hi")
        self.assertEqual(self.mock.requests[0]["messages"][0]["role"], "user")

    def test_model_comes_from_ai_conf(self):
        with open(os.path.join(self.home, "config", "ai.conf"), "w") as fh:
            fh.write('OLLAMA_MODEL="tiny-model"\n')
        run(self.home, self.mock.url, "ollama", "--once", "hi")
        self.assertEqual(self.mock.requests[0]["model"], "tiny-model")

    def test_unreachable_server_gives_friendly_error(self):
        r = run(self.home, "http://127.0.0.1:1", "ollama", "--once", "hi")
        self.assertEqual(r.returncode, 1)
        self.assertIn("ollama serve", r.stderr)

    def test_openrouter_without_key_explains(self):
        env = dict(os.environ, GALAXYHUB_HOME=self.home)
        env.pop("OPENROUTER_KEY", None)
        r = subprocess.run([sys.executable, CLIENT, "openrouter", "--once", "hi"],
                           env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 1)
        self.assertIn("No OpenRouter key", r.stderr)

    def test_interactive_session_keeps_history_and_saves_transcript(self):
        r = run(self.home, self.mock.url, "ollama", stdin="one\ntwo\n/quit\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.mock.requests[1]["messages"]), 4)  # system, one, echo, two
        chats = os.listdir(os.path.join(self.home, "data", "chats"))
        self.assertEqual(len(chats), 1)


if __name__ == "__main__":
    unittest.main()
