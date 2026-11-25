"""Training by phases and run records (T-024). Synthetic images, CPU, no network."""

import hashlib
import json
import os
import signal
import time
from pathlib import Path
from typing import Any

import keras
import numpy as np
import pytest
import tensorflow as tf

from deeplearning_redes_neurais import training
from deeplearning_redes_neurais.evaluation import EvaluationError, predict_split
from deeplearning_redes_neurais.experiment import ExperimentConfig, Phase, train_subset
from deeplearning_redes_neurais.pipeline import PipelineError, load_split
from deeplearning_redes_neurais.runs import (
    PROGRESS_FILE,
    RUN_FILE,
    ExperimentMetadata,
    Progress,
    RunError,
    load_run,
    read_progress,
    start_run,
    write_progress,
)
from deeplearning_redes_neurais.splits import Row, write_csv
from deeplearning_redes_neurais.training import (
    Provenance,
    TrainingStopped,
    _Monitor,
    class_names,
    fit_phases,
    make_optimizer,
    run_experiment,
)

NAMES = ["Apple___healthy", "Apple___scab", "Grape___rot"]
COLORS = [(40, 160, 40), (150, 120, 40), (90, 40, 110)]
SIZE = 32


@pytest.fixture
def data(tmp_path: Path) -> tuple[Path, Path, str]:
    """Twelve train and six val PNGs per run: one color per class, with noise."""
    rng = np.random.default_rng(0)
    dataset = tmp_path / "dataset"
    rows = []
    for label, (name, color) in enumerate(zip(NAMES, COLORS, strict=True)):
        folder = dataset / "raw/color" / name
        folder.mkdir(parents=True)
        for index in range(6):
            split = "val" if index >= 4 else "train"
            noise = rng.integers(-30, 30, (SIZE, SIZE, 3))
            image = np.clip(np.array(color) + noise, 0, 255).astype(np.uint8)
            path = folder / f"{index}.png"
            path.write_bytes(tf.io.encode_png(image).numpy())
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            relative = f"raw/color/{name}/{index}.png"
            rows.append(Row(relative, name, label, f"{name}-{index}", "mapped", split, digest))
    split = tmp_path / "split.csv"
    with split.open("w", encoding="utf-8", newline="") as stream:
        write_csv(rows, stream)
    split_sha = hashlib.sha256(split.read_bytes()).hexdigest()
    split.with_name("split.csv.sha256").write_text(f"{split_sha}  split.csv\n", "utf-8")
    return split, dataset, split_sha


def _config(split_sha: str, **training_changes: Any) -> ExperimentConfig:
    values: dict[str, Any] = {
        "category": "PRELIMINARY",
        "group": "BASELINE",
        "seed": 7,
        "split_sha256": split_sha,
        "model": {
            "architecture": "CNN_FROM_SCRATCH",
            "blocks": 1,
            "dense_units": 8,
            "activation": "relu",
            "dropout": 0.0,
            "l2": 0.0,
        },
        "optimizer": {"name": "adam"},
        "loss": {"name": "cross_entropy", "class_weights": False, "label_smoothing": 0.0},
        "training": {
            "batch_size": 4,
            "image_size": SIZE,
            "augmentation": True,
            "patience": 2,
            "train_fraction": 1.0,
            "phases": [{"trainable": "all", "max_epochs": 2, "learning_rate": 0.01}],
            **training_changes,
        },
    }
    return ExperimentConfig.model_validate(values)


def _transfer(split_sha: str) -> ExperimentConfig:
    payload = _config(split_sha).model_dump(mode="json")
    payload["model"] = {"architecture": "RESNET50", "dropout": 0.0}
    payload["training"]["phases"] = [
        {"trainable": "head", "max_epochs": 1, "learning_rate": 0.01},
        {"trainable": "conv5", "max_epochs": 1, "learning_rate": 0.001},
    ]
    return ExperimentConfig.model_validate(payload)


def _provenance(split_sha: str, **changes: Any) -> Provenance:
    values: dict[str, Any] = {
        "commit": "a" * 40,
        "dirty": True,
        "gate_1_passed": False,
        "data_hashes": {"split.csv": split_sha},
        **changes,
    }
    return Provenance(**values)


def _run(data: tuple[Path, Path, str], tmp_path: Path, run_id: str = "r1", **kwargs: Any) -> Path:
    split, dataset, split_sha = data
    config = kwargs.pop("config", None) or _config(split_sha)
    provenance = kwargs.pop("provenance", None) or _provenance(split_sha)
    return run_experiment(
        config,
        split,
        dataset,
        tmp_path / "experiments",
        tmp_path / "artifacts",
        run_id,
        provenance,
        force_cpu=True,
        **kwargs,
    )


def test_a_transfer_run_records_its_phases_weights_and_machine(
    data: tuple[Path, Path, str], tmp_path: Path
) -> None:
    directory = _run(data, tmp_path, config=_transfer(data[2]))

    run = load_run(directory)
    assert isinstance(run, ExperimentMetadata)
    assert run.phase_epochs == [1, 1]
    head, conv5 = run.trainable_parameters
    assert head == 2048 * 3 + 3 and conv5 > head
    assert set(run.history) == {"loss", "val_loss", "val_f1_macro", "val_accuracy"}
    assert run.metrics["val_loss"] == min(run.history["val_loss"])
    # The selection metric of the kept epoch is the one measured again on the saved weights.
    assert run.history["val_f1_macro"][run.best_epoch] == pytest.approx(run.metrics["val_f1_macro"])
    assert run.history["val_accuracy"][run.best_epoch] == pytest.approx(run.metrics["val_accuracy"])
    weights = tmp_path / "artifacts/r1/model.keras"
    assert run.weights_sha256 == hashlib.sha256(weights.read_bytes()).hexdigest()
    assert {"cpu", "cores", "ram_gib", "gpus", "vram_gib", "kernel", "rocm"} <= run.hardware.keys()
    assert run.device == "/CPU:0"
    assert read_progress(directory).status == "COMPLETE"
    assert read_progress(directory).elapsed_seconds == run.duration_seconds
    evaluation = json.loads((directory / "evaluation.json").read_text("utf-8"))
    assert evaluation["split"] == "val" and evaluation["classes"] == NAMES
    assert sum(map(sum, evaluation["confusion"])) == 6
    assert evaluation["f1_macro"] == run.metrics["val_f1_macro"]


def test_the_saved_model_gives_the_recorded_metrics(
    data: tuple[Path, Path, str], tmp_path: Path
) -> None:
    directory = _run(data, tmp_path)
    run = load_run(directory)
    assert isinstance(run, ExperimentMetadata)
    model = keras.models.load_model(tmp_path / "artifacts/r1/model.keras", safe_mode=True)
    split, dataset, _ = data
    rows = training.load_experiment_split(_config(data[2]), split)
    labels, probabilities = predict_split(model, rows, dataset, "val", batch_size=4, size=SIZE)
    assert training.evaluate(labels, probabilities, NAMES)["f1_macro"] == pytest.approx(
        run.metrics["val_f1_macro"]
    )


def test_the_same_seed_gives_the_same_run(data: tuple[Path, Path, str], tmp_path: Path) -> None:
    first, second = (load_run(_run(data, tmp_path, run_id)) for run_id in ("r1", "r2"))
    assert isinstance(first, ExperimentMetadata) and isinstance(second, ExperimentMetadata)
    assert first.history == second.history
    assert first.metrics == second.metrics


def test_a_run_trains_only_on_its_train_subset(
    data: tuple[Path, Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    trained: list[str] = []
    real_dataset = training.image_dataset

    def spy(rows: Any, dataset_dir: Path, split: str, **kwargs: Any) -> Any:
        if split == "train":
            trained.extend(row.path for row in rows if row.split == "train")
        return real_dataset(rows, dataset_dir, split, **kwargs)

    weighted: list[int] = []
    real_weights = training.balanced_class_weights

    def weights_spy(labels: list[int], classes: int) -> Any:
        weighted.extend(labels)
        return real_weights(labels, classes)

    monkeypatch.setattr(training, "image_dataset", spy)
    monkeypatch.setattr(training, "balanced_class_weights", weights_spy)
    config = _config(data[2], train_fraction=0.5).model_copy(
        update={"loss": _config(data[2]).loss.model_copy(update={"class_weights": True})}
    )
    metadata = load_run(_run(data, tmp_path, config=config))
    assert isinstance(metadata, ExperimentMetadata)

    subset = train_subset(load_split(data[0]), 0.5, config.seed)
    assert len(subset) == 6 and trained == [row.path for row in subset]
    assert weighted == [row.label for row in subset]
    digest = hashlib.sha256("\n".join(trained).encode()).hexdigest()
    assert metadata.data_hashes["train_subset"] == digest


def _scripted_monitor(model: Any, losses: list[float], patience: int) -> tuple[_Monitor, list]:
    """A monitor whose validation loss follows `losses`; records the weights at each epoch."""
    snapshots: list[list[np.ndarray]] = []
    labels = [0, 1, 2]

    def predict() -> np.ndarray:
        snapshots.append(model.get_weights())
        # Cross-entropy of the true class is the scripted loss when that class has p = exp(-loss).
        p = np.exp(-losses[len(snapshots) - 1])
        rows = np.full((3, 3), (1 - p) / 2)
        rows[np.arange(3), labels] = p
        return rows

    def loss(truth: Any, probabilities: Any) -> Any:
        return keras.losses.sparse_categorical_crossentropy(truth, probabilities)

    monitor = _Monitor(predict, labels, NAMES, loss, patience, np.inf, lambda _: None, 0.0)
    return monitor, snapshots


def _tiny(phases: list[dict[str, Any]]) -> tuple[ExperimentConfig, Any, Any]:
    """A two-weight model and a config with `phases`, bypassing the one-phase rule of model A."""
    config = _config("b" * 64)
    training_config = config.training.model_copy(
        update={"phases": [Phase.model_validate(phase) for phase in phases]}
    )
    config = config.model_copy(update={"training": training_config})
    model = keras.Sequential([keras.Input((2,)), keras.layers.Dense(3, activation="softmax")])
    train = tf.data.Dataset.from_tensor_slices(([[0.0, 1.0]] * 4, [0, 1, 2, 0])).batch(2)
    return config, model, train


def test_early_stopping_follows_the_validation_loss_and_keeps_the_best_weights() -> None:
    config, model, train = _tiny([{"trainable": "all", "max_epochs": 10, "learning_rate": 0.1}])
    monitor, snapshots = _scripted_monitor(model, [1.0, 0.5, 0.7, 0.8, 0.1], patience=2)

    outcome = fit_phases(config, model, train, monitor, None)

    assert outcome.phase_epochs == [4]  # epochs 3 and 4 do not improve on epoch 2
    assert outcome.best_epoch == 1
    assert outcome.history["val_loss"] == pytest.approx([1.0, 0.5, 0.7, 0.8], abs=1e-6)
    for kept, best in zip(model.get_weights(), snapshots[1], strict=True):
        np.testing.assert_array_equal(kept, best)


def test_each_phase_starts_from_the_best_weights_of_the_one_before() -> None:
    # Phase 2 barely moves the weights, so its first validation sees where it started.
    config, model, train = _tiny(
        [
            {"trainable": "all", "max_epochs": 3, "learning_rate": 0.1},
            {"trainable": "all", "max_epochs": 3, "learning_rate": 1e-12},
        ]
    )
    # Patience 1. Phase 1: best at epoch 1, stops after epoch 2. Phase 2: 0.9, 0.4, 0.6; stops.
    monitor, snapshots = _scripted_monitor(model, [0.5, 0.2, 0.3, 0.9, 0.4, 0.6], patience=1)

    outcome = fit_phases(config, model, train, monitor, None)

    assert outcome.phase_epochs == [3, 3]
    assert outcome.best_epoch == 1  # phase 2 never beats phase 1
    for start, best in zip(snapshots[3], snapshots[1], strict=True):
        np.testing.assert_allclose(start, best, rtol=0, atol=1e-6)
    for kept, best in zip(model.get_weights(), snapshots[1], strict=True):
        np.testing.assert_array_equal(kept, best)


def test_the_best_weights_of_an_earlier_phase_are_kept() -> None:
    # Phase 2 trains with a large step, so its weights differ from phase 1's best.
    phase = {"trainable": "all", "max_epochs": 2, "learning_rate": 0.5}
    config, model, train = _tiny([phase, phase])
    monitor, snapshots = _scripted_monitor(model, [0.9, 0.1, 0.8, 0.7], patience=5)

    outcome = fit_phases(config, model, train, monitor, None)

    assert (outcome.phase_epochs, outcome.best_epoch) == ([2, 2], 1)
    assert not np.array_equal(snapshots[3][0], snapshots[1][0])
    for kept, best in zip(model.get_weights(), snapshots[1], strict=True):
        np.testing.assert_array_equal(kept, best)


def test_validation_loss_includes_the_weight_penalty() -> None:
    config, _, train = _tiny([{"trainable": "all", "max_epochs": 1, "learning_rate": 0.1}])
    model = keras.Sequential(
        [
            keras.Input((2,)),
            keras.layers.Dense(
                3, activation="softmax", kernel_regularizer=keras.regularizers.L2(0.5)
            ),
        ]
    )
    monitor, _ = _scripted_monitor(model, [1.0], patience=1)

    fit_phases(config, model, train, monitor, None)

    penalty = sum(float(loss) for loss in model.losses)
    assert penalty > 0.01
    assert monitor.history["val_loss"] == pytest.approx([1.0 + penalty], abs=1e-5)


def test_the_epoch_history_records_macro_f1_and_accuracy() -> None:
    # Unbalanced on purpose: macro F1 (0.25) differs from weighted F1 (0.45). Everything is
    # predicted as class 0, so class 0 has precision 3/5, recall 1, F1 0.75; the others F1 0.
    labels = [0, 0, 0, 1, 2]
    probabilities = np.tile([0.8, 0.1, 0.1], (5, 1))
    model = keras.Sequential([keras.Input((2,)), keras.layers.Dense(3, activation="softmax")])
    monitor = _Monitor(
        lambda: probabilities,
        labels,
        NAMES,
        keras.losses.sparse_categorical_crossentropy,
        1,
        np.inf,
        lambda _: None,
        0.0,
    )
    monitor.set_model(model)

    monitor.on_epoch_end(0, {"loss": 1.0})

    assert monitor.history["val_f1_macro"] == pytest.approx([0.25])
    assert monitor.history["val_accuracy"] == pytest.approx([0.6])
    assert monitor.history["val_loss"] == pytest.approx(
        [-(3 * np.log(0.8) + 2 * np.log(0.1)) / 5], abs=1e-5
    )


@pytest.mark.parametrize("weighted", [False, True])
def test_class_weights_reach_the_fit(
    data: tuple[Path, Path, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    weighted: bool,
) -> None:
    received = []
    original = training.fit_phases

    def spy(config: Any, model: Any, train: Any, monitor: Any, class_weight: Any) -> Any:
        received.append(class_weight)
        return original(config, model, train, monitor, class_weight)

    monkeypatch.setattr(training, "fit_phases", spy)
    payload = _config(data[2]).model_dump(mode="json")
    payload["loss"]["class_weights"] = weighted
    _run(data, tmp_path, config=ExperimentConfig.model_validate(payload))

    # Four train images per class: balanced weights are all 1.
    assert received == [{0: 1.0, 1: 1.0, 2: 1.0} if weighted else None]


def test_fit_phases_passes_the_class_weights_to_every_fit() -> None:
    phase = {"trainable": "all", "max_epochs": 1, "learning_rate": 0.1}
    config, model, train = _tiny([phase, phase])
    monitor, _ = _scripted_monitor(model, [1.0, 0.5], patience=1)
    received = []
    fit = model.fit

    def spy(*args: Any, **kwargs: Any) -> Any:
        received.append(kwargs.get("class_weight"))
        return fit(*args, **kwargs)

    model.fit = spy
    weights = {0: 0.5, 1: 2.0, 2: 1.0}
    fit_phases(config, model, train, monitor, weights)
    assert received == [weights, weights]


def test_every_phase_is_compiled_without_xla() -> None:
    # XLA's autotuner fails on ROCm for the last, smaller batch (T-025 smoke).
    phase = {"trainable": "all", "max_epochs": 1, "learning_rate": 0.1}
    config, model, train = _tiny([phase, phase])
    monitor, _ = _scripted_monitor(model, [1.0, 0.5], patience=1)
    received = []
    compile_ = model.compile

    def spy(*args: Any, **kwargs: Any) -> Any:
        received.append(kwargs.get("jit_compile"))
        return compile_(*args, **kwargs)

    model.compile = spy
    fit_phases(config, model, train, monitor, None)
    assert received == [False, False]


def test_a_non_finite_training_loss_fails_the_run() -> None:
    _, model, _ = _tiny([{"trainable": "all", "max_epochs": 3, "learning_rate": 0.1}])
    monitor, _ = _scripted_monitor(model, [1.0, 1.0, 1.0], patience=2)
    monitor.set_model(model)
    monitor.on_train_batch_end(0, {"loss": float("nan")})
    assert monitor.stopped is not None and monitor.stopped.status == "FAILED"


def test_a_non_finite_epoch_metric_fails_the_run_and_is_not_kept() -> None:
    _, model, _ = _tiny([{"trainable": "all", "max_epochs": 3, "learning_rate": 0.1}])
    monitor, _ = _scripted_monitor(model, [1.0], patience=2)
    monitor.set_model(model)
    monitor.on_epoch_end(0, {"loss": float("inf")})
    assert monitor.stopped is not None and monitor.stopped.status == "FAILED"
    assert monitor.history == {}


def _assert_not_a_result(tmp_path: Path, status: str) -> Progress:
    directory = tmp_path / "experiments/r1"
    assert not (directory / RUN_FILE).exists()
    progress = read_progress(directory)
    assert progress.status == status
    assert progress.elapsed_seconds > 0
    return progress


def test_a_nan_loss_is_marked_failed_and_not_recorded(
    data: tuple[Path, Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def nan_loss(config: Any, classes: int) -> Any:
        return lambda labels, probabilities: tf.reduce_sum(probabilities, axis=-1) * np.nan

    monkeypatch.setattr(training, "make_loss", nan_loss)
    with pytest.raises(TrainingStopped, match="non-finite"):
        _run(data, tmp_path)
    _assert_not_a_result(tmp_path, "FAILED")


def test_a_run_is_cut_when_the_budget_runs_out(
    data: tuple[Path, Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(training, "check_budget", lambda root, category, group: 1e-9)
    with pytest.raises(TrainingStopped, match="budget"):
        _run(data, tmp_path)
    _assert_not_a_result(tmp_path, "OVER_BUDGET")


def test_a_budget_spent_by_the_final_prediction_is_not_recorded(
    data: tuple[Path, Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = {"offset": 0.0}
    real_predict = training.predict_split

    def slow_predict(*args: Any, **kwargs: Any) -> Any:
        clock["offset"] = 10 * 3600.0  # the final prediction outlasts any budget
        return real_predict(*args, **kwargs)

    fake_time = type(
        "FakeTime", (), {"monotonic": staticmethod(lambda: time.monotonic() + clock["offset"])}
    )
    monkeypatch.setattr(training, "time", fake_time)
    monkeypatch.setattr(training, "predict_split", slow_predict)
    with pytest.raises(TrainingStopped, match="budget"):
        _run(data, tmp_path)
    _assert_not_a_result(tmp_path, "OVER_BUDGET")
    assert not (tmp_path / "artifacts/r1").exists()


def test_an_interrupted_run_is_marked_and_not_recorded(
    data: tuple[Path, Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def interrupt(*args: Any, **kwargs: Any) -> Any:
        raise KeyboardInterrupt

    monkeypatch.setattr(training, "fit_phases", interrupt)
    with pytest.raises(KeyboardInterrupt):
        _run(data, tmp_path)
    progress = read_progress(tmp_path / "experiments/r1")
    assert (progress.status, progress.reason) == ("INTERRUPTED", "KeyboardInterrupt")
    assert not (tmp_path / "experiments/r1" / RUN_FILE).exists()


def test_an_error_during_training_fails_the_run(
    data: tuple[Path, Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def out_of_memory(*args: Any, **kwargs: Any) -> Any:
        raise tf.errors.ResourceExhaustedError(None, None, "OOM when allocating tensor")

    monkeypatch.setattr(training, "fit_phases", out_of_memory)
    with pytest.raises(tf.errors.ResourceExhaustedError):
        _run(data, tmp_path)
    progress = read_progress(tmp_path / "experiments/r1")
    assert progress.status == "FAILED"
    assert progress.reason.startswith("ResourceExhaustedError: OOM")
    assert not (tmp_path / "experiments/r1" / RUN_FILE).exists()


def test_the_machine_is_described_before_training(
    data: tuple[Path, Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unreadable(*args: Any, **kwargs: Any) -> Any:
        raise ValueError("unexpected sysfs")

    monkeypatch.setattr(training, "describe_machine", unreadable)
    with pytest.raises(ValueError, match="sysfs"):
        _run(data, tmp_path)
    assert not (tmp_path / "experiments/r1").exists()
    assert not (tmp_path / "artifacts/r1").exists()


def test_a_spent_budget_refuses_the_run_before_it_starts(
    data: tuple[Path, Path, str], tmp_path: Path
) -> None:
    spent = start_run(tmp_path / "experiments", "old", "PRELIMINARY", "BASELINE")
    write_progress(
        spent,
        Progress(
            category="PRELIMINARY", group="BASELINE", status="FAILED", elapsed_seconds=4 * 3600
        ),
    )
    with pytest.raises(RunError, match="PRELIMINARY budget"):
        _run(data, tmp_path)
    assert not (tmp_path / "experiments/r1").exists()


def test_a_split_other_than_the_configured_one_is_refused_before_training(
    data: tuple[Path, Path, str], tmp_path: Path
) -> None:
    with pytest.raises(PipelineError, match="not the split of this configuration"):
        _run(data, tmp_path, config=_config("c" * 64), provenance=_provenance("c" * 64))
    assert not (tmp_path / "experiments").exists()


def test_a_final_run_from_a_dirty_tree_is_refused_before_training(
    data: tuple[Path, Path, str], tmp_path: Path
) -> None:
    payload = _config(data[2]).model_dump(mode="json")
    payload |= {"category": "FINAL", "group": "FINAL"}
    payload["training"]["image_size"] = 224
    with pytest.raises(RunError, match="clean working tree"):
        _run(data, tmp_path, config=ExperimentConfig.model_validate(payload))
    assert not (tmp_path / "experiments").exists()


def test_data_hashes_must_name_the_split(data: tuple[Path, Path, str], tmp_path: Path) -> None:
    with pytest.raises(RunError, match="data_hashes"):
        _run(data, tmp_path, provenance=_provenance(data[2], data_hashes={"x": "d" * 64}))
    assert not (tmp_path / "experiments").exists()


def test_a_run_id_is_never_trained_twice(data: tuple[Path, Path, str], tmp_path: Path) -> None:
    (tmp_path / "artifacts/r1").mkdir(parents=True)
    with pytest.raises(RunError, match="already exists"):
        _run(data, tmp_path)
    assert not (tmp_path / "experiments").exists()


def test_the_test_split_is_never_evaluated_here(data: tuple[Path, Path, str]) -> None:
    split, dataset, split_sha = data
    rows = training.load_experiment_split(_config(split_sha), split)
    with pytest.raises(EvaluationError, match="Gate 8"):
        predict_split(None, rows, dataset, "test", batch_size=4, size=SIZE)


@pytest.mark.parametrize(
    ("name", "options", "kind"),
    [
        ("adam", {}, keras.optimizers.Adam),
        ("adamw", {"weight_decay": 0.01}, keras.optimizers.AdamW),
        ("rmsprop", {}, keras.optimizers.RMSprop),
        ("sgd", {"momentum": 0.9}, keras.optimizers.SGD),
    ],
)
def test_optimizers_follow_the_configuration(
    name: str, options: dict[str, Any], kind: type
) -> None:
    config = _config("b" * 64).optimizer.model_validate({"name": name, **options})
    optimizer = make_optimizer(config, 0.25)
    assert type(optimizer) is kind
    assert float(optimizer.learning_rate) == 0.25
    if name == "sgd":
        assert optimizer.momentum == 0.9
    if name == "adamw":
        assert optimizer.weight_decay == 0.01


def test_class_names_come_from_the_labels() -> None:
    rows = [
        Row(f"p{i}", name, i, f"l{i}", "mapped", "train", str(i)) for i, name in enumerate("ab")
    ]
    assert class_names(rows) == ["a", "b"]
    with pytest.raises(ValueError, match=r"0\.\.N-1"):
        class_names(rows[1:])


def test_cli_trains_and_reports_errors(
    data: tuple[Path, Path, str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    split, dataset, split_sha = data
    config = tmp_path / "config.yaml"
    config.write_text(json.dumps(_config(split_sha).model_dump(mode="json")), "utf-8")
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", "utf-8")
    common = [
        str(config),
        "--commit",
        "a" * 40,
        "--dirty",
        "--split",
        str(split),
        "--dataset",
        str(dataset),
        "--manifest",
        str(manifest),
        "--experiments",
        str(tmp_path / "experiments"),
        "--artifacts",
        str(tmp_path / "artifacts"),
        "--cpu",
    ]
    assert training.main([*common, "--run-id", "cli"]) == 0
    run = load_run(tmp_path / "experiments/cli")
    assert run.data_hashes == {
        "split.csv": split_sha,
        "manifest.json": hashlib.sha256(b"{}").hexdigest(),
        "train_subset": hashlib.sha256(
            "\n".join(row.path for row in load_split(split) if row.split == "train").encode()
        ).hexdigest(),
    }
    assert training.main([*common, "--run-id", "cli"]) == 1
    assert "already exists" in capsys.readouterr().err
    assert (tmp_path / "experiments/cli" / PROGRESS_FILE).exists()


def test_sigterm_marks_the_run_interrupted(
    data: tuple[Path, Path, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def terminated(*args: Any, **kwargs: Any) -> Any:
        os.kill(os.getpid(), signal.SIGTERM)
        raise AssertionError("SIGTERM did not stop the run")

    split, dataset, split_sha = data
    config = tmp_path / "config.yaml"
    config.write_text(json.dumps(_config(split_sha).model_dump(mode="json")), "utf-8")
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", "utf-8")
    monkeypatch.setattr(training, "fit_phases", terminated)
    before = signal.getsignal(signal.SIGTERM)

    code = training.main(
        [
            str(config),
            "--run-id",
            "r1",
            "--commit",
            "a" * 40,
            "--split",
            str(split),
            "--dataset",
            str(dataset),
            "--manifest",
            str(manifest),
            "--experiments",
            str(tmp_path / "experiments"),
            "--artifacts",
            str(tmp_path / "artifacts"),
            "--cpu",
        ]
    )

    assert code == 128 + signal.SIGTERM
    assert "INTERRUPTED" in capsys.readouterr().err
    progress = read_progress(tmp_path / "experiments/r1")
    assert (progress.status, progress.reason) == ("INTERRUPTED", "Terminated")
    assert not (tmp_path / "experiments/r1" / RUN_FILE).exists()
    assert signal.getsignal(signal.SIGTERM) == before
    assert signal.getsignal(signal.SIGTERM) is not training._terminate
