import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
import pandas as pd
from data.splits import (assign_groups, group_kfold, group_train_val_test_split,
                         upsample_minority, leakage_report)


def make_df(n_poi=40, per_poi=15, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for g in range(n_poi):
        for i in range(per_poi):
            rows.append({'poi_gene_id': f'G{g}', 'Smiles_nostereo': f'C{g}.{i % 6}',
                         'poi_seq': f'SEQ{g}', 'e3_ligase': ['CRBN', 'VHL'][i % 2],
                         'active': int(rng.random() < 0.3)})
    return pd.DataFrame(rows)


class SplitTests(unittest.TestCase):
    def test_poi_split_has_no_shared_targets(self):
        tr, va, te = group_train_val_test_split(make_df(), strategy='poi')
        for a, b in [(tr, va), (tr, te), (va, te)]:
            self.assertEqual(set(a.poi_gene_id) & set(b.poi_gene_id), set())
        self.assertEqual(len(tr) + len(va) + len(te), 40 * 15)

    def test_fractions_and_balance_roughly_hold(self):
        df = make_df()
        tr, va, te = group_train_val_test_split(df, 0.1, 0.2, 'poi')
        self.assertAlmostEqual(len(te) / len(df), 0.2, delta=0.08)
        self.assertAlmostEqual(len(va) / len(df), 0.1, delta=0.08)
        self.assertAlmostEqual(te.active.mean(), df.active.mean(), delta=0.12)

    def test_smiles_strategy_keeps_molecule_together(self):
        tr, va, te = group_train_val_test_split(make_df(), strategy='smiles')
        self.assertEqual(set(tr.Smiles_nostereo) & set(te.Smiles_nostereo), set())

    def test_kfold_groups_disjoint_and_cover_all(self):
        df = make_df()
        seen = []
        for tr, va in group_kfold(df, 5, 'poi'):
            self.assertEqual(set(df.poi_gene_id.iloc[tr]) & set(df.poi_gene_id.iloc[va]), set())
            seen.extend(va.tolist())
        self.assertEqual(sorted(seen), list(range(len(df))))

    def test_deterministic_for_seed(self):
        df = make_df()
        a = group_train_val_test_split(df, seed=1)[2].index.tolist()
        b = group_train_val_test_split(df, seed=1)[2].index.tolist()
        self.assertEqual(a, b)

    def test_upsample_balances_train_only(self):
        tr, va, te = group_train_val_test_split(make_df(), strategy='poi')
        up = upsample_minority(tr)
        self.assertEqual(up.active.value_counts().nunique(), 1)
        rep = leakage_report({'train': up, 'val': va, 'test': te}, ['poi_gene_id'])
        self.assertTrue((rep.n_shared == 0).all())

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            assign_groups(make_df(), 'nope')
        with self.assertRaises(ValueError):
            group_train_val_test_split(make_df(n_poi=2), strategy='poi')


if __name__ == '__main__':
    unittest.main()
