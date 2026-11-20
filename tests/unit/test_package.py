"""Smoke test: the package is importable inside the environment."""

import deeplearning_redes_neurais


def test_package_exposes_version() -> None:
    assert deeplearning_redes_neurais.__version__ == "0.1.0"
