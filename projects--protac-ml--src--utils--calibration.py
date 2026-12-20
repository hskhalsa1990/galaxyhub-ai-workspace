"""Calibration and uncertainty utilities (NumPy/SciPy only, no torch needed)."""
from __future__ import annotations
from typing import Dict, Tuple

import numpy as np
from scipy.optimize import minimize_scalar

_EPS = 1e-12


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -500, 500)))


def nll(probs: np.ndarray, labels: np.ndarray) -> float:
    p = np.clip(probs, _EPS, 1 - _EPS)
    return float(-np.mean(labels * np.log(p) + (1 - labels) * np.log(1 - p)))


def brier(probs: np.ndarray, labels: np.ndarray) -> float:
    return float(np.mean((probs - labels) ** 2))


def reliability_bins(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10
                     ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (mean confidence, empirical accuracy/positive rate, count) per bin."""
    edges = np.linspace(0, 1, n_bins + 1)
    idx = np.clip(np.digitize(probs, edges[1:-1]), 0, n_bins - 1)
    conf, acc, cnt = (np.zeros(n_bins) for _ in range(3))
    for b in range(n_bins):
        m = idx == b
        cnt[b] = m.sum()
        if cnt[b]:
            conf[b], acc[b] = probs[m].mean(), labels[m].mean()
    return conf, acc, cnt


def expected_calibration_error(probs: np.ndarray, labels: np.ndarray,
                               n_bins: int = 10) -> float:
    """Binary ECE on the positive-class probability."""
    conf, acc, cnt = reliability_bins(probs, labels, n_bins)
    return float(np.sum(cnt / max(cnt.sum(), 1) * np.abs(conf - acc)))


def fit_temperature(logits: np.ndarray, labels: np.ndarray,
                    bounds: Tuple[float, float] = (0.05, 20.0)) -> float:
    """Fit a scalar temperature T minimising NLL of sigmoid(logits / T).

    Fit this on a held-out *validation* set, never on training data or on the
    test set you report on. T > 1 softens over-confident models.
    """
    logits = np.asarray(logits, dtype=np.float64).ravel()
    labels = np.asarray(labels, dtype=np.float64).ravel()
    if len(np.unique(labels)) < 2:
        raise ValueError('Need both classes in the calibration set.')
    res = minimize_scalar(lambda t: nll(sigmoid(logits / t), labels),
                          bounds=bounds, method='bounded')
    return float(res.x)


def apply_temperature(logits: np.ndarray, temperature: float) -> np.ndarray:
    return sigmoid(np.asarray(logits, dtype=np.float64) / temperature)


def calibration_summary(probs: np.ndarray, labels: np.ndarray,
                        n_bins: int = 10) -> Dict[str, float]:
    return {'nll': nll(probs, labels), 'brier': brier(probs, labels),
            'ece': expected_calibration_error(probs, labels, n_bins)}


def _binary_entropy(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, _EPS, 1 - _EPS)
    return -(p * np.log(p) + (1 - p) * np.log(1 - p))


def summarize_samples(sample_probs: np.ndarray) -> Dict[str, np.ndarray]:
    """Summarise stochastic predictions of shape (n_samples, n_items).

    Works for MC-dropout passes or deep-ensemble members.
        mean: predictive probability.
        std: spread across samples.
        entropy: total predictive uncertainty.
        epistemic: mutual information = entropy of the mean minus mean entropy
            (model uncertainty; goes to 0 when all samples agree).
        aleatoric: mean of per-sample entropies (irreducible noise).
    """
    sample_probs = np.asarray(sample_probs, dtype=np.float64)
    mean = sample_probs.mean(axis=0)
    total = _binary_entropy(mean)
    aleatoric = _binary_entropy(sample_probs).mean(axis=0)
    return {'mean': mean, 'std': sample_probs.std(axis=0), 'entropy': total,
            'epistemic': np.maximum(total - aleatoric, 0.0), 'aleatoric': aleatoric}
