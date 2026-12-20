from __future__ import annotations
from typing import List

from utils.lightning_compat import pl
import torch
from torch import nn


class POIEmbeddingEncoder(pl.LightningModule):

    def __init__(self,
                 input_size: int = 480,
                 embedding_size: int = 64,
                 dropout: float = 0.3,
                 ):
        """Project precomputed protein language model embeddings of the POI.

        Expects `x_in['poi_seq']` to hold fixed ESM-2 embeddings, which
        `ProtacDataset` provides when built with `poi_plm_embeddings=<cache.npz>`.
        The dropout layer also enables MC-dropout uncertainty estimates.

        Args:
            input_size (int, optional): PLM embedding size (480 for esm2_t12_35M, 320 for esm2_t6_8M, 1280 for esm2_t33_650M). Defaults to 480.
            embedding_size (int, optional): Output embedding size. Defaults to 64.
            dropout (float, optional): Dropout probability. Defaults to 0.3.
        """
        super().__init__()
        self.embedding_size = embedding_size
        self.proj = nn.Sequential(
            nn.Linear(input_size, embedding_size),
            nn.BatchNorm1d(embedding_size),
            nn.ReLU(),
            nn.Dropout(dropout),
        )

    def forward(self, x_in):
        return self.proj(x_in['poi_seq'].float())

    def get_embedding_size(self):
        return self.embedding_size
