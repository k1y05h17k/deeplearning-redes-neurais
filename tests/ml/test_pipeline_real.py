"""Input contract on 64 real train and validation images (T-021). Test images are never read."""

from pathlib import Path

import numpy as np
import pytest
import tensorflow as tf

from deeplearning_redes_neurais.device import gpu_memory_limit_mib, select_device
from deeplearning_redes_neurais.ingest import REVISION
from deeplearning_redes_neurais.pipeline import image_dataset, load_split

ROOT = Path(__file__).parents[2]
DATASET = ROOT / "data" / "raw" / "plantvillage" / REVISION


@pytest.mark.slow
@pytest.mark.parametrize("split", ["train", "val"])
def test_real_images_follow_the_contract(split: str) -> None:
    if not DATASET.is_dir():
        pytest.skip("dataset not ingested")
    device = select_device()
    if Path("/dev/kfd").exists():  # the rocm profile must not fall back to the CPU silently
        assert device == "/GPU:0"
    rows = [r for r in load_split(ROOT / "reports/data/split-color.csv") if r.split == split]
    sample = rows[:: len(rows) // 32][:32]
    assert len(sample) == 32 and {row.split for row in sample} == {split}

    dataset = image_dataset(
        sample, DATASET, split, batch_size=16, seed=42, augmented=split == "train"
    )
    with tf.device(device):
        batches = [(images, labels) for images, labels in dataset]
        means = [tf.reduce_mean(images, axis=[1, 2]) for images, _ in batches]

    assert [tuple(images.shape) for images, _ in batches] == [(16, 224, 224, 3)] * 2
    for (images, labels), mean in zip(batches, means, strict=True):
        assert images.dtype == tf.float32 and labels.dtype == tf.int32
        values = images.numpy()
        assert np.isfinite(values).all() and values.min() >= 0 and values.max() <= 255
        assert values.max() > 2
        assert device.removeprefix("/") in mean.device
        np.testing.assert_allclose(mean.numpy(), values.mean(axis=(1, 2)), rtol=1e-3)
    assert sorted(y for _, labels in batches for y in labels.numpy().tolist()) == sorted(
        row.label for row in sample
    )
    if split == "val":
        again = [images.numpy() for images, _ in dataset]
        for (images, _), repeated in zip(batches, again, strict=True):
            np.testing.assert_array_equal(images.numpy(), repeated)
    for gpu in tf.config.list_physical_devices("GPU"):
        configuration = tf.config.get_logical_device_configuration(gpu)
        assert configuration[0].memory_limit == gpu_memory_limit_mib()
