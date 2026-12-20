#!/usr/bin/env bash
# Score one PROTAC with one command.
#
#   ./predict_one.sh SMILES POI_SEQ E3_LIGASE CELL_TYPE
#
# Needs a trained model. Set PROTAC_CONFIG (config.yaml from `main.py fit`) and
# PROTAC_CKPT (one checkpoint, or several separated by spaces for an ensemble).
# Output goes to predictions_one.csv, and the result is printed.
set -euo pipefail

usage() { echo "Usage: $0 SMILES POI_SEQ E3_LIGASE CELL_TYPE"; exit 2; }
[ $# -eq 4 ] || usage
smiles="$1"; poi="$2"; e3="$3"; cell="$4"
[ -n "$smiles" ] || { echo "SMILES is empty."; exit 2; }
[ -n "$poi" ]    || { echo "POI sequence is empty."; exit 2; }
[ -n "$e3" ]     || { echo "E3 ligase is empty."; exit 2; }
[ -n "$cell" ]   || { echo "Cell type is empty."; exit 2; }

config="${PROTAC_CONFIG:-}"
ckpt="${PROTAC_CKPT:-}"
[ -n "$config" ] || { echo "Set PROTAC_CONFIG to the config.yaml written by 'main.py fit'."; exit 2; }
[ -n "$ckpt" ]   || { echo "Set PROTAC_CKPT to one or more checkpoint files."; exit 2; }
[ -f "$config" ] || { echo "Config not found: $config"; exit 2; }
for c in $ckpt; do [ -f "$c" ] || { echo "Checkpoint not found: $c"; exit 2; }; done

here="$(cd "$(dirname "$0")" && pwd)"
out="$here/predictions_one.csv"
python3 "$here/src/predict.py" --config "$config" --ckpt $ckpt \
    --smiles "$smiles" --poi-seq "$poi" --e3-ligase "$e3" --cell-type "$cell" \
    --output "$out"
echo; cat "$out"
