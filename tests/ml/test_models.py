"""Contracts of models A and B (ENG-ML-001, ADR-0006). Random weights, CPU, no network."""

from pathlib import Path
from typing import Any

import keras
import numpy as np
import pytest
import tensorflow as tf

from deeplearning_redes_neurais.experiment import ScratchModel, TransferModel
from deeplearning_redes_neurais.models import (
    build_scratch,
    build_transfer,
    count_parameters,
    set_phase,
)
from deeplearning_redes_neurais.seeding import set_seed

SIZE, CLASSES = 64, 38


def _scratch(size: int = SIZE, **changes: Any) -> Any:
    values = {
        "architecture": "CNN_FROM_SCRATCH",
        "blocks": 4,
        "dense_units": 256,
        "activation": "relu",
        "dropout": 0.5,
        "l2": 0.0,
        **changes,
    }
    return build_scratch(ScratchModel.model_validate(values), size, CLASSES)


def _transfer(size: int = SIZE) -> Any:
    config = TransferModel(architecture="RESNET50", dropout=0.0)
    return build_transfer(config, size, CLASSES, weights=None)


def _images(count: int = 4, size: int = SIZE) -> Any:
    return tf.random.stateless_uniform((count, size, size, 3), (1, 2), 0.0, 255.0)


@pytest.fixture(autouse=True)
def _seed() -> None:
    set_seed(42)


@pytest.mark.parametrize("build", [_scratch, _transfer])
def test_forward_backward_and_save(build: Any, tmp_path: Path) -> None:
    model = build()
    images, labels = _images(), tf.constant([0, 1, 2, 37])

    with tf.GradientTape() as tape:
        output = model(images, training=True)
        loss = tf.reduce_mean(keras.losses.sparse_categorical_crossentropy(labels, output))
    gradients = tape.gradient(loss, model.trainable_weights)

    assert output.shape == (4, CLASSES) and output.dtype == tf.float32
    np.testing.assert_allclose(tf.reduce_sum(output, axis=1), 1, atol=1e-5)
    assert gradients and len(gradients) == len(model.trainable_weights)
    for gradient in gradients:
        assert bool(tf.reduce_all(tf.math.is_finite(gradient)))
    model.save(tmp_path / "model.keras")
    restored = keras.models.load_model(tmp_path / "model.keras", safe_mode=True)
    np.testing.assert_array_equal(restored(images), model(images))


def test_parameter_counts_at_224() -> None:
    """Model A and the frozen B equal ADR-0004; batch normalization is frozen in B (T-023)."""
    assert count_parameters(_scratch(224)) == (1_250_694, 1_248_774)
    model = _transfer(224)
    counts = {}
    for phase in ("head", "conv5", "all"):
        set_phase(model, phase)
        counts[phase] = count_parameters(model)
    assert counts == {
        "head": (23_665_574, 77_862),
        "conv5": (23_665_574, 15_031_334),
        # 23,612,454 in ADR-0004, minus 53,120 gamma and beta of the 53 normalization layers.
        "all": (23_665_574, 23_559_334),
    }


@pytest.mark.parametrize("phase", ["head", "conv5", "all"])
def test_phases_train_the_chosen_layers_and_never_batch_normalization(phase: Any) -> None:
    model = _transfer()
    backbone = model.get_layer("resnet50")
    norms = [x for x in backbone.layers if isinstance(x, keras.layers.BatchNormalization)]
    convolutions = [x for x in backbone.layers if isinstance(x, keras.layers.Conv2D)]
    assert (len(norms), len(convolutions)) == (53, 53)
    set_phase(model, phase)
    assert backbone.trainable == (phase != "head")
    before = {x.path: x.numpy().copy() for x in backbone.weights}

    model.compile(keras.optimizers.SGD(0.1), "sparse_categorical_crossentropy")
    model.fit(_images(), tf.constant([0, 1, 2, 37]), epochs=1, verbose=0)

    changed = {
        layer.name
        for layer in backbone.layers
        for weight in layer.weights
        if not np.array_equal(before[weight.path], weight.numpy())
    }
    assert not changed & {layer.name for layer in norms}
    if phase == "head":
        assert not changed
    elif phase == "conv5":
        assert changed and all(name.startswith("conv5") for name in changed)
    else:
        assert "conv1_conv" in changed


def test_phases_can_be_chosen_in_any_order() -> None:
    model = _transfer()
    expected = {}
    for phase in ("head", "conv5", "all", "conv5", "head"):
        set_phase(model, phase)
        expected.setdefault(phase, count_parameters(model))
        assert count_parameters(model) == expected[phase]


def test_scratch_normalizes_once_inside_the_model() -> None:
    model = _scratch()
    rescaling = [x for x in model.layers if isinstance(x, keras.layers.Rescaling)]
    assert [layer.scale for layer in rescaling] == [1 / 255]
    np.testing.assert_allclose(rescaling[0](tf.constant([255.0])), [1.0])


def test_transfer_applies_the_resnet50_preprocessing() -> None:
    """BGR minus the ImageNet mean: computed by hand, not by the function under test."""
    model = _transfer()
    images = _images(2)
    centered = images.numpy()[..., ::-1] - np.array([103.939, 116.779, 123.68], np.float32)
    features = model.get_layer("resnet50")(centered, training=False)

    expected = model.layers[-1](tf.reduce_mean(features, axis=[1, 2]))

    np.testing.assert_allclose(model(images, training=False), expected, atol=1e-5)


@pytest.mark.parametrize(("blocks", "filters"), [(3, 128), (4, 256), (5, 512)])
def test_blocks_double_the_filters(blocks: int, filters: int) -> None:
    layers = [x for x in _scratch(blocks=blocks).layers if isinstance(x, keras.layers.Conv2D)]
    assert [x.filters for x in layers] == [32 * 2**i for i in range(blocks) for _ in range(2)]
    assert layers[-1].filters == filters


def test_options_reach_the_layers() -> None:
    model = _scratch(dense_units=128, activation="elu", dropout=0.25, l2=0.01)
    dense = [x for x in model.layers if isinstance(x, keras.layers.Dense)]
    assert [x.units for x in dense] == [128, CLASSES]
    assert dense[0].activation is keras.activations.elu
    assert dense[1].activation is keras.activations.softmax
    activations = [x for x in model.layers if isinstance(x, keras.layers.Activation)]
    assert len(activations) == 8
    assert all(x.activation is keras.activations.elu for x in activations)
    assert [x.rate for x in model.layers if isinstance(x, keras.layers.Dropout)] == [0.25]
    assert len(model.losses) == 9  # 8 convolutions and the hidden dense layer
    assert not _scratch().losses


def test_l2_penalty_uses_the_configured_value() -> None:
    model = _scratch(l2=0.01)
    kernels = [
        layer.kernel
        for layer in model.layers
        if isinstance(layer, keras.layers.Conv2D)
        or (isinstance(layer, keras.layers.Dense) and layer.units != CLASSES)
    ]
    expected = sum(0.01 * float(tf.reduce_sum(tf.square(kernel))) for kernel in kernels)
    np.testing.assert_allclose(float(tf.add_n(model.losses)), expected, rtol=1e-5)


@pytest.mark.parametrize("blocks", [3, 4, 5])
def test_each_block_halves_the_resolution(blocks: int) -> None:
    model = _scratch(128, blocks=blocks)
    pools = [x for x in model.layers if isinstance(x, keras.layers.MaxPooling2D)]
    pooled = next(x for x in model.layers if isinstance(x, keras.layers.GlobalAveragePooling2D))
    assert len(pools) == blocks
    assert {(x.pool_size, x.strides, x.padding) for x in pools} == {((2, 2), (2, 2), "valid")}
    assert tuple(pooled.input.shape) == (
        None,
        128 // 2**blocks,
        128 // 2**blocks,
        32 * 2 ** (blocks - 1),
    )


def test_transfer_starts_with_only_the_head_trainable() -> None:
    model = _transfer()
    assert not model.get_layer("resnet50").trainable
    assert count_parameters(model)[1] == 2048 * CLASSES + CLASSES


def test_transfer_dropout_comes_from_the_configuration() -> None:
    config = TransferModel(architecture="RESNET50", dropout=0.3)
    model = build_transfer(config, SIZE, CLASSES, weights=None)
    assert [x.rate for x in model.layers if isinstance(x, keras.layers.Dropout)] == [0.3]


@pytest.mark.parametrize("contents", [b"not weights", b"x" * 94_765_736])
def test_transfer_refuses_weights_that_are_not_the_pinned_file(
    tmp_path: Path, contents: bytes
) -> None:
    from deeplearning_redes_neurais.weights import WeightsError

    path = tmp_path / "weights.h5"
    path.write_bytes(contents)
    config = TransferModel(architecture="RESNET50", dropout=0.0)
    with pytest.raises(WeightsError):
        build_transfer(config, SIZE, CLASSES, path)


PRETRAINED = Path(__file__).parents[2] / "artifacts/pretrained"


@pytest.mark.slow
def test_pinned_imagenet_weights_load_into_model_b() -> None:
    """Needs `make weights-ingest`; outside the gate, which uses random weights."""
    from deeplearning_redes_neurais.weights import FILENAME, verified_copy

    path = PRETRAINED / FILENAME
    if not path.is_file():
        pytest.skip("run `make weights-ingest` first")
    model = build_transfer(TransferModel(architecture="RESNET50", dropout=0.0), SIZE, CLASSES, path)
    plain = keras.applications.ResNet50(
        include_top=False, weights=None, input_shape=(SIZE, SIZE, 3)
    )
    with verified_copy(path) as verified:
        plain.load_weights(str(verified))
    loaded = model.get_layer("resnet50").get_weights()
    assert len(loaded) == 318
    assert all(np.array_equal(a, b) for a, b in zip(loaded, plain.get_weights(), strict=True))


def _head(model: Any, first: type) -> list[str]:
    """Layer types from the first layer of type `first` to the output, in order."""
    start = next(i for i, x in enumerate(model.layers) if isinstance(x, first))
    return [type(x).__name__ for x in model.layers[start:]]


def test_heads_follow_adr_0006() -> None:
    gap = keras.layers.GlobalAveragePooling2D
    assert _head(_scratch(), gap) == ["GlobalAveragePooling2D", "Dense", "Dropout", "Dense"]
    assert _head(_transfer(), gap) == ["GlobalAveragePooling2D", "Dropout", "Dense"]
