import numpy as np
import pytest
from sklearn.metrics import f1_score, log_loss

from deeplearning_redes_neurais.evaluation import EvaluationError, evaluate

NAMES = ["a", "b", "c", "absent"]
LABELS = [0, 0, 0, 1, 1, 2]
PREDICTED = [0, 0, 1, 1, 1, 0]


def _probabilities(predicted: list[int], peak: float = 0.7) -> np.ndarray:
    scores = np.full((len(predicted), 4), (1 - peak) / 3)
    scores[np.arange(len(predicted)), predicted] = peak
    return scores


def test_metrics_equal_values_computed_by_hand() -> None:
    result = evaluate(LABELS, _probabilities(PREDICTED), NAMES)

    # a: 2 of 3 predictions right, 2 of 3 images found. b: 2 of 3 and 2 of 2. c: never predicted.
    assert result["images"] == 6
    assert result["accuracy"] == pytest.approx(4 / 6)
    assert result["per_class"]["a"] == pytest.approx(
        {"precision": 2 / 3, "recall": 2 / 3, "f1": 2 / 3, "support": 3}
    )
    assert result["per_class"]["b"] == pytest.approx(
        {"precision": 2 / 3, "recall": 1.0, "f1": 0.8, "support": 2}
    )
    for name, support in (("c", 1), ("absent", 0)):
        assert result["per_class"][name] == {
            "precision": 0.0,
            "recall": 0.0,
            "f1": 0.0,
            "support": support,
        }
    assert result["f1_macro"] == pytest.approx((2 / 3 + 0.8) / 4)
    assert result["f1_weighted"] == pytest.approx((3 * 2 / 3 + 2 * 0.8) / 6)
    assert result["cross_entropy"] == pytest.approx(-(4 * np.log(0.7) + 2 * np.log(0.1)) / 6)
    assert result["confusion"] == [[2, 1, 0, 0], [0, 2, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0]]


def test_metrics_agree_with_scikit_learn() -> None:
    generator = np.random.default_rng(3)
    scores = generator.dirichlet(np.ones(4), 200)
    labels = generator.integers(0, 4, 200)

    result = evaluate(labels.tolist(), scores, NAMES)

    predicted = scores.argmax(axis=1)
    assert result["f1_macro"] == pytest.approx(f1_score(labels, predicted, average="macro"))
    assert result["f1_weighted"] == pytest.approx(f1_score(labels, predicted, average="weighted"))
    assert result["cross_entropy"] == pytest.approx(log_loss(labels, scores, labels=range(4)))


@pytest.mark.parametrize(
    ("labels", "scores"),
    [
        ([], np.empty((0, 4))),
        ([0], np.full((2, 4), 0.25)),
        ([0], np.full((1, 3), 1 / 3)),
        ([4], np.full((1, 4), 0.25)),
        ([-1], np.full((1, 4), 0.25)),
        ([0], np.full((1, 4), np.nan)),
        ([0], np.full((1, 4), 0.5)),
    ],
)
def test_invalid_predictions_are_refused(labels: list[int], scores: np.ndarray) -> None:
    with pytest.raises(EvaluationError):
        evaluate(labels, scores, NAMES)
