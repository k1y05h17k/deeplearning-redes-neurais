"""Synthetic training-throughput benchmark (T-015 spike; input to Gate 7, ADR-0006).

Measures training steps per second for the two candidate models on synthetic images already on
the device. It measures model compute only: decoding, resizing and augmentation are excluded, so
real epochs will be slower. The derived epoch time is an ESTIMATE (GR-09).

The model definitions here are spike-only copies of ADR-0006; the project models live in
`models.py` (T-023).

Usage (inside the `rocm` profile):
    python scripts/benchmark_throughput.py --model scratch
    python scripts/benchmark_throughput.py --model resnet50 --mode frozen
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Any

import keras
import tensorflow as tf

from deeplearning_redes_neurais.device import gpu_memory_limit_mib, select_device


def _scratch_cnn(image_size: int, num_classes: int) -> keras.Model:
    inputs = keras.Input((image_size, image_size, 3))
    x = keras.layers.Rescaling(1 / 255)(inputs)
    for filters in (32, 64, 128, 256):
        for _ in range(2):
            x = keras.layers.Conv2D(filters, 3, padding="same", use_bias=False)(x)
            x = keras.layers.BatchNormalization()(x)
            x = keras.layers.ReLU()(x)
        x = keras.layers.MaxPooling2D()(x)
    x = keras.layers.GlobalAveragePooling2D()(x)
    x = keras.layers.Dense(256, activation="relu")(x)
    x = keras.layers.Dropout(0.5)(x)
    outputs = keras.layers.Dense(num_classes, activation="softmax")(x)
    return keras.Model(inputs, outputs, name="scratch_cnn")


def _resnet50(image_size: int, num_classes: int, mode: str) -> keras.Model:
    # weights=None: no download; throughput does not depend on the weight values.
    base = keras.applications.ResNet50(
        include_top=False, weights=None, input_shape=(image_size, image_size, 3)
    )
    base.trainable = mode == "full"
    inputs = keras.Input((image_size, image_size, 3))
    x = keras.applications.resnet50.preprocess_input(inputs)
    x = base(x, training=False)
    x = keras.layers.GlobalAveragePooling2D()(x)
    outputs = keras.layers.Dense(num_classes, activation="softmax")(x)
    return keras.Model(inputs, outputs, name=f"resnet50_{mode}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=["scratch", "resnet50"], required=True)
    parser.add_argument("--mode", choices=["frozen", "full"], default="frozen")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--image-size", type=int, default=224)
    parser.add_argument("--num-classes", type=int, default=38)
    parser.add_argument("--warmup-steps", type=int, default=10)
    parser.add_argument("--steps", type=int, default=50)
    parser.add_argument("--epoch-images", type=int, default=37_000)
    args = parser.parse_args()

    device = select_device()  # caps VRAM before any GPU op (ADR-0004)
    memory_limit_mib = gpu_memory_limit_mib() if device == "/GPU:0" else None
    keras.utils.set_random_seed(0)
    if args.model == "scratch":
        model = _scratch_cnn(args.image_size, args.num_classes)
    else:
        model = _resnet50(args.image_size, args.num_classes, args.mode)
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", jit_compile=False)

    shape = (args.batch_size, args.image_size, args.image_size, 3)
    images = tf.random.uniform(shape, 0, 255, seed=0)
    labels = tf.random.uniform((args.batch_size,), 0, args.num_classes, tf.int32, seed=0)
    dataset = tf.data.Dataset.from_tensors((images, labels)).repeat()

    report: dict[str, Any] = {
        **vars(args),
        "model_name": model.name,
        "gpu_memory_limit_mib": memory_limit_mib,
        "trainable_params": int(sum(keras.ops.size(w) for w in model.trainable_weights)),
        "total_params": int(model.count_params()),
        "devices": [d.name for d in tf.config.list_physical_devices("GPU")] or ["CPU"],
        "tensorflow": tf.__version__,
        "keras": keras.__version__,
    }
    model.fit(dataset, steps_per_epoch=args.warmup_steps, epochs=1, verbose=0)
    start = time.perf_counter()
    history = model.fit(dataset, steps_per_epoch=args.steps, epochs=1, verbose=0)
    elapsed = time.perf_counter() - start

    images_per_second = args.steps * args.batch_size / elapsed
    report["measured_seconds"] = round(elapsed, 3)
    report["step_ms"] = round(1000 * elapsed / args.steps, 2)
    report["images_per_second"] = round(images_per_second, 1)
    report["estimated_epoch_seconds"] = round(args.epoch_images / images_per_second, 1)
    report["final_loss_finite"] = bool(tf.math.is_finite(history.history["loss"][-1]))
    print(json.dumps(report, indent=2))
    return 0 if report["final_loss_finite"] else 1


if __name__ == "__main__":
    sys.exit(main())
