import glob
import os
import shutil
import stat
import subprocess
import tempfile
import unittest

from tests.helpers import ROOT, make_home


class Round76Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        self.bin = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.bin, ignore_errors=True)

    def fake(self, name, body):
        p = os.path.join(self.bin, name)
        with open(p, "w") as fh:
            fh.write("#!/bin/sh\n" + body + "\n")
        os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)

    def run_mod(self, name, stdin, path=None):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb",
                   PATH=path or (self.bin + os.pathsep + os.environ["PATH"]))
        return subprocess.run([shutil.which("bash"), os.path.join(ROOT, "modules", name + ".sh")],
                              input=stdin, env=env, capture_output=True, text=True, timeout=20)

    def dl(self, *parts):
        return os.path.join(self.home, "downloads", *parts)

    def test_delete_download_asks_first(self):
        os.makedirs(self.dl(), exist_ok=True)
        open(self.dl("keep.zip"), "w").close()
        self.run_mod("download_manager", "5\nkeep.zip\nn\n\n0\n")
        self.assertTrue(os.path.exists(self.dl("keep.zip")))
        self.run_mod("download_manager", "5\nkeep.zip\ny\n\n0\n")
        self.assertFalse(os.path.exists(self.dl("keep.zip")))

    def test_curl_download_is_complete_or_absent_and_never_overwrites(self):
        self.fake("curl", 'out=""; while [ $# -gt 0 ]; do [ "$1" = -o ] && out="$2"; shift; done; echo data > "$out"')
        self.run_mod("download_manager", "2\nhttps://example.com/f\nf.bin\n\n0\n")
        self.assertEqual(open(self.dl("f.bin")).read().strip(), "data")
        self.assertFalse(os.path.exists(self.dl("f.bin.part")))
        r = self.run_mod("download_manager", "2\nhttps://example.com/f\nf.bin\n\n0\n")
        self.assertIn("already exists", r.stdout)

    def test_failed_curl_leaves_no_partial_file(self):
        self.fake("curl", 'out=""; while [ $# -gt 0 ]; do [ "$1" = -o ] && out="$2"; shift; done; echo half > "$out"; exit 22')
        r = self.run_mod("download_manager", "2\nhttps://example.com/f\ng.bin\n\n0\n")
        self.assertIn("Download failed", r.stdout)
        self.assertEqual(os.listdir(self.dl()), [])

    def test_missing_tool_is_explained(self):
        r = self.run_mod("download_manager", "1\nhttps://example.com/f\n\n0\n", path="/usr/bin_none")
        self.assertIn("wget is not installed", r.stdout)

    def test_git_clone_blocks_ext_helper(self):
        log = os.path.join(self.bin, "git.log")
        self.fake("git", 'echo "$@" >> "%s"' % log)
        self.run_mod("download_manager", "3\nhttps://example.com/r.git\n\n0\n")
        self.assertIn("protocol.ext.allow=never", open(log).read())

    def test_rss_error_message_has_no_prefix_or_tab(self):
        self.run_mod("rss_manager", "1\nhttp://127.0.0.1:9/none.xml\n0\n")
        r = self.run_mod("rss_manager", "3\n\n0\n")
        self.assertIn("could not read: ", r.stdout)
        self.assertNotIn("ERROR", r.stdout)
        self.assertNotIn("\t", r.stdout)

    def test_all_prompts_keep_backslashes(self):
        bad = []
        for path in glob.glob(os.path.join(ROOT, "modules", "*.sh")) + \
                glob.glob(os.path.join(ROOT, "core", "*.sh")) + \
                glob.glob(os.path.join(ROOT, "database", "*.sh")):
            for n, line in enumerate(open(path).read().splitlines(), 1):
                if "read -p " in line:
                    bad.append("%s:%d" % (os.path.basename(path), n))
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
