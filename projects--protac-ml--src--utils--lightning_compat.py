"""Single place that resolves Lightning imports across versions.

Lightning 2.x ships as `lightning` (preferred); the older `pytorch_lightning`
namespace is the fallback so the current pinned environment keeps working.
Modules should import from here instead of from either package directly.
"""
from __future__ import annotations

try:  # Lightning >= 2.1 unified package
    import lightning.pytorch as pl
    from lightning.pytorch import LightningModule, LightningDataModule, Trainer
    from lightning.pytorch.callbacks import Callback
    from lightning.pytorch.cli import (LightningCLI, ArgsType,
                                       LightningArgumentParser, SaveConfigCallback)
    from lightning.pytorch.utilities import move_data_to_device
    BACKEND = 'lightning'
except ImportError:  # fall back to the pinned pytorch_lightning
    import pytorch_lightning as pl
    from pytorch_lightning import LightningModule, LightningDataModule, Trainer
    from pytorch_lightning.callbacks import Callback
    from pytorch_lightning.cli import (LightningCLI, ArgsType,
                                       LightningArgumentParser, SaveConfigCallback)
    from pytorch_lightning.utilities import move_data_to_device
    BACKEND = 'pytorch_lightning'

__all__ = ['pl', 'LightningModule', 'LightningDataModule', 'Trainer', 'Callback',
           'LightningCLI', 'ArgsType', 'LightningArgumentParser', 'SaveConfigCallback',
           'move_data_to_device', 'BACKEND']
