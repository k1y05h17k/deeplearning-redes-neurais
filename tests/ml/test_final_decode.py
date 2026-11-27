"""A test image that does not decode is named, not skipped (T-031)."""

from __future__ import annotations

from pathlib import Path

import tensorflow as tf

from deeplearning_redes_neurais.final_evaluation import undecodable
from deeplearning_redes_neurais.splits import Row


def test_only_the_broken_test_image_is_reported(tmp_path: Path) -> None:
    image = tf.io.encode_jpeg(tf.zeros((8, 8, 3), tf.uint8)).numpy()
    (tmp_path / "good.jpg").write_bytes(image)
    (tmp_path / "broken.jpg").write_bytes(image[: len(image) // 3])
    (tmp_path / "train.jpg").write_bytes(b"not read: train")
    rows = [
        Row("good.jpg", "a", 0, "l1", "mapped", "test", "0"),
        Row("broken.jpg", "a", 0, "l2", "mapped", "test", "0"),
        Row("train.jpg", "a", 0, "l3", "mapped", "train", "0"),
    ]
    assert undecodable(rows, tmp_path) == ["broken.jpg"]
