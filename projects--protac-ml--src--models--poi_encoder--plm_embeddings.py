"""Protein language model (ESM-2) embeddings for POI sequences.

Embeddings are computed once, cached to an .npz keyed by a hash of the sequence,
and then fed to the model as fixed features by `ProtacDataset`
(`poi_plm_embeddings=<cache>`) and `POIEmbeddingEncoder`.
"""
from __future__ import annotations
from typing import Dict, Iterable, List, Optional
import hashlib
import os

import numpy as np

DEFAULT_PLM = 'facebook/esm2_t12_35M_UR50D'  # 35M params, 480-dim embeddings
_VALID = set('ACDEFGHIKLMNPQRSTVWYBXZUO')


def seq_key(seq: str) -> str:
    """Stable cache key for a protein sequence."""
    return hashlib.sha1(seq.strip().upper().encode()).hexdigest()


def clean_sequence(seq: str) -> str:
    seq = ''.join(str(seq).split()).upper()
    bad = set(seq) - _VALID
    if not seq or bad:
        raise ValueError(f'Invalid protein sequence (empty or bad letters {sorted(bad)}).')
    return seq


def load_cache(path: str) -> Dict[str, np.ndarray]:
    if path and os.path.exists(path):
        with np.load(path) as z:
            return {k: z[k] for k in z.files}
    return {}


def save_cache(path: str, cache: Dict[str, np.ndarray]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    np.savez_compressed(path, **cache)


def _windows(seq: str, max_len: int) -> List[str]:
    return [seq[i:i + max_len] for i in range(0, len(seq), max_len)]


def embed_sequences(sequences: Iterable[str],
                    model_name: str = DEFAULT_PLM,
                    batch_size: int = 8,
                    max_len: int = 1022,
                    device: Optional[str] = None) -> Dict[str, np.ndarray]:
    """Mean-pooled residue embeddings. Returns {seq_key: float32 vector}.

    Sequences longer than `max_len` residues are split into windows whose
    embeddings are averaged, weighted by window length.
    """
    import torch
    from transformers import AutoTokenizer, AutoModel

    seqs = sorted({clean_sequence(s) for s in sequences})
    device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
    tok = AutoTokenizer.from_pretrained(model_name)
    model = AutoModel.from_pretrained(model_name).to(device).eval()

    # Flatten to (seq, window) work items, sorted by length for efficient padding
    items = [(s, w) for s in seqs for w in _windows(s, max_len)]
    items.sort(key=lambda it: len(it[1]))
    sums: Dict[str, np.ndarray] = {}
    with torch.no_grad():
        for i in range(0, len(items), batch_size):
            chunk = items[i:i + batch_size]
            enc = tok([w for _, w in chunk], return_tensors='pt', padding=True).to(device)
            hidden = model(**enc).last_hidden_state            # (B, L, D)
            mask = enc['attention_mask'].clone()
            lengths = mask.sum(1)
            mask[:, 0] = 0                                      # <cls>
            mask[torch.arange(len(chunk)), lengths - 1] = 0     # <eos>
            m = mask.unsqueeze(-1).to(hidden.dtype)
            pooled = (hidden * m).sum(1) / m.sum(1).clamp(min=1)
            for (s, w), vec in zip(chunk, pooled.float().cpu().numpy()):
                sums[s] = sums.get(s, 0) + vec * len(w)
    return {seq_key(s): (sums[s] / len(s)).astype(np.float32) for s in seqs}


def get_embeddings(sequences: Iterable[str],
                   cache_path: str,
                   model_name: str = DEFAULT_PLM,
                   **embed_kwargs) -> np.ndarray:
    """Return an (N, D) matrix aligned with `sequences`, computing only what is
    missing from the cache at `cache_path` and updating it."""
    sequences = [clean_sequence(s) for s in sequences]
    cache = load_cache(cache_path)
    missing = [s for s in set(sequences) if seq_key(s) not in cache]
    if missing:
        cache.update(embed_sequences(missing, model_name=model_name, **embed_kwargs))
        save_cache(cache_path, cache)
    return np.stack([cache[seq_key(s)] for s in sequences]).astype(np.float32)
