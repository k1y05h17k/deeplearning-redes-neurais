import copy
import hashlib
from collections import Counter
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from deeplearning_redes_neurais.config import ConfigError, load_config
from deeplearning_redes_neurais.experiment import (
    ExperimentConfig,
    Loss,
    Optimizer,
    load_experiment_split,
    train_subset,
)
from deeplearning_redes_neurais.pipeline import PipelineError
from deeplearning_redes_neurais.splits import TEST, TRAIN, VAL, Row, write_csv

ROOT = Path(__file__).parents[2]
CONFIGS = sorted((ROOT / "configs").rglob("*.yaml"))

SCRATCH: dict[str, Any] = {
    "category": "COMPARATIVE",
    "group": "E1",
    "seed": 42,
    "split_sha256": "a" * 64,
    "model": {
        "architecture": "CNN_FROM_SCRATCH",
        "blocks": 4,
        "dense_units": 256,
        "activation": "relu",
        "dropout": 0.5,
        "l2": 0.0,
    },
    "optimizer": {"name": "adam"},
    "loss": {"name": "cross_entropy", "class_weights": False, "label_smoothing": 0.0},
    "training": {
        "batch_size": 32,
        "image_size": 224,
        "augmentation": True,
        "patience": 5,
        "train_fraction": 1.0,
        "phases": [{"trainable": "all", "max_epochs": 20, "learning_rate": 0.001}],
    },
}


def _phase(trainable: str) -> dict[str, Any]:
    return {"trainable": trainable, "max_epochs": 5, "learning_rate": 0.001}


def _transfer(*phases: str) -> dict[str, Any]:
    config = copy.deepcopy(SCRATCH)
    config["group"] = "E7"
    config["model"] = {"architecture": "RESNET50", "dropout": 0.0}
    config["training"]["phases"] = [_phase(phase) for phase in phases]
    return config


def _changed(path: str, value: object) -> dict[str, Any]:
    config = copy.deepcopy(SCRATCH)
    *parents, last = path.split(".")
    target: Any = config
    for key in parents:
        target = target[int(key)] if key.isdigit() else target[key]
    target[last] = value
    return config


def _field_paths(value: object, prefix: str = "") -> list[str]:
    if isinstance(value, list):
        return [
            path for i, item in enumerate(value) for path in _field_paths(item, f"{prefix}{i}.")
        ]
    if not isinstance(value, dict):
        return []
    paths = []
    for key, item in value.items():
        paths += [f"{prefix}{key}", *_field_paths(item, f"{prefix}{key}.")]
    return paths


def test_scratch_and_transfer_configurations_load() -> None:
    assert ExperimentConfig.model_validate(SCRATCH).model_dump(exclude_none=True) == SCRATCH
    for phases in (["head"], ["head", "conv5"], ["head", "all"], ["head", "conv5", "all"]):
        ExperimentConfig.model_validate(_transfer(*phases))


@pytest.mark.parametrize("path", _field_paths(SCRATCH))
def test_every_field_is_required(path: str) -> None:
    config = copy.deepcopy(SCRATCH)
    *parents, last = path.split(".")
    target: Any = config
    for key in parents:
        target = target[int(key)] if key.isdigit() else target[key]
    del target[last]

    with pytest.raises(ValidationError):
        ExperimentConfig.model_validate(config)


@pytest.mark.parametrize(
    "path", ["extra", "model.extra", "optimizer.extra", "loss.extra", "training.extra"]
)
def test_unknown_fields_are_refused(path: str) -> None:
    with pytest.raises(ValidationError, match="Extra inputs"):
        ExperimentConfig.model_validate(_changed(path, 1))


def test_unknown_phase_field_is_refused() -> None:
    with pytest.raises(ValidationError, match="Extra inputs"):
        ExperimentConfig.model_validate(_changed("training.phases.0.extra", 1))


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ("category", "preliminary"),
        ("group", "E10"),
        ("seed", "42"),
        ("seed", True),
        ("seed", -1),
        ("seed", 2**31),
        ("split_sha256", "A" * 64),
        ("split_sha256", "a" * 63),
        ("model.architecture", "VGG16"),
        ("model.blocks", 4.5),
        ("model.blocks", 0),
        ("model.blocks", 6),
        ("model.dense_units", 7),
        ("model.dense_units", 2049),
        ("model.activation", "tanh"),
        ("model.dropout", 1.0),
        ("model.dropout", -0.1),
        ("model.dropout", float("nan")),
        ("model.l2", -0.1),
        ("model.l2", 1.1),
        ("optimizer.name", "lion"),
        ("loss.name", "mse"),
        ("loss.class_weights", 1),
        ("loss.label_smoothing", 1.0),
        ("training.batch_size", 0),
        ("training.batch_size", 257),
        ("training.image_size", 31),
        ("training.image_size", 225),
        ("training.image_size", 512),
        ("training.augmentation", "true"),
        ("training.patience", 0),
        ("training.patience", 101),
        ("training.train_fraction", 0.0),
        ("training.train_fraction", 1.01),
        ("training.train_fraction", "0.1"),
        ("training.train_fraction", float("nan")),
        ("training.phases", []),
        ("training.phases.0.trainable", "conv4"),
        ("training.phases.0.max_epochs", 0),
        ("training.phases.0.max_epochs", 101),
        ("training.phases.0.learning_rate", 0.0),
        ("training.phases.0.learning_rate", 1.1),
        ("training.phases.0.learning_rate", "1e-3"),
        ("training.phases.0.learning_rate", float("inf")),
    ],
)
def test_wrong_type_or_out_of_range_is_refused(path: str, value: object) -> None:
    with pytest.raises(ValidationError):
        ExperimentConfig.model_validate(_changed(path, value))


@pytest.mark.parametrize(
    "options",
    [
        {"name": "sgd"},
        {"name": "adam", "momentum": 0.9},
        {"name": "adamw"},
        {"name": "sgd", "momentum": 0.9, "weight_decay": 0.01},
    ],
)
def test_optimizer_options_must_match_the_optimizer(options: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match=r"momentum|weight_decay"):
        Optimizer.model_validate(options)


@pytest.mark.parametrize(
    "options",
    [
        {"name": "sgd", "momentum": -0.1},
        {"name": "sgd", "momentum": 1.0},
        {"name": "adamw", "weight_decay": -0.1},
        {"name": "adamw", "weight_decay": 1.1},
    ],
)
def test_optimizer_options_out_of_range_are_refused(options: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        Optimizer.model_validate(options)


@pytest.mark.parametrize("gamma", [-1.0, 0.0, 10.1, float("nan")])
def test_focal_gamma_out_of_range_is_refused(gamma: float) -> None:
    with pytest.raises(ValidationError):
        Loss.model_validate(
            {"name": "focal", "class_weights": False, "label_smoothing": 0.0, "focal_gamma": gamma}
        )


def test_option_limits_are_inclusive_where_stated() -> None:
    Optimizer.model_validate({"name": "sgd", "momentum": 0.0})
    Optimizer.model_validate({"name": "adamw", "weight_decay": 0.0})
    Optimizer.model_validate({"name": "adamw", "weight_decay": 1.0})
    base = {"name": "focal", "class_weights": False, "label_smoothing": 0.0}
    Loss.model_validate({**base, "focal_gamma": 10.0})
    Loss.model_validate({**base, "focal_gamma": 0.001})


@pytest.mark.parametrize(
    ("key", "value"), [("dropout", 1.0), ("dropout", -0.1), ("dropout", "0"), ("extra", 1)]
)
def test_transfer_model_options_are_checked(key: str, value: object) -> None:
    config = _transfer("head")
    config["model"][key] = value
    with pytest.raises(ValidationError):
        ExperimentConfig.model_validate(config)


def test_optimizers_and_losses_accept_their_own_options() -> None:
    Optimizer.model_validate({"name": "sgd", "momentum": 0.9})
    Optimizer.model_validate({"name": "adamw", "weight_decay": 0.01})
    Optimizer.model_validate({"name": "rmsprop"})
    base = {"class_weights": True, "label_smoothing": 0.0}
    Loss.model_validate({"name": "focal", "focal_gamma": 2.0, **base})
    with pytest.raises(ValidationError, match="focal_gamma"):
        Loss.model_validate({"name": "focal", **base})
    with pytest.raises(ValidationError, match="focal_gamma"):
        Loss.model_validate({"name": "cross_entropy", "focal_gamma": 2.0, **base})


@pytest.mark.parametrize(
    "phases",
    [["all"], ["conv5"], ["conv5", "head"], ["head", "head"], ["head", "all", "conv5"]],
)
def test_transfer_phases_start_frozen_and_only_unfreeze(phases: list[str]) -> None:
    with pytest.raises(ValidationError, match="RESNET50"):
        ExperimentConfig.model_validate(_transfer(*phases))


@pytest.mark.parametrize("phases", [["head"], ["all", "all"], ["head", "all"]])
def test_scratch_has_a_single_phase(phases: list[str]) -> None:
    config = _changed("training.phases", [_phase(phase) for phase in phases])
    with pytest.raises(ValidationError, match="from scratch"):
        ExperimentConfig.model_validate(config)


@pytest.mark.parametrize(("category", "group"), [("FINAL", "E1"), ("COMPARATIVE", "FINAL")])
def test_final_category_and_group_go_together(category: str, group: str) -> None:
    config = {**SCRATCH, "category": category, "group": group}
    with pytest.raises(ValidationError, match="go together"):
        ExperimentConfig.model_validate(config)


def test_only_preliminary_runs_may_reduce_the_resolution() -> None:
    reduced = _changed("training.image_size", 64)
    ExperimentConfig.model_validate({**reduced, "category": "PRELIMINARY"})
    for size in (32, 224):
        ExperimentConfig.model_validate(
            {**_changed("training.image_size", size), "category": "PRELIMINARY"}
        )
    for size in (31, 225):
        with pytest.raises(ValidationError, match="image_size"):
            ExperimentConfig.model_validate(
                {**_changed("training.image_size", size), "category": "PRELIMINARY"}
            )
    with pytest.raises(ValidationError, match="224"):
        ExperimentConfig.model_validate(reduced)
    with pytest.raises(ValidationError, match="224"):
        ExperimentConfig.model_validate({**reduced, "category": "FINAL", "group": "FINAL"})


def test_load_config_reads_yaml(tmp_path: Path) -> None:
    path = tmp_path / "run.yaml"
    path.write_text(yaml.safe_dump(SCRATCH), encoding="utf-8")
    assert load_config(path, ExperimentConfig) == ExperimentConfig.model_validate(SCRATCH)

    path.write_text(yaml.safe_dump({**SCRATCH, "extra": 1}), encoding="utf-8")
    with pytest.raises(ConfigError, match="ExperimentConfig"):
        load_config(path, ExperimentConfig)


def test_there_are_versioned_configurations() -> None:
    assert CONFIGS


@pytest.mark.parametrize("path", CONFIGS, ids=lambda path: str(path.relative_to(ROOT)))
def test_versioned_configurations_are_valid_and_name_the_versioned_split(path: Path) -> None:
    config = load_config(path, ExperimentConfig)
    sidecar = ROOT / "reports/data/split-color.csv.sha256"
    assert config.split_sha256 == sidecar.read_text("utf-8").split()[0]


@pytest.fixture
def split(tmp_path: Path) -> Path:
    rows = [
        Row("a.jpg", "A", 0, "leaf-1", "mapped", "train", "1"),
        Row("b.jpg", "A", 0, "leaf-2", "mapped", "val", "2"),
    ]
    path = tmp_path / "split.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        write_csv(rows, stream)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_name("split.csv.sha256").write_text(f"{digest}  split.csv\n", encoding="utf-8")
    return path


def _config(digest: str) -> ExperimentConfig:
    return ExperimentConfig.model_validate({**SCRATCH, "split_sha256": digest})


def test_split_named_by_the_configuration_loads(split: Path) -> None:
    digest = hashlib.sha256(split.read_bytes()).hexdigest()
    assert [row.path for row in load_experiment_split(_config(digest), split)] == ["a.jpg", "b.jpg"]


def test_another_split_is_refused(split: Path) -> None:
    with pytest.raises(PipelineError, match="not the split of this configuration"):
        load_experiment_split(_config("b" * 64), split)


def test_altered_split_is_refused(split: Path) -> None:
    digest = hashlib.sha256(split.read_bytes()).hexdigest()
    with split.open("a", encoding="utf-8") as stream:
        stream.write("c.jpg,A,0,leaf-3,mapped,train,3\n")
    with pytest.raises(PipelineError, match="recorded sha256"):
        load_experiment_split(_config(digest), split)


def test_a_final_run_trains_on_the_whole_train_split() -> None:
    final = {**SCRATCH, "category": "FINAL", "group": "FINAL"}
    assert ExperimentConfig.model_validate(final).training.train_fraction == 1.0
    ExperimentConfig.model_validate(_changed("training.train_fraction", 0.1))
    with pytest.raises(ValidationError, match="whole train split"):
        ExperimentConfig.model_validate(
            {**_changed("training.train_fraction", 0.5), "category": "FINAL", "group": "FINAL"}
        )


def _row(path: str, split: str, leaf: str = "", label: int = 0) -> Row:
    return Row(path, "AB"[label], label, leaf or path, "mapped", split, path)


def _leaves(count_a: int, count_b: int) -> list[Row]:
    """Class A with `count_a` leaves of 2 images, class B with `count_b` of 3, plus val and test."""
    rows = [_row(f"a{i}-{j}", TRAIN, leaf=f"a{i}") for i in range(count_a) for j in range(2)]
    rows += [
        _row(f"b{i}-{j}", TRAIN, leaf=f"b{i}", label=1) for i in range(count_b) for j in range(3)
    ]
    return [*rows, _row("v", VAL, leaf="v"), _row("t", TEST, leaf="t", label=1)]


def test_the_train_subset_keeps_whole_leaves_of_every_class() -> None:
    rows = _leaves(20, 10)
    subset = train_subset(rows, 0.1, seed=3)
    assert {row.split for row in subset} == {TRAIN}
    assert Counter(row.label for row in subset) == {0: 4, 1: 3}  # 2 of 20 leaves, 1 of 10
    leaves = {row.leaf_id for row in subset}
    assert subset == [row for row in rows if row.leaf_id in leaves]  # whole leaves, split order
    tiny = train_subset(rows, 0.001, seed=3)
    assert Counter(row.label for row in tiny) == {0: 2, 1: 3}  # at least one leaf per class


def test_train_subsets_are_nested_and_follow_the_seed() -> None:
    rows = _leaves(40, 30)
    sizes = []
    previous: set[str] = set()
    for fraction in (0.1, 0.25, 0.5, 1.0):
        paths = {row.path for row in train_subset(rows, fraction, seed=5)}
        assert previous <= paths
        previous = paths
        sizes.append(len(paths))
    assert sizes == [8 + 9, 20 + 24, 40 + 45, 80 + 90]
    assert train_subset(rows, 1.0, seed=5) == [row for row in rows if row.split == TRAIN]
    assert train_subset(rows, 0.25, seed=5) == train_subset(rows, 0.25, seed=5)
    assert train_subset(rows, 0.25, seed=5) != train_subset(rows, 0.25, seed=6)


@pytest.mark.parametrize("fraction", [0.0, -0.1, 1.5])
def test_a_train_fraction_outside_zero_one_is_refused(fraction: float) -> None:
    with pytest.raises(PipelineError, match="fraction"):
        train_subset(_leaves(2, 2), fraction, seed=0)


def test_the_train_fraction_counts_images_not_leaves() -> None:
    # One leaf of 9 images and nine of 1: half the images is 9, half the leaves could be 5 images.
    rows = [_row(f"big-{j}", TRAIN, leaf="big") for j in range(9)]
    rows += [_row(f"small-{i}", TRAIN, leaf=f"small-{i}") for i in range(9)]
    for seed in range(20):
        subset = train_subset(rows, 0.5, seed)
        sizes = Counter(row.leaf_id for row in subset)
        assert len(subset) >= 9
        assert len(subset) - max(sizes.values()) < 9  # no more leaves than needed
