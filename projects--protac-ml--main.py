from __future__ import annotations
import os
import sys
from typing import Any, Dict, Set, Optional, Union

# Make the src-relative imports (data.*, models.*, utils.*) work from the repo root.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

from utils.lightning_compat import pl
from utils.lightning_compat import LightningCLI, ArgsType, LightningArgumentParser


from jsonargparse import (
    ActionConfigFile,
    ArgumentParser,
    class_from_function,
)

# simple demo classes for your convenience
from data.protac_dataloader import PROTACDataModule
from models.wrapper_model import WrapperModel, ProtacModel # noqa: F401
from models.smiles_encoder.mlp.rdkit_fp_model import RDKitFingerprintEncoder # noqa: F401


def cli_main():
    cli = LightningCLI(
        ProtacModel,
        PROTACDataModule,
        # subclass_mode_model=True,
        seed_everything_default=42,
        parser_kwargs={'parser_mode': 'omegaconf'},
        save_config_kwargs={'overwrite': True},
    )


if __name__ == '__main__':
    cli_main()