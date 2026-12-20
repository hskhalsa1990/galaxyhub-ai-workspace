import http.client
import json
import os
import shutil
import subprocess
import sys
import time
import unittest

from tests.helpers import ROOT, free_port, make_home


def memory(home, stdin):
    env = dict(os.environ, GALAXYHUB_HOME=home, HOME=home, TERM="dumb")
    return subprocess.run(["bash", os.path.join(ROOT, "modules", "ai_memory.sh")], input=stdin,
                          env=env, capture_output=True, text=True, timeout=20)


def notes_file(home):
    with open(os.path.join(home, "data", "memory", "notes.txt")) as fh:
        return fh.read()


class MemoryShellTests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def test_backslashes_are_kept(self):
        memory(self.home, "1\nfolder C:\\temp\\new\n0\n")
        self.assertIn("folder C:\\temp\\new", notes_file(self.home))

    def test_escape_codes_and_pipes_become_spaces(self):
        memory(self.home, "1\nred\x1b[31mtext|x\n0\n")
        body = notes_file(self.home).split("|", 1)[1]
        self.assertNotIn("\x1b", body)
        self.assertNotIn("|", body)
        self.assertIn("red [31mtext x", body)

    def test_note_over_500_characters_is_refused(self):
        r = memory(self.home, "1\n" + "a" * 501 + "\n0\n")
        self.assertIn("too long", r.stdout)
        self.assertEqual(notes_file(self.home), "")
        memory(self.home, "1\n" + "a" * 500 + "\n0\n")
        self.assertEqual(len(notes_file(self.home).strip().split("|", 1)[1]), 500)

    def test_search_says_when_nothing_matches(self):
        memory(self.home, "1\nlikes tea\n0\n")
        r = memory(self.home, "3\ncoffee\n\n0\n")
        self.assertIn("No matches.", r.stdout)
        r = memory(self.home, "3\nTEA\n\n0\n")
        self.assertIn("likes tea", r.stdout)
        self.assertNotIn("No matches.", r.stdout)

    def test_forget_removes_only_that_note(self):
        memory(self.home, "1\none\n1\ntwo\n4\n1\n0\n")
        self.assertEqual([l.split("|", 1)[1] for l in notes_file(self.home).splitlines()], ["two"])


class MemoryBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = make_home()
        cls.port = free_port()
        env = dict(os.environ, GALAXYHUB_HOME=cls.home, GALAXYHUB_PORT=str(cls.port))
        cls.proc = subprocess.Popen(
            [sys.executable, os.path.join(cls.home, "backend", "python_backend.py")],
            env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for _ in range(50):
            try:
                http.client.HTTPConnection("127.0.0.1", cls.port, timeout=1).request("GET", "/health")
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

    def test_backend_strips_escape_codes_like_the_shell(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("POST", "/memory", json.dumps({"text": "red\x1b[31m a|b"}),
                     {"Content-Type": "application/json"})
        r = conn.getresponse()
        data = json.loads(r.read())
        self.assertEqual(r.status, 201)
        self.assertEqual(data["notes"][-1]["text"], "red [31m a b")


if __name__ == "__main__":
    unittest.main()
