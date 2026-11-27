"""Leaf thumbnails for the report notebook (T-035): one train image per class and, for each frozen
run, seeded examples of right and wrong predictions on the validation split.

Usage: python -m deeplearning_redes_neurais.samples RUN_ID [RUN_ID ...] --out DIR
           [--split CSV] [--dataset DIR] [--experiments DIR] [--artifacts DIR]
           [--seed N] [--per-kind N]

The test split is never read (ADR-0006): its evaluation keeps only aggregates, so the examples
come from validation, drawn with a fixed seed, not picked by hand. The weights must be those
recorded in `run.json`; the validation metrics recomputed here are written next to the recorded
ones. Writes `DIR/samples.json` and small JPEGs under `DIR/gallery/` and `DIR/predictions/<run>/`.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from deeplearning_redes_neurais.evaluation import EvaluationError, evaluate
from deeplearning_redes_neurais.experiment import ExperimentConfig, load_experiment_split
from deeplearning_redes_neurais.final_evaluation import class_names, sha256_of
from deeplearning_redes_neurais.runs import RunError, read_progress
from deeplearning_redes_neurais.splits import TEST, TRAIN, VAL, Row

THUMBNAIL = 128
QUALITY = 85
OUTPUT = "samples.json"

Predict = Callable[[Any, Sequence[Row], Path, int, int], Any]
Thumbnail = Callable[[Path, Path], None]


def write_thumbnail(source: Path, target: Path) -> None:
    """A THUMBNAIL-pixel JPEG of `source` (aspect ratio kept)."""
    import tensorflow as tf

    image = tf.io.decode_image(tf.io.read_file(str(source)), channels=3, expand_animations=False)
    image = tf.image.resize(image, [THUMBNAIL, THUMBNAIL], preserve_aspect_ratio=True)
    data = tf.io.encode_jpeg(tf.cast(tf.round(image), tf.uint8), quality=QUALITY)
    target.parent.mkdir(parents=True, exist_ok=True)
    tf.io.write_file(str(target), data)


def predict_val(model: Any, rows: Sequence[Row], dataset_dir: Path, batch: int, size: int) -> Any:
    from deeplearning_redes_neurais.pipeline import image_dataset

    dataset = image_dataset(rows, dataset_dir, VAL, batch_size=batch, seed=0, size=size)
    return model.predict(dataset, verbose=0)


def gallery(
    rows: Sequence[Row], dataset_dir: Path, out: Path, *, seed: int, thumbnail: Thumbnail
) -> list[dict[str, Any]]:
    """One train image per class, drawn with `seed`, in label order."""
    by_label: dict[int, list[Row]] = {}
    for row in rows:
        if row.split == TRAIN:
            by_label.setdefault(row.label, []).append(row)
    draw = random.Random(seed)  # noqa: S311 - a reproducible draw, not a secret
    items = []
    for label in sorted(by_label):
        row = draw.choice(sorted(by_label[label], key=lambda r: r.path))
        file = f"gallery/{label:02d}.jpg"
        thumbnail(dataset_dir / row.path, out / file)
        items.append(
            {"file": file, "label": label, "class_name": row.class_name, "source_path": row.path}
        )
    return items


def examples(
    run_id: str,
    rows: Sequence[Row],
    dataset_dir: Path,
    experiments: Path,
    artifacts: Path,
    out: Path,
    *,
    load_model: Callable[[Path], Any],
    seed: int,
    per_kind: int,
    thumbnail: Thumbnail,
    predict: Predict = predict_val,
) -> dict[str, Any]:
    """Predict validation with the frozen run; keep `per_kind` right and `per_kind` wrong cases."""
    directory = experiments / run_id
    if read_progress(directory).status != "COMPLETE":
        raise RunError(f"{run_id} is not COMPLETE")
    record = json.loads((directory / "run.json").read_text("utf-8"))
    config = ExperimentConfig.model_validate(record["config"])
    model_path = artifacts / run_id / "model.keras"
    if sha256_of(model_path) != record["weights_sha256"]:
        raise RunError(f"{model_path} is not the model recorded by {run_id}")
    val_rows = [row for row in rows if row.split == VAL]
    if not val_rows:
        raise EvaluationError("no images in the validation split")
    names = class_names(rows)
    probabilities = predict(
        load_model(model_path),
        val_rows,
        dataset_dir,
        config.training.batch_size,
        config.training.image_size,
    )
    result = evaluate([row.label for row in val_rows], probabilities, names)
    if result["images"] != len(val_rows):
        raise EvaluationError("the predictions do not cover the validation split")
    predicted = [int(label) for label in np.asarray(probabilities).argmax(axis=1)]
    right = [i for i, row in enumerate(val_rows) if predicted[i] == row.label]
    wrong = [i for i, row in enumerate(val_rows) if predicted[i] != row.label]
    draw = random.Random(seed)  # noqa: S311 - a reproducible draw, not a secret
    chosen = sorted(draw.sample(right, min(per_kind, len(right))))
    chosen += sorted(draw.sample(wrong, min(per_kind, len(wrong))))
    cases = []
    for number, index in enumerate(chosen):
        row = val_rows[index]
        file = f"predictions/{run_id}/{number:02d}.jpg"
        thumbnail(dataset_dir / row.path, out / file)
        cases.append(
            {
                "file": file,
                "true": row.class_name,
                "predicted": names[predicted[index]],
                "probability": float(probabilities[index][predicted[index]]),
                "probability_true": float(probabilities[index][row.label]),
                "correct": predicted[index] == row.label,
                "source_path": row.path,
            }
        )
    metrics = record["metrics"]
    return {
        "run_id": run_id,
        "category": record["category"],
        "train_fraction": config.training.train_fraction,
        "weights_sha256": record["weights_sha256"],
        "split": VAL,
        "images": len(val_rows),
        "errors": len(wrong),
        "recomputed": {"accuracy": result["accuracy"], "f1_macro": result["f1_macro"]},
        "recorded": {"accuracy": metrics["val_accuracy"], "f1_macro": metrics["val_f1_macro"]},
        "examples": cases,
    }


def build(
    run_ids: Sequence[str],
    rows: Sequence[Row],
    dataset_dir: Path,
    experiments: Path,
    artifacts: Path,
    out: Path,
    *,
    load_model: Callable[[Path], Any],
    seed: int = 42,
    per_kind: int = 8,
    thumbnail: Thumbnail = write_thumbnail,
    predict: Predict = predict_val,
) -> dict[str, Any]:
    """Write the thumbnails and `samples.json` under `out`; no test row is ever touched."""
    usable = [row for row in rows if row.split != TEST]
    bundle = {
        "seed": seed,
        "thumbnail_pixels": THUMBNAIL,
        "gallery": gallery(usable, dataset_dir, out, seed=seed, thumbnail=thumbnail),
        "predictions": [
            examples(
                run_id,
                usable,
                dataset_dir,
                experiments,
                artifacts,
                out,
                load_model=load_model,
                seed=seed,
                per_kind=per_kind,
                thumbnail=thumbnail,
                predict=predict,
            )
            for run_id in run_ids
        ],
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / OUTPUT).write_text(json.dumps(bundle, indent=1, sort_keys=True) + "\n", "utf-8")
    return bundle


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m deeplearning_redes_neurais.samples")
    parser.add_argument("run_ids", nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--split", type=Path, default=Path("reports/data/split-color.csv"))
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/raw/plantvillage/9e97599868962bd0079b8db4b7f1efa9185fa1e7"),
    )
    parser.add_argument("--experiments", type=Path, default=Path("experiments"))
    parser.add_argument("--artifacts", type=Path, default=Path("artifacts/runs"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--per-kind", type=int, default=8)
    args = parser.parse_args(argv)
    import keras

    try:
        record = json.loads((args.experiments / args.run_ids[0] / "run.json").read_text("utf-8"))
        rows = load_experiment_split(ExperimentConfig.model_validate(record["config"]), args.split)
        bundle = build(
            args.run_ids,
            rows,
            args.dataset,
            args.experiments,
            args.artifacts,
            args.out,
            load_model=lambda path: keras.models.load_model(path, compile=False),
            seed=args.seed,
            per_kind=args.per_kind,
        )
    except (RunError, EvaluationError, OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    for run in bundle["predictions"]:
        print(
            f"{run['run_id']}: val F1 macro recomputed {run['recomputed']['f1_macro']:.4f} "
            f"(recorded {run['recorded']['f1_macro']:.4f}), "
            f"{run['errors']} errors of {run['images']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
