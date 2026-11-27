"""The test split is read once, after Gate 8, by frozen runs only (T-031)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from deeplearning_redes_neurais.config import load_config
from deeplearning_redes_neurais.evaluation import EvaluationError
from deeplearning_redes_neurais.experiment import ExperimentConfig
from deeplearning_redes_neurais.final_evaluation import RESULT_FILE, evaluate_run
from deeplearning_redes_neurais.runs import RunError
from deeplearning_redes_neurais.splits import Row

ROOT = Path(__file__).resolve().parents[2]
RUN = "t029-final-b"
ROWS = [
    Row("a/1.jpg", "a", 0, "l1", "mapped", "train", "0"),
    Row("b/2.jpg", "b", 1, "l2", "mapped", "val", "0"),
    Row("a/3.jpg", "a", 0, "l3", "mapped", "test", "0"),
    Row("b/4.jpg", "b", 1, "l4", "mapped", "test", "0"),
    Row("b/5.jpg", "b", 1, "l5", "mapped", "test", "0"),
]


def _frozen_run(tmp_path: Path, status: str = "COMPLETE") -> tuple[Path, Path]:
    experiments, artifacts = tmp_path / "experiments", tmp_path / "artifacts"
    (experiments / RUN).mkdir(parents=True)
    (artifacts / RUN).mkdir(parents=True)
    model = artifacts / RUN / "model.keras"
    model.write_bytes(b"frozen weights")
    config = load_config(ROOT / "configs" / "final" / "b.yaml", ExperimentConfig)
    record = {
        "config": config.model_dump(mode="json"),
        "category": "FINAL",
        "weights_sha256": hashlib.sha256(b"frozen weights").hexdigest(),
    }
    (experiments / RUN / "run.json").write_text(json.dumps(record), "utf-8")
    progress = {"category": "FINAL", "group": "FINAL", "status": status, "elapsed_seconds": 1.0}
    (experiments / RUN / "progress.json").write_text(json.dumps(progress), "utf-8")
    return experiments, artifacts


def _evaluate(experiments: Path, artifacts: Path, **overrides: Any) -> dict[str, Any]:
    seen: list[list[str]] = []

    def predict(model: Any, rows: Any, dataset_dir: Path, batch: int, size: int) -> Any:
        seen.append([row.split for row in rows])
        # Asymmetric: labels in another order than the rows would lower the accuracy.
        return np.array([[0.9, 0.1], [0.2, 0.8], [0.4, 0.6]])

    arguments: dict[str, Any] = {
        "gate_8_passed": True,
        "load_model": lambda path: object(),
        "decode_check": lambda rows, dataset_dir: [],
        "predict": predict,
    } | overrides
    result = evaluate_run(RUN, ROWS, Path("data"), experiments, artifacts, **arguments)
    assert seen in ([], [["test", "test", "test"]])  # only test rows reach the model
    return result


def test_a_frozen_run_is_evaluated_on_the_test_rows_and_recorded(tmp_path: Path) -> None:
    experiments, artifacts = _frozen_run(tmp_path)
    result = _evaluate(experiments, artifacts)
    assert (result["split"], result["images"], result["decoded_images"]) == ("test", 3, 3)
    assert result["accuracy"] == 1.0
    assert result["gate_8_passed"] is True
    assert result["train_fraction"] == 1.0
    written = json.loads((experiments / RUN / RESULT_FILE).read_text("utf-8"))
    assert written == result


def test_the_test_split_is_refused_before_gate_8(tmp_path: Path) -> None:
    experiments, artifacts = _frozen_run(tmp_path)
    with pytest.raises(RunError, match="Gate 8"):
        _evaluate(experiments, artifacts, gate_8_passed=False)
    assert not (experiments / RUN / RESULT_FILE).exists()


def test_the_test_split_is_read_only_once(tmp_path: Path) -> None:
    experiments, artifacts = _frozen_run(tmp_path)
    _evaluate(experiments, artifacts)
    before = (experiments / RUN / RESULT_FILE).read_bytes()
    with pytest.raises(RunError, match="already evaluated"):
        _evaluate(experiments, artifacts)
    assert (experiments / RUN / RESULT_FILE).read_bytes() == before


def test_weights_changed_after_training_are_refused(tmp_path: Path) -> None:
    experiments, artifacts = _frozen_run(tmp_path)
    (artifacts / RUN / "model.keras").write_bytes(b"tuned later")
    with pytest.raises(RunError, match="not the model recorded"):
        _evaluate(experiments, artifacts)


def test_a_run_that_did_not_complete_is_refused(tmp_path: Path) -> None:
    experiments, artifacts = _frozen_run(tmp_path, status="INTERRUPTED")
    with pytest.raises(RunError, match="not COMPLETE"):
        _evaluate(experiments, artifacts)


def test_an_image_that_does_not_decode_stops_with_its_name(tmp_path: Path) -> None:
    experiments, artifacts = _frozen_run(tmp_path)
    with pytest.raises(EvaluationError, match=r"1 test images do not decode.*b/4\.jpg"):
        _evaluate(experiments, artifacts, decode_check=lambda rows, dataset_dir: ["b/4.jpg"])
    assert not (experiments / RUN / RESULT_FILE).exists()
