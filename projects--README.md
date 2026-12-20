# Projects

Self-contained projects that live inside GalaxyHub. Each keeps its own dependencies and tests.

- `protac-ml/`: machine learning for predicting targeted protein degradation (PROTAC). Python, PyTorch Lightning, RDKit. Run its tests with `cd projects/protac-ml && python -m unittest discover -s tests`. It needs a full environment (`environment.yml`) for training; the tests run without a GPU.

Prediction for one molecule: `./predict_one.sh SMILES POI_SEQ E3_LIGASE CELL_TYPE`, with `PROTAC_CONFIG` and `PROTAC_CKPT` set. The result is written to `predictions_one.csv`. It needs a trained model and the full environment.
