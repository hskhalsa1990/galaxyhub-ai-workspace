"""Explain individual predictions.

For each input molecule writes (to --out-dir):
    branches.csv    contribution of each input branch (SMILES / POI / E3 / cell type)
    atoms_<i>.csv   per-atom attribution scores        (Morgan-fingerprint models)
    atoms_<i>.svg   structure, blue = raises the output, red = lowers it

Example:
    python explain.py --config cfg.yaml --ckpt best.ckpt --input new_protacs.csv
    python explain.py --config cfg.yaml --ckpt best.ckpt --smiles "..." \
        --poi-seq MKT... --e3-ligase CRBN --cell-type HEK293 --target 1

`--target` picks the output: 0 = activity logit (classification) or Dmax,
1 = pDC50 (regression). Attributions explain the model, not the biology.
"""
from __future__ import annotations
import argparse
import os
import sys

import numpy as np
import pandas as pd


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--config', required=True)
    p.add_argument('--ckpt', required=True)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument('--input')
    src.add_argument('--smiles')
    p.add_argument('--poi-seq')
    p.add_argument('--e3-ligase')
    p.add_argument('--cell-type')
    p.add_argument('--target', type=int, default=0)
    p.add_argument('--out-dir', default='explanations')
    p.add_argument('--steps', type=int, default=32, help='Integrated-gradient steps.')
    p.add_argument('--device', default='cpu')
    args = p.parse_args(argv)

    from torch.utils.data import DataLoader
    from utils.lightning_compat import move_data_to_device
    from data.protac_dataloader import custom_collate
    from utils.inference import load_model, prepare_frame, make_dataset
    from utils.explain import (branch_ablation, morgan_atom_attributions,
                               draw_atom_attributions)

    raw = pd.read_csv(args.input) if args.input else pd.DataFrame([{
        'Smiles': args.smiles, 'poi_seq': args.poi_seq,
        'e3_ligase': args.e3_ligase, 'cell_type': args.cell_type}])
    model, ds_args = load_model(args.config, args.ckpt, args.device)
    ds_args['task'] = getattr(model, 'task', ds_args.get('task', 'predict_active_inactive'))
    try:
        frame, valid = prepare_frame(raw, ds_args)
    except ValueError as e:
        sys.exit(f'Error: {e}')
    frame = frame[valid.to_numpy()].reset_index(drop=True)
    if frame.empty:
        sys.exit('No valid rows.')
    os.makedirs(args.out_dir, exist_ok=True)
    dataset = make_dataset(frame, ds_args)
    use_atoms = bool(ds_args.get('use_morgan_fp'))
    if not use_atoms:
        print('NOTE: atom attributions need a Morgan-fingerprint model '
              '(use_morgan_fp); writing branch contributions only.', file=sys.stderr)

    rows, atom_idx = [], 0
    loader = DataLoader(dataset, batch_size=16, shuffle=False, collate_fn=custom_collate)
    for batch in loader:
        batch = move_data_to_device(batch, args.device)
        n = len(batch['labels'])
        smiles = frame['Smiles_nostereo'].iloc[atom_idx:atom_idx + n].tolist()
        br = branch_ablation(model, batch, args.target)
        for j in range(n):
            rows.append({'Smiles': smiles[j], 'output': float(br['full'][j]),
                         **{f'{k}_contribution': float(v[j]) for k, v in br.items() if k != 'full'}})
        if use_atoms:
            scores = morgan_atom_attributions(
                model, batch, smiles, ds_args.get('morgan_atomic_radius', 2),
                ds_args.get('morgan_bits', 1024), args.target, args.steps)
            for j, sc in enumerate(scores):
                i = atom_idx + j
                pd.DataFrame({'atom': range(len(sc)), 'score': sc}).to_csv(
                    os.path.join(args.out_dir, f'atoms_{i}.csv'), index=False)
                draw_atom_attributions(smiles[j], sc, os.path.join(args.out_dir, f'atoms_{i}.svg'))
        atom_idx += n
    pd.DataFrame(rows).to_csv(os.path.join(args.out_dir, 'branches.csv'), index=False)
    print(pd.DataFrame(rows).drop(columns='Smiles').round(3).to_string())
    print(f'\nWrote explanations -> {args.out_dir}/', file=sys.stderr)


if __name__ == '__main__':
    main()
