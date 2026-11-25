"""Train one experiment by phases and record it (T-024, ADR-0006).

Usage: python -m deeplearning_redes_neurais.training <config.yaml> --run-id ID --commit SHA
           [--dirty]
           [--gate-1-passed] [--split CSV] [--dataset DIR] [--manifest JSON] [--experiments DIR]
           [--artifacts DIR] [--weights H5] [--cpu]

Early stopping reads the validation loss; the kept weights are those of the lowest validation loss
over all phases. Validation is predicted once per epoch, and its loss and F1 macro come from those
predictions. The test split is never read here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import signal
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import keras
import numpy as np
import tensorflow as tf

from deeplearning_redes_neurais.config import load_config
from deeplearning_redes_neurais.device import select_device
from deeplearning_redes_neurais.evaluation import EvaluationError, evaluate, predict_split
from deeplearning_redes_neurais.experiment import (
    ExperimentConfig,
    Optimizer,
    ScratchModel,
    load_experiment_split,
    train_subset,
)
from deeplearning_redes_neurais.losses import balanced_class_weights, make_loss
from deeplearning_redes_neurais.models import (
    build_scratch,
    build_transfer,
    count_parameters,
    set_phase,
)
from deeplearning_redes_neurais.pipeline import image_dataset
from deeplearning_redes_neurais.runs import (
    ExperimentMetadata,
    RunError,
    check_budget,
    check_category,
    describe_machine,
    finish_run,
    read_progress,
    start_run,
    write_progress,
)
from deeplearning_redes_neurais.seeding import set_seed
from deeplearning_redes_neurais.splits import TRAIN, VAL, Row


class Terminated(BaseException):
    """SIGTERM (`docker stop`, a kill): raised so the run is marked INTERRUPTED like Ctrl-C."""


def _terminate(signum: int, frame: object) -> None:
    raise Terminated


class TrainingStopped(RuntimeError):
    """The run ended without a result: non-finite values or the budget ran out."""

    def __init__(self, status: str, reason: str) -> None:
        super().__init__(reason)
        self.status = status


def make_optimizer(config: Optimizer, learning_rate: float) -> Any:
    if config.name == "adam":
        return keras.optimizers.Adam(learning_rate)
    if config.name == "adamw":
        return keras.optimizers.AdamW(learning_rate, weight_decay=config.weight_decay)
    if config.name == "rmsprop":
        return keras.optimizers.RMSprop(learning_rate)
    return keras.optimizers.SGD(learning_rate, momentum=config.momentum)


def class_names(rows: Sequence[Row]) -> list[str]:
    """Class names by label; labels must be 0..N-1, each with one name."""
    names = {row.label: row.class_name for row in rows}
    if sorted(names) != list(range(len(names))) or len(set(names.values())) != len(names):
        raise ValueError("labels must be 0..N-1 with one class name each")
    return [names[label] for label in range(len(names))]


class _Monitor(keras.callbacks.Callback):  # type: ignore[misc]  # Keras is untyped
    """Validation, early stopping, best weights, budget and progress, in one place.

    Keras callbacks run in order on the same logs; keeping this together makes the order explicit.
    `predict` returns the validation probabilities; `report` receives the elapsed seconds.
    """

    def __init__(
        self,
        predict: Callable[[], Any],
        labels: list[int],
        names: list[str],
        loss: Callable[[Any, Any], Any],
        patience: int,
        deadline: float,
        report: Callable[[float], None],
        started: float,
    ) -> None:
        super().__init__()
        self.predict, self.labels, self.names, self.loss = predict, labels, names, loss
        self.patience, self.deadline, self.report, self.started = (
            patience,
            deadline,
            report,
            started,
        )
        self.history: dict[str, list[float]] = {}
        self.best_loss, self.best_epoch = math.inf, -1
        self.best_weights: list[Any] | None = None
        self.stopped: TrainingStopped | None = None
        self.begin_phase()

    def begin_phase(self) -> None:
        self.phase_best, self.wait = math.inf, 0
        self.phase_weights: list[Any] | None = None

    def _stop(self, status: str, reason: str) -> None:
        self.stopped = TrainingStopped(status, reason)
        self.model.stop_training = True

    def on_train_batch_end(self, batch: int, logs: dict[str, Any] | None = None) -> None:
        loss = (logs or {}).get("loss")
        if loss is not None and not math.isfinite(float(loss)):
            self._stop("FAILED", "non-finite training loss")
        elif time.monotonic() >= self.deadline:
            self._stop("OVER_BUDGET", "the GPU budget ran out")

    def on_epoch_end(self, epoch: int, logs: dict[str, Any] | None = None) -> None:
        if self.stopped is not None:
            return
        probabilities = self.predict()
        try:
            result = evaluate(self.labels, probabilities, self.names)
        except EvaluationError as error:
            self._stop("FAILED", f"validation: {error}")
            return
        # The training loss on validation plus the weight penalty, like Keras' own val_loss.
        penalty = sum(float(loss) for loss in self.model.losses)
        val_loss = float(np.mean(self.loss(tf.constant(self.labels), probabilities))) + penalty
        values = {
            "loss": float((logs or {}).get("loss", math.nan)),
            "val_loss": val_loss,
            "val_f1_macro": result["f1_macro"],
            "val_accuracy": result["accuracy"],
        }
        if not all(math.isfinite(value) for value in values.values()):
            self._stop("FAILED", "non-finite metric at the end of an epoch")
            return
        for key, value in values.items():
            self.history.setdefault(key, []).append(value)
        if val_loss < self.phase_best:
            self.phase_best, self.phase_weights, self.wait = val_loss, self.model.get_weights(), 0
        else:
            self.wait += 1
            if self.wait >= self.patience:
                self.model.stop_training = True
        if val_loss < self.best_loss:
            self.best_loss, self.best_weights = val_loss, self.phase_weights
            self.best_epoch = len(self.history["val_loss"]) - 1
        self.report(time.monotonic() - self.started)


@dataclass(frozen=True)
class Outcome:
    model: Any
    history: dict[str, list[float]]
    phase_epochs: list[int]
    best_epoch: int
    parameters: int
    trainable_parameters: list[int]


def fit_phases(
    config: ExperimentConfig,
    model: Any,
    train: Any,
    monitor: _Monitor,
    class_weight: dict[int, float] | None,
) -> Outcome:
    """Run each phase from the best weights of the one before; keep the best weights overall."""
    phase_epochs, trainable = [], []
    for phase in config.training.phases:
        if not isinstance(config.model, ScratchModel):
            set_phase(model, phase.trainable)
        # XLA off: on ROCm its autotuner fails on the last, smaller batch (T-025 smoke); the
        # T-015 throughput was measured without it too.
        model.compile(
            make_optimizer(config.optimizer, phase.learning_rate), monitor.loss, jit_compile=False
        )
        trainable.append(count_parameters(model)[1])
        before = len(monitor.history.get("val_loss", []))
        monitor.begin_phase()
        model.fit(
            train,
            epochs=phase.max_epochs,
            callbacks=[monitor],
            class_weight=class_weight,
            verbose=2,
        )
        if monitor.stopped is not None:
            raise monitor.stopped
        phase_epochs.append(len(monitor.history["val_loss"]) - before)
        model.set_weights(monitor.phase_weights)
    model.set_weights(monitor.best_weights)
    return Outcome(
        model=model,
        history=monitor.history,
        phase_epochs=phase_epochs,
        best_epoch=monitor.best_epoch,
        parameters=count_parameters(model)[0],
        trainable_parameters=trainable,
    )


def build_model(config: ExperimentConfig, classes: int, weights: Path | None) -> Any:
    size = config.training.image_size
    if isinstance(config.model, ScratchModel):
        return build_scratch(config.model, size, classes)
    return build_transfer(config.model, size, classes, weights=weights)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


@dataclass(frozen=True)
class Provenance:
    commit: str
    dirty: bool
    gate_1_passed: bool
    data_hashes: dict[str, str]


def run_experiment(
    config: ExperimentConfig,
    split: Path,
    dataset_dir: Path,
    experiments: Path,
    artifacts: Path,
    run_id: str,
    provenance: Provenance,
    *,
    weights: Path | None = None,
    force_cpu: bool = False,
) -> Path:
    """Train and record one run and return its directory. A failed run is not a result."""
    rows = load_experiment_split(config, split)
    check_category(config.category, dirty=provenance.dirty, gate_1_passed=provenance.gate_1_passed)
    if config.split_sha256 not in provenance.data_hashes.values():
        raise RunError("data_hashes must include the split")
    left = check_budget(experiments, config.category, config.group)
    device = select_device(force_cpu=force_cpu)
    names = class_names(rows)
    subset = train_subset(rows, config.training.train_fraction, config.seed)
    subset_sha256 = hashlib.sha256("\n".join(row.path for row in subset).encode()).hexdigest()
    # Described before training: a surprise here must not cost the hours of a finished run.
    hardware = describe_machine()
    target = artifacts / run_id
    if target.exists():
        raise RunError(f"{target} already exists")
    directory = start_run(experiments, run_id, config.category, config.group)
    started = time.monotonic()

    def report(elapsed: float, status: str = "RUNNING", reason: str = "") -> None:
        progress = read_progress(directory)
        write_progress(
            directory,
            progress.model_copy(
                update={"status": status, "elapsed_seconds": elapsed, "reason": reason}
            ),
        )

    try:
        set_seed(config.seed)
        training = config.training
        with tf.device(device):
            model = build_model(config, len(names), weights)
            train = image_dataset(
                subset,
                dataset_dir,
                TRAIN,
                batch_size=training.batch_size,
                seed=config.seed,
                size=training.image_size,
                augmented=training.augmentation,
                cache=True,
            )
            labels = [row.label for row in rows if row.split == VAL]
            validation = image_dataset(
                rows,
                dataset_dir,
                VAL,
                batch_size=training.batch_size,
                seed=config.seed,
                size=training.image_size,
                cache=True,
            )
            class_weight = (
                balanced_class_weights([row.label for row in subset], len(names))
                if config.loss.class_weights
                else None
            )
            monitor = _Monitor(
                predict=lambda: model.predict(validation, verbose=0),
                labels=labels,
                names=names,
                loss=make_loss(config.loss, len(names)),
                patience=training.patience,
                deadline=started + left,
                report=report,
                started=started,
            )
            outcome = fit_phases(config, model, train, monitor, class_weight)
            labels, probabilities = predict_split(
                outcome.model,
                rows,
                dataset_dir,
                VAL,
                batch_size=training.batch_size,
                size=training.image_size,
            )
        result = evaluate(labels, probabilities, names)
        # The batch check cannot see the last validation pass or the final prediction.
        if time.monotonic() >= started + left:
            raise TrainingStopped("OVER_BUDGET", "the GPU budget ran out")
        duration = time.monotonic() - started
        target.mkdir(parents=True)
        # Saved uncompiled: the loss is a closure that `load_model` could not rebuild.
        saved = build_model(config, len(names), None)
        saved.set_weights(outcome.model.get_weights())
        saved.save(target / "model.keras")
        best = outcome.best_epoch
        metadata = ExperimentMetadata(
            seed=config.seed,
            config=config.model_dump(mode="json"),
            commit=provenance.commit,
            dirty=provenance.dirty,
            data_hashes={**provenance.data_hashes, "train_subset": subset_sha256},
            device=device,
            duration_seconds=duration,
            metrics={
                "val_accuracy": result["accuracy"],
                "val_f1_macro": result["f1_macro"],
                "val_f1_weighted": result["f1_weighted"],
                "val_cross_entropy": result["cross_entropy"],
                "val_loss": outcome.history["val_loss"][best],
            },
            category=config.category,
            group=config.group,
            split_sha256=config.split_sha256,
            gate_1_passed=provenance.gate_1_passed,
            parameters=outcome.parameters,
            trainable_parameters=outcome.trainable_parameters,
            history=outcome.history,
            phase_epochs=outcome.phase_epochs,
            best_epoch=best,
            weights_sha256=_sha256(target / "model.keras"),
            hardware=hardware,
        )
        evaluation = {"split": VAL, "classes": names, **result}
        finish_run(
            directory,
            metadata,
            {"evaluation.json": (json.dumps(evaluation, indent=2) + "\n").encode("utf-8")},
        )
    except TrainingStopped as stopped:
        report(time.monotonic() - started, stopped.status, str(stopped))
        raise
    except Exception as error:
        report(time.monotonic() - started, "FAILED", f"{type(error).__name__}: {error}"[:500])
        raise
    except BaseException as error:  # Ctrl-C, SIGTERM (`Terminated`)
        report(time.monotonic() - started, "INTERRUPTED", type(error).__name__)
        raise
    return directory


def main(argv: Sequence[str] | None = None) -> int:
    from deeplearning_redes_neurais.weights import FILENAME

    parser = argparse.ArgumentParser(prog="python -m deeplearning_redes_neurais.training")
    parser.add_argument("config", type=Path)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--dirty", action="store_true")
    parser.add_argument("--gate-1-passed", action="store_true")
    parser.add_argument("--split", type=Path, default=Path("reports/data/split-color.csv"))
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/raw/plantvillage/9e97599868962bd0079b8db4b7f1efa9185fa1e7"),
    )
    parser.add_argument("--manifest", type=Path, default=Path("data/raw-manifest.json"))
    parser.add_argument("--experiments", type=Path, default=Path("experiments"))
    parser.add_argument("--artifacts", type=Path, default=Path("artifacts/runs"))
    parser.add_argument("--weights", type=Path, default=Path("artifacts/pretrained") / FILENAME)
    parser.add_argument("--cpu", action="store_true", help="train on the CPU even with a GPU")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config, ExperimentConfig)
        provenance = Provenance(
            commit=args.commit,
            dirty=args.dirty,
            gate_1_passed=args.gate_1_passed,
            data_hashes={
                args.split.name: config.split_sha256,
                args.manifest.name: _sha256(args.manifest),
            },
        )
        previous = signal.signal(signal.SIGTERM, _terminate)
        try:
            directory = run_experiment(
                config,
                args.split,
                args.dataset,
                args.experiments,
                args.artifacts,
                args.run_id,
                provenance,
                weights=args.weights,
                force_cpu=args.cpu,
            )
        finally:
            signal.signal(signal.SIGTERM, previous)
    except Terminated:
        print(f"error: run {args.run_id} INTERRUPTED: terminated", file=sys.stderr)
        return 128 + signal.SIGTERM
    except TrainingStopped as stopped:
        print(f"error: run {args.run_id} {stopped.status}: {stopped}", file=sys.stderr)
        return 1
    except (RunError, OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"run recorded in {directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
