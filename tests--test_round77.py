import os
import shutil
import stat
import subprocess
import tempfile
import unittest

from tests.helpers import ROOT, make_home


class Round77Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        self.work = os.path.join(self.home, "work")
        os.makedirs(self.work)
        self.bin = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.bin, ignore_errors=True)

    def fm(self, stdin, mod="file_manager", path=None):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb")
        if path:
            env["PATH"] = path
        return subprocess.run([shutil.which("bash"), os.path.join(ROOT, "modules", mod + ".sh")],
                              input=stdin, env=env, capture_output=True, text=True,
                              timeout=20, cwd=self.work)

    def w(self, name):
        return os.path.join(self.work, name)

    def write(self, name, text):
        with open(self.w(name), "w") as fh:
            fh.write(text)

    def test_names_starting_with_dash_are_plain_names(self):
        self.fm("3\n-m\n\n4\n-x\n\n0\n")
        self.assertTrue(os.path.isdir(self.w("-m")))
        self.assertTrue(os.path.isfile(self.w("-x")))

    def test_create_file_does_not_claim_to_create_existing(self):
        self.write("a.txt", "keep")
        r = self.fm("4\na.txt\n\n0\n")
        self.assertIn("already exists", r.stdout)
        self.assertEqual(open(self.w("a.txt")).read(), "keep")

    def test_view_hides_escape_codes_and_keeps_text(self):
        self.write("f.txt", "plain \x1b[31mred\x1b[0m caf\u00e9\nline2\n")
        r = self.fm("5\nf.txt\n\n0\n")
        self.assertNotIn("\x1b", r.stdout)
        self.assertIn("caf\u00e9", r.stdout)
        self.assertIn("line2", r.stdout)

    def test_view_directory_is_explained(self):
        os.makedirs(self.w("d"))
        self.assertIn("Not a file", self.fm("5\nd\n\n0\n").stdout)

    def test_copy_asks_before_replacing_and_reports_failure(self):
        self.write("a", "new")
        self.write("b", "old")
        self.fm("7\na\nb\nn\n\n0\n")
        self.assertEqual(open(self.w("b")).read(), "old")
        self.fm("7\na\nb\ny\n\n0\n")
        self.assertEqual(open(self.w("b")).read(), "new")
        r = self.fm("7\nmissing\nz\n\n0\n")
        self.assertIn("Source not found", r.stdout)
        self.assertNotIn("Copied.", r.stdout)

    def test_move_into_folder_checks_the_real_target(self):
        os.makedirs(self.w("d"))
        self.write("a", "new")
        self.write("d/a", "old")
        self.fm("8\na\nd\nn\n\n0\n")
        self.assertTrue(os.path.exists(self.w("a")))
        self.assertEqual(open(self.w("d/a")).read(), "old")
        self.fm("8\na\nd\ny\n\n0\n")
        self.assertFalse(os.path.exists(self.w("a")))
        self.assertEqual(open(self.w("d/a")).read(), "new")

    def test_search_is_plain_text(self):
        self.write("alpha.txt", "")
        self.write("b[1].txt", "")
        r = self.fm("10\n*\n\n10\nb[1]\n\n0\n")
        self.assertEqual(r.stdout.count("alpha.txt"), 0)
        self.assertIn("b[1].txt", r.stdout)

    def test_tilde_means_home(self):
        os.makedirs(os.path.join(self.home, "docs"))
        r = self.fm("2\n~/docs\n\n1\n0\n")
        self.assertNotIn("Folder not found", r.stdout)

    def test_package_manager_waits_after_update_and_explains_missing_pkg(self):
        pkg = os.path.join(self.bin, "pkg")
        with open(pkg, "w") as fh:
            fh.write("#!/bin/sh\necho PKGRAN \"$@\"\n")
        os.chmod(pkg, os.stat(pkg).st_mode | stat.S_IEXEC)
        path = self.bin + os.pathsep + os.environ["PATH"]
        r = self.fm("1\n\n0\n", "package_manager", path)
        self.assertIn("PKGRAN update", r.stdout)
        r2 = self.fm("", "package_manager", "/usr/bin_none")
        self.assertIn("works inside Termux only", r2.stdout)


if __name__ == "__main__":
    unittest.main()
