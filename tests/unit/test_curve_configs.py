"""Learning-curve and seed configurations of T-029 (ADR-0006: winners at 10/25/50%, 3 seeds)."""

from __future__ import annotations

from pathlib import Path

import pytest

from deeplearning_redes_neurais.config import load_config
from deeplearning_redes_neurais.experiment import ExperimentConfig

ROOT = Path(__file__).resolve().parents[2]
CURVE = ROOT / "configs" / "curve"
WINNERS = {"a": "e5-focal.yaml", "b": "e7-full-finetune.yaml"}  # T-027 and T-028
CONFIGS = sorted(CURVE.glob("*.yaml"))


def _load(path: Path) -> ExperimentConfig:
    return load_config(path, ExperimentConfig)


def _base(path: Path) -> Path:
    first = path.read_text("utf-8").splitlines()[0]
    assert first.startswith("# base: ")
    return (path.parent / first.removeprefix("# base: ")).resolve()


def test_the_curve_has_two_fractions_and_two_extra_seeds_per_model() -> None:
    assert {path.stem for path in CONFIGS} == {
        f"{model}-{kind}"
        for model in WINNERS
        for kind in ("frac-0.25", "frac-0.5", "seed-43", "seed-44")
    }


@pytest.mark.parametrize("path", CONFIGS, ids=lambda path: path.name)
def test_a_curve_run_is_the_winner_with_only_the_fraction_or_the_seed_changed(path: Path) -> None:
    model, kind, value = path.stem.split("-", 2)
    base = _base(path)
    assert base == (ROOT / "configs" / "comparative" / WINNERS[model]).resolve()
    config, winner = _load(path), _load(base)
    assert config.category == "COMPARATIVE"
    if kind == "frac":
        assert (config.training.train_fraction, config.seed) == (float(value), 42)
    else:
        assert (config.training.train_fraction, config.seed) == (0.1, int(value))
    expected = winner.model_dump()
    expected["seed"] = config.seed
    expected["training"]["train_fraction"] = config.training.train_fraction
    assert config.model_dump() == expected
