import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
from utils.fingerprint_checks import precomputed_fingerprint


class FingerprintCheckTests(unittest.TestCase):
    def setUp(self):
        self.state = {'use_morgan_fp': True, 'morgan_fp': np.ones((2, 4)),
                      'use_maccs_fp': False, 'maccs_fp': None,
                      'use_path_fp': False, 'path_fp': None}

    def test_returns_enabled_fingerprint(self):
        np.testing.assert_array_equal(precomputed_fingerprint(self.state, 'morgan_fp'), np.ones((2, 4)))

    def test_disabled_fingerprint_raises_instead_of_none(self):
        with self.assertRaisesRegex(ValueError, 'was not computed'):
            precomputed_fingerprint(self.state, 'maccs_fp')

    def test_unknown_type_raises(self):
        with self.assertRaisesRegex(ValueError, 'not recognized'):
            precomputed_fingerprint(self.state, 'ecfp')

    def test_enabled_but_missing_values_raises(self):
        self.state['use_path_fp'] = True
        with self.assertRaisesRegex(ValueError, 'no precomputed values'):
            precomputed_fingerprint(self.state, 'path_fp')


if __name__ == '__main__':
    unittest.main()
