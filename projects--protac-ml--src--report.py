"""Build an HTML evaluation report (metrics + CIs, ROC/PR/calibration/confusion,
per-group breakdowns, uncertainty curve; regression scatter/residuals).

Two ways to run:
    # 1) score a labelled CSV with a model
    python report.py --config cfg.yaml --ckpt best.ckpt --csv data/test/test_bin.csv --out-dir report/
    # 2) from an existing predictions CSV (e.g. predict.py output with labels kept)
    python report.py --predictions preds.csv --out-dir report/

The CSV needs the label column (`active`, or `Dmax`/`pDC50` for regression).
Report on a TEST set the model never saw, and, if you calibrated, one that was
not used for calibrating.
"""
from __future__ import annotations
import argparse
import sys

import pandas as pd


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out-dir', default='report')
    p.add_argument('--title', default='PROTAC model report')
    p.add_argument('--threshold', type=float, default=0.5)
    p.add_argument('--n-boot', type=int, default=500)
    p.add_argument('--task', default=None, choices=['predict_active_inactive', 'predict_pDC50_and_Dmax'],
                   help='Required with --predictions if it cannot be inferred.')
    src = p.add_argument_group('score with a model')
    src.add_argument('--config')
    src.add_argument('--ckpt', nargs='+')
    src.add_argument('--csv')
    src.add_argument('--mc-samples', type=int, default=20)
    src.add_argument('--temperature', default=None)
    src.add_argument('--device', default='cpu')
    p.add_argument('--predictions', help='CSV that already holds predictions and labels.')
    args = p.parse_args(argv)

    from utils.report import build_report

    notes = []
    if args.predictions:
        df = pd.read_csv(args.predictions)
        task = args.task or ('predict_active_inactive' if 'prob_active' in df
                             else 'predict_pDC50_and_Dmax')
        if 'valid' in df:
            df['valid'] = df['valid'].astype(bool)
    elif args.config and args.ckpt and args.csv:
        from utils.inference import Predictor
        predictor = Predictor(args.config, args.ckpt, args.device, args.mc_samples,
                              args.temperature, args.threshold)
        df = predictor.predict(pd.read_csv(args.csv))
        task = predictor.task
        notes = list(df.attrs.get('warnings', [])) + [
            f'Checkpoints: {", ".join(args.ckpt)}; MC samples: {predictor.mc_samples}; '
            f'temperature: {predictor.temperature:.3f}']
    else:
        p.error('give either --predictions, or --config --ckpt --csv')
    try:
        metrics = build_report(df, args.out_dir, task, threshold=args.threshold,
                               title=args.title, n_boot=args.n_boot, notes=notes)
    except ValueError as e:
        sys.exit(f'Error: {e}')
    print(f'Wrote {args.out_dir}/report.html and metrics.json')
    for k, v in metrics.items():
        if k != 'groups':
            print(k, {m: round(x, 3) for m, x in v.items() if isinstance(x, float)})


if __name__ == '__main__':
    main()
