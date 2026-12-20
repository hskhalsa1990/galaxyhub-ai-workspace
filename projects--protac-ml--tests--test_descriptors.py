import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
from utils.descriptors import (compute_descriptors, fit_robust_scaler, matrix_for, transform)


def fake_calc(smiles):
    if smiles == 'BAD':
        return [np.nan, np.nan]
    n = len(smiles)
    return [float(n), float(n * 2)]


class DescriptorTests(unittest.TestCase):
    def test_compute_unique_and_invalid_rows(self):
        cache = compute_descriptors(['CC', 'CCC', 'CC', 'BAD'], calculator=fake_calc, n_features=2)
        self.assertEqual(set(cache), {'CC', 'CCC', 'BAD'})
        self.assertTrue(np.isnan(cache['BAD']).all())

    def test_wrong_width_is_rejected(self):
        with self.assertRaises(ValueError):
            compute_descriptors(['CC'], calculator=lambda s: [1.0], n_features=2)

    def test_custom_calculator_needs_width(self):
        with self.assertRaises(ValueError):
            compute_descriptors(['CC'], calculator=fake_calc)

    def test_matrix_alignment_and_missing(self):
        cache = compute_descriptors(['CC', 'CCC'], calculator=fake_calc, n_features=2)
        X = matrix_for(['CCC', 'UNSEEN', 'CC'], cache, 2)
        np.testing.assert_array_equal(X[0], [3, 6])
        self.assertTrue(np.isnan(X[1]).all())
        np.testing.assert_array_equal(X[2], [2, 4])

    def test_scaler_uses_training_statistics_only(self):
        train = np.array([[1.0], [2.0], [3.0], [4.0], [5.0]])
        sc = fit_robust_scaler(train)
        self.assertAlmostEqual(sc['median'][0], 3.0)
        # a huge test value must not change the scaler, only the output
        test_out = transform(np.array([[1000.0]]), sc, clip=10.0)
        self.assertEqual(test_out[0, 0], np.float32(10.0))
        self.assertEqual(sc['median'][0], 3.0)

    def test_transform_imputes_and_has_no_nonfinite(self):
        train = np.array([[1.0, 5.0], [3.0, 5.0], [5.0, 5.0]])
        sc = fit_robust_scaler(train)
        Z = transform(np.array([[np.nan, np.inf], [3.0, 5.0]]), sc)
        self.assertTrue(np.isfinite(Z).all())
        self.assertAlmostEqual(float(Z[0, 0]), 0.0)   # imputed with median 3 -> 0
        self.assertAlmostEqual(float(Z[1, 0]), 0.0)

    def test_constant_column_is_not_scaled_to_inf(self):
        sc = fit_robust_scaler(np.array([[2.0], [2.0], [2.0]]))
        self.assertEqual(float(sc['scale'][0]), 1.0)

    def test_empty_training_matrix_does_not_crash(self):
        sc = fit_robust_scaler(np.zeros((0, 3)))
        self.assertEqual(sc['median'].shape, (3,))


if __name__ == '__main__':
    unittest.main()
