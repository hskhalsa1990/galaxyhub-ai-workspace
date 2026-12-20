"""CLI: summarise the features of a PROTAC dataset before training.

Reports, per split, the row count, class balance, number of unique targets (POIs),
E3 ligases, cell types and molecules, plus the fraction of non-missing values for
every input column. Helps spot empty columns, heavy class skew and thin coverage.

Example:
    python feature_summary.py --csv data/train/train_bin.csv data/val/val_bin.csv \
        data/test/test_bin.csv --out summary.json
"""
from __future__ import annotations
import argparse
import json
import os
from typing import Dict, List

import pandas as pd

ID_COLS = {
    'targets': 'poi_gene_id',
    'e3_ligases': 'e3_ligase',
    'cell_types': 'cell_type',
    'molecules': 'Smiles_nostereo',
}
INPUT_COLS = ['Smiles_nostereo', 'poi_gene_id', 'poi_seq', 'e3_ligase', 'cell_type']


def summarise_split(df: pd.DataFrame, name: str, label_col: str = 'active') -> Dict:
    out: Dict = {'split': name, 'rows': int(len(df))}
    if label_col in df:
        y = df[label_col].astype(int)
        out['active_fraction'] = round(float(y.mean()), 4) if len(y) else None
    for key, col in ID_COLS.items():
        out[f'unique_{key}'] = int(df[col].nunique(dropna=True)) if col in df else None
    out['column_coverage'] = {
        c: round(float(df[c].notna().mean()), 4) for c in INPUT_COLS if c in df
    }
    return out


def summarise(partitions: Dict[str, pd.DataFrame], label_col: str = 'active') -> Dict:
    splits = [summarise_split(df, n, label_col) for n, df in partitions.items()]
    warnings: List[str] = []
    for s in splits:
        if s['rows'] == 0:
            warnings.append(f'{s["split"]}: empty split')
        frac = s.get('active_fraction')
        if frac is not None and s['rows'] and (frac < 0.05 or frac > 0.95):
            warnings.append(f'{s["split"]}: severe class imbalance (active={frac:.2%})')
        for c, cov in s['column_coverage'].items():
            if cov < 0.5:
                warnings.append(f'{s["split"]}: column "{c}" is {cov:.0%} populated')
    return {'splits': splits, 'warnings': warnings}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--csv', nargs='+', required=True, help='One CSV per split, named by file stem.')
    p.add_argument('--label-col', default='active')
    p.add_argument('--out', default=None, help='Optional path to write the summary as JSON.')
    args = p.parse_args(argv)

    partitions = {os.path.splitext(os.path.basename(path))[0]: pd.read_csv(path) for path in args.csv}
    summary = summarise(partitions, args.label_col)
    for s in summary['splits']:
        print(f"{s['split']:>12s}: {s['rows']:7d} rows, targets={s['unique_targets']}, "
              f"e3={s['unique_e3_ligases']}, cells={s['unique_cell_types']}, "
              f"molecules={s['unique_molecules']}")
    for w in summary['warnings']:
        print('WARNING:', w)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as fh:
            json.dump(summary, fh, indent=2)
        print('wrote', args.out)
    return summary


if __name__ == '__main__':
    main()
