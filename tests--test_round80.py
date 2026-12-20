import os
import shutil
import stat
import subprocess
import tempfile
import unittest

from tests.helpers import ROOT, make_home


class Round80Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        self.bin = tempfile.mkdtemp()
        self.log = os.path.join(self.bin, "git.log")
        p = os.path.join(self.bin, "git")
        with open(p, "w") as fh:
            fh.write('#!/bin/sh\necho "$@" >> "%s"\n' % self.log)
        os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.bin, ignore_errors=True)

    def run_mod(self, name, stdin):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb",
                   PATH=self.bin + os.pathsep + os.environ["PATH"])
        return subprocess.run([shutil.which("bash"), os.path.join(self.home, "modules", name + ".sh")],
                              input=stdin, env=env, capture_output=True, text=True, timeout=20)

    def read(self, *parts):
        with open(os.path.join(self.home, "config", *parts)) as fh:
            return fh.read()

    def git_calls(self):
        return open(self.log).read().splitlines() if os.path.exists(self.log) else []

    # ---- one theme everywhere
    def test_settings_theme_updates_both_files(self):
        self.run_mod("settings", "1\nquiet-luxury\n0\n")
        self.assertIn('THEME="quiet-luxury"', self.read("galaxyhub.conf"))
        self.assertEqual(self.read("theme.conf").strip(), "THEME=quiet-luxury")

    def test_theme_manager_updates_settings_file_too(self):
        self.run_mod("settings", "0\n")  # creates galaxyhub.conf
        self.run_mod("theme_manager", "4\n0\n")
        self.assertEqual(self.read("theme.conf").strip(), "THEME=old-money")
        self.assertIn('THEME="old-money"', self.read("galaxyhub.conf"))
        r = self.run_mod("settings", "0\n")
        self.assertIn("Theme      : old-money", r.stdout)
        self.assertEqual(self.read("galaxyhub.conf").count("THEME="), 1)

    def test_invalid_theme_changes_nothing(self):
        self.run_mod("settings", "1\nlight\n0\n")
        r = self.run_mod("settings", "1\nneon\n0\n")
        self.assertIn("Theme must be dark, light, quiet-luxury or old-money", r.stdout)
        self.assertEqual(self.read("theme.conf").strip(), "THEME=light")
        self.assertIn('THEME="light"', self.read("galaxyhub.conf"))

    def test_theme_manager_alone_does_not_create_settings_file(self):
        self.run_mod("theme_manager", "2\n0\n")
        self.assertEqual(self.read("theme.conf").strip(), "THEME=light")
        self.assertFalse(os.path.exists(os.path.join(self.home, "config", "galaxyhub.conf")))

    # ---- Git identity
    def test_git_identity_applied_only_after_yes(self):
        self.run_mod("settings", "4\nAda\n5\nada@example.com\n8\nn\n\n0\n")
        self.assertEqual(self.git_calls(), [])
        r = self.run_mod("settings", "8\ny\n\n0\n")
        self.assertEqual(self.git_calls(),
                         ["config --global user.name Ada",
                          "config --global user.email ada@example.com"])
        self.assertIn("Done.", r.stdout)

    def test_git_identity_needs_both_values(self):
        r = self.run_mod("settings", "4\nAda\n8\n\n0\n")
        self.assertIn("Set both a Git username", r.stdout)
        self.assertEqual(self.git_calls(), [])

    def test_git_identity_refuses_a_bad_email(self):
        r = self.run_mod("settings", "4\nAda\n5\nnot-an-email\n8\n\n0\n")
        self.assertIn("does not look like an email", r.stdout)
        self.assertEqual(self.git_calls(), [])

    def test_git_failure_is_reported(self):
        with open(os.path.join(self.bin, "git"), "w") as fh:
            fh.write("#!/bin/sh\nexit 1\n")
        r = self.run_mod("settings", "4\nAda\n5\nada@example.com\n8\ny\n\n0\n")
        self.assertIn("git could not save the settings", r.stdout)
        self.assertNotIn("Done.", r.stdout)

    def test_menus_still_end_at_end_of_input(self):
        for mod in ("settings", "theme_manager"):
            self.assertEqual(self.run_mod(mod, "").returncode, 0, mod)


if __name__ == "__main__":
    unittest.main()
