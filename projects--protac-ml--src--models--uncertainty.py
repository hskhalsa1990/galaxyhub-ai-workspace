"""MC-dropout helpers for epistemic uncertainty."""
from __future__ import annotations
from typing import Set

import torch
from torch import nn

_DROPOUT_TYPES = (nn.Dropout, nn.Dropout1d, nn.Dropout2d, nn.Dropout3d, nn.AlphaDropout)


def _output_dropouts(model: nn.Module) -> Set[int]:
    """ids of dropout layers that act directly on the model output.

    torchvision's MLP (the default classification head) ends with a Dropout after
    its last Linear. Left stochastic, it zeroes the output logit in ~p of the
    passes, which is noise rather than model uncertainty, so we keep it off.
    """
    head = getattr(model, 'head', None)
    if isinstance(head, nn.Sequential) and len(head) and isinstance(head[-1], _DROPOUT_TYPES):
        return {id(head[-1])}
    return set()


def _active_dropouts(model: nn.Module):
    skip = _output_dropouts(model)
    return [m for m in model.modules()
            if isinstance(m, _DROPOUT_TYPES) and m.p > 0 and id(m) not in skip]


def count_dropout_layers(model: nn.Module) -> int:
    """Number of dropout layers that MC-dropout will actually randomise."""
    return len(_active_dropouts(model))


def enable_mc_dropout(model: nn.Module) -> nn.Module:
    """Eval mode everywhere (so BatchNorm uses running stats), but hidden dropout
    layers stay stochastic."""
    model.eval()
    for m in _active_dropouts(model):
        m.train()
    return model


@torch.no_grad()
def mc_dropout_logits(model: nn.Module, batch, n_samples: int = 20) -> torch.Tensor:
    """Run `n_samples` stochastic forward passes; returns outputs (S, B, K)."""
    enable_mc_dropout(model)
    out = []
    for _ in range(n_samples):
        y = model(batch)
        out.append(y.reshape(y.shape[0], -1))
    model.eval()
    return torch.stack(out)
