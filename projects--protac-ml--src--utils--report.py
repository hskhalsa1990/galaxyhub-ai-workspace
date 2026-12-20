"""Experiment report: metrics with confidence intervals, ROC / PR / calibration /
confusion plots (classification) or scatter / residual plots (regression),
per-group breakdowns, and an uncertainty "risk-coverage" curve. Output is one
self-contained HTML file plus metrics.json. No torch needed."""
from __future__ import annotations
import base64
import html
import io
import json
import os
from typing import Dict, List, Optional, Sequence

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score,
                             matthews_corrcoef, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score, roc_curve)

from utils.calibration import calibration_summary, reliability_bins


def _bootstrap_ci(fn, arrays: Sequence[np.ndarray], n_boot: int = 500,
                  seed: int = 0) -> Optional[List[float]]:
    """95% percentile CI of fn(*arrays) over row resamples; None if undefined."""
    rng = np.random.default_rng(seed)
    n, vals = len(arrays[0]), []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        try:
            vals.append(fn(*[a[idx] for a in arrays]))
        except ValueError:      # e.g. single class in a resample
            continue
    if len(vals) < n_boot * 0.5:
        return None
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def _fig_to_b64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=110, bbox_inches='tight')
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


# ----------------------------------------------------------- classification
def classification_metrics(y: np.ndarray, p: np.ndarray, threshold: float = 0.5,
                           n_boot: int = 500) -> Dict:
    y, p = np.asarray(y).astype(int), np.asarray(p, dtype=float)
    pred = (p >= threshold).astype(int)
    m = {'n': int(len(y)), 'positive_rate': float(y.mean()), 'threshold': threshold,
         'accuracy': float((pred == y).mean()),
         'precision': float(precision_score(y, pred, zero_division=0)),
         'recall': float(recall_score(y, pred, zero_division=0)),
         'f1': float(f1_score(y, pred, zero_division=0)),
         'mcc': float(matthews_corrcoef(y, pred)) if len(set(pred)) > 1 else 0.0,
         **calibration_summary(p, y.astype(float))}
    if len(np.unique(y)) == 2:
        m['auroc'] = float(roc_auc_score(y, p))
        m['auprc'] = float(average_precision_score(y, p))
        m['auroc_ci95'] = _bootstrap_ci(roc_auc_score, [y, p], n_boot)
        m['auprc_ci95'] = _bootstrap_ci(average_precision_score, [y, p], n_boot)
    else:
        m['auroc'] = m['auprc'] = m['auroc_ci95'] = m['auprc_ci95'] = None
    return m


def _classification_plots(y, p, threshold, epistemic=None) -> Dict[str, str]:
    plots = {}
    if len(np.unique(y)) == 2:
        fpr, tpr, _ = roc_curve(y, p)
        fig, ax = plt.subplots(figsize=(4, 4))
        ax.plot(fpr, tpr, label=f'AUROC {roc_auc_score(y, p):.3f}')
        ax.plot([0, 1], [0, 1], 'k--', lw=0.8)
        ax.set(xlabel='False positive rate', ylabel='True positive rate', title='ROC')
        ax.legend(loc='lower right')
        plots['ROC curve'] = _fig_to_b64(fig)
        prec, rec, _ = precision_recall_curve(y, p)
        fig, ax = plt.subplots(figsize=(4, 4))
        ax.plot(rec, prec, label=f'AUPRC {average_precision_score(y, p):.3f}')
        ax.axhline(y.mean(), color='k', ls='--', lw=0.8, label='prevalence')
        ax.set(xlabel='Recall', ylabel='Precision', title='Precision-recall')
        ax.legend()
        plots['Precision-recall'] = _fig_to_b64(fig)
    conf, acc, cnt = reliability_bins(p, y.astype(float), 10)
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(4, 5), gridspec_kw={'height_ratios': [3, 1]}, sharex=True)
    keep = cnt > 0
    ax.plot([0, 1], [0, 1], 'k--', lw=0.8)
    ax.plot(conf[keep], acc[keep], 'o-')
    ax.set(ylabel='Observed positive rate', title='Reliability')
    ax2.bar(np.linspace(0.05, 0.95, 10), cnt, width=0.08)
    ax2.set(xlabel='Predicted probability', ylabel='Count')
    plots['Calibration'] = _fig_to_b64(fig)
    cm = confusion_matrix(y, (p >= threshold).astype(int), labels=[0, 1])
    fig, ax = plt.subplots(figsize=(3.6, 3.6))
    ax.imshow(cm, cmap='Blues')
    for (i, j), v in np.ndenumerate(cm):
        ax.text(j, i, str(v), ha='center', va='center')
    ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=['inactive', 'active'],
           yticklabels=['inactive', 'active'], xlabel='Predicted', ylabel='Actual',
           title=f'Confusion @ {threshold:g}')
    plots['Confusion matrix'] = _fig_to_b64(fig)
    if epistemic is not None and np.isfinite(epistemic).any() and np.nanmax(epistemic) > 0:
        order = np.argsort(epistemic)
        correct = ((p >= threshold).astype(int) == y)[order]
        cover = np.arange(1, len(y) + 1) / len(y)
        acc_at = np.cumsum(correct) / np.arange(1, len(y) + 1)
        fig, ax = plt.subplots(figsize=(4, 4))
        ax.plot(cover, acc_at)
        ax.set(xlabel='Coverage (most certain first)', ylabel='Accuracy',
               title='Accuracy vs. epistemic uncertainty')
        plots['Risk-coverage'] = _fig_to_b64(fig)
    return plots


# --------------------------------------------------------------- regression
def regression_metrics(y: np.ndarray, pred: np.ndarray, n_boot: int = 500) -> Dict:
    y, pred = np.asarray(y, float), np.asarray(pred, float)
    ok = np.isfinite(y) & np.isfinite(pred)
    y, pred = y[ok], pred[ok]
    res = y - pred
    ss_tot = ((y - y.mean()) ** 2).sum()
    r2 = lambda a, b: 1 - ((a - b) ** 2).sum() / max(((a - a.mean()) ** 2).sum(), 1e-12)
    m = {'n': int(len(y)), 'mae': float(np.abs(res).mean()),
         'rmse': float(np.sqrt((res ** 2).mean())),
         'r2': float(1 - (res ** 2).sum() / ss_tot) if ss_tot > 0 else None}
    m['mae_ci95'] = _bootstrap_ci(lambda a, b: np.abs(a - b).mean(), [y, pred], n_boot)
    m['r2_ci95'] = _bootstrap_ci(r2, [y, pred], n_boot) if ss_tot > 0 else None
    if len(y) > 2 and y.std() > 0 and pred.std() > 0:
        m['pearson'] = float(pearsonr(y, pred)[0])
        m['spearman'] = float(spearmanr(y, pred)[0])
    else:
        m['pearson'] = m['spearman'] = None
    return m


def _regression_plots(name, y, pred) -> Dict[str, str]:
    ok = np.isfinite(y) & np.isfinite(pred)
    y, pred = y[ok], pred[ok]
    lo, hi = min(y.min(), pred.min()), max(y.max(), pred.max())
    fig, ax = plt.subplots(figsize=(4, 4))
    ax.scatter(y, pred, s=8, alpha=0.5)
    ax.plot([lo, hi], [lo, hi], 'k--', lw=0.8)
    ax.set(xlabel=f'Measured {name}', ylabel=f'Predicted {name}', title=f'{name}: predicted vs measured')
    out = {f'{name} scatter': _fig_to_b64(fig)}
    fig, ax = plt.subplots(figsize=(4, 4))
    ax.hist(y - pred, bins=30)
    ax.set(xlabel='Residual (measured - predicted)', ylabel='Count', title=f'{name}: residuals')
    out[f'{name} residuals'] = _fig_to_b64(fig)
    return out


# ------------------------------------------------------------------ groups
def group_breakdown(df: pd.DataFrame, group_col: str, y_col: str, p_col: str,
                    min_n: int = 20, top: int = 15) -> pd.DataFrame:
    """Per-group n, positive rate and AUROC (classification)."""
    rows = []
    for g, sub in df.groupby(group_col):
        if len(sub) < min_n:
            continue
        y = sub[y_col].astype(int).to_numpy()
        auc = roc_auc_score(y, sub[p_col]) if len(np.unique(y)) == 2 else np.nan
        rows.append({group_col: g, 'n': len(sub), 'positive_rate': y.mean(), 'auroc': auc})
    return (pd.DataFrame(rows).sort_values('n', ascending=False).head(top)
            if rows else pd.DataFrame(columns=[group_col, 'n', 'positive_rate', 'auroc']))


# -------------------------------------------------------------------- html
def _fmt(v, ci=None) -> str:
    if v is None:
        return 'n/a'
    s = f'{v:.3f}' if isinstance(v, float) else str(v)
    return s + (f' [{ci[0]:.3f}, {ci[1]:.3f}]' if ci else '')


def _metrics_table(m: Dict) -> str:
    rows = []
    for k, v in m.items():
        if k.endswith('_ci95'):
            continue
        rows.append(f'<tr><td>{html.escape(k)}</td><td>{_fmt(v, m.get(k + "_ci95"))}</td></tr>')
    return '<table>' + ''.join(rows) + '</table>'


def build_report(df: pd.DataFrame, out_dir: str, task: str = 'predict_active_inactive',
                 label_col: str = 'active', prob_col: str = 'prob_active',
                 threshold: float = 0.5, title: str = 'PROTAC model report',
                 group_cols: Sequence[str] = ('e3_ligase', 'cell_type', 'poi_gene_id'),
                 n_boot: int = 500, notes: Sequence[str] = ()) -> Dict:
    """Write report.html and metrics.json to `out_dir`; returns the metrics dict."""
    os.makedirs(out_dir, exist_ok=True)
    sections, metrics, plots = [], {}, {}
    if task == 'predict_active_inactive':
        d = df[df['valid']] if 'valid' in df else df
        d = d.dropna(subset=[label_col, prob_col])
        if d.empty:
            raise ValueError('No labelled, valid rows to evaluate.')
        y, p = d[label_col].astype(int).to_numpy(), d[prob_col].to_numpy(float)
        metrics['classification'] = classification_metrics(y, p, threshold, n_boot)
        epi = d['epistemic'].to_numpy(float) if 'epistemic' in d else None
        plots.update(_classification_plots(y, p, threshold, epi))
        sections.append(('Metrics (95% bootstrap CI)', _metrics_table(metrics['classification'])))
        for g in group_cols:
            if g in d:
                bd = group_breakdown(d, g, label_col, prob_col)
                if len(bd):
                    metrics.setdefault('groups', {})[g] = bd.to_dict(orient='records')
                    sections.append((f'By {g} (groups with n>=20, top 15)',
                                     bd.to_html(index=False, float_format='%.3f')))
    else:
        for name in ('Dmax', 'pDC50'):
            pc = f'{name}_pred'
            if name not in df or pc not in df:
                continue
            d = df[df['valid']] if 'valid' in df else df
            y, p = d[name].to_numpy(float), d[pc].to_numpy(float)
            if np.isfinite(y).sum() < 3:
                continue
            metrics[name] = regression_metrics(y, p, n_boot)
            plots.update(_regression_plots(name, y, p))
            sections.append((f'{name} metrics (95% bootstrap CI)', _metrics_table(metrics[name])))
        if not metrics:
            raise ValueError('No labelled Dmax / pDC50 values to evaluate.')
    note_html = ''.join(f'<p class="note">{html.escape(n)}</p>' for n in notes)
    imgs = ''.join(f'<figure><img src="data:image/png;base64,{b}"/><figcaption>{html.escape(k)}'
                   f'</figcaption></figure>' for k, b in plots.items())
    body = ''.join(f'<h2>{html.escape(t)}</h2>{c}' for t, c in sections)
    page = f"""<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;color:#222}}
table{{border-collapse:collapse;margin:.5rem 0}}td,th{{border:1px solid #ccc;padding:3px 10px;text-align:right}}
td:first-child{{text-align:left}}.grid{{display:flex;flex-wrap:wrap;gap:1rem}}figure{{margin:0}}
figcaption{{text-align:center;font-size:.85rem;color:#555}}.note{{background:#fff8e1;padding:.5rem .8rem;border-radius:4px}}
</style></head><body><h1>{html.escape(title)}</h1>{note_html}{body}<h2>Plots</h2><div class="grid">{imgs}</div>
</body></html>"""
    with open(os.path.join(out_dir, 'report.html'), 'w') as f:
        f.write(page)
    with open(os.path.join(out_dir, 'metrics.json'), 'w') as f:
        json.dump(metrics, f, indent=2, default=lambda o: None if o is None else float(o))
    return metrics
