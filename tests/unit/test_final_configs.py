"""The FINAL configurations of T-029 are the winners on the whole train split (ADR-0006)."""

from __future__ import annotations

from pathlib import Path

import pytest

from deeplearning_redes_neurais.config import load_config
from deeplearning_redes_neurais.experiment import ExperimentConfig

ROOT = Path(__file__).resolve().parents[2]
FINAL = ROOT / "configs" / "final"
WINNERS = {"a": "e5-focal.yaml", "b": "e7-full-finetune.yaml"}  # T-027 and T-028


def _load(path: Path) -> ExperimentConfig:
    return load_config(path, ExperimentConfig)


def test_there_is_one_final_configuration_per_model() -> None:
    assert {path.stem for path in FINAL.glob("*.yaml")} == set(WINNERS)


@pytest.mark.parametrize("model", sorted(WINNERS))
def test_a_final_run_is_the_winner_on_the_whole_train_split(model: str) -> None:
    path = FINAL / f"{model}.yaml"
    first = path.read_text("utf-8").splitlines()[0]
    assert first == f"# base: ../comparative/{WINNERS[model]}"
    config = _load(path)
    winner = _load(ROOT / "configs" / "comparative" / WINNERS[model])
    assert (config.category, config.group, config.seed) == ("FINAL", "FINAL", 42)
    assert config.training.train_fraction == 1
    expected = winner.model_dump()
    expected |= {"category": "FINAL", "group": "FINAL"}
    expected["training"]["train_fraction"] = 1.0
    assert config.model_dump() == expected
