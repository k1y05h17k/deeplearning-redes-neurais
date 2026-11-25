"""Classification metrics over every class of the split (T-024)."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

from deeplearning_redes_neurais.pipeline import image_dataset
from deeplearning_redes_neurais.splits import TRAIN, VAL, Row


class EvaluationError(ValueError):
    """Predictions and labels do not describe the same images and classes."""


def evaluate(
    labels: Sequence[int], probabilities: Any, class_names: Sequence[str]
) -> dict[str, Any]:
    """Return accuracy, macro and weighted F1, per-class values and the confusion matrix.

    Rows of the matrix are true classes. A class with no prediction has precision 0; a class with no
    image has recall 0 and still counts in the macro average.
    """
    truth, scores = np.asarray(labels), np.asarray(probabilities, dtype=np.float64)
    count = len(class_names)
    if truth.ndim != 1 or truth.size == 0 or scores.shape != (truth.size, count):
        raise EvaluationError(f"expected {truth.size} rows of {count} probabilities")
    if truth.min() < 0 or truth.max() >= count:
        raise EvaluationError("labels outside the known classes")
    if not np.isfinite(scores).all():
        raise EvaluationError("probabilities must be finite")
    if not np.allclose(scores.sum(axis=1), 1, atol=1e-3):
        raise EvaluationError("each row of probabilities must add up to 1")
    predicted = scores.argmax(axis=1)
    classes = list(range(count))
    precision, recall, f1, support = precision_recall_fscore_support(
        truth, predicted, labels=classes, zero_division=0
    )
    chosen = np.clip(scores[np.arange(truth.size), truth], 1e-7, 1.0)
    return {
        "images": int(truth.size),
        "accuracy": float((predicted == truth).mean()),
        "f1_macro": float(f1.mean()),
        "f1_weighted": float(np.average(f1, weights=support)),
        # The same for every training loss, so it can compare runs of E5.
        "cross_entropy": float(-np.log(chosen).mean()),
        "per_class": {
            name: {
                "precision": float(precision[i]),
                "recall": float(recall[i]),
                "f1": float(f1[i]),
                "support": int(support[i]),
            }
            for i, name in enumerate(class_names)
        },
        "confusion": confusion_matrix(truth, predicted, labels=classes).tolist(),
    }


def predict_split(
    model: Any, rows: Sequence[Row], dataset_dir: Path, split: str, *, batch_size: int, size: int
) -> tuple[list[int], Any]:
    """Labels and probabilities of one split, in the order of `rows`.

    Only train and val: the test split is read once, by the final evaluation after Gate 8 (T-031).
    """
    if split not in (TRAIN, VAL):
        raise EvaluationError(
            f"split {split!r} is not evaluated here; test is read only after Gate 8"
        )
    dataset = image_dataset(rows, dataset_dir, split, batch_size=batch_size, seed=0, size=size)
    labels = [row.label for row in rows if row.split == split]
    return labels, model.predict(dataset, verbose=0)
