"""Pure-pandas helpers for the HTTP API (no torch / FastAPI needed)."""
from __future__ import annotations
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

_FIELDS = {'smiles': 'Smiles', 'poi_seq': 'poi_seq',
           'e3_ligase': 'e3_ligase', 'cell_type': 'cell_type'}


def items_to_frame(items: List[Dict[str, Any]], max_items: Optional[int] = None) -> pd.DataFrame:
    """Request items (lower-case API field names) -> frame with model column names.
    Raises ValueError on an empty or oversized batch."""
    if not items:
        raise ValueError('`items` must contain at least one molecule.')
    if max_items is not None and len(items) > max_items:
        raise ValueError(f'Batch of {len(items)} exceeds the limit of {max_items} items.')
    rows = []
    for it in items:
        if not str(it.get('smiles') or '').strip():
            raise ValueError('Every item needs a non-empty `smiles`.')
        rows.append({col: it.get(key) for key, col in _FIELDS.items()})
    df = pd.DataFrame(rows)
    # Keep optional columns only if used, so the model's own "missing column"
    # check produces a clear message instead of failing on all-None columns
    for col in ('poi_seq', 'e3_ligase', 'cell_type'):
        if df[col].isna().all():
            df = df.drop(columns=col)
    return df


def frame_to_records(df: pd.DataFrame, ids: Optional[List[Any]] = None) -> List[Dict[str, Any]]:
    """DataFrame -> JSON-safe records (NaN/inf -> null, numpy -> python)."""
    out = df.copy()
    if ids is not None:
        out.insert(0, 'id', ids)
    records = []
    for row in out.to_dict(orient='records'):
        clean = {}
        for k, v in row.items():
            if isinstance(v, (np.bool_,)):
                v = bool(v)
            elif isinstance(v, (np.integer,)):
                v = int(v)
            elif isinstance(v, (float, np.floating)):
                v = None if not np.isfinite(v) else float(v)
            elif v is pd.NA or (not isinstance(v, str) and pd.isna(v)):
                v = None
            clean[k] = v
        records.append(clean)
    return records
