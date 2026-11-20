"""Seed Python and PyTorch random number generators."""

import random


def set_seed(seed: int) -> None:
    """Seed generators without forcing deterministic kernels."""
    import torch

    torch.manual_seed(seed)
    random.seed(seed)
