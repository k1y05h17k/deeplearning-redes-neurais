"""Real-data throughput for Gate 7 (T-025, ADR-0006 "Amostra e projeção").

Uses the project's own pipeline (decode, resize, augmentation, cache) on the train sample of a
configuration and prints one JSON line per measurement. Every number is measured; the epoch times
derived from them for other fractions are estimates and belong to the report, not here.

Usage (`rocm` profile; the test split is never read):
    python scripts/measure_pipeline.py train configs/preliminary/baseline-b.yaml \
        --phases head conv5 all
    python scripts/measure_pipeline.py predict configs/preliminary/baseline-a.yaml \
        artifacts/runs/t025-baseline-a/model.keras --cpu
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

DATASET = Path("data/raw/plantvillage/9e97599868962bd0079b8db4b7f1efa9185fa1e7")
SPLIT = Path("reports/data/split-color.csv")
WEIGHTS = Path("artifacts/pretrained/resnet50_weights_tf_dim_ordering_tf_kernels_notop.h5")


def _timed(action: Any) -> float:
    start = time.monotonic()
    action()
    return time.monotonic() - start


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["train", "predict"])
    parser.add_argument("config", type=Path)
    parser.add_argument("model", type=Path, nargs="?")
    parser.add_argument("--phases", nargs="+", default=["all"])
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args(argv)

    from deeplearning_redes_neurais.device import select_device

    device = select_device(force_cpu=args.cpu)

    import keras
    import tensorflow as tf

    from deeplearning_redes_neurais.config import load_config
    from deeplearning_redes_neurais.experiment import (
        ExperimentConfig,
        load_experiment_split,
        train_subset,
    )
    from deeplearning_redes_neurais.models import set_phase
    from deeplearning_redes_neurais.pipeline import image_dataset
    from deeplearning_redes_neurais.seeding import set_seed
    from deeplearning_redes_neurais.splits import TRAIN, VAL
    from deeplearning_redes_neurais.training import build_model, class_names, make_optimizer

    config = load_config(args.config, ExperimentConfig)
    rows = load_experiment_split(config, SPLIT)
    names = class_names(rows)
    training = config.training
    set_seed(config.seed)
    report: dict[str, Any] = {"config": str(args.config), "device": device}

    with tf.device(device):
        validation = image_dataset(
            rows,
            DATASET,
            VAL,
            batch_size=training.batch_size,
            seed=config.seed,
            size=training.image_size,
            cache=True,
        )
        val_images = sum(1 for row in rows if row.split == VAL)
        if args.mode == "predict":
            model = keras.models.load_model(args.model, safe_mode=True)
            first = _timed(lambda: model.predict(validation, verbose=0))
            second = _timed(lambda: model.predict(validation, verbose=0))
            report |= {
                "mode": "predict",
                "val_images": val_images,
                "first_pass_seconds": round(first, 2),
                "cached_pass_seconds": round(second, 2),
                "cached_images_per_second": round(val_images / second, 1),
            }
            print(json.dumps(report))
            return 0

        subset = train_subset(rows, training.train_fraction, config.seed)
        train = image_dataset(
            [*subset, *(row for row in rows if row.split != TRAIN)],
            DATASET,
            TRAIN,
            batch_size=training.batch_size,
            seed=config.seed,
            size=training.image_size,
            augmented=training.augmentation,
            cache=True,
        )
        images = len(subset)
        fill = _timed(lambda: [None for _ in train])  # decodes once and fills the cache
        pipeline = _timed(lambda: [None for _ in train])
        val_fill = _timed(lambda: [None for _ in validation])
        print(
            json.dumps(
                report
                | {
                    "mode": "pipeline",
                    "train_images": images,
                    "val_images": val_images,
                    "first_pass_seconds": round(fill, 2),
                    "cached_pass_seconds": round(pipeline, 2),
                    "cached_images_per_second": round(images / pipeline, 1),
                    "val_first_pass_seconds": round(val_fill, 2),
                }
            ),
            flush=True,
        )

        weights = WEIGHTS if config.model.architecture == "RESNET50" else None
        model = build_model(config, len(names), weights)
        for phase in args.phases:
            if config.model.architecture == "RESNET50":
                set_phase(model, phase)
            model.compile(
                make_optimizer(config.optimizer, 1e-4),
                "sparse_categorical_crossentropy",
                jit_compile=False,
            )
            warm = _timed(lambda: model.fit(train, epochs=1, verbose=0))
            epoch = _timed(lambda: model.fit(train, epochs=1, verbose=0))
            predict = _timed(lambda: model.predict(validation, verbose=0))
            print(
                json.dumps(
                    report
                    | {
                        "mode": "train",
                        "phase": phase,
                        "train_images": images,
                        "warm_epoch_seconds": round(warm, 2),
                        "epoch_seconds": round(epoch, 2),
                        "train_images_per_second": round(images / epoch, 1),
                        "val_predict_seconds": round(predict, 2),
                        "val_images_per_second": round(val_images / predict, 1),
                    }
                ),
                flush=True,
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
