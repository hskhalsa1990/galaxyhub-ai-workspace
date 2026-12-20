"""Fit a temperature on a held-out validation set so predicted probabilities
match observed frequencies. Writes calibration.json next to the checkpoint,
which predict.py picks up automatically.

Example:
    python calibrate.py --config cfg.yaml --ckpt best.ckpt --val-csv data/val/val_bin.csv

Use the validation set, never the test set you report on. With several --ckpt the
temperature is fit on the members' mean logit.
"""
from __future__ import annotations
import argparse
import json
import os

import numpy as np
import pandas as pd

from utils.calibration import (fit_temperature, apply_temperature, sigmoid,
                               calibration_summary)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--config', required=True)
    p.add_argument('--ckpt', nargs='+', required=True)
    p.add_argument('--val-csv', required=True)
    p.add_argument('--out', default=None, help='Default: calibration.json next to the first ckpt.')
    p.add_argument('--batch-size', type=int, default=32)
    p.add_argument('--device', default='cpu')
    args = p.parse_args(argv)

    from utils.inference import load_model, prepare_frame, make_dataset, predict_logits

    df = pd.read_csv(args.val_csv)
    if 'active' not in df.columns:
        raise SystemExit('Validation CSV needs an "active" label column.')
    logits = []
    for ckpt in args.ckpt:
        model, ds_args = load_model(args.config, ckpt, args.device)
        frame, valid = prepare_frame(df, ds_args)
        frame = frame[valid.to_numpy()].reset_index(drop=True)
        logits.append(predict_logits(model, make_dataset(frame, ds_args),
                                     args.batch_size, args.device)[0])
    logits = np.mean(logits, axis=0)
    labels = frame['active'].astype(float).to_numpy()

    T = fit_temperature(logits, labels)
    before = calibration_summary(sigmoid(logits), labels)
    after = calibration_summary(apply_temperature(logits, T), labels)
    print(f'Temperature: {T:.3f}  (n={len(labels)})')
    print(f'{"":8s}{"NLL":>8s}{"Brier":>8s}{"ECE":>8s}')
    for name, m in (('before', before), ('after', after)):
        print(f'{name:8s}{m["nll"]:8.4f}{m["brier"]:8.4f}{m["ece"]:8.4f}')
    out = args.out or os.path.join(os.path.dirname(os.path.abspath(args.ckpt[0])),
                                   'calibration.json')
    with open(out, 'w') as f:
        json.dump({'temperature': T, 'n_val': int(len(labels)),
                   'before': before, 'after': after}, f, indent=2)
    print(f'Saved -> {out}')


if __name__ == '__main__':
    main()
