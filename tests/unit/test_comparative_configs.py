"""The comparative configurations follow the fichas of T-026 (ADR-0006: one factor at a time)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from deeplearning_redes_neurais.config import load_config
from deeplearning_redes_neurais.experiment import ExperimentConfig, ScratchModel

ROOT = Path(__file__).resolve().parents[2]
COMPARATIVE = ROOT / "configs" / "comparative"
SPLIT_SHA256 = ROOT / "reports" / "data" / "split-color.csv.sha256"

# What each group may change against its base (a dotted prefix of the configuration).
VARIABLE = {
    "E1": ("model.blocks",),
    "E2": ("model.dense_units",),
    "E3": ("model.activation",),
    "E4": ("model.dropout", "model.l2"),
    "E5": ("loss.",),
    # The learning rate follows the optimizer; the single phase of model A stays one phase.
    "E6": ("optimizer.", "training.phases.0.learning_rate"),
    "E7": ("training.phases",),
    "E8": ("training.augmentation",),
}
CONFIGS = sorted(COMPARATIVE.glob("*.yaml"))


def _flat(value: Any, prefix: str = "") -> dict[str, Any]:
    if isinstance(value, list):
        value = dict(enumerate(value))  # phases become training.phases.<index>.<field>
    if not isinstance(value, dict):
        return {prefix.rstrip("."): value}
    flat: dict[str, Any] = {}
    for key, item in value.items():
        flat |= _flat(item, f"{prefix}{key}.")
    return flat


def _load(path: Path) -> ExperimentConfig:
    return load_config(path, ExperimentConfig)


def _base(path: Path) -> Path | None:
    first = path.read_text("utf-8").splitlines()[0]
    return COMPARATIVE / first.removeprefix("# base: ") if first.startswith("# base: ") else None


def test_the_baselines_and_the_variants_that_depend_only_on_them_exist() -> None:
    names = {path.name for path in CONFIGS}
    assert {"baseline-a.yaml", "baseline-b.yaml"} <= names
    assert any(name.startswith("e1-") for name in names)
    assert any(name.startswith("e7-") for name in names)


@pytest.mark.parametrize("path", CONFIGS, ids=lambda path: path.name)
def test_a_comparative_run_uses_the_protocol_of_the_sample(path: Path) -> None:
    config = _load(path)
    assert config.category == "COMPARATIVE"
    assert config.seed == 42
    assert config.split_sha256 == SPLIT_SHA256.read_text("utf-8").split()[0]
    assert config.training.train_fraction == 0.1
    epochs = sum(phase.max_epochs for phase in config.training.phases)
    # Gate 7: up to 20 epochs for model A and 10 for model B on the sample.
    assert epochs == (20 if isinstance(config.model, ScratchModel) else 10)


@pytest.mark.parametrize("path", CONFIGS, ids=lambda path: path.name)
def test_a_variant_changes_only_the_variable_of_its_group(path: Path) -> None:
    config, base = _load(path), _base(path)
    if path.name.startswith("baseline-"):
        assert config.group == "BASELINE"
        assert base is None
        return
    assert path.name.split("-")[0].upper() == config.group
    assert base is not None
    assert base.is_file()
    before = _flat(_load(base).model_dump(exclude={"group"}))
    after = _flat(config.model_dump(exclude={"group"}))
    changed = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
    assert changed
    assert all(key.startswith(VARIABLE[config.group]) for key in changed), changed


def test_the_baselines_are_those_of_adr_0006() -> None:
    a, b = _load(COMPARATIVE / "baseline-a.yaml"), _load(COMPARATIVE / "baseline-b.yaml")
    assert a.model.model_dump() == {
        "architecture": "CNN_FROM_SCRATCH",
        "blocks": 4,
        "dense_units": 256,
        "activation": "relu",
        "dropout": 0.5,
        "l2": 0.0,
    }
    assert b.model.model_dump() == {"architecture": "RESNET50", "dropout": 0.2}
    for config in (a, b):
        assert config.optimizer.model_dump() == {
            "name": "adam",
            "momentum": None,
            "weight_decay": None,
        }
        assert config.loss.model_dump() == {
            "name": "cross_entropy",
            "class_weights": False,
            "label_smoothing": 0.0,
            "focal_gamma": None,
        }
        assert config.training.augmentation is True
    assert [(p.trainable, p.max_epochs, p.learning_rate) for p in a.training.phases] == [
        ("all", 20, 0.001)
    ]
    assert [(p.trainable, p.max_epochs, p.learning_rate) for p in b.training.phases] == [
        ("head", 4, 0.001),
        ("conv5", 6, 0.0001),
    ]
