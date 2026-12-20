"""Guard against README drift: every dotted class path in the README must map to a real file.

Torch is not needed: we only check that `a.b.c.ClassName` resolves to `a/b/c.py` (or a package)
and that the class is defined there.
"""
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
PATH_RE = re.compile(r'\b((?:src|models)\.[A-Za-z_][\w.]*?)\.([A-Z]\w+)\b')


def _module_file(dotted):
    rel = dotted.replace('.', os.sep)
    for cand in (rel + '.py', os.path.join(rel, '__init__.py')):
        full = os.path.join(ROOT, cand)
        if os.path.isfile(full):
            return full
    return None


class ReadmePathTests(unittest.TestCase):
    def test_readme_class_paths_resolve(self):
        with open(os.path.join(ROOT, 'README.md'), encoding='utf-8') as fh:
            text = fh.read()
        refs = set(PATH_RE.findall(text))
        self.assertTrue(refs, 'expected dotted class paths in README')
        for module, cls in refs:
            # README uses `src.models...` (run from repo root) and `models...` (run from src/)
            if module.startswith('src.'):
                module_path = module[len('src.'):]
                fpath = _module_file(os.path.join('src', module_path))
            else:
                fpath = _module_file(os.path.join('src', module))
            with self.subTest(path=f'{module}.{cls}'):
                self.assertIsNotNone(fpath, f'module for {module}.{cls} not found')
                with open(fpath, encoding='utf-8') as fh:
                    self.assertIsNotNone(re.search(rf'^class {cls}\b', fh.read(), re.M))


if __name__ == '__main__':
    unittest.main()


class ReadmeCommandTests(unittest.TestCase):
    def test_commands_use_portable_paths(self):
        """README commands must use forward slashes so they run on Windows, macOS and Linux."""
        with open(os.path.join(ROOT, 'README.md'), encoding='utf-8') as fh:
            text = fh.read()
        self.assertNotIn('.\\', text, 'found a Windows-only backslash path in README')
        self.assertNotIn('\\lightning_logs', text)
