import os
import shutil
import stat
import subprocess
import tarfile
import tempfile
import unittest

from tests.helpers import ROOT, make_home


class Round78Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        self.bin = tempfile.mkdtemp()
        self.backups = tempfile.mkdtemp()

    def tearDown(self):
        for d in (self.home, self.bin, self.backups):
            shutil.rmtree(d, ignore_errors=True)

    def fake(self, name, body):
        p = os.path.join(self.bin, name)
        with open(p, "w") as fh:
            fh.write("#!/bin/sh\n" + body + "\n")
        os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)

    def run_mod(self, name, stdin, **extra):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb",
                   GALAXYHUB_BACKUPS=self.backups,
                   PATH=self.bin + os.pathsep + os.environ["PATH"])
        env.update(extra)
        return subprocess.run([shutil.which("bash"), os.path.join(ROOT, "modules", name + ".sh")],
                              input=stdin, env=env, capture_output=True, text=True, timeout=30)

    def failing_tar(self):
        self.fake("tar", 'echo partial > "$2"; exit 2')

    # ---- backups
    def test_update_backup_says_created_once_on_success(self):
        r = self.run_mod("auto_update", "1\n\n0\n")
        self.assertEqual(r.stdout.count("Backup Created"), 1)
        self.assertNotIn("Backup failed", r.stdout)
        self.assertEqual(len(os.listdir(self.backups)), 1)

    def test_update_backup_failure_is_reported_and_leaves_no_file(self):
        self.failing_tar()
        r = self.run_mod("auto_update", "1\n\n0\n")
        self.assertIn("Backup failed", r.stdout)
        self.assertNotIn("Backup Created", r.stdout)
        self.assertEqual(os.listdir(self.backups), [])

    def test_backup_manager_failure_leaves_no_file(self):
        self.failing_tar()
        r = self.run_mod("backup_manager", "1\n\n0\n")
        self.assertIn("Backup failed", r.stdout)
        self.assertEqual(os.listdir(self.backups), [])

    def test_update_backup_inside_folder_excludes_itself(self):
        inside = os.path.join(self.home, "bk")
        self.run_mod("auto_update", "1\n\n0\n", GALAXYHUB_BACKUPS=inside)
        import time
        time.sleep(1.1)
        self.run_mod("auto_update", "1\n\n0\n", GALAXYHUB_BACKUPS=inside)
        newest = sorted(os.listdir(inside))[-1]
        with tarfile.open(os.path.join(inside, newest)) as tf:
            names = tf.getnames()
        self.assertEqual([n for n in names if "/bk/galaxyhub_" in n], [])

    def test_git_pull_only_runs_after_a_good_backup(self):
        os.makedirs(os.path.join(self.home, ".git"))
        log = os.path.join(self.bin, "git.log")
        self.fake("git", 'echo "$@" >> "%s"' % log)
        self.failing_tar()
        r = self.run_mod("auto_update", "3\n\n0\n")
        self.assertIn("nothing was updated", r.stdout)
        self.assertNotIn("pull", open(log).read() if os.path.exists(log) else "")
        os.remove(os.path.join(self.bin, "tar"))
        self.run_mod("auto_update", "3\n\n0\n")
        self.assertIn("pull --ff-only", open(log).read())

    # ---- logs
    def test_clearing_log_can_be_cancelled(self):
        logs = os.path.join(self.home, "logs")
        os.makedirs(logs, exist_ok=True)
        with open(os.path.join(logs, "system.log"), "w") as fh:
            fh.write("keep this\n")
        r = self.run_mod("log_manager", "4\nn\n\n0\n")
        self.assertIn("Kept.", r.stdout)
        self.assertNotIn("Cleared", r.stdout)
        self.assertEqual(open(os.path.join(logs, "system.log")).read(), "keep this\n")
        r = self.run_mod("log_manager", "4\ny\n\n0\n")
        self.assertIn("System Log Cleared.", r.stdout)
        self.assertEqual(open(os.path.join(logs, "system.log")).read(), "")

    # ---- search
    def test_search_names_plain_text_and_no_matches_message(self):
        d = os.path.join(self.home, "notes")
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "alpha.txt"), "w").close()
        open(os.path.join(d, "b[1].txt"), "w").close()
        r = self.run_mod("search_engine", "1\n*\n\n0\n")
        self.assertNotIn("alpha.txt", r.stdout)
        r = self.run_mod("search_engine", "1\nb[1]\n\n0\n")
        self.assertIn("notes/b[1].txt", r.stdout)
        r = self.run_mod("search_engine", "1\nzzzzqqq\n\n0\n")
        self.assertIn("No matches.", r.stdout)

    def test_search_text_and_markdown_skip_repos_and_hide_escape_codes(self):
        with open(os.path.join(self.home, "n.md"), "w") as fh:
            fh.write("needle \x1b[31mred\n")
        os.makedirs(os.path.join(self.home, "repos", "x"), exist_ok=True)
        with open(os.path.join(self.home, "repos", "x", "r.md"), "w") as fh:
            fh.write("needle in third party\n")
        r = self.run_mod("search_engine", "2\nneedle\n\n4\nneedle\n\n0\n")
        self.assertNotIn("\x1b", r.stdout)
        self.assertNotIn("third party", r.stdout)
        self.assertIn("n.md", r.stdout)

    # ---- Open WebUI
    def test_start_command_uses_configured_values(self):
        cfg = os.path.join(self.home, "config", "openwebui.conf")
        os.makedirs(os.path.dirname(cfg), exist_ok=True)
        with open(cfg, "w") as fh:
            fh.write("OPENWEBUI_PATH=/data/my web\nHOST=0.0.0.0\nPORT=3456\n")
        r = self.run_mod("openwebui_manager", "3\n\n0\n")
        self.assertIn("cd /data/my\\ web", r.stdout)
        self.assertIn("open-webui serve --host 0.0.0.0 --port 3456", r.stdout)
        self.assertIn("http://0.0.0.0:3456", r.stdout)

    def test_odd_host_or_port_fall_back_to_defaults(self):
        cfg = os.path.join(self.home, "config", "openwebui.conf")
        os.makedirs(os.path.dirname(cfg), exist_ok=True)
        with open(cfg, "w") as fh:
            fh.write("OPENWEBUI_PATH=/x\nHOST=a;b\nPORT=12x\n")
        r = self.run_mod("openwebui_manager", "3\n\n0\n")
        self.assertIn("--host 127.0.0.1 --port 3000", r.stdout)


if __name__ == "__main__":
    unittest.main()
