"""Guard: Lightning must be imported only through src/utils/lightning_compat.py."""
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
DIRECT = re.compile(r'^\s*(import pytorch_lightning|from pytorch_lightning[ .]|from lightning[ .])', re.M)


class LightningImportTests(unittest.TestCase):
    def test_no_direct_lightning_imports_outside_shim(self):
        offenders = []
        for base in ('src', '.'):
            for dirpath, dirnames, files in os.walk(os.path.join(ROOT, base)):
                dirnames[:] = [d for d in dirnames if d not in ('__pycache__', 'notebooks', 'tests')]
                if base == '.' and dirpath != os.path.normpath(os.path.join(ROOT)):
                    continue
                for f in files:
                    if not f.endswith('.py') or f == 'lightning_compat.py':
                        continue
                    path = os.path.join(dirpath, f)
                    with open(path, encoding='utf-8') as fh:
                        if DIRECT.search(fh.read()):
                            offenders.append(os.path.relpath(path, ROOT))
        self.assertEqual(offenders, [], f'direct Lightning imports found: {offenders}')


if __name__ == '__main__':
    unittest.main()
