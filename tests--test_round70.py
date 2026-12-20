import os
import shutil
import subprocess
import sys
import unittest

from tests.helpers import ROOT, make_home

DASH = os.path.join(ROOT, "dashboard", "ai_dashboard_v3.py")


class Round70Tests(unittest.TestCase):
    def setUp(self):
        self.home = make_home()
        os.makedirs(os.path.join(self.home, "dashboard"), exist_ok=True)
        # a stand-in module that records that it ran
        mod = os.path.join(self.home, "modules", "settings.sh")
        with open(mod, "w") as fh:
            fh.write('#!/bin/bash\necho "SETTINGS MODULE RAN in $GALAXYHUB_HOME"\n')

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def run_dash(self, stdin):
        env = dict(os.environ, GALAXYHUB_HOME=self.home, HOME=self.home, TERM="dumb")
        return subprocess.run([sys.executable, DASH], input=stdin, env=env,
                              capture_output=True, text=True, timeout=20)

    def test_menu_runs_real_module(self):
        r = self.run_dash("6\n0\n")
        self.assertIn("SETTINGS MODULE RAN in " + self.home, r.stdout)
        self.assertEqual(r.returncode, 0)

    def test_missing_module_is_explained(self):
        os.remove(os.path.join(self.home, "modules", "model_manager.sh"))
        r = self.run_dash("5\n\n0\n")
        self.assertIn("Module 'model_manager' not found", r.stdout)

    def test_exits_on_end_of_input_without_traceback(self):
        r = self.run_dash("")
        self.assertEqual(r.returncode, 0)
        self.assertNotIn("Traceback", r.stderr)

    def test_invalid_choice_and_sample_prompts(self):
        r = self.run_dash("9\n\n7\n2\n\n0\n0\n")
        self.assertIn("Invalid Option", r.stdout)
        self.assertIn("cyber-samurai", r.stdout)
        self.assertEqual(r.returncode, 0)

    def test_start_dashboard_script_parses_and_uses_home(self):
        text = open(os.path.join(ROOT, "start_dashboard.sh")).read()
        self.assertIn("GALAXYHUB_HOME", text)
        self.assertNotIn("~/storage", text)
        for rel in ("start_dashboard.sh", "scripts/start.sh", "scripts/start_dashboard.sh"):
            self.assertEqual(subprocess.run(["bash", "-n", os.path.join(ROOT, rel)]).returncode, 0)


if __name__ == "__main__":
    unittest.main()
