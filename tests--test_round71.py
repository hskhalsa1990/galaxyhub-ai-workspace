import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

from tests.helpers import ROOT, make_home

GH = os.path.join(ROOT, "scripts", "github_manager.py")


class Round71Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        self.bin = tempfile.mkdtemp()
        self.log = os.path.join(self.bin, "git.log")
        for name, body in (("git", '#!/bin/sh\necho "$@" >> "%s"\n' % self.log),
                           ("clear", "#!/bin/sh\n:\n")):
            p = os.path.join(self.bin, name)
            with open(p, "w") as fh:
                fh.write(body)
            os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)
        self.repos = os.path.join(self.home, "repos", "github")
        os.makedirs(self.repos, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.bin, ignore_errors=True)

    def run_py(self, stdin):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb",
                   PATH=self.bin + os.pathsep + os.environ["PATH"])
        return subprocess.run([sys.executable, GH], input=stdin, env=env,
                              capture_output=True, text=True, timeout=15)

    def calls(self):
        return open(self.log).read().splitlines() if os.path.exists(self.log) else []

    def test_clone_valid_url_uses_double_dash_and_blocks_ext(self):
        self.run_py("2\nhttps://example.com/a/b.git\n\n0\n")
        c = self.calls()
        self.assertEqual(len(c), 1)
        self.assertIn("protocol.ext.allow=never", c[0])
        self.assertTrue(c[0].endswith("clone -- https://example.com/a/b.git"))

    def test_clone_refuses_option_ext_and_file_urls(self):
        for bad in ("--upload-pack=x", "ext::sh -c id", "file:///etc", "-x", ""):
            r = self.run_py("2\n%s\n\n0\n" % bad)
            self.assertIn("Invalid URL", r.stdout, bad)
        self.assertEqual(self.calls(), [])

    def test_delete_asks_and_validates_number(self):
        os.makedirs(os.path.join(self.repos, "one"))
        self.run_py("4\n1\nn\n\n0\n")
        self.assertTrue(os.path.isdir(os.path.join(self.repos, "one")))
        r = self.run_py("4\n7\n\n0\n")
        self.assertIn("Invalid selection", r.stdout)
        self.assertTrue(os.path.isdir(os.path.join(self.repos, "one")))
        self.run_py("4\n1\ny\n\n0\n")
        self.assertFalse(os.path.isdir(os.path.join(self.repos, "one")))

    def test_update_uses_ff_only_and_eof_is_clean(self):
        os.makedirs(os.path.join(self.repos, "one"))
        self.run_py("3\n\n0\n")
        self.assertTrue(self.calls()[0].endswith("pull --ff-only"))
        r = self.run_py("")
        self.assertEqual(r.returncode, 0)
        self.assertNotIn("Traceback", r.stderr)

    def test_v2_wrapper_runs_same_program(self):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, TERM="dumb",
                   PATH=self.bin + os.pathsep + os.environ["PATH"])
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "github_manager_v2.py")],
                           input="0\n", env=env, capture_output=True, text=True, timeout=15)
        self.assertEqual(r.returncode, 0)
        self.assertIn("GitHub Manager", r.stdout)

    def test_news_script_reports_failures_without_network(self):
        env = dict(os.environ, HOME=self.home, NEWS_DIR=os.path.join(self.home, "news_out"),
                   PATH=self.bin + os.pathsep + os.environ["PATH"])
        wget = os.path.join(self.bin, "wget")
        with open(wget, "w") as fh:
            fh.write("#!/bin/sh\nexit 1\n")
        os.chmod(wget, os.stat(wget).st_mode | stat.S_IEXEC)
        r = subprocess.run(["bash", os.path.join(ROOT, "scripts", "ai_news_dashboard.sh")],
                           env=env, capture_output=True, text=True, timeout=15)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Failed: 6", r.stdout)
        self.assertEqual([f for f in os.listdir(env["NEWS_DIR"]) if f.endswith(".part")], [])


if __name__ == "__main__":
    unittest.main()
