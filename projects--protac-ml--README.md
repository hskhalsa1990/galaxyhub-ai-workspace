![Maturity level-0](https://img.shields.io/badge/Maturity%20Level-ML--0-red)

# ML for Predicting Targeted Protein Degradation

This repository contains the code developed within the master thesis project: _"Machine Learning for Predicting Targetd Protain Degradation"_. A brief overview of the project and the thesis report can be read at this [repository](https://github.com/ribesstefano/ml-for-protacs).

## Code Overview

The `ProtacModel` class, defined in the `src/models/wrapper_model.py` file, is a subclass of the PyTorch Lightning `LightningModule` class. It is a wrapper class that makes predictions on PROTAC data.
The `ProtacModel` class takes in several encoders and a head module, which are used to encode the input data and make predictions. The forward method defines the forward pass of the model, which takes in the input data and passes it through the encoders and head module to produce the output.

The model roughly follows the following architecture:

![image](https://github.com/ribesstefano/ml-for-protacs/assets/17163014/5adedfd7-9e5e-419b-bc8f-5334c9a41c4f)

The `ProtacModel` class is used in the root-level `main.py` for training and testing the model through a `LightningCLI` module. The `LightningCLI` module is a command-line interface that allows to train and test the model using a YAML configuration file. The configuration file contains the hyperparameters and dataset arguments that are used to define and automatically instantiate the model and the dataset before performing training and testing.

The `src/models/wrapper_model.py` file contains instead the `WrapperModel` class, which is a wrapper around the PyTorch Lightning `ProtacModel` class. The purpose of this class is to provide a simple and flexible way to train and test various models using the same interface.
The `WrapperModel` class can be used as a stand-alone class to train and test the model without the `LightningCLI` module. This is useful when one wants to train and test the model using a Jupyter Notebook or a Python script.

### Encoders

In the `src/models` folder different encoders are defined. The encoders are used to encode the diverse input data about PROTACs before passing it to the head module. The encoders are all defined as subclasses of the `nn.Module` class and are used in the `ProtacModel` class to encode the input data.

### PROTACDataset and PROTACDataLoader

The `PROTACDataset` class represents a dataset used for training and testing the PROTAC models. It takes in a Pandas DataFrame containing the PROTAC data and various arguments to preprocess the data.

The `PROTACDataModule` class is defined in the `src/data/protac_dataloader.py` file and is a subclass of the PyTorch Lightning `LightningDataModule` class. It provides a convenient and customizable way to load and preprocess the PROTAC data and create PyTorch dataloaders for training, validation, and testing.

## Data Curation

The data curation process is detailed and carried on in the notebooks `notebooks/protac_db_data_curation.ipynb` and `notebooks/protac_pedia_data_curation.ipynb`. They are based on the [PROTAC-DB](http://cadd.zju.edu.cn/protacdb/about) and [PROTAC-Pedia](https://protacpedia.weizmann.ac.il/ptcb/main) datasets. The directory `data` already contains curated versions of the aforementioned datasets. In order to perform data curation, one shall download the raw datasets from the respective sources and run the respective notebooks.

## Quick Start

1. Install the required dependencies by running `conda env create -f environment.yml` in your terminal.

2. To train an MLP model, run the following command:

```bash
python main.py fit \
    --trainer="{'max_epochs': 10, 'accelerator': 'gpu', 'precision': 16}" \
    --model.smiles_encoder=src.models.smiles_encoder.mlp.rdkit_fp_model.RDKitFingerprintEncoder \
    --data.protac_dataset_args="{'use_morgan_fp': True, 'morgan_bits': 1024, 'precompute_fingerprints': True, 'poi_vectorizer': 'models/poi_encoder.joblib', 'e3_ligase_enc': 'models/e3_ligase_encoder.joblib', 'cell_type_enc': 'models/cell_type_encoder.joblib'}"
```
This will train an MLP model with the specified hyperparameters and dataset arguments.

3. To test the MLP model, run the following command:
    
```bash
python main.py test --ckpt_path=lightning_logs/version_7/checkpoints/epoch=9-step=930.ckpt -c lightning_logs/version_7/config.yaml
```
This will test the MLP model using the specified checkpoint path and configuration file.

4. To train a GNN model, for instance, run the following command instead:

```bash
python main.py fit --trainer="{'max_epochs': 10, 'accelerator': 'gpu', 'precision': 16}" \
    --model.smiles_encoder=src.models.smiles_encoder.gnn.torch_geom_architectures.GnnSubModel \
    --model.use_smiles_only=False \
    --data.protac_dataset_args="{'include_smiles_as_graphs': True, 'precompute_smiles_as_graphs': True, 'poi_vectorizer': 'models/poi_encoder.joblib', 'e3_ligase_enc': 'models/e3_ligase_encoder.joblib', 'cell_type_enc': 'models/cell_type_encoder.joblib'}" \
    --model.cell_type_encoder=src.models.cell_type_encoder.cell_type_ordinal_encoder.CellTypeEncoder \
    --model.e3_ligase_encoder=src.models.e3_ligase_encoder.e3_ordinal_encoder.E3LigaseEncoder \
    --model.poi_seq_encoder=src.models.poi_encoder.poi_count_vectorizer.POISequenceEncoder \
    --model.poi_seq_encoder_args=" {'poi_seq_encoder_filepath': 'models/poi_encoder.joblib'}"
```

This will train a GNN model with the specified hyperparameters and dataset arguments.

That's it! You can modify the hyperparameters and dataset arguments as needed to train and test different models. Additionally, there are some TODOs in the code that you can work on to improve the functionality of the code.

## Hyperparameters Search with Optuna

The `src/tune.py` file provides a convenient way to perform hyperparameter tuning using the Optuna library. It defines several functions that create PyTorch Lightning objects with the specified hyperparameters, and an objective function that is optimized by Optuna. By running it with the appropriate configuration files, one can perform hyperparameter tuning on the `ProtacModel` and obtain the best configuration as a YAML file.

The `config_optuna.yml` file contains an example configuration for the Optuna hyperparameter tuning. It defines the search space for the hyperparameters and the number of trials to run. The `config_default.yml` file contains the default configuration for the model and dataset arguments for the `ProtacModel` and `ProtacDataset`. You can modify the configuration files as needed to perform hyperparameter tuning on your models.

The `objective` function in `src/hyperparameter_tuning/optuna_utils.py` is the objective function that is optimized by Optuna during hyperparameter tuning. It returns the validation loss of the model trained with the suggested hyperparameters. Note that the CLI script will only change the arguments to be passed to `nn.Module` classes in the model before instantiating them. For more advanced hyperparameters configurations, one shall write a custom objective function. Please refer to the file `notebooks/machine_learning.ipynb` for some tailored examples.

Here's a brief overview of what the `objective` function does:

* Ovefits a trial model with the suggested hyperparameters on a minibatch.
* If the training accuracy on the minibatch is less than 0.95, returns a score of 0.0.
* Otherwise, it fits a trial model with the suggested hyperparameters.
* Finally, returns the validation loss of the model.

Example of usage:

```bash
python src/tune.py --config config_default.yml --config config_optuna.yml
```
## New features

All commands below run from `src/` (like `tune.py`; `main.py` at the repo root uses the same `src`-relative imports).

### 1. Leak-free splits (group-aware)

Random row-wise splits leak: the same PROTAC appears in several cell types, one target has dozens of analogues, and a pre-upsampled CSV copies rows across partitions. `split_data.py` splits by group so each group lives in exactly one partition, upsamples the *train* split only, and prints a leakage report.

```bash
python split_data.py --input curated.csv --strategy poi --upsample-train --out-dir ./data
```

Strategies: `poi` (unseen targets, hardest), `smiles` (same molecule), `scaffold` (new chemotypes, needs RDKit), `poi_e3`. For cross-validation use `data.splits.group_kfold`. Metrics on a `poi` split will usually be lower than on the old split; that is the honest number.

### 2. Protein language model (ESM-2) embeddings for the POI

```bash
python precompute_poi_embeddings.py --csv data/train/train_bin.csv data/val/val_bin.csv data/test/test_bin.csv --out models/poi_esm2.npz
python ../main.py fit ... \
    --data.protac_dataset_args="{..., 'poi_plm_embeddings': 'models/poi_esm2.npz'}" \
    --model.poi_seq_encoder=models.poi_encoder.poi_plm_encoder.POIEmbeddingEncoder \
    --model.poi_seq_encoder_args="{'input_size': 480, 'embedding_size': 64}"
```

Embeddings are computed once and cached (keyed by sequence hash). `input_size` must match the PLM (480 for the default `esm2_t12_35M`). Sequences over 1022 residues are windowed and averaged.

### 3. Calibrated probabilities and uncertainty

```bash
python calibrate.py --config lightning_logs/version_0/config.yaml --ckpt best.ckpt --val-csv data/val/val_bin.csv
```

fits a temperature on the validation set and reports NLL / Brier / ECE before and after. Uncertainty comes from MC dropout (`--mc-samples`) and/or a deep ensemble (several `--ckpt`); `predict.py` reports `prob_std`, `entropy`, `epistemic` (mutual information) and `aleatoric`. High `epistemic` flags inputs the model has not learned about, e.g. a novel target.

### 4. Predict CLI for new PROTACs

```bash
python predict.py --config lightning_logs/version_0/config.yaml --ckpt best.ckpt \
    --input new_protacs.csv --output predictions.csv
python predict.py --config cfg.yaml --ckpt best.ckpt --smiles "..." --poi-seq MKT... --e3-ligase CRBN --cell-type HEK293
```

Invalid SMILES / sequences are flagged `valid=False` rather than crashing the batch; E3 ligases or cell types unseen in training trigger a warning. Uses `calibration.json` next to the checkpoint when present.

### 5. Regression mode: predict Dmax and pDC50

`ProtacModel` now takes `task='predict_pDC50_and_Dmax'` (the dataset must use the same `task`). The head outputs `[Dmax, pDC50]`, trained with Huber loss; missing labels are masked per target, and MAE / MSE / R2 / Pearson are logged per target. Use `loss_weights` to balance the two targets, whose scales differ.

```bash
python ../main.py fit --model.task=predict_pDC50_and_Dmax --model.loss_weights="[1.0, 1.0]" \
    --data.protac_dataset_args="{'task': 'predict_pDC50_and_Dmax', ...}" ...
```

`predict.py`, `report.py` and `serve.py` detect the task from the model and output `Dmax_pred/_std` and `pDC50_pred/_std` (calibration is classification-only).

### 6. Explainability

```bash
python explain.py --config cfg.yaml --ckpt best.ckpt --input new_protacs.csv --out-dir explanations/
```

* `branches.csv`: change in the output when each input branch (SMILES, POI, E3 ligase, cell type) is zeroed. Works for any model. Read it as relative importance, since zero is an arbitrary baseline for a learned embedding.
* `atoms_<i>.svg/.csv`: integrated-gradient attributions on Morgan-fingerprint bits, mapped back to atoms (blue raises the output, red lowers it). Needs a model trained with `use_morgan_fp`.

These explain what the *model* uses, which may be dataset bias, not mechanism.

### 7. HTTP API

```bash
pip install fastapi uvicorn
python serve.py --config cfg.yaml --ckpt best.ckpt --port 8000
curl -X POST localhost:8000/predict -H 'Content-Type: application/json' \
  -d '{"items": [{"id": "p1", "smiles": "...", "poi_seq": "MKT...", "e3_ligase": "CRBN", "cell_type": "HEK293"}]}'
```

`GET /health`, `GET /info`, `POST /predict` (batch, optional `mc_samples` / `threshold`, default limit 1000 items, interactive docs at `/docs`). Bad input returns 422; unparseable molecules come back with `valid: false`. There is no authentication: put it behind a gateway before exposing it.

### 8. Evaluation report

```bash
python report.py --config cfg.yaml --ckpt best.ckpt --csv data/test/test_bin.csv --out-dir report/
python report.py --predictions preds.csv --out-dir report/      # from an existing predictions CSV with labels
```

Writes `report.html` (self-contained) and `metrics.json`: accuracy / precision / recall / F1 / MCC / AUROC / AUPRC with bootstrap 95% CIs, NLL / Brier / ECE, ROC, PR, reliability and confusion plots, per-E3 / cell-type / target breakdowns and accuracy vs. epistemic uncertainty. Regression gets MAE / RMSE / R2 / Pearson / Spearman, scatter and residual plots. Bootstrap CIs resample rows, so they are optimistic if rows share targets or molecules.

### 9. Dataset feature summary

```bash
cd src && python feature_summary.py --csv ../data/train/train_bin.csv ../data/val/val_bin.csv ../data/test/test_bin.csv --out summary.json
```

Prints rows, active fraction, and the number of unique targets, E3 ligases, cell types and molecules per split, plus column coverage. Warnings flag empty splits, severe class imbalance and columns that are less than half populated. Run it before training to catch a bad split early.

### 10. RDKit descriptor features

```bash
cd src && python precompute_descriptors.py --train ../data/train/train_bin.csv \
    --splits ../data/val/val_bin.csv ../data/test/test_bin.csv --out ../models/descriptors.npz
```

Computes RDKit's full 2D descriptor set once per unique PROTAC, caches it, and fits a robust scaler (median and IQR) on the training split only. Validation and test rows are transformed with those training statistics, so they cannot leak into the feature scaling. Invalid SMILES yield NaN rows, which are imputed with the training median. Apply the result with `utils.descriptors.transform`. Requires RDKit (`conda install -c conda-forge rdkit`).

Status: the cache and scaler are unit-tested with a stand-in calculator. `ProtacDataset` accepts `descriptors=<descriptors.npz>` and emits `x_in['descriptors']`, and `models/descriptor_encoder/DescriptorEncoder` projects them. `ProtacModel` takes `descriptor_encoder=` and concatenates its output to the head input (with `join_branches='cat'`). `WrapperModel` takes the same `descriptor_encoder=` argument. Still to do: validate on a GPU against the baseline. With `join_branches='sum'`, the encoder's embedding size must match the other branches, as it already must for the existing encoders.

### Tests

`python -m unittest discover -s tests` (splits, calibration maths, embedding cache; no GPU or torch needed).

### Fixed along the way

`WrapperModel.forward` read `self.join_branches`, which was never set on that class, so every forward raised `AttributeError`. It now always concatenates branches, which is what its head is sized for.

MC-dropout previously also randomised the dropout that torchvision's `MLP` head applies *after its final layer*, which zeroes the output logit in ~30% of passes. That is noise, not model uncertainty; it is now left off (`models/uncertainty.py`).

`PROTACDataModule` defined `test_dataloader` twice, so the second silently replaced the first; the second is now `predict_dataloader`.

## Visual overview notebook

`notebooks/protac_visual_overview.ipynb` has dark-themed charts (architecture, calibration reliability, ROC/PR, regression), 3D diagrams and a 360° rotating surface. It uses synthetic data with a fixed seed, because the curated datasets are not in this repository. It needs numpy, pandas, matplotlib, scipy, scikit-learn, pillow and Jupyter, but no GPU or torch. Running it saves `notebooks/outputs/surface_360.gif`.
