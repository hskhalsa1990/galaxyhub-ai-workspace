import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
import pandas as pd
from utils.report import (build_report, classification_metrics, regression_metrics,
                          group_breakdown)


def clf_frame(n=600, seed=0):
    rng = np.random.default_rng(seed)
    y = (rng.random(n) < 0.4).astype(int)
    p = np.clip(0.5 + (y - 0.5) * 0.5 + rng.normal(0, 0.2, n), 0.01, 0.99)
    return pd.DataFrame({'active': y, 'prob_active': p, 'valid': True,
                         'e3_ligase': rng.choice(['CRBN', 'VHL'], n),
                         'cell_type': rng.choice(['A', 'B', 'C'], n),
                         'epistemic': rng.random(n)})


class ReportTests(unittest.TestCase):
    def test_perfect_classifier(self):
        y = np.array([0, 0, 1, 1] * 10)
        m = classification_metrics(y, y.astype(float) * 0.9 + 0.05, n_boot=50)
        self.assertEqual(m['auroc'], 1.0)
        self.assertEqual(m['accuracy'], 1.0)
        self.assertEqual(m['mcc'], 1.0)

    def test_single_class_has_no_auroc(self):
        m = classification_metrics(np.ones(10, int), np.full(10, .7), n_boot=20)
        self.assertIsNone(m['auroc'])

    def test_regression_metrics_known_values(self):
        y = np.linspace(0, 10, 50)
        m = regression_metrics(y, y + 1.0, n_boot=50)
        self.assertAlmostEqual(m['mae'], 1.0)
        self.assertAlmostEqual(m['rmse'], 1.0)
        self.assertAlmostEqual(m['pearson'], 1.0)

    def test_regression_ignores_nan_labels(self):
        y = np.array([1., 2., np.nan, 4., 5.]); p = np.array([1., 2., 3., 4., 5.])
        self.assertEqual(regression_metrics(y, p, n_boot=20)['n'], 4)

    def test_group_breakdown_skips_small_groups(self):
        df = clf_frame()
        bd = group_breakdown(df.head(100), 'e3_ligase', 'active', 'prob_active', min_n=20)
        self.assertTrue((bd.n >= 20).all())

    def test_classification_report_files(self):
        with tempfile.TemporaryDirectory() as d:
            m = build_report(clf_frame(), d, n_boot=50, notes=['<b>x</b>'])
            with open(os.path.join(d, 'report.html'), encoding='utf-8') as fh:
                html = fh.read()
            self.assertIn('data:image/png;base64', html)
            self.assertIn('Risk-coverage', html)
            self.assertIn('&lt;b&gt;x', html)            # notes are escaped
            self.assertGreater(m['classification']['auroc'], 0.8)
            with open(os.path.join(d, 'metrics.json'), encoding='utf-8') as fh:
                self.assertIn('groups', json.load(fh))

    def test_invalid_rows_excluded(self):
        df = clf_frame(); df.loc[:99, 'valid'] = False; df.loc[:99, 'prob_active'] = np.nan
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(build_report(df, d, n_boot=20)['classification']['n'], 500)

    def test_regression_report(self):
        rng = np.random.default_rng(1)
        y = rng.normal(7, 1, 200)
        df = pd.DataFrame({'pDC50': y, 'pDC50_pred': y + rng.normal(0, .3, 200),
                           'Dmax': rng.random(200), 'valid': True})
        df['Dmax_pred'] = df.Dmax * .9
        with tempfile.TemporaryDirectory() as d:
            m = build_report(df, d, task='predict_pDC50_and_Dmax', n_boot=30)
            self.assertIn('pDC50', m); self.assertIn('Dmax', m)
            self.assertTrue(os.path.exists(os.path.join(d, 'report.html')))

    def test_no_labels_raises(self):
        df = pd.DataFrame({'active': [np.nan] * 5, 'prob_active': [.5] * 5, 'valid': True})
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            build_report(df, d)


if __name__ == '__main__':
    unittest.main()
