"""Guards for the stack upgrade (see UPGRADE.md).

These run without torch/Lightning installed: they check the things the upgrade can
silently break, namely the pinned requirement files and the places that depend on
the feature width of `from_smiles` and on the dropout layout used by MC-dropout.
"""
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')


def _read(name):
    with open(os.path.join(ROOT, name), encoding='utf-8') as fh:
        return fh.read()


class UpgradePinTests(unittest.TestCase):
    def test_extra_requirements_are_not_unpinned_for_lightning(self):
        # Lightning is not in environment.yml; the upgraded env must pin it explicitly.
        text = _read('requirements-extra.txt')
        self.assertIn('lightning', text.lower(),
                      'add an explicit lightning==<version> pin to requirements-extra.txt')

    def test_default_num_node_features_documented_as_from_smiles_width(self):
        # num_node_features=9 matches PyG's from_smiles default; if it changes
        # upstream, the GNN input layer silently mis-sizes. Keep the default visible.
        text = _read(os.path.join('src', 'models', 'smiles_encoder', 'gnn', 'torch_geom_architectures.py'))
        self.assertRegex(text, r'num_node_features:\s*int\s*=\s*9')


class MCDropoutLayoutTests(unittest.TestCase):
    def test_uncertainty_skips_output_dropout(self):
        # The output-dropout exclusion in uncertainty.py is what MC-dropout relies on.
        text = _read(os.path.join('src', 'models', 'uncertainty.py'))
        self.assertIn('head[-1]', text)
        self.assertIn('_output_dropouts', text)


if __name__ == '__main__':
    unittest.main()
