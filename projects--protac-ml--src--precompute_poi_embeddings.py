"""CLI: precompute ESM-2 embeddings for every POI sequence in one or more CSVs.

Example:
    python precompute_poi_embeddings.py --csv data/train/train_bin.csv \
        data/val/val_bin.csv data/test/test_bin.csv --out models/poi_esm2.npz
Then train with:
    --data.protac_dataset_args="{..., 'poi_plm_embeddings': 'models/poi_esm2.npz'}" \
    --model.poi_seq_encoder=models.poi_encoder.poi_plm_encoder.POIEmbeddingEncoder
"""
import argparse

import pandas as pd

from models.poi_encoder.plm_embeddings import get_embeddings, DEFAULT_PLM


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--csv', nargs='+', required=True)
    p.add_argument('--out', default='models/poi_esm2.npz')
    p.add_argument('--seq-col', default='poi_seq')
    p.add_argument('--model', default=DEFAULT_PLM)
    p.add_argument('--batch-size', type=int, default=8)
    p.add_argument('--device', default=None)
    args = p.parse_args()
    seqs = pd.concat([pd.read_csv(f, usecols=[args.seq_col]) for f in args.csv])
    seqs = seqs[args.seq_col].dropna().unique().tolist()
    print(f'{len(seqs)} unique POI sequences')
    emb = get_embeddings(seqs, args.out, model_name=args.model,
                         batch_size=args.batch_size, device=args.device)
    print(f'Cached embeddings of dim {emb.shape[1]} -> {args.out}')


if __name__ == '__main__':
    main()
