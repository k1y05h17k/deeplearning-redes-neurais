"""Select a supported PyTorch device."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from torch import device


def select_device(*, force_cpu: bool = False) -> device:
    import torch

    if not force_cpu and torch.version.hip is not None and torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")
