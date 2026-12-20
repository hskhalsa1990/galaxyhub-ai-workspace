"""Shared inference helpers for predict.py and calibrate.py."""
from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader

from data.protac_dataloader import PROTACDataModule, custom_collate
from data.protac_dataset import ProtacDataset
from models.uncertainty import mc_dropout_logits, count_dropout_layers

_FILL = ['Smiles', 'Smiles_nostereo', 'DC50', 'pDC50', 'Dmax', 'poi_gene_id',
         'poi_seq', 'cell_type', 'e3_ligase', 'active']


def load_model(config_path: str, ckpt_path: str, device: str = 'cpu'
               ) -> Tuple[torch.nn.Module, Dict[str, Any]]:
    """Rebuild a ProtacModel from a LightningCLI `config.yaml` and load weights.

    The model's sub-modules are not saved as hyperparameters, so the config that
    `main.py fit` writes into `lightning_logs/version_N/config.yaml` is needed.
    Returns (model in eval mode, ProtacDataset kwargs from the same config).
    """
    from utils.lightning_compat import LightningCLI
    from models.wrapper_model import ProtacModel
    cli = LightningCLI(
        ProtacModel, PROTACDataModule, run=False,
        args=['--config', config_path,
              '--trainer.accelerator', 'cpu', '--trainer.precision', '32',
              '--trainer.logger', 'false', '--trainer.enable_checkpointing', 'false'],
        parser_kwargs={'parser_mode': 'omegaconf'},
    )
    model = cli.model
    # Our own checkpoints: weights_only=False is needed for Lightning ckpts on torch>=2.6
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    model.load_state_dict(ckpt['state_dict'])
    return model.to(device).eval(), dict(cli.datamodule.protac_dataset_args)


def _strip_stereo(smiles: str) -> Optional[str]:
    from rdkit import Chem
    mol = Chem.MolFromSmiles(smiles)
    return None if mol is None else Chem.MolToSmiles(mol, isomericSmiles=False)


def prepare_frame(df: pd.DataFrame, dataset_args: Dict[str, Any]
                  ) -> Tuple[pd.DataFrame, pd.Series]:
    """Make a user frame digestible by ProtacDataset.

    Needs a `Smiles` column, plus `poi_seq`, `e3_ligase` and `cell_type` when the
    model was trained with them. Returns (frame with all expected columns,
    boolean Series marking valid rows). Invalid rows are replaced by a harmless
    placeholder so batching works; drop them using the mask afterwards.
    """
    df = df.reset_index(drop=True).copy()
    need = ['Smiles']
    if dataset_args.get('include_poi_seq', True):
        need.append('poi_seq')
    if dataset_args.get('include_e3_ligase', True):
        need.append('e3_ligase')
    if dataset_args.get('include_cell_type', True):
        need.append('cell_type')
    missing = [c for c in need if c not in df.columns]
    if missing:
        raise ValueError(f'Input is missing required column(s): {missing}')
    if 'Smiles_nostereo' not in df.columns:
        df['Smiles_nostereo'] = df['Smiles'].astype(str).map(_strip_stereo)
    valid = df['Smiles_nostereo'].notna()
    if 'poi_seq' in need:
        valid &= df['poi_seq'].notna() & df['poi_seq'].astype(str).str.fullmatch(r'[A-Za-z\s]+')
    placeholder = df.loc[valid].iloc[0] if valid.any() else None
    if placeholder is not None:
        for i in df.index[~valid]:
            df.loc[i, need + ['Smiles_nostereo']] = placeholder[need + ['Smiles_nostereo']].values
    if 'active' not in df.columns:
        df['active'] = 0
    df['active'] = df['active'].fillna(0).astype(int)
    for c in _FILL:
        if c not in df.columns:
            df[c] = 'unknown' if c in ('poi_gene_id',) else np.nan
    return df, valid


def warn_unknown_categories(df: pd.DataFrame, dataset_args: Dict[str, Any]) -> List[str]:
    """Report E3 ligases / cell types the trained encoders have not seen."""
    import joblib
    notes = []
    for col, key in (('e3_ligase', 'e3_ligase_enc'), ('cell_type', 'cell_type_enc')):
        path = dataset_args.get(key)
        if col in df.columns and isinstance(path, str):
            try:
                known = set(joblib.load(path).categories_[0])
            except Exception:
                continue
            unseen = sorted(set(df[col].dropna()) - known)
            if unseen:
                notes.append(f'{col}: unseen values {unseen} (encoded as unknown)')
    return notes


@torch.no_grad()
def predict_outputs(model: torch.nn.Module, dataset: ProtacDataset,
                    batch_size: int = 32, device: str = 'cpu',
                    mc_samples: int = 0) -> np.ndarray:
    """Raw model outputs of shape (S, N, K).

    S = 1 (deterministic) or `mc_samples`; K = 1 for classification (a logit),
    2 for regression ([Dmax, pDC50]).
    """
    from utils.lightning_compat import move_data_to_device
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False,
                        collate_fn=custom_collate)
    model.eval()
    chunks = []
    for batch in loader:
        batch = move_data_to_device(batch, device)
        if mc_samples > 0:
            out = mc_dropout_logits(model, batch, mc_samples)         # (S, B, K)
        else:
            out = model(batch)
            out = out.reshape(1, out.shape[0], -1)
        chunks.append(out.float().cpu().numpy())
    return np.concatenate(chunks, axis=1)


def predict_logits(model, dataset, batch_size=32, device='cpu', mc_samples=0):
    """Classification logits of shape (S, N)."""
    return predict_outputs(model, dataset, batch_size, device, mc_samples)[..., 0]


def make_dataset(df: pd.DataFrame, dataset_args: Dict[str, Any]) -> ProtacDataset:
    return ProtacDataset(df, **dataset_args)


def dropout_available(model: torch.nn.Module) -> bool:
    return count_dropout_layers(model) > 0


# --------------------------------------------------------------------------- #
# High-level predictor shared by predict.py, report.py, explain.py and serve.py
# --------------------------------------------------------------------------- #
import json
import os

from utils.calibration import apply_temperature, summarize_samples

CLASSIFICATION = 'predict_active_inactive'
REGRESSION = 'predict_pDC50_and_Dmax'
TARGETS = ('Dmax', 'pDC50')  # label order of the regression task


def load_temperature(arg: Optional[str], ckpt_path: str) -> Tuple[float, Optional[str]]:
    """Resolve a temperature from a float, a calibration.json path, or the
    calibration.json next to the checkpoint. Returns (T, source or None)."""
    if arg is not None:
        try:
            return float(arg), 'cli'
        except ValueError:
            path = arg
    else:
        path = os.path.join(os.path.dirname(os.path.abspath(ckpt_path)), 'calibration.json')
    if os.path.exists(path):
        with open(path) as f:
            return float(json.load(f)['temperature']), path
    return 1.0, None


class Predictor:
    """Loads one or more checkpoints (an ensemble) and scores new PROTACs."""

    def __init__(self, config: str, ckpts: List[str], device: str = 'cpu',
                 mc_samples: int = 20, temperature: Optional[str] = None,
                 threshold: float = 0.5, batch_size: int = 32):
        self.models, self.device = [], device
        for ckpt in ckpts:
            model, ds_args = load_model(config, ckpt, device)
            self.models.append(model)
        self.ds_args = ds_args
        self.task = getattr(self.models[0], 'task', CLASSIFICATION)
        self.ds_args['task'] = self.task      # keep dataset and model in sync
        self.ckpts, self.threshold, self.batch_size = ckpts, threshold, batch_size
        self.mc_samples = mc_samples
        self.startup_warnings: List[str] = []
        if mc_samples > 0 and not dropout_available(self.models[0]):
            self.startup_warnings.append(
                'Model has no hidden dropout layers; MC-dropout would add nothing. '
                'Using deterministic passes.')
            self.mc_samples = 0
        if self.mc_samples == 0 and len(self.models) == 1:
            self.startup_warnings.append(
                'Single deterministic pass: uncertainty columns will be 0. Use '
                'mc_samples > 0 or several checkpoints for uncertainty.')
        if self.task == CLASSIFICATION:
            self.temperature, self.temperature_source = load_temperature(temperature, ckpts[0])
            if self.temperature_source is None:
                self.startup_warnings.append(
                    'Probabilities are uncalibrated (no calibration.json found; run calibrate.py).')
        else:
            self.temperature, self.temperature_source = 1.0, None

    def info(self) -> Dict[str, Any]:
        return {'task': self.task, 'n_models': len(self.models),
                'mc_samples': self.mc_samples, 'temperature': self.temperature,
                'temperature_source': self.temperature_source,
                'threshold': self.threshold, 'checkpoints': self.ckpts,
                'warnings': self.startup_warnings}

    def predict(self, raw: pd.DataFrame, mc_samples: Optional[int] = None,
                threshold: Optional[float] = None) -> pd.DataFrame:
        """Score `raw` (columns: Smiles, poi_seq, e3_ligase, cell_type).

        Returns a copy of `raw` with prediction columns appended. Classification:
        prob_active, prob_std, entropy, epistemic, aleatoric, pred_active.
        Regression: Dmax_pred/_std, pDC50_pred/_std. Both: valid, note.
        Raises ValueError when required input columns are missing.
        """
        mc = self.mc_samples if mc_samples is None else (
            mc_samples if dropout_available(self.models[0]) else 0)
        thr = self.threshold if threshold is None else threshold
        frame, valid = prepare_frame(raw, self.ds_args)
        warnings_ = list(self.startup_warnings) + warn_unknown_categories(frame, self.ds_args)
        out = raw.reset_index(drop=True).copy()
        out['valid'] = valid.to_numpy()
        out['note'] = np.where(valid, '', 'invalid SMILES or POI sequence; prediction meaningless')
        if not valid.any():
            out.attrs['warnings'] = warnings_ + ['No valid rows.']
            return out
        dataset = make_dataset(frame, self.ds_args)
        raw_out = np.concatenate(
            [predict_outputs(m, dataset, self.batch_size, self.device, mc)
             for m in self.models], axis=0)                       # (S, N, K)
        if self.task == CLASSIFICATION:
            st = summarize_samples(apply_temperature(raw_out[..., 0], self.temperature))
            cols = {'prob_active': st['mean'], 'prob_std': st['std'],
                    'entropy': st['entropy'], 'epistemic': st['epistemic'],
                    'aleatoric': st['aleatoric'], 'pred_active': st['mean'] >= thr}
        else:
            cols = {}
            for k, name in enumerate(TARGETS):
                cols[f'{name}_pred'] = raw_out[..., k].mean(0)
                cols[f'{name}_std'] = raw_out[..., k].std(0)
        for name, vals in cols.items():
            out[name] = np.asarray(vals)
            out.loc[~out['valid'], name] = np.nan
        out.attrs['warnings'] = warnings_
        return out
