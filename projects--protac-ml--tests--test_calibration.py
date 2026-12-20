import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
from utils.calibration import (sigmoid, fit_temperature, apply_temperature, nll,
                               expected_calibration_error, summarize_samples)


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        true_logit = rng.normal(0, 1.5, 6000)
        self.labels = (rng.random(6000) < sigmoid(true_logit)).astype(float)
        self.overconfident = true_logit * 3.0  # model logits 3x too sharp

    def test_temperature_recovers_scale(self):
        T = fit_temperature(self.overconfident, self.labels)
        self.assertAlmostEqual(T, 3.0, delta=0.4)

    def test_calibration_improves_nll_and_ece(self):
        T = fit_temperature(self.overconfident, self.labels)
        raw, cal = sigmoid(self.overconfident), apply_temperature(self.overconfident, T)
        self.assertLess(nll(cal, self.labels), nll(raw, self.labels))
        self.assertLess(expected_calibration_error(cal, self.labels),
                        expected_calibration_error(raw, self.labels))

    def test_single_class_rejected(self):
        with self.assertRaises(ValueError):
            fit_temperature(np.zeros(5), np.ones(5))

    def test_summary_agreeing_samples_have_zero_epistemic(self):
        s = summarize_samples(np.tile([[0.9, 0.5]], (10, 1)))
        np.testing.assert_allclose(s['epistemic'], 0, atol=1e-9)
        np.testing.assert_allclose(s['std'], 0, atol=1e-9)

    def test_summary_disagreeing_samples_have_high_epistemic(self):
        s = summarize_samples(np.array([[0.99], [0.01]] * 5))
        self.assertGreater(s['epistemic'][0], 0.5)
        self.assertAlmostEqual(s['mean'][0], 0.5)
        # same mean, but members agree on 0.5 -> purely aleatoric
        t = summarize_samples(np.full((10, 1), 0.5))
        self.assertAlmostEqual(t['epistemic'][0], 0, places=9)
        self.assertGreater(t['aleatoric'][0], 0.6)


if __name__ == '__main__':
    unittest.main()
