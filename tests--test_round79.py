import os
import shutil
import sqlite3
import stat
import subprocess
import tempfile
import unittest

from tests.helpers import ROOT, make_home


class Round79Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        self.bin = tempfile.mkdtemp()
        shutil.copy(os.path.join(ROOT, "config", "settings_manager.sh"),
                    os.path.join(self.home, "config", "settings_manager.sh"))
        # Minimal sqlite3 command built on Python's sqlite3 (the real command may be absent).
        shim = os.path.join(self.bin, "sqlite3")
        with open(shim, "w") as fh:
            fh.write('''#!/usr/bin/env python3
import sqlite3, sys
db = sqlite3.connect(sys.argv[1])
if len(sys.argv) > 2 and not sys.argv[2].startswith("."):
    for row in db.execute(sys.argv[2]):
        print("|".join(str(c) for c in row))
elif len(sys.argv) == 2:
    db.executescript(sys.stdin.read())
db.commit()
''')
        os.chmod(shim, 0o755)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.bin, ignore_errors=True)

    def fake(self, name, body):
        p = os.path.join(self.bin, name)
        with open(p, "w") as fh:
            fh.write("#!/bin/sh\n" + body + "\n")
        os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)

    def run_script(self, rel, stdin, env_extra=None, drop=()):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb",
                   PATH=self.bin + os.pathsep + os.environ["PATH"])
        for k in drop:
            env.pop(k, None)
        env.update(env_extra or {})
        return subprocess.run([shutil.which("bash"), os.path.join(self.home, rel)], input=stdin,
                              env=env, capture_output=True, text=True, timeout=30)

    def conf(self):
        with open(os.path.join(self.home, "config", "galaxyhub.conf")) as fh:
            return fh.read()

    # ---- Project Manager: input must never reach sed as a command
    def test_project_number_cannot_inject_sed_commands(self):
        os.makedirs(os.path.join(self.home, "projects", "demo"), exist_ok=True)
        with open(os.path.join(self.home, "projects", "demo", "README.md"), "w") as fh:
            fh.write("# Demo project\nhello\n")
        marker = os.path.join(self.home, "pwned")
        r = self.run_script("modules/project_manager.sh", "d\n1w %s\n\nd\n1e touch %s2\n\n0\n" % (marker, marker))
        self.assertIn("No such project", r.stdout)
        self.assertEqual([f for f in os.listdir(self.home) if f.startswith("pwned")], [])

    def test_project_details_still_work(self):
        os.makedirs(os.path.join(self.home, "projects", "demo"), exist_ok=True)
        with open(os.path.join(self.home, "projects", "demo", "README.md"), "w") as fh:
            fh.write("# Demo project\nhello\n")
        r = self.run_script("modules/project_manager.sh", "d\n1\n\n0\n")
        self.assertIn("Path: ", r.stdout)
        self.assertIn("hello", r.stdout)

    # ---- Settings
    def test_reset_asks_first_and_keeps_a_copy(self):
        self.run_script("modules/settings.sh", "4\nAda\n0\n")
        self.assertIn('GIT_USER="Ada"', self.conf())
        self.run_script("modules/settings.sh", "7\nn\n0\n")
        self.assertIn('GIT_USER="Ada"', self.conf())
        self.run_script("modules/settings.sh", "7\ny\n0\n")
        self.assertIn('GIT_USER=""', self.conf())
        copies = [f for f in os.listdir(os.path.join(self.home, "config")) if f.endswith(".bak")]
        self.assertEqual(len(copies), 1)

    def test_control_characters_and_long_values_are_refused(self):
        self.run_script("modules/settings.sh", "4\nAda\x1b[31m\n0\n")
        self.assertNotIn("\x1b", self.conf())
        self.run_script("modules/settings.sh", "4\n" + "x" * 101 + "\n0\n")
        self.assertNotIn("xxxxxxxxxx", self.conf())

    def test_legacy_settings_manager_never_runs_the_config_file(self):
        os.makedirs(os.path.join(self.home, "config"), exist_ok=True)
        marker = os.path.join(self.home, "ran")
        with open(os.path.join(self.home, "config", "galaxyhub.conf"), "w") as fh:
            fh.write('THEME="dark"\ntouch %s\n' % marker)
        r = self.run_script("config/settings_manager.sh", "")
        self.assertEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(marker))
        self.assertIn("SETTINGS MANAGER", r.stdout)

    def test_saved_editor_reaches_modules(self):
        self.fake("myedit", "exit 0")
        os.makedirs(os.path.join(self.home, "config"), exist_ok=True)
        with open(os.path.join(self.home, "config", "galaxyhub.conf"), "w") as fh:
            fh.write('EDITOR="myedit"\n')
        with open(os.path.join(self.home, "modules", "chat_manager.sh"), "w") as fh:
            fh.write('#!/bin/bash\necho "EDITOR_IS=$EDITOR"\n')
        r = self.run_script("start.sh", "20\n1\n\n0\n0\n", drop=("EDITOR",))
        self.assertIn("EDITOR_IS=myedit", r.stdout)
        r = self.run_script("start.sh", "20\n1\n\n0\n0\n", env_extra={"EDITOR": "vi"})
        self.assertIn("EDITOR_IS=vi", r.stdout)

    def test_saved_editor_ignored_when_not_installed_or_odd(self):
        os.makedirs(os.path.join(self.home, "config"), exist_ok=True)
        with open(os.path.join(self.home, "modules", "chat_manager.sh"), "w") as fh:
            fh.write('#!/bin/bash\necho "EDITOR_IS=[$EDITOR]"\n')
        for value in ("no-such-editor-xyz", "a;b"):
            with open(os.path.join(self.home, "config", "galaxyhub.conf"), "w") as fh:
                fh.write('EDITOR="%s"\n' % value)
            r = self.run_script("start.sh", "20\n1\n\n0\n0\n", drop=("EDITOR",))
            self.assertIn("EDITOR_IS=[]", r.stdout, value)

    # ---- SQLite
    def test_backup_prints_the_real_file(self):
        r = self.run_script("modules/sqlite_manager.sh", "3\n\n0\n")
        folder = os.path.join(self.home, "data", "sqlite")
        backups = [f for f in os.listdir(folder) if f.endswith(".backup")]
        self.assertEqual(len(backups), 1)
        self.assertIn(os.path.join(folder, backups[0]), r.stdout)

    def test_reset_does_nothing_if_the_safety_copy_fails(self):
        self.run_script("modules/sqlite_manager.sh", "0\n")
        db = os.path.join(self.home, "data", "sqlite", "galaxyhub.db")
        con = sqlite3.connect(db)
        con.execute("INSERT INTO settings VALUES('k','v')")
        con.commit()
        con.close()
        self.fake("cp", "exit 1")
        r = self.run_script("modules/sqlite_manager.sh", "6\nRESET\n\n0\n")
        self.assertIn("nothing was deleted", r.stdout)
        con = sqlite3.connect(db)
        self.assertEqual(con.execute("SELECT value FROM settings").fetchall(), [("v",)])
        con.close()

    def test_reset_keeps_old_data_in_the_backup(self):
        self.run_script("modules/sqlite_manager.sh", "0\n")
        db = os.path.join(self.home, "data", "sqlite", "galaxyhub.db")
        con = sqlite3.connect(db)
        con.execute("INSERT INTO settings VALUES('k','v')")
        con.commit()
        con.close()
        r = self.run_script("modules/sqlite_manager.sh", "6\nRESET\n\n0\n")
        self.assertIn("Database Reset Complete", r.stdout)
        con = sqlite3.connect(db)
        self.assertEqual(con.execute("SELECT count(*) FROM settings").fetchall(), [(0,)])
        con.close()
        folder = os.path.dirname(db)
        old = [f for f in os.listdir(folder) if "before_reset" in f][0]
        con = sqlite3.connect(os.path.join(folder, old))
        self.assertEqual(con.execute("SELECT value FROM settings").fetchall(), [("v",)])
        con.close()

    def test_gh_conf_value_reads_without_running(self):
        marker = os.path.join(self.home, "ran2")
        cfg = os.path.join(self.home, "c.conf")
        with open(cfg, "w") as fh:
            fh.write('A="one"\nB=two\ntouch %s\n' % marker)
        out = subprocess.run(
            ["bash", "-c", '. "%s/core/safe.sh"; gh_conf_value "%s" A; gh_conf_value "%s" B; gh_conf_value "%s" C'
             % (ROOT, cfg, cfg, cfg)], capture_output=True, text=True).stdout.split("\n")
        self.assertEqual(out[:3], ["one", "two", ""])
        self.assertFalse(os.path.exists(marker))


if __name__ == "__main__":
    unittest.main()
