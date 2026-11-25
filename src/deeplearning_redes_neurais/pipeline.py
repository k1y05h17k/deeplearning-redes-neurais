"""Single `tf.data` input pipeline for both models (T-021, ADR-0006).

Batches are `float32 [B, size, size, 3]` RGB in [0, 255] with `int32` labels. Normalization belongs
to the models. Augmentation is applied to the train split only and never changes hue.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import tensorflow as tf

from deeplearning_redes_neurais.splits import TEST, TRAIN, USED, Row, check, read_csv

IMAGE_SIZE = 224
MAX_ROTATION = math.radians(15)
MAX_BRIGHTNESS = 0.1 * 255
MAX_CONTRAST = 0.1


class PipelineError(ValueError):
    """The requested dataset would break the input contract or the test protection."""


def load_split(path: Path) -> list[Row]:
    """Read the versioned split, refusing a file that differs from its recorded sha256."""
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if path.with_name(f"{path.name}.sha256").read_text("utf-8").split() != [digest, path.name]:
        raise PipelineError(f"{path} does not match its recorded sha256")
    rows = read_csv(path)
    check(rows)
    return rows


def decode(data: Any, size: int = IMAGE_SIZE) -> Any:
    """Decode a JPEG or PNG into `float32 [size, size, 3]` RGB in [0, 255].

    Gray images are repeated over the three channels. An alpha channel is dropped, not composed.
    """
    image = tf.io.decode_image(data, channels=3, expand_animations=False)
    image.set_shape([None, None, 3])
    return tf.image.resize(image, [size, size], method="bilinear")


def augment(image: Any, seed: Any) -> Any:
    """Flip, rotate and change brightness and contrast, as a pure function of `seed` (shape [2]).

    Corners uncovered by the rotation are filled by reflection. Contrast is taken around one mean
    for the three channels: brightness and contrast are the same affine map for every channel, so
    they do not shift hue, except where values are clipped to [0, 255].
    """
    draw = tf.random.stateless_uniform([5], seed, -1.0, 1.0)
    image = tf.cond(draw[0] < 0, lambda: tf.image.flip_left_right(image), lambda: image)
    image = tf.cond(draw[1] < 0, lambda: tf.image.flip_up_down(image), lambda: image)
    image = _rotate(image, draw[2] * MAX_ROTATION)
    mean = tf.reduce_mean(image)
    image = (image - mean) * (1.0 + draw[3] * MAX_CONTRAST) + mean + draw[4] * MAX_BRIGHTNESS
    return tf.clip_by_value(image, 0.0, 255.0)


def _rotate(image: Any, angle: Any) -> Any:
    """Rotate around the center by `angle` radians (bilinear)."""
    shape = tf.shape(image)
    center_y = tf.cast(shape[0] - 1, tf.float32) / 2
    center_x = tf.cast(shape[1] - 1, tf.float32) / 2
    cos, sin = tf.cos(angle), tf.sin(angle)
    transform = [
        cos,
        -sin,
        center_x - cos * center_x + sin * center_y,
        sin,
        cos,
        center_y - sin * center_x - cos * center_y,
        0.0,
        0.0,
    ]
    return tf.raw_ops.ImageProjectiveTransformV3(
        images=image[tf.newaxis],
        transforms=tf.stack(transform)[tf.newaxis],
        output_shape=shape[:2],
        fill_value=0.0,
        interpolation="BILINEAR",
        fill_mode="REFLECT",
    )[0]


def image_dataset(
    rows: Sequence[Row],
    dataset_dir: Path,
    split: str,
    *,
    batch_size: int,
    seed: int,
    size: int = IMAGE_SIZE,
    augmented: bool = False,
    cache: bool = False,
    final_evaluation: bool = False,
) -> Any:
    """Build the batches of one split.

    Train is shuffled on every iteration and may be augmented; with the same `seed` (and the same
    global seed) a new dataset repeats the same sequence of epochs on the CPU. Validation and test
    follow the order of `rows` and are never augmented. `cache` keeps the encoded files in memory:
    decoded images would not fit.

    `split="test"` is refused unless `final_evaluation=True`: its pixels are read once, after
    Gate 8 (ADR-0006).
    """
    if split not in USED:
        raise PipelineError(f"unknown split {split!r}; expected one of {USED}")
    if split == TEST and final_evaluation is not True:
        raise PipelineError("the test split is only read in the final evaluation (Gate 8)")
    if split != TEST and final_evaluation:
        raise PipelineError("final_evaluation applies to the test split only")
    if augmented and split != TRAIN:
        raise PipelineError("augmentation applies to the train split only")
    if batch_size < 1 or size < 1:
        raise PipelineError("batch_size and size must be positive")
    selected = [row for row in rows if row.split == split]
    if not selected:
        raise PipelineError(f"no images in split {split!r}")

    paths = [str(dataset_dir / row.path) for row in selected]
    labels = tf.constant([row.label for row in selected], tf.int32)
    files = tf.data.Dataset.from_tensor_slices((paths, labels)).map(
        lambda path, label: (tf.io.read_file(path), label), num_parallel_calls=tf.data.AUTOTUNE
    )
    if cache:
        files = files.cache()
    if split == TRAIN:
        files = files.shuffle(len(selected), seed=seed, reshuffle_each_iteration=True)
    images = files.map(
        lambda data, label: (decode(data, size), label), num_parallel_calls=tf.data.AUTOTUNE
    )
    if augmented:
        seeds = tf.data.Dataset.random(seed=seed, rerandomize_each_iteration=True)
        images = tf.data.Dataset.zip(images, seeds.batch(2, drop_remainder=True)).map(
            lambda example, pair: (augment(example[0], pair), example[1]),
            num_parallel_calls=tf.data.AUTOTUNE,
        )
    return images.batch(batch_size).prefetch(tf.data.AUTOTUNE)
