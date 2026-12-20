import glob
import os
import shutil
import subprocess
import tarfile
import unittest

from tests.helpers import ROOT, make_home


def run(home, script, stdin="", timeout=15, **extra):
    env = dict(os.environ, GALAXYHUB_HOME=home, HOME=home, TERM="dumb", **extra)
    return subprocess.run(["bash", script], input=stdin, env=env, capture_output=True,
                          text=True, timeout=timeout)


class Round72Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def test_every_menu_module_ends_when_input_ends(self):
        # With no input at all, no module may loop forever (it used to spin when a session closed).
        hung = []
        for path in sorted(glob.glob(os.path.join(ROOT, "modules", "*.sh"))):
            try:
                run(self.home, path, "", timeout=10)
            except subprocess.TimeoutExpired:
                hung.append(os.path.basename(path))
        self.assertEqual(hung, [])

    def test_no_bare_read_left_in_menus(self):
        bad = []
        for path in glob.glob(os.path.join(ROOT, "modules", "*.sh")) + \
                glob.glob(os.path.join(ROOT, "core", "*.sh")):
            for n, line in enumerate(open(path).read().splitlines(), 1):
                s = line.strip()
                if (s == "read" or s.startswith("read ")) and "||" not in s and "IFS=" not in s:
                    bad.append("%s:%d" % (os.path.basename(path), n))
        self.assertEqual(bad, [])

    def test_backup_inside_folder_does_not_contain_older_backups(self):
        inside = os.path.join(self.home, "backups_here")
        run(self.home, os.path.join(ROOT, "modules", "backup_manager.sh"), "1\n\n0\n",
            GALAXYHUB_BACKUPS=inside)
        first = os.listdir(inside)
        self.assertEqual(len(first), 1)
        import time
        time.sleep(1.1)
        run(self.home, os.path.join(ROOT, "modules", "backup_manager.sh"), "1\n\n0\n",
            GALAXYHUB_BACKUPS=inside)
        newest = sorted(os.listdir(inside))[-1]
        with tarfile.open(os.path.join(inside, newest)) as tf:
            names = tf.getnames()
        self.assertEqual([n for n in names if "backups_here/galaxyhub_" in n], [])
        self.assertTrue(any(n.endswith("start.sh") for n in names))

    def test_config_has_no_machine_specific_paths(self):
        conf = open(os.path.join(ROOT, "config", "config.conf")).read()
        self.assertNotIn("/data/data/com.termux", conf)


if __name__ == "__main__":
    unittest.main()
