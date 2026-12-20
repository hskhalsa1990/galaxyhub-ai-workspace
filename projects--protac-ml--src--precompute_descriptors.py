"""CLI: compute RDKit descriptor features once, cache them, and fit the scaler on train only.

Example (run from src/, RDKit required):
    python precompute_descriptors.py --train ../data/train/train_bin.csv \
        --splits ../data/val/val_bin.csv ../data/test/test_bin.csv --out ../models/descriptors.npz

Writes `descriptors.npz` with the scaler, a SMILES->vector cache, and the descriptor names.
"""
from __future__ import annotations
import argparse
import os

import numpy as np
import pandas as pd

from utils.descriptors import (_rdkit_calculator, compute_descriptors, fit_robust_scaler,
                               matrix_for)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--train', required=True, help='Training CSV. The scaler is fit on this only.')
    p.add_argument('--splits', nargs='*', default=[], help='Other CSVs to transform (val/test).')
    p.add_argument('--smiles-col', default='Smiles_nostereo')
    p.add_argument('--out', default='models/descriptors.npz')
    args = p.parse_args(argv)

    names, calc = _rdkit_calculator()
    n = len(names)
    train = pd.read_csv(args.train)
    cache = compute_descriptors(pd.concat([pd.read_csv(f)[args.smiles_col] for f in [args.train, *args.splits]]),
                                calculator=calc, n_features=n)
    scaler = fit_robust_scaler(matrix_for(train[args.smiles_col], cache, n))

    arrays = {'median': scaler['median'], 'scale': scaler['scale'],
              'names': np.array(names), 'smiles': np.array(list(cache.keys())),
              'vectors': np.stack(list(cache.values()))}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    np.savez_compressed(args.out, **arrays)
    print(f'{len(cache)} unique molecules x {n} descriptors -> {args.out}')
    print('fit scaler on train only; apply with utils.descriptors.transform')


if __name__ == '__main__':
    main()
