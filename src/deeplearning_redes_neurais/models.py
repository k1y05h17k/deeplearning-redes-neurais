"""Models A (from scratch) and B (ResNet50) of ADR-0006 (T-023).

Both take `float32 [B, size, size, 3]` RGB in [0, 255], normalize inside their own graph and return
softmax probabilities.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import keras

from deeplearning_redes_neurais.experiment import ScratchModel, Trainable, TransferModel
from deeplearning_redes_neurais.weights import verified_copy

FIRST_FILTERS = 32
BACKBONE = "resnet50"


def build_scratch(config: ScratchModel, image_size: int, num_classes: int) -> Any:
    """Build model A. The filters double at each block, starting at 32."""
    penalty = keras.regularizers.L2(config.l2) if config.l2 else None
    inputs = keras.Input((image_size, image_size, 3))
    x = keras.layers.Rescaling(1 / 255)(inputs)
    for block in range(config.blocks):
        for _ in range(2):
            x = keras.layers.Conv2D(
                FIRST_FILTERS * 2**block,
                3,
                padding="same",
                use_bias=False,
                kernel_regularizer=penalty,
            )(x)
            x = keras.layers.BatchNormalization()(x)
            x = keras.layers.Activation(config.activation)(x)
        x = keras.layers.MaxPooling2D()(x)
    x = keras.layers.GlobalAveragePooling2D()(x)
    x = keras.layers.Dense(
        config.dense_units, activation=config.activation, kernel_regularizer=penalty
    )(x)
    x = keras.layers.Dropout(config.dropout)(x)
    outputs = keras.layers.Dense(num_classes, activation="softmax")(x)
    return keras.Model(inputs, outputs, name="scratch_cnn")


def build_transfer(
    config: TransferModel, image_size: int, num_classes: int, weights: Path | None
) -> Any:
    """Build model B with the pinned ImageNet weights, or random ones if `weights` is None.

    Only the head is trainable until `set_phase` is called.
    """
    backbone = keras.applications.ResNet50(
        include_top=False, weights=None, input_shape=(image_size, image_size, 3), name=BACKBONE
    )
    if weights is not None:
        with verified_copy(weights) as verified:
            backbone.load_weights(verified)
    inputs = keras.Input((image_size, image_size, 3))
    x = keras.applications.resnet50.preprocess_input(inputs)
    x = backbone(x)
    x = keras.layers.GlobalAveragePooling2D()(x)
    x = keras.layers.Dropout(config.dropout)(x)
    outputs = keras.layers.Dense(num_classes, activation="softmax")(x)
    model = keras.Model(inputs, outputs, name="resnet50_transfer")
    set_phase(model, "head")
    return model


def set_phase(model: Any, trainable: Trainable) -> None:
    """Choose which layers of model B train. Compile the model again afterwards.

    Batch normalization stays frozen, hence in inference mode, in every phase (ADR-0006). Calling
    the backbone with `training=False` is not enough: `fit` overrides it in Keras 3.
    """
    backbone = model.get_layer(BACKBONE)
    backbone.trainable = True
    for layer in backbone.layers:
        chosen = trainable == "all" or (trainable == "conv5" and layer.name.startswith("conv5"))
        layer.trainable = chosen and not isinstance(layer, keras.layers.BatchNormalization)
    if trainable == "head":
        backbone.trainable = False


def count_parameters(model: Any) -> tuple[int, int]:
    """Total and trainable parameters in the current phase."""
    trainable = sum(math.prod(weight.shape) for weight in model.trainable_weights)
    return int(model.count_params()), trainable
