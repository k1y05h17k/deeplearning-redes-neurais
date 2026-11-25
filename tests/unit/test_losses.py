import keras
import numpy as np
import pytest
import tensorflow as tf

from deeplearning_redes_neurais.experiment import Loss
from deeplearning_redes_neurais.losses import balanced_class_weights, make_loss

SCORES = tf.constant([[0.7, 0.2, 0.1], [0.1, 0.1, 0.8]])
LABELS = tf.constant([0, 1])


def _loss(name: str = "cross_entropy", smoothing: float = 0.0, gamma: float | None = None) -> Loss:
    values = {"name": name, "class_weights": False, "label_smoothing": smoothing}
    return Loss.model_validate({**values, "focal_gamma": gamma})


def test_cross_entropy_and_focal_by_hand() -> None:
    plain = make_loss(_loss(), 3)(LABELS, SCORES)
    np.testing.assert_allclose(plain, [-np.log(0.7), -np.log(0.1)], rtol=1e-6)
    focal = make_loss(_loss("focal", gamma=2.0), 3)(LABELS, SCORES)
    expected = [-(0.3**2) * np.log(0.7), -(0.9**2) * np.log(0.1)]
    np.testing.assert_allclose(focal, expected, rtol=1e-5)


def test_label_smoothing_agrees_with_keras() -> None:
    ours = make_loss(_loss(smoothing=0.1), 3)(LABELS, SCORES)
    theirs = keras.losses.categorical_crossentropy(
        tf.one_hot(LABELS, 3), SCORES, label_smoothing=0.1
    )
    np.testing.assert_allclose(ours, theirs, rtol=1e-5)


@pytest.mark.parametrize("config", [_loss(), _loss(smoothing=0.1), _loss("focal", gamma=2.0)])
def test_loss_and_gradient_are_finite_at_the_extremes(config: Loss) -> None:
    scores = tf.constant([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    with tf.GradientTape() as tape:
        tape.watch(scores)
        value = make_loss(config, 3)(LABELS, scores)
    assert bool(tf.reduce_all(tf.math.is_finite(value)))
    assert bool(tf.reduce_all(tf.math.is_finite(tape.gradient(value, scores))))


def test_labels_may_come_as_a_column() -> None:
    loss = make_loss(_loss(), 3)
    np.testing.assert_array_equal(loss(LABELS[:, None], SCORES), loss(LABELS, SCORES))


def test_class_weights_are_inverse_frequencies_with_mean_one() -> None:
    labels = [0] * 6 + [1] * 3 + [2]
    weights = balanced_class_weights(labels, 3)
    assert weights == pytest.approx({0: 10 / 18, 1: 10 / 9, 2: 10 / 3})
    assert np.mean([weights[label] for label in labels]) == pytest.approx(1)
    with pytest.raises(ValueError, match=r"\[3\]"):
        balanced_class_weights(labels, 4)
