"""Predict PROTAC activity (classification) or Dmax / pDC50 (regression) for new
molecules, with calibrated probabilities and uncertainty estimates.

Examples:
    # A CSV with columns Smiles, poi_seq, e3_ligase, cell_type
    python predict.py --config lightning_logs/version_0/config.yaml \
        --ckpt lightning_logs/version_0/checkpoints/epoch=9-step=930.ckpt \
        --input new_protacs.csv --output predictions.csv

    # One molecule, 30 MC-dropout passes, a 3-model ensemble
    python predict.py --config cfg.yaml --ckpt a.ckpt b.ckpt c.ckpt \
        --smiles "CC(=O)N..." --poi-seq MKT... --e3-ligase CRBN --cell-type HEK293 \
        --mc-samples 30

Classification output columns:
    prob_active   calibrated probability (temperature from calibrate.py if found)
    prob_std      spread of the probability across MC passes / ensemble members
    entropy       total predictive uncertainty (nats; max 0.693)
    epistemic     model uncertainty (mutual information); high = out of domain
    aleatoric     data noise
    pred_active   prob_active >= threshold
Regression output columns: Dmax_pred, Dmax_std, pDC50_pred, pDC50_std
Both: valid / note. Rows with an unparseable SMILES or sequence get valid=False.
"""
from __future__ import annotations
import argparse
import sys

import pandas as pd


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--config', required=True, help='config.yaml written by `main.py fit`.')
    p.add_argument('--ckpt', nargs='+', required=True,
                   help='One checkpoint, or several to form a deep ensemble.')
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument('--input', help='CSV of molecules to score.')
    src.add_argument('--smiles', help='A single PROTAC SMILES.')
    p.add_argument('--poi-seq')
    p.add_argument('--e3-ligase')
    p.add_argument('--cell-type')
    p.add_argument('--output', default='predictions.csv')
    p.add_argument('--mc-samples', type=int, default=20,
                   help='MC-dropout passes per checkpoint (0 = deterministic).')
    p.add_argument('--temperature', default=None,
                   help='Float, or path to calibration.json. Default: calibration.json '
                        'next to the first checkpoint, else 1.0 (uncalibrated).')
    p.add_argument('--threshold', type=float, default=0.5)
    p.add_argument('--batch-size', type=int, default=32)
    p.add_argument('--device', default='cpu')
    args = p.parse_args(argv)

    from utils.inference import Predictor

    if args.input:
        raw = pd.read_csv(args.input)
    else:
        raw = pd.DataFrame([{'Smiles': args.smiles, 'poi_seq': args.poi_seq,
                             'e3_ligase': args.e3_ligase, 'cell_type': args.cell_type}])
    predictor = Predictor(args.config, args.ckpt, args.device, args.mc_samples,
                          args.temperature, args.threshold, args.batch_size)
    try:
        out = predictor.predict(raw)
    except ValueError as e:
        sys.exit(f'Error: {e}')
    for w in out.attrs.get('warnings', []):
        print(f'WARNING {w}', file=sys.stderr)
    out.to_csv(args.output, index=False)
    print(f'Wrote {len(out)} rows ({int(out.valid.sum())} valid) -> {args.output}',
          file=sys.stderr)
    if len(out) <= 5:
        keep = [c for c in out.columns if c.endswith(('_pred', '_std')) or c in
                ('prob_active', 'epistemic', 'pred_active', 'valid')]
        print(out[keep].to_string())


if __name__ == '__main__':
    main()
