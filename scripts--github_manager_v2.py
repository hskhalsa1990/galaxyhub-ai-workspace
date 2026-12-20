#!/usr/bin/env python3
"""Old name kept for compatibility; runs github_manager.py next to it."""
import os
import runpy

runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "github_manager.py"),
               run_name="__main__")
