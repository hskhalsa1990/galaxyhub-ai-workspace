from __future__ import annotations

from utils.lightning_compat import pl
import torch
from torch import nn


class DescriptorEncoder(pl.LightningModule):

    def __init__(self,
                 input_size: int,
                 embedding_size: int = 64,
                 dropout: float = 0.2,
                 ):
        """Project RDKit descriptor features (already scaled by `utils.descriptors`).

        Expects `x_in['descriptors']`, which `ProtacDataset` provides when built with
        `descriptors=<descriptors.npz>`. `input_size` must equal the number of descriptors
        stored in that file (`len(names)`, about 200 for RDKit's full set).

        Args:
            input_size (int): Number of RDKit descriptors.
            embedding_size (int, optional): Output embedding size. Defaults to 64.
            dropout (float, optional): Dropout probability. Defaults to 0.2.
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
        return self.proj(x_in['descriptors'].float())

    def get_embedding_size(self):
        return self.embedding_size
