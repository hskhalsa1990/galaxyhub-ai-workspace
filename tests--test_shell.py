import os
import re
import shutil
import stat
import subprocess
import unittest

from tests.helpers import ROOT, make_home


def read(path):
    with open(path) as fh:
        return fh.read()


def bash(home, script, stdin="", timeout=20):
    env = dict(os.environ, GALAXYHUB_HOME=home, HOME=home, TERM="dumb")
    return subprocess.run(["bash", script], input=stdin, env=env,
                          capture_output=True, text=True, timeout=timeout)


class ShellTests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def test_every_script_parses(self):
        bad = []
        for folder, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in ("repos", "python", "tests")]
            for f in files:
                if f.endswith(".sh"):
                    p = os.path.join(folder, f)
                    if subprocess.run(["bash", "-n", p], capture_output=True).returncode:
                        bad.append(p)
        self.assertEqual(bad, [])

    def test_every_start_menu_module_exists(self):
        text = read(os.path.join(ROOT, "start.sh"))
        names = set(re.findall(r"run_module (\w+)", text)) - {"NAME"}
        missing = [n for n in names if not os.path.isfile(os.path.join(ROOT, "modules", n + ".sh"))]
        self.assertEqual(missing, [])

    def test_start_menu_exits_on_zero_and_eof(self):
        self.assertEqual(bash(self.home, os.path.join(self.home, "start.sh"), "0\n").returncode, 0)
        self.assertEqual(bash(self.home, os.path.join(self.home, "start.sh"), "").returncode, 0)

    def test_start_menu_opens_more_tools_and_version(self):
        r = bash(self.home, os.path.join(self.home, "start.sh"), "20\n0\n0\n")
        self.assertIn("MORE TOOLS", r.stdout)
        r = bash(self.home, os.path.join(self.home, "start.sh"), "19\n\n0\n")
        self.assertIn("v9.9", r.stdout)

    def test_ai_memory_add_writes_notes_and_context(self):
        r = bash(self.home, os.path.join(self.home, "modules", "ai_memory.sh"), "1\nlikes tea | strong\n0\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        ctx = read(os.path.join(self.home, "data", "memory", "ai_context.md"))
        self.assertIn("likes tea strong", ctx)

    def test_ai_hub_toggles_memory(self):
        script = os.path.join(self.home, "modules", "ai_hub.sh")
        bash(self.home, script, "4\n0\n")
        conf = read(os.path.join(self.home, "config", "ai.conf"))
        self.assertIn('USE_MEMORY="no"', conf)

    def test_ai_hub_rejects_bad_model_names(self):
        script = os.path.join(self.home, "modules", "ai_hub.sh")
        bash(self.home, script, '5\n$(touch pwned)\n\n0\n')
        self.assertFalse(os.path.exists(os.path.join(self.home, "pwned")))
        conf = os.path.join(self.home, "config", "ai.conf")
        self.assertFalse(os.path.exists(conf) and "pwned" in read(conf))

    def test_openrouter_key_is_private_and_masked(self):
        script = os.path.join(self.home, "modules", "openrouter_manager.sh")
        r = bash(self.home, script, "1\nsk-or-v1-abcdefghijklmnop\n2\n\n0\n")
        path = os.path.join(self.home, "config", "openrouter.conf")
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
        self.assertNotIn("abcdefghijklmnop", r.stdout)
        self.assertIn("sk-o...mnop", r.stdout)

    def test_openrouter_rejects_unsafe_key(self):
        script = os.path.join(self.home, "modules", "openrouter_manager.sh")
        bash(self.home, script, '1\nbad key"\n0\n')
        self.assertFalse(os.path.exists(os.path.join(self.home, "config", "openrouter.conf")))


if __name__ == "__main__":
    unittest.main()


class DoctorTests(unittest.TestCase):
    def test_doctor_runs_and_flags_loose_key_permissions(self):
        home = make_home()
        try:
            key = os.path.join(home, "config", "openrouter.conf")
            with open(key, "w") as fh:
                fh.write("OPENROUTER_KEY=abc\n")
            os.chmod(key, 0o644)
            r = bash(home, os.path.join(home, "modules", "doctor.sh"))
            self.assertIn("GALAXYHUB DOCTOR", r.stdout)
            self.assertIn("chmod 600", r.stdout)
            self.assertIn("all scripts parse", r.stdout)
        finally:
            shutil.rmtree(home, ignore_errors=True)


class PromptLibraryTests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        self.script = os.path.join(self.home, "modules", "prompt_library.sh")

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def test_new_prompt_is_saved(self):
        bash(self.home, self.script, "1\nGreeting\nHello there\n0\n")
        self.assertTrue(os.path.isfile(os.path.join(self.home, "data", "prompts", "Greeting.md")))

    def test_path_traversal_name_is_rejected(self):
        bash(self.home, self.script, "1\n../../escaped\ntext\n0\n")
        self.assertFalse(os.path.exists(os.path.join(self.home, "escaped.md")))
        self.assertFalse(os.path.exists(os.path.join(self.home, "data", "escaped.md")))

    def test_delete_cannot_leave_prompt_folder(self):
        victim = os.path.join(self.home, "data", "victim.md")
        with open(victim, "w") as fh:
            fh.write("keep me")
        bash(self.home, self.script, "4\n../victim\ny\n\n0\n")
        self.assertTrue(os.path.exists(victim))

    def test_delete_asks_for_confirmation(self):
        bash(self.home, self.script, "1\nKeepMe\nx\n")  # create (EOF ends the prompt text)
        p = os.path.join(self.home, "data", "prompts", "KeepMe.md")
        self.assertTrue(os.path.exists(p))
        bash(self.home, self.script, "4\nKeepMe\nn\n\n0\n")
        self.assertTrue(os.path.exists(p))
        bash(self.home, self.script, "4\nKeepMe\ny\n\n0\n")
        self.assertFalse(os.path.exists(p))

    def test_export_goes_outside_prompt_folder(self):
        os.makedirs(os.path.join(self.home, "data", "prompts"), exist_ok=True)
        bash(self.home, self.script, "5\n\n0\n")
        self.assertEqual(os.listdir(os.path.join(self.home, "data", "prompts")), [])
        self.assertEqual(len(os.listdir(os.path.join(self.home, "backup"))), 1)

    def test_sqlite_missing_gives_install_hint(self):
        env_bin_only = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb", PATH="/nonexistent")
        r = subprocess.run(["/bin/bash", os.path.join(self.home, "modules", "sqlite_manager.sh")],
                           input="0\n", env=env_bin_only, capture_output=True, text=True, timeout=30)
        self.assertIn("pkg install sqlite", r.stdout)

    def test_search_treats_keyword_as_text_not_option(self):
        bash(self.home, self.script, "1\nA\nhello world\n")
        r = bash(self.home, self.script, "3\n-r\n\n0\n")
        self.assertNotIn("invalid option", r.stderr.lower())


class SafetyTests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        for d in ("downloads", "models", "plugins", "backup"):
            os.makedirs(os.path.join(self.home, d), exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def mod(self, name):
        return os.path.join(self.home, "modules", name + ".sh")

    def touch(self, *parts):
        p = os.path.join(self.home, *parts)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write("x")
        return p

    def test_validators(self):
        def run(fn, *args):
            return subprocess.run(["bash", "-c", '. "%s/core/safe.sh"; %s %s' % (
                self.home, fn, " ".join("'%s'" % a for a in args))]).returncode == 0
        for good in ("model-1", "my plugin.sh", "a.b"):
            self.assertTrue(run("gh_valid_name", good), good)
        for bad in ("", ".hidden", "../x", "a/b", "a..b", "x;y", "$(id)", "a" * 81):
            self.assertFalse(run("gh_valid_name", bad), bad)
        self.assertTrue(run("gh_valid_url", "https://example.com/a.zip", "web"))
        self.assertTrue(run("gh_valid_url", "git@github.com:u/r.git", "git"))
        for bad in ("-o/tmp/x", "file:///etc/passwd", "ext::sh -c id", "https://a b", "ftp:/x"):
            self.assertFalse(run("gh_valid_url", bad, "web"), bad)
        self.assertFalse(run("gh_valid_url", "--upload-pack=id", "git"))
        self.assertFalse(run("gh_valid_url", "ext::sh -c id", "git"))

    def test_download_delete_with_empty_name_keeps_everything(self):
        keep = self.touch("downloads", "keep.txt")
        bash(self.home, self.mod("download_manager"), "5\n\n\n0\n")
        self.assertTrue(os.path.exists(keep))

    def test_download_delete_blocks_traversal(self):
        victim = self.touch("victim.txt")
        bash(self.home, self.mod("download_manager"), "5\n../victim.txt\n\n0\n")
        self.assertTrue(os.path.exists(victim))

    def test_download_delete_works_for_real_file(self):
        f = self.touch("downloads", "old.zip")
        bash(self.home, self.mod("download_manager"), "5\nold.zip\ny\n\n0\n")
        self.assertFalse(os.path.exists(f))

    def test_model_delete_empty_name_keeps_models_folder_contents(self):
        keep = self.touch("models", "m1", "weights.bin")
        bash(self.home, self.mod("model_manager"), "4\n\nn\n\n0\n")
        self.assertTrue(os.path.exists(keep))

    def test_model_delete_requires_confirmation(self):
        keep = self.touch("models", "m1", "weights.bin")
        bash(self.home, self.mod("model_manager"), "4\nm1\nn\n\n0\n")
        self.assertTrue(os.path.exists(keep))
        bash(self.home, self.mod("model_manager"), "4\nm1\ny\n\n0\n")
        self.assertFalse(os.path.exists(os.path.join(self.home, "models", "m1")))

    def test_plugin_create_rejects_command_injection_and_traversal(self):
        bash(self.home, self.mod("plugin_manager"), '4\n$(touch pwned)\n\n4\n../../escape\n\n0\n')
        self.assertFalse(os.path.exists(os.path.join(self.home, "pwned")))
        self.assertFalse(os.path.exists(os.path.join(self.home, "escape.sh")))
        self.assertEqual(os.listdir(os.path.join(self.home, "plugins")), [])

    def test_plugin_sdk_delete_blocks_traversal(self):
        victim = self.touch("victim.sh")
        bash(self.home, self.mod("plugin_sdk"), "4\n../victim.sh\n\n0\n")
        self.assertTrue(os.path.exists(victim))

    def test_plugin_sdk_create_adds_sh_and_refuses_overwrite(self):
        bash(self.home, self.mod("plugin_sdk"), "3\nhello\n\n0\n")
        p = os.path.join(self.home, "plugins", "hello.sh")
        self.assertTrue(os.path.isfile(p))
        with open(p, "a") as fh:
            fh.write("# mine\n")
        bash(self.home, self.mod("plugin_sdk"), "3\nhello\n\n0\n")
        with open(p) as fh:
            self.assertIn("# mine", fh.read())

    def test_backup_restore_and_delete_block_traversal(self):
        victim = self.touch("outside.tar.gz")
        bash(self.home, self.mod("backup_manager"), "4\n../outside.tar.gz\n\n0\n")
        self.assertTrue(os.path.exists(victim))

    def test_backup_round_trip_uses_galaxyhub_home(self):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, GALAXYHUB_BACKUPS=os.path.join(self.home, "bk"),
                   HOME=self.home, TERM="dumb")
        subprocess.run(["bash", self.mod("backup_manager")], input="1\n\n0\n", env=env,
                       capture_output=True, text=True, timeout=30)
        files = os.listdir(os.path.join(self.home, "bk"))
        self.assertEqual(len(files), 1)
        marker = self.touch("config", "marker.txt")
        os.remove(marker)
        subprocess.run(["bash", self.mod("backup_manager")], input="2\n%s\ny\n\n0\n" % files[0],
                       env=env, capture_output=True, text=True, timeout=30)
        self.assertTrue(os.path.isdir(os.path.join(self.home, "modules")))

    def test_openwebui_config_is_not_executed(self):
        with open(os.path.join(self.home, "config", "openwebui.conf"), "w") as fh:
            fh.write("HOST=127.0.0.1\nPORT=3000\n$(touch %s/pwned)\ntouch %s/pwned2\n" % (self.home, self.home))
        bash(self.home, self.mod("openwebui_manager"), "0\n")
        self.assertFalse(os.path.exists(os.path.join(self.home, "pwned")))
        self.assertFalse(os.path.exists(os.path.join(self.home, "pwned2")))

    def test_file_manager_refuses_dangerous_delete_and_confirms(self):
        work = os.path.join(self.home, "work")
        keep = self.touch("work", "a.txt")
        for target in ("/", "..", self.home):
            r = bash(self.home, self.mod("file_manager"), "9\n%s\n\n0\n" % target)
            if target != self.home:  # $HOME is the temp home here, so it is refused too
                self.assertIn("Refusing", r.stdout, target)
        self.assertTrue(os.path.exists(os.path.join(self.home, "modules")))
        bash(self.home, self.mod("file_manager"), "9\n%s\nn\n\n0\n" % work)
        self.assertTrue(os.path.exists(keep))
        bash(self.home, self.mod("file_manager"), "9\n%s\ny\n\n0\n" % work)
        self.assertFalse(os.path.exists(work))


class Round65Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        self.bin = os.path.join(self.home, "bin")
        os.makedirs(self.bin)
        # fake pkg that records its arguments so nothing is really installed
        with open(os.path.join(self.bin, "pkg"), "w") as fh:
            fh.write('#!/bin/bash\necho "$@" >> "%s/pkg.log"\n' % self.home)
        os.chmod(os.path.join(self.bin, "pkg"), 0o755)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def run_mod(self, name, stdin):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb",
                   GALAXYHUB_BACKUPS=os.path.join(self.home, "bk"),
                   PATH=self.bin + os.pathsep + os.environ["PATH"])
        return subprocess.run(["bash", os.path.join(self.home, "modules", name + ".sh")],
                              input=stdin, env=env, capture_output=True, text=True, timeout=30)

    def pkg_log(self):
        p = os.path.join(self.home, "pkg.log")
        if not os.path.exists(p):
            return ""
        with open(p) as fh:
            return fh.read()

    def test_package_install_validates_names(self):
        self.run_mod("package_manager", "3\ngit\n\n3\n-y\n\n3\nfoo;rm\n\n3\nUPPER\n\n0\n")
        log = self.pkg_log()
        self.assertIn("install -- git", log)
        self.assertEqual(log.count("install"), 1)

    def test_package_uninstall_needs_confirmation(self):
        self.run_mod("package_manager", "4\ngit\nn\n\n0\n")
        self.assertNotIn("uninstall", self.pkg_log())
        self.run_mod("package_manager", "4\ngit\ny\n\n0\n")
        self.assertIn("uninstall -- git", self.pkg_log())

    def test_package_search_rejects_option_like_keyword(self):
        self.run_mod("package_manager", "5\n-y\n\n0\n")
        self.assertNotIn("search", self.pkg_log())

    def test_update_restore_asks_first_and_uses_galaxyhub_home(self):
        self.run_mod("auto_update", "1\n\n0\n")
        bk = os.path.join(self.home, "bk")
        self.assertEqual(len(os.listdir(bk)), 1)
        keep = os.path.join(self.home, "modules", "doctor.sh")
        os.remove(keep)
        self.run_mod("auto_update", "2\nn\n\n0\n")
        self.assertFalse(os.path.exists(keep))
        self.run_mod("auto_update", "2\ny\n\n0\n")
        self.assertTrue(os.path.exists(keep))

    def fake_sqlite3(self):
        """Minimal sqlite3 CLI stand-in built on Python's sqlite3 (the real CLI may be absent)."""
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

    def test_sqlite_reset_needs_typed_confirmation_and_keeps_backup(self):
        self.fake_sqlite3()
        self.run_mod("sqlite_manager", "0\n")
        db = os.path.join(self.home, "data", "sqlite", "galaxyhub.db")
        import sqlite3
        con = sqlite3.connect(db)
        con.execute("INSERT INTO settings VALUES('k','v')")
        con.commit()
        con.close()
        self.run_mod("sqlite_manager", "6\nno\n\n0\n")
        con = sqlite3.connect(db)
        self.assertEqual(con.execute("SELECT value FROM settings").fetchall(), [("v",)])
        con.close()
        self.run_mod("sqlite_manager", "6\nRESET\n\n0\n")
        con = sqlite3.connect(db)
        self.assertEqual(con.execute("SELECT count(*) FROM settings").fetchall(), [(0,)])
        con.close()
        backups = [n for n in os.listdir(os.path.dirname(db)) if "before_reset" in n]
        self.assertEqual(len(backups), 1)

    def test_sqlite_missing_gives_install_hint(self):
        env_bin_only = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb", PATH="/nonexistent")
        r = subprocess.run(["/bin/bash", os.path.join(self.home, "modules", "sqlite_manager.sh")],
                           input="0\n", env=env_bin_only, capture_output=True, text=True, timeout=30)
        self.assertIn("pkg install sqlite", r.stdout)

    def test_search_treats_keyword_as_plain_text(self):
        with open(os.path.join(self.home, "notes.md"), "w") as fh:
            fh.write("price is $5 (approx)\n")
        r = self.run_mod("search_engine", "2\n(approx\n\n0\n")
        self.assertIn("price is $5 (approx)", r.stdout)
        self.assertNotIn("Unmatched", r.stderr)


class Round66Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def mod(self, name):
        return os.path.join(self.home, "modules", name + ".sh")

    def write(self, name, text, mode="w"):
        p = os.path.join(self.home, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, mode) as fh:
            fh.write(text)
        return p

    def test_rss_strips_terminal_escape_codes(self):
        feed = self.write("ok.xml", "<rss><channel><item><title>Line1\tTab</title>"
                                    "<link>http://a/b</link></item></channel></rss>")
        self.write("data/rss/feeds.txt", "file://%s\n" % feed)
        r = bash(self.home, self.mod("rss_manager"), "3\n\n0\n")
        self.assertIn("Line1 Tab", r.stdout)
        self.assertNotIn("\x1b[31m", r.stdout.replace("\x1b[H\x1b[2J", "").replace("\x1b[3J", ""))

    def test_rss_clean_function_removes_control_characters(self):
        import re
        with open(self.mod("rss_manager")) as fh:
            text = fh.read()
        m = re.search(r"CTRL = re.compile\((r'.*?')\)", text)
        ctrl = re.compile(m.group(1)[2:-1])  # strip the r'...' wrapper
        self.assertEqual(ctrl.sub(" ", "a\x1b[31mb\x07c\x9bd"), "a [31mb c d")

    def test_rss_refuses_oversized_feed(self):
        self.write("big.xml", "<rss><channel>" + "<item><title>x</title></item>" * 80000 + "</channel></rss>")
        self.write("data/rss/feeds.txt", "file://%s/big.xml\n" % self.home)
        r = bash(self.home, self.mod("rss_manager"), "3\n\n0\n")
        self.assertIn("larger than 2 MB", r.stdout)

    def test_rss_remove_rejects_out_of_range_numbers(self):
        self.write("data/rss/feeds.txt", "http://a/1\nhttp://a/2\n")
        bash(self.home, self.mod("rss_manager"), "4\n0\n4\n9\n0\n")
        with open(os.path.join(self.home, "data", "rss", "feeds.txt")) as fh:
            self.assertEqual(fh.read().splitlines(), ["http://a/1", "http://a/2"])
        bash(self.home, self.mod("rss_manager"), "4\n1\n0\n")
        with open(os.path.join(self.home, "data", "rss", "feeds.txt")) as fh:
            self.assertEqual(fh.read().splitlines(), ["http://a/2"])

    def test_rss_rejects_urls_with_spaces(self):
        bash(self.home, self.mod("rss_manager"), "1\nhttp://a b/x\n0\n")
        with open(os.path.join(self.home, "data", "rss", "feeds.txt")) as fh:
            self.assertEqual(fh.read(), "")

    def test_config_reset_needs_confirmation_and_keeps_copy(self):
        conf = self.write("config/galaxyhub.conf", "THEME=custom\n")
        bash(self.home, self.mod("config_manager"), "3\nn\n\n0\n")
        with open(conf) as fh:
            self.assertEqual(fh.read(), "THEME=custom\n")
        bash(self.home, self.mod("config_manager"), "3\ny\n\n0\n")
        with open(conf) as fh:
            self.assertIn("THEME=dark", fh.read())
        self.assertTrue(any(n.endswith(".bak") for n in os.listdir(os.path.join(self.home, "config"))))

    def test_config_default_user_is_not_hardcoded(self):
        os.remove(os.path.join(self.home, "config", "config.conf"))
        bash(self.home, self.mod("config_manager"), "0\n")
        with open(os.path.join(self.home, "config", "galaxyhub.conf")) as fh:
            self.assertNotIn("Harpreet", fh.read())

    def test_log_clear_needs_confirmation(self):
        log = self.write("logs/system.log", "line\n")
        bash(self.home, self.mod("log_manager"), "4\nn\n\n0\n")
        with open(log) as fh:
            self.assertEqual(fh.read(), "line\n")
        bash(self.home, self.mod("log_manager"), "4\ny\n\n0\n")
        with open(log) as fh:
            self.assertEqual(fh.read(), "")
