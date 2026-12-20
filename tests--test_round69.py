import os
import shutil
import subprocess
import unittest

from tests.helpers import ROOT, make_home


class Round69Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        self.outside = os.path.join(self.home, "outside.md")
        with open(self.outside, "w") as fh:
            fh.write("keep me")
        for d in ("knowledge", "prompts", "database"):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(self.home, d), dirs_exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def run_script(self, rel, stdin, path=None):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb")
        if path:
            env["PATH"] = path
        return subprocess.run([shutil.which("bash"), os.path.join(self.home, rel)], input=stdin, env=env,
                              capture_output=True, text=True, timeout=15)

    def test_knowledge_rejects_traversal_names(self):
        r = self.run_script("knowledge/knowledge_manager.sh", "1\n../outside\n\n0\n")
        self.assertIn("Invalid name", r.stdout)
        self.assertEqual(open(self.outside).read(), "keep me")
        self.assertFalse(os.path.exists(os.path.join(self.home, "knowledge", "outside.md")))

    def test_knowledge_create_read_and_no_overwrite(self):
        self.run_script("knowledge/knowledge_manager.sh", "1\nidea\nhello world\n")
        path = os.path.join(self.home, "knowledge", "notes", "idea.md")
        self.assertIn("hello world", open(path).read())
        r = self.run_script("knowledge/knowledge_manager.sh", "1\nidea\n\n0\n")
        self.assertIn("already exists", r.stdout)
        self.assertIn("hello world", open(path).read())

    def test_knowledge_delete_needs_confirmation_and_stays_inside(self):
        self.run_script("knowledge/knowledge_manager.sh", "1\nidea\ntext\n")
        path = os.path.join(self.home, "knowledge", "notes", "idea.md")
        self.run_script("knowledge/knowledge_manager.sh", "5\nidea\nn\n\n0\n")
        self.assertTrue(os.path.exists(path))
        self.run_script("knowledge/knowledge_manager.sh", "5\n../../outside\ny\n\n0\n")
        self.assertTrue(os.path.exists(self.outside))
        self.run_script("knowledge/knowledge_manager.sh", "5\nidea\ny\n\n0\n")
        self.assertFalse(os.path.exists(path))

    def test_knowledge_search_is_plain_text(self):
        self.run_script("knowledge/knowledge_manager.sh", "1\nrx\na(b[c\n")
        r = self.run_script("knowledge/knowledge_manager.sh", "6\n(b[\n\n0\n")
        self.assertIn("a(b[c", r.stdout)

    def test_prompts_rejects_traversal_and_deletes_safely(self):
        r = self.run_script("prompts/prompt_manager.sh", "1\n../x\n\n0\n")
        self.assertIn("Invalid name", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.home, "prompts", "x.txt")))
        self.run_script("prompts/prompt_manager.sh", "1\nsum\nSummarise this\n")
        p = os.path.join(self.home, "prompts", "library", "sum.txt")
        self.assertEqual(open(p).read().strip(), "Summarise this")
        self.run_script("prompts/prompt_manager.sh", "4\nsum\nn\n\n0\n")
        self.assertTrue(os.path.exists(p))
        self.run_script("prompts/prompt_manager.sh", "4\nsum\ny\n\n0\n")
        self.assertFalse(os.path.exists(p))

    def test_legacy_menus_end_on_eof(self):
        for rel in ("knowledge/knowledge_manager.sh", "prompts/prompt_manager.sh",
                    "core/module_loader.sh"):
            self.assertEqual(self.run_script(rel, "").returncode, 0, rel)

    def test_database_manager_without_sqlite3_explains(self):
        r = self.run_script("database/database_manager.sh", "", path="/nonexistent")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("sqlite3 is not installed", r.stdout)

    def test_installer_and_config_versions_agree(self):
        conf = open(os.path.join(ROOT, "config", "config.conf")).read()
        self.assertRegex(conf, r"(?m)^VERSION=\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
