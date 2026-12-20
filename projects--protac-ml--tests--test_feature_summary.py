import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
import pandas as pd
from feature_summary import summarise, summarise_split


def frame(n=20, active_rate=0.3, seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({
        'Smiles_nostereo': [f'M{i % 5}' for i in range(n)],
        'poi_gene_id': [f'G{i % 4}' for i in range(n)],
        'poi_seq': ['MKT'] * n,
        'e3_ligase': ['CRBN'] * n,
        'cell_type': ['HEK293'] * n,
        'active': (rng.random(n) < active_rate).astype(int),
    })


class FeatureSummaryTests(unittest.TestCase):
    def test_counts_unique_entities(self):
        s = summarise_split(frame(), 'train')
        self.assertEqual(s['rows'], 20)
        self.assertEqual(s['unique_targets'], 4)
        self.assertEqual(s['unique_molecules'], 5)
        self.assertEqual(s['unique_e3_ligases'], 1)

    def test_active_fraction(self):
        df = frame()
        self.assertAlmostEqual(summarise_split(df, 'x')['active_fraction'], df.active.mean(), places=4)

    def test_coverage_reports_missing_values(self):
        df = frame()
        df['poi_seq'] = None
        s = summarise_split(df, 'x')
        self.assertEqual(s['column_coverage']['poi_seq'], 0.0)

    def test_warns_on_empty_and_imbalanced_splits(self):
        out = summarise({'train': frame(), 'val': frame(active_rate=0.0), 'test': frame().iloc[:0]})
        text = ' '.join(out['warnings'])
        self.assertIn('test: empty split', text)
        self.assertIn('val: severe class imbalance', text)

    def test_no_warnings_on_healthy_data(self):
        out = summarise({'train': frame(n=200, active_rate=0.4)})
        self.assertEqual(out['warnings'], [])

    def test_missing_optional_columns_do_not_crash(self):
        out = summarise({'train': pd.DataFrame({'active': [0, 1]})})
        self.assertEqual(out['splits'][0]['unique_targets'], None)


if __name__ == '__main__':
    unittest.main()
