import os
import shutil
import subprocess
import unittest

from tests.helpers import ROOT, make_home


class Round68Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def run_mod(self, name, stdin):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb")
        return subprocess.run(["bash", os.path.join(ROOT, "modules", name + ".sh")],
                              input=stdin, env=env, capture_output=True, text=True, timeout=15)

    def theme(self):
        with open(os.path.join(self.home, "config", "theme.conf")) as fh:
            return fh.read().strip()

    def test_theme_sets_and_shows_current(self):
        r = self.run_mod("theme_manager", "3\n0\n")
        self.assertEqual(self.theme(), "THEME=quiet-luxury")
        self.assertIn("Current: quiet-luxury", r.stdout)

    def test_theme_ignores_invalid_and_ends_on_eof(self):
        self.run_mod("theme_manager", "9\n")
        self.assertEqual(self.theme(), "THEME=dark")

    def test_system_monitor_ends_on_eof_and_works_without_android(self):
        r = self.run_mod("system_monitor", "1\n\n2\n\n0\n")
        self.assertEqual(r.returncode, 0)
        self.assertNotIn("command not found", r.stderr)
        self.assertEqual(self.run_mod("system_monitor", "").returncode, 0)

    def test_installer_fallback_start_script_is_valid(self):
        text = open(os.path.join(ROOT, "galaxyhub_installer.sh")).read()
        body = text.split("<<'START'\n")[1].split("\nSTART\n")[0]
        path = os.path.join(self.home, "fallback_start.sh")
        with open(path, "w") as fh:
            fh.write(body + "\n")
        self.assertEqual(subprocess.run(["bash", "-n", path]).returncode, 0)
        env = dict(os.environ, GALAXYHUB_HOME=self.home, TERM="dumb")
        r = subprocess.run(["bash", path], input="0\n", env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(subprocess.run(["bash", path], input="", env=env,
                                        capture_output=True, text=True, timeout=10).returncode, 0)


if __name__ == "__main__":
    unittest.main()
