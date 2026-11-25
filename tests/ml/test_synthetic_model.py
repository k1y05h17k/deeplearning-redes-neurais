"""Contract tests for a minimal trainable Keras model on synthetic tensors."""

from pathlib import Path

import keras
import numpy as np
import pytest
import tensorflow as tf

from deeplearning_redes_neurais.device import select_device
from deeplearning_redes_neurais.seeding import set_seed


@pytest.mark.parametrize(
    "use_gpu",
    [pytest.param(False, id="cpu"), pytest.param(True, id="rocm", marks=pytest.mark.gpu)],
)
def test_model_contract(tmp_path: Path, use_gpu: bool) -> None:
    device = select_device(force_cpu=not use_gpu)
    if use_gpu and device == "/CPU:0":
        pytest.skip("ROCm device unavailable")

    set_seed(42)
    with tf.device(device):
        inputs = tf.random.uniform((4, 3), dtype=tf.float32)
        model = keras.Sequential([keras.Input((3,)), keras.layers.Dense(2)])
        with tf.GradientTape() as tape:
            output = model(inputs)
            loss = tf.reduce_mean(tf.square(output))
        gradients = tape.gradient(loss, model.trainable_weights)

    assert output.shape == (4, 2)
    assert output.dtype == inputs.dtype
    assert device.removeprefix("/") in output.device
    assert bool(tf.reduce_all(tf.math.is_finite(output)))

    assert len(gradients) == len(model.trainable_weights)
    for gradient, weight in zip(gradients, model.trainable_weights, strict=True):
        assert gradient is not None
        assert gradient.shape == weight.shape
        assert bool(tf.reduce_all(tf.math.is_finite(gradient)))

    checkpoint = tmp_path / "model.keras"
    model.save(checkpoint)
    restored = keras.models.load_model(checkpoint, safe_mode=True)
    with tf.device(device):
        np.testing.assert_array_equal(restored(inputs).numpy(), output.numpy())
