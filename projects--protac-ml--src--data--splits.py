"""Group-aware dataset splitting to prevent train/test leakage.

PROTAC datasets contain many near-duplicate rows: the same PROTAC measured in
several cell types, the same target (POI) hit by dozens of analogues, and
minority-class upsampling that copies rows. A random row-wise split therefore
leaks information from train into val/test and inflates metrics.

This module splits by *group* instead, so that every member of a group lands in
exactly one partition.
"""
from __future__ import annotations
from typing import Dict, Iterator, List, Literal, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

GroupStrategy = Literal['poi', 'smiles', 'scaffold', 'poi_e3']


def _murcko_scaffold(smiles: str) -> str:
    """Return the Bemis-Murcko scaffold SMILES (requires RDKit)."""
    from rdkit import Chem
    from rdkit.Chem.Scaffolds import MurckoScaffold
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return f'invalid::{smiles}'
    return MurckoScaffold.MurckoScaffoldSmiles(mol=mol, includeChirality=False)


def assign_groups(df: pd.DataFrame,
                  strategy: GroupStrategy = 'poi',
                  smiles_col: str = 'Smiles_nostereo',
                  poi_col: str = 'poi_gene_id',
                  e3_col: str = 'e3_ligase') -> np.ndarray:
    """Assign an integer group id to every row.

    Strategies:
        poi: group by target protein. Tests generalisation to unseen targets
            (the hardest and most realistic setting).
        smiles: group by exact PROTAC (stereo-stripped SMILES). Prevents the
            same molecule, measured in several cell types, from straddling splits.
        scaffold: group by Murcko scaffold. Tests generalisation to new chemotypes.
        poi_e3: group by (target, E3 ligase) pair.
    """
    if strategy == 'poi':
        keys = df[poi_col].astype(str)
    elif strategy == 'smiles':
        keys = df[smiles_col].astype(str)
    elif strategy == 'scaffold':
        keys = df[smiles_col].astype(str).map(_murcko_scaffold)
    elif strategy == 'poi_e3':
        keys = df[poi_col].astype(str) + '||' + df[e3_col].astype(str)
    else:
        raise ValueError(f'Unknown group strategy "{strategy}". '
                         'Available: poi | smiles | scaffold | poi_e3')
    return pd.factorize(keys)[0]


def _stratified_group_folds(y: np.ndarray, groups: np.ndarray, n_splits: int,
                            seed: int) -> Iterator[Tuple[np.ndarray, np.ndarray]]:
    skf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    yield from skf.split(np.zeros(len(y)), y, groups)


def group_kfold(df: pd.DataFrame,
                n_splits: int = 5,
                strategy: GroupStrategy = 'poi',
                label_col: str = 'active',
                seed: int = 42,
                **group_kwargs) -> Iterator[Tuple[np.ndarray, np.ndarray]]:
    """Yield (train_idx, val_idx) positional indices for stratified group k-fold."""
    groups = assign_groups(df, strategy, **group_kwargs)
    y = df[label_col].astype(int).to_numpy()
    yield from _stratified_group_folds(y, groups, n_splits, seed)


def group_train_val_test_split(df: pd.DataFrame,
                               val_frac: float = 0.1,
                               test_frac: float = 0.2,
                               strategy: GroupStrategy = 'poi',
                               label_col: str = 'active',
                               seed: int = 42,
                               **group_kwargs
                               ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split into train/val/test with no group shared between partitions.

    Class balance is preserved as well as grouping allows (stratified group
    k-fold under the hood). Fractions are approximate, since whole groups move
    together. Raises if there are fewer groups than partitions.
    """
    if not 0 < val_frac + test_frac < 1:
        raise ValueError('val_frac + test_frac must be in (0, 1)')
    groups = assign_groups(df, strategy, **group_kwargs)
    if len(np.unique(groups)) < 3:
        raise ValueError(f'Strategy "{strategy}" yields fewer than 3 groups; '
                         'cannot make three disjoint partitions.')
    y = df[label_col].astype(int).to_numpy()
    df = df.reset_index(drop=True)
    # Carve out test: pick a k such that 1/k ~ test_frac and take one fold
    k_test = max(2, int(round(1 / test_frac)))
    rest_idx, test_idx = next(_stratified_group_folds(y, groups, k_test, seed))
    # Carve val out of the remainder, with the fraction rescaled
    val_rel = val_frac / (1 - test_frac)
    k_val = max(2, int(round(1 / val_rel)))
    sub_train, sub_val = next(_stratified_group_folds(
        y[rest_idx], groups[rest_idx], k_val, seed))
    train_idx, val_idx = rest_idx[sub_train], rest_idx[sub_val]
    return df.iloc[train_idx], df.iloc[val_idx], df.iloc[test_idx]


def upsample_minority(df: pd.DataFrame, label_col: str = 'active',
                      seed: int = 42) -> pd.DataFrame:
    """Upsample the minority class by duplication. Call on the TRAIN split only.

    Upsampling before splitting (as in a pre-upsampled CSV) copies rows across
    partitions and leaks labels; do it after.
    """
    counts = df[label_col].value_counts()
    if len(counts) < 2:
        return df
    majority_n = counts.max()
    parts = []
    for label, n in counts.items():
        sub = df[df[label_col] == label]
        if n < majority_n:
            extra = sub.sample(majority_n - n, replace=True, random_state=seed)
            sub = pd.concat([sub, extra])
        parts.append(sub)
    return pd.concat(parts).sample(frac=1, random_state=seed).reset_index(drop=True)


def leakage_report(partitions: Dict[str, pd.DataFrame],
                   columns: Optional[List[str]] = None) -> pd.DataFrame:
    """Count values shared between every pair of partitions, per column.

    Zero in the group column(s) means no leakage for that notion of identity.
    Other columns (e.g. E3 ligase) are expected to overlap and are reported for
    information only.
    """
    columns = columns or ['Smiles_nostereo', 'poi_gene_id', 'poi_seq']
    names = list(partitions)
    rows = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for col in columns:
                if col not in partitions[a] or col not in partitions[b]:
                    continue
                shared = set(partitions[a][col].dropna()) & set(partitions[b][col].dropna())
                rows.append({'a': a, 'b': b, 'column': col, 'n_shared': len(shared)})
    return pd.DataFrame(rows, columns=['a', 'b', 'column', 'n_shared'])
