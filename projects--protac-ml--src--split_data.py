"""CLI: make leak-free train/val/test CSVs by grouping.

Example:
    python split_data.py --input curated.csv --strategy poi --upsample-train \
        --out-dir ./data
Writes ./data/train/train_bin.csv, ./data/val/val_bin.csv,
./data/test/test_bin.csv and prints a leakage report.
"""
from __future__ import annotations
import argparse
import os

import pandas as pd

from data.splits import (group_train_val_test_split, upsample_minority,
                         leakage_report)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--input', required=True, help='Curated CSV with all PROTACs.')
    p.add_argument('--out-dir', default='./data')
    p.add_argument('--strategy', default='poi',
                   choices=['poi', 'smiles', 'scaffold', 'poi_e3'])
    p.add_argument('--val-frac', type=float, default=0.1)
    p.add_argument('--test-frac', type=float, default=0.2)
    p.add_argument('--label-col', default='active')
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--upsample-train', action='store_true',
                   help='Balance classes in the train split only (after splitting).')
    args = p.parse_args()

    df = pd.read_csv(args.input)
    train, val, test = group_train_val_test_split(
        df, args.val_frac, args.test_frac, args.strategy, args.label_col, args.seed)
    if args.upsample_train:
        train = upsample_minority(train, args.label_col, args.seed)

    for name, part in (('train', train), ('val', val), ('test', test)):
        os.makedirs(os.path.join(args.out_dir, name), exist_ok=True)
        path = os.path.join(args.out_dir, name, f'{name}_bin.csv')
        part.to_csv(path, index=False)
        pos = part[args.label_col].astype(int).mean()
        print(f'{name:5s}: {len(part):6d} rows, {pos:.1%} active -> {path}')
    print('\nShared values between partitions (0 = no leakage):')
    print(leakage_report({'train': train, 'val': val, 'test': test}).to_string(index=False))


if __name__ == '__main__':
    main()
