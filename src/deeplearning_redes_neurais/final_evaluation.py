"""Evaluate frozen runs on the test split, once, after Gate 8 (T-031, ADR-0006).

Usage: python -m deeplearning_redes_neurais.final_evaluation RUN_ID [RUN_ID ...] --gate-8-passed
           [--split CSV] [--dataset DIR] [--experiments DIR] [--artifacts DIR] [--cpu]

For each run: the weights must be those recorded in its `run.json` (frozen); every test image is
decoded first, and any file that does not decode stops the evaluation with its name; then the model
predicts the test split and `test_evaluation.json` is written next to `run.json`. A run that already
has that file is refused: the test is read once and nothing is tuned from it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from deeplearning_redes_neurais.evaluation import EvaluationError, evaluate
from deeplearning_redes_neurais.experiment import ExperimentConfig, load_experiment_split
from deeplearning_redes_neurais.runs import RunError, read_progress
from deeplearning_redes_neurais.splits import TEST, Row

RESULT_FILE = "test_evaluation.json"

Predict = Callable[[Any, Sequence[Row], Path, int, int], Any]
Decode = Callable[[Sequence[Row], Path], list[str]]


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def class_names(rows: Sequence[Row]) -> list[str]:
    names = {row.label: row.class_name for row in rows}
    if sorted(names) != list(range(len(names))) or len(set(names.values())) != len(names):
        raise EvaluationError("labels must be 0..N-1 with one class name each")
    return [names[label] for label in range(len(names))]


def undecodable(rows: Sequence[Row], dataset_dir: Path) -> list[str]:
    """Paths of the test images that TensorFlow cannot decode as 3-channel images."""
    import tensorflow as tf

    failed = []
    for row in rows:
        if row.split != TEST:
            continue
        try:
            tf.io.decode_image(
                tf.io.read_file(str(dataset_dir / row.path)), channels=3, expand_animations=False
            )
        except (tf.errors.OpError, OSError):
            failed.append(row.path)
    return failed


def predict_test(model: Any, rows: Sequence[Row], dataset_dir: Path, batch: int, size: int) -> Any:
    from deeplearning_redes_neurais.pipeline import image_dataset

    dataset = image_dataset(
        rows, dataset_dir, TEST, batch_size=batch, seed=0, size=size, final_evaluation=True
    )
    return model.predict(dataset, verbose=0)


def evaluate_run(
    run_id: str,
    rows: Sequence[Row],
    dataset_dir: Path,
    experiments: Path,
    artifacts: Path,
    *,
    gate_8_passed: bool,
    load_model: Callable[[Path], Any],
    decode_check: Decode = undecodable,
    predict: Predict = predict_test,
    device: str = "unknown",
) -> dict[str, Any]:
    """Evaluate one frozen run on the test split and write its `test_evaluation.json`."""
    if gate_8_passed is not True:
        raise RunError("the test split is read only after Gate 8")
    directory = experiments / run_id
    target = directory / RESULT_FILE
    if target.exists():
        raise RunError(f"{run_id} was already evaluated on the test split")
    if read_progress(directory).status != "COMPLETE":
        raise RunError(f"{run_id} is not COMPLETE")
    record = json.loads((directory / "run.json").read_text("utf-8"))
    config = ExperimentConfig.model_validate(record["config"])
    model_path = artifacts / run_id / "model.keras"
    if sha256_of(model_path) != record["weights_sha256"]:
        raise RunError(f"{model_path} is not the model recorded by {run_id}")
    test_rows = [row for row in rows if row.split == TEST]
    if not test_rows:
        raise EvaluationError("no images in the test split")
    started = time.monotonic()
    failed = decode_check(test_rows, dataset_dir)
    if failed:
        raise EvaluationError(f"{len(failed)} test images do not decode, e.g. {failed[:5]}")
    decode_seconds = time.monotonic() - started
    names = class_names(rows)
    started = time.monotonic()
    probabilities = predict(
        load_model(model_path),
        test_rows,
        dataset_dir,
        config.training.batch_size,
        config.training.image_size,
    )
    predict_seconds = time.monotonic() - started
    result = evaluate([row.label for row in test_rows], probabilities, names)
    if result["images"] != len(test_rows):
        raise EvaluationError("the predictions do not cover the test split")
    evaluation = {
        "split": TEST,
        "run_id": run_id,
        "category": record["category"],
        "train_fraction": config.training.train_fraction,
        "weights_sha256": record["weights_sha256"],
        "split_sha256": config.split_sha256,
        "gate_8_passed": True,
        "device": device,
        "decoded_images": len(test_rows),
        "decode_seconds": decode_seconds,
        "predict_seconds": predict_seconds,
        "evaluated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "classes": names,
        **result,
    }
    with target.open("x", encoding="utf-8") as stream:  # never overwrite: the test is read once
        stream.write(json.dumps(evaluation, indent=2) + "\n")
    return evaluation


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m deeplearning_redes_neurais.final_evaluation")
    parser.add_argument("run_ids", nargs="+")
    parser.add_argument("--gate-8-passed", action="store_true")
    parser.add_argument("--split", type=Path, default=Path("reports/data/split-color.csv"))
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/raw/plantvillage/9e97599868962bd0079b8db4b7f1efa9185fa1e7"),
    )
    parser.add_argument("--experiments", type=Path, default=Path("experiments"))
    parser.add_argument("--artifacts", type=Path, default=Path("artifacts/runs"))
    parser.add_argument("--cpu", action="store_true", help="predict on the CPU even with a GPU")
    args = parser.parse_args(argv)
    if not args.gate_8_passed:
        print("error: the test split is read only after Gate 8 (--gate-8-passed)", file=sys.stderr)
        return 1
    import keras

    from deeplearning_redes_neurais.device import select_device

    device = select_device(force_cpu=args.cpu)
    for run_id in args.run_ids:
        try:
            record = json.loads((args.experiments / run_id / "run.json").read_text("utf-8"))
            config = ExperimentConfig.model_validate(record["config"])
            rows = load_experiment_split(config, args.split)
            result = evaluate_run(
                run_id,
                rows,
                args.dataset,
                args.experiments,
                args.artifacts,
                gate_8_passed=True,
                load_model=lambda path: keras.models.load_model(path, compile=False),
                device=str(device),
            )
        except (RunError, EvaluationError, OSError, ValueError) as error:
            print(f"error: {run_id}: {error}", file=sys.stderr)
            return 1
        print(
            f"{run_id}: test F1 macro {result['f1_macro']:.4f}, accuracy {result['accuracy']:.4f}, "
            f"{result['images']} images"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
