"""Shared pytest setup."""

import pytest

from deeplearning_redes_neurais.device import select_device


def pytest_configure(config: pytest.Config) -> None:
    # Cap VRAM before any test touches TensorFlow, whatever the selection or order (ADR-0004).
    select_device()
