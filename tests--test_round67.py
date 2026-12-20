import os
import shutil
import stat
import subprocess
import tempfile
import unittest

from tests.helpers import ROOT, make_home


class Round67Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        self.bindir = tempfile.mkdtemp()
        self.log = os.path.join(self.bindir, "calls.log")
        fake = os.path.join(self.bindir, "ollama")
        with open(fake, "w") as fh:
            fh.write('#!/bin/sh\necho "$@" >> "%s"\n' % self.log)
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.bindir, ignore_errors=True)

    def run_mod(self, name, stdin, with_ollama=True):
        path = self.bindir + os.pathsep + os.environ["PATH"] if with_ollama else "/usr/bin:/bin"
        env = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb", PATH=path)
        return subprocess.run(["bash", os.path.join(ROOT, "modules", name + ".sh")],
                              input=stdin, env=env, capture_output=True, text=True, timeout=20)

    def calls(self):
        if not os.path.exists(self.log):
            return []
        return open(self.log).read().splitlines()

    def test_ollama_pull_valid(self):
        self.run_mod("ollama_manager", "2\nllama3.2:1b\n\n0\n")
        self.assertEqual(self.calls(), ["pull -- llama3.2:1b"])

    def test_ollama_rejects_option_like_and_bad_names(self):
        r = self.run_mod("ollama_manager", "2\n-a\n\n2\nx;rm\n\n2\n\n\n0\n")
        self.assertEqual(self.calls(), [])
        self.assertIn("Invalid model name", r.stdout)

    def test_ollama_remove_needs_confirmation(self):
        self.run_mod("ollama_manager", "3\nfoo\nn\n\n0\n")
        self.assertNotIn("rm -- foo", self.calls())
        self.run_mod("ollama_manager", "3\nfoo\ny\n\n0\n")
        self.assertIn("rm -- foo", self.calls())

    def test_ollama_missing_is_explained(self):
        r = self.run_mod("ollama_manager", "1\n\n0\n", with_ollama=False)
        self.assertIn("not installed", r.stdout)

    def test_ollama_exits_on_end_of_input(self):
        r = self.run_mod("ollama_manager", "")
        self.assertEqual(r.returncode, 0)

    def test_model_search_treats_glob_as_text(self):
        os.makedirs(os.path.join(self.home, "models", "alpha"), exist_ok=True)
        r = self.run_mod("model_manager", "6\n*\n\n0\n")
        self.assertNotIn("alpha", r.stdout.split("Keyword:")[-1])

    def shell_count(self):
        r = self.run_mod("analytics", "\n")
        line = [l for l in r.stdout.splitlines() if l.startswith("Shell Scripts")][0]
        return int(line.split(":")[1].strip())

    def test_analytics_skips_repos(self):
        before = self.shell_count()
        os.makedirs(os.path.join(self.home, "repos", "x"), exist_ok=True)
        for i in range(3):
            open(os.path.join(self.home, "repos", "x", "f%d.sh" % i), "w").close()
        self.assertEqual(self.shell_count(), before)

    def test_version_matches_installer(self):
        import re
        conf = open(os.path.join(ROOT, "config", "config.conf")).read()
        inst = open(os.path.join(ROOT, "galaxyhub_installer.sh")).read()
        v = re.search(r"^VERSION=(\S+)", conf, re.M).group(1)
        self.assertIn("VERSION=" + v, inst)
        self.assertIn("v" + v + " Installer", inst)


if __name__ == "__main__":
    unittest.main()
