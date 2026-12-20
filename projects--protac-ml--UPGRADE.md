# Stack upgrade plan

Goal: move from the 2023 stack (PyTorch 2.0.1, Lightning 2.0-era, transformers 4.29,
jsonargparse 4.23) to current releases, without changing model behaviour.

This plan was prepared in an environment with no network access, so no new version
was installed or tested. Everything below must be verified on a machine with the
dependencies installed.

## 1. Baseline first (before touching versions)

1. Create a fresh env from the current `environment.yml` (`conda env create -f environment.yml`).
2. Run `python -m unittest discover -s tests` and record the result.
3. Train the MLP baseline on a fixed seed and save `metrics.json` from `report.py`.
   These numbers are the reference the upgrade must reproduce (within noise).

## 2. Known breaking points (from a source audit)

| Area | Where | Risk | What to check |
|---|---|---|---|
| Lightning package | `src/**` imports `pytorch_lightning` | 2.x moved CLI to `lightning.pytorch.cli`; the `pytorch_lightning` namespace still works but may warn or differ | Switch to `import lightning.pytorch as pl`; update `LightningCLI`, `ArgsType`, `move_data_to_device` imports in `tune.py`, `hyperparameter_tuning/cli.py`, `explain.py` |
| Lightning CLI | `hyperparameter_tuning/cli.py` subclasses `LightningCLI` | Constructor and `parser_kwargs` signature changed across minor versions | Run `tune.py` with `--config config_optuna.yml` for 1 trial |
| jsonargparse | pinned 4.23.1 in `environment.yml` | Lightning 2.x needs a newer jsonargparse; the `omegaconf` parser mode may change | Run `main.py fit --help`; confirm config round-trip (`config.yaml` written by `fit` re-loads with `test -c`) |
| torchvision `MLP` | `wrapper_model.py`, `rdkit_fp_model.py`; `uncertainty.py` relies on its last-layer `Dropout` | The `dropout` placement is the behaviour MC-dropout code depends on | Confirm `count_dropout_layers(model)` still excludes the output dropout; re-run `tests/test_calibration.py` |
| torchmetrics | `Accuracy(task=...)`, `binary_accuracy`, `mean_absolute_error`, `R2Score`, `PearsonCorrCoef` | Functional import paths were reorganised in 1.x | Import errors show at module load; fix the paths and re-check metric values on the baseline |
| torch_geometric | `from_smiles`, `GIN/GAT/GCN/AttentiveFP` | Import paths stable, but `from_smiles` output feature dims may change | Compare node feature dimension against `num_node_features=9` default |
| transformers | pinned 4.29.2; ESM-2 in `plm_embeddings.py` | Old pin; ESM-2 loading should still work, but tokenizer padding behaviour changed | Re-run `tests/test_plm_cache.py` and embed 3 sequences, compare with the cached 2023 vectors |
| torch | `nn.Dropout1d` etc. | None expected | `python -W error -c "import torch"` |

## 3. Procedure

1. Bump versions in a branch. Pin exact versions in `environment.yml` and `requirements-extra.txt`.
2. Fix the import paths in the table above. Keep behaviour identical; do not refactor in the same change.
3. Run unit tests. All 35 must pass with `-W error::DeprecationWarning` where it is not from third-party code.
4. Re-train the MLP baseline with the same seed. Accept small differences from non-deterministic CUDA kernels; investigate anything larger.
5. Run `report.py` and diff `metrics.json` against the baseline.
6. Only after steps 3 to 5 pass, delete the old pins.

## 4. Out of scope here

- Changing the model architecture or hyperparameters.
- Switching the default PLM (`esm2_t12_35M_UR50D`).
- Replacing the Optuna search.
