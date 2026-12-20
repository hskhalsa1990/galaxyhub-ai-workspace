import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
import pandas as pd
from utils.explain import bits_to_atom_scores
from utils.serving_utils import items_to_frame, frame_to_records


class AtomMappingTests(unittest.TestCase):
    env = staticmethod(lambda c, r: [c] if r == 0 else [c - 1, c, c + 1])

    def test_score_is_conserved(self):
        bit_scores = {10: 1.0, 20: -0.5, 30: 0.25}
        info = {10: ((2, 0),), 20: ((3, 1),), 30: ((0, 0), (5, 1))}
        atoms = bits_to_atom_scores(bit_scores, info, self.env, 8)
        self.assertAlmostEqual(atoms.sum(), sum(bit_scores.values()))

    def test_single_atom_environment_gets_everything(self):
        atoms = bits_to_atom_scores({1: 2.0}, {1: ((4, 0),)}, self.env, 6)
        self.assertEqual(atoms[4], 2.0); self.assertEqual(atoms.sum(), 2.0)

    def test_radius_spreads_evenly(self):
        atoms = bits_to_atom_scores({1: 3.0}, {1: ((4, 1),)}, self.env, 8)
        np.testing.assert_allclose(atoms[[3, 4, 5]], 1.0)

    def test_collision_splits_between_occurrences(self):
        atoms = bits_to_atom_scores({1: 2.0}, {1: ((0, 0), (7, 0))}, self.env, 8)
        self.assertEqual(atoms[0], 1.0); self.assertEqual(atoms[7], 1.0)

    def test_bits_without_info_ignored(self):
        self.assertEqual(bits_to_atom_scores({99: 5.0}, {}, self.env, 4).sum(), 0)


class ServingUtilTests(unittest.TestCase):
    def test_items_to_frame_renames_columns(self):
        df = items_to_frame([{'smiles': 'CCO', 'poi_seq': 'MKT', 'e3_ligase': 'CRBN', 'cell_type': 'X'}])
        self.assertEqual(list(df.columns), ['Smiles', 'poi_seq', 'e3_ligase', 'cell_type'])

    def test_all_missing_optional_columns_dropped(self):
        df = items_to_frame([{'smiles': 'CCO'}, {'smiles': 'CCN'}])
        self.assertEqual(list(df.columns), ['Smiles'])

    def test_limits_and_validation(self):
        with self.assertRaises(ValueError): items_to_frame([])
        with self.assertRaises(ValueError): items_to_frame([{'smiles': ' '}])
        with self.assertRaises(ValueError): items_to_frame([{'smiles': 'C'}] * 3, max_items=2)

    def test_records_are_json_safe(self):
        import json
        df = pd.DataFrame({'p': [0.5, np.nan, np.inf], 'ok': np.array([True, False, True]),
                           'n': np.array([1, 2, 3]), 's': ['a', None, 'c']})
        recs = frame_to_records(df, ids=['x', 'y', None])
        json.dumps(recs, allow_nan=False)                     # must not raise
        self.assertIsNone(recs[1]['p']); self.assertIsNone(recs[2]['p'])
        self.assertIsNone(recs[1]['s']); self.assertEqual(recs[0]['id'], 'x')


if __name__ == '__main__':
    unittest.main()
