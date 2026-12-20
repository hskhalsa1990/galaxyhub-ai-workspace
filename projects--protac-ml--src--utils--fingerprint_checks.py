"""Validation for precomputed fingerprints (numpy only, no RDKit or torch needed)."""
from __future__ import annotations
from typing import Any, Mapping

FP_TYPES = ('morgan_fp', 'maccs_fp', 'path_fp')
_FLAG_FOR = {'morgan_fp': 'use_morgan_fp', 'maccs_fp': 'use_maccs_fp', 'path_fp': 'use_path_fp'}


def precomputed_fingerprint(state: Mapping[str, Any], fp_type: str) -> Any:
    """Return the precomputed fingerprint array for `fp_type`, or fail clearly.

    `state` is the dataset's attribute dict (e.g. `vars(dataset)`). Raises ValueError for
    an unknown type, and for a type that was not enabled when the dataset was built,
    instead of silently returning None.
    """
    if fp_type not in FP_TYPES:
        raise ValueError(f'Fingerprint type "{fp_type}" not recognized. '
                         f'Available: {" | ".join(repr(t) for t in FP_TYPES)}')
    flag = _FLAG_FOR[fp_type]
    if not state.get(flag, False):
        raise ValueError(f'"{fp_type}" was not computed: build the dataset with {flag}=True '
                         f'(and precompute_fingerprints=True) to use it.')
    value = state.get(fp_type)
    if value is None:
        raise ValueError(f'"{fp_type}" is enabled but no precomputed values are stored.')
    return value
