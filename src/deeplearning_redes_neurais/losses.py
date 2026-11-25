"""Training losses over integer labels and softmax probabilities (T-024, E5)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from typing import Any

import tensorflow as tf

from deeplearning_redes_neurais.experiment import Loss

_EPSILON = 1e-7


def make_loss(config: Loss, num_classes: int) -> Callable[[Any, Any], Any]:
    """Cross-entropy or focal loss, with optional label smoothing; one value per image."""
    gamma = config.focal_gamma if config.name == "focal" else None

    def loss(labels: Any, probabilities: Any) -> Any:
        flat = tf.reshape(tf.cast(labels, tf.int32), [-1])
        target = tf.one_hot(flat, num_classes, dtype=probabilities.dtype)
        target = target * (1 - config.label_smoothing) + config.label_smoothing / num_classes
        clipped = tf.clip_by_value(probabilities, _EPSILON, 1.0)
        terms = -target * tf.math.log(clipped)
        if gamma is not None:
            terms *= tf.pow(1 - clipped, gamma)
        return tf.reduce_sum(terms, axis=-1)

    return loss


def balanced_class_weights(labels: Sequence[int], num_classes: int) -> dict[int, float]:
    """Weight each class by the inverse of its frequency in train; the mean over images is 1."""
    counts = Counter(labels)
    if missing := [label for label in range(num_classes) if not counts[label]]:
        raise ValueError(f"classes without train images: {missing}")
    return {label: len(labels) / (num_classes * counts[label]) for label in range(num_classes)}
