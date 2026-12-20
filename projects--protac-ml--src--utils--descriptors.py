"""RDKit molecular descriptors as model inputs (numpy core; RDKit only for computing).

Workflow:
  1. `compute_descriptors` evaluates every RDKit 2D descriptor for each unique SMILES
     (invalid SMILES give an all-NaN row instead of crashing the batch).
  2. `fit_robust_scaler` learns median and IQR from the TRAINING split only.
  3. `transform` imputes NaN/inf with the training median, scales, and clips to +/-`clip`.

The scaler is fit on training rows only, so validation and test molecules cannot
influence the feature transform (no leakage).
"""
from __future__ import annotations
from typing import Callable, Dict, Iterable, List, Optional, Sequence

import numpy as np

DEFAULT_CLIP = 10.0


def _rdkit_calculator():
    """Return (names, function smiles -> list of floats). Imports RDKit lazily."""
    from rdkit import Chem
    from rdkit.Chem import Descriptors

    names = [n for n, _ in Descriptors._descList]

    def calc(smiles: str) -> List[float]:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return [np.nan] * len(names)
        out = []
        for _, fn in Descriptors._descList:
            try:
                out.append(float(fn(mol)))
            except Exception:  # some descriptors fail on unusual molecules
                out.append(np.nan)
        return out

    return names, calc


def compute_descriptors(smiles: Sequence[str],
                        calculator: Optional[Callable[[str], List[float]]] = None,
                        n_features: Optional[int] = None) -> Dict[str, np.ndarray]:
    """Return {smiles: float32 descriptor vector} for each unique SMILES.

    `calculator` maps one SMILES to a list of values. Pass a custom one for tests;
    by default RDKit's full descriptor list is used. Returns NaN rows for invalid input.
    """
    if calculator is None:
        names, calculator = _rdkit_calculator()
        n_features = len(names)
    if n_features is None:
        raise ValueError('n_features is required when a custom calculator is given.')
    out: Dict[str, np.ndarray] = {}
    for s in dict.fromkeys(str(x) for x in smiles):  # unique, order-preserving
        vals = calculator(s)
        if len(vals) != n_features:
            raise ValueError(f'calculator returned {len(vals)} values, expected {n_features}')
        out[s] = np.asarray(vals, dtype=np.float32)
    return out


def matrix_for(smiles: Iterable[str], cache: Dict[str, np.ndarray], n_features: int) -> np.ndarray:
    """Align cached vectors to a row order, one row per input SMILES."""
    rows = [cache.get(str(s), np.full(n_features, np.nan, dtype=np.float32)) for s in smiles]
    return np.stack(rows).astype(np.float32) if rows else np.zeros((0, n_features), np.float32)


def fit_robust_scaler(train_X: np.ndarray) -> Dict[str, np.ndarray]:
    """Median and IQR per column, from training rows only (NaN/inf ignored)."""
    X = np.asarray(train_X, dtype=np.float64)
    X = np.where(np.isfinite(X), X, np.nan)
    median = np.nanmedian(X, axis=0) if X.size else np.zeros(X.shape[1])
    q75, q25 = np.nanpercentile(X, [75, 25], axis=0) if X.size else (np.zeros(X.shape[1]),) * 2
    scale = q75 - q25
    median = np.where(np.isfinite(median), median, 0.0)
    scale = np.where(np.isfinite(scale) & (scale > 0), scale, 1.0)  # constant columns: no scaling
    return {'median': median, 'scale': scale}


def transform(X: np.ndarray, scaler: Dict[str, np.ndarray], clip: float = DEFAULT_CLIP) -> np.ndarray:
    """Impute with training medians, scale, and clip. Returns float32 with no NaN/inf."""
    X = np.asarray(X, dtype=np.float64)
    X = np.where(np.isfinite(X), X, scaler['median'])
    Z = (X - scaler['median']) / scaler['scale']
    return np.clip(Z, -clip, clip).astype(np.float32)
