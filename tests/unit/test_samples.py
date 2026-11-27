"""Leaf thumbnails come from train and validation only, drawn by seed (T-035)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from deeplearning_redes_neurais.config import load_config
from deeplearning_redes_neurais.experiment import ExperimentConfig
from deeplearning_redes_neurais.runs import RunError
from deeplearning_redes_neurais.samples import OUTPUT, build
from deeplearning_redes_neurais.splits import Row

ROOT = Path(__file__).resolve().parents[2]
RUN = "t029-final-b"
ROWS = [
    Row("a/1.jpg", "a", 0, "l1", "mapped", "train", "0"),
    Row("b/2.jpg", "b", 1, "l2", "mapped", "train", "0"),
    Row("a/3.jpg", "a", 0, "l3", "mapped", "val", "0"),
    Row("b/4.jpg", "b", 1, "l4", "mapped", "val", "0"),
    Row("b/5.jpg", "b", 1, "l5", "mapped", "val", "0"),
    Row("a/6.jpg", "a", 0, "l6", "mapped", "test", "0"),
    Row("b/7.jpg", "b", 1, "l7", "mapped", "test", "0"),
]
# Rows of validation in order a/3, b/4, b/5: right, right, wrong (b predicted as a).
PROBABILITIES = np.array([[0.9, 0.1], [0.2, 0.8], [0.7, 0.3]])


def _frozen_run(tmp_path: Path, weights: bytes = b"frozen weights") -> tuple[Path, Path]:
    experiments, artifacts = tmp_path / "experiments", tmp_path / "artifacts"
    (experiments / RUN).mkdir(parents=True)
    (artifacts / RUN).mkdir(parents=True)
    (artifacts / RUN / "model.keras").write_bytes(weights)
    config = load_config(ROOT / "configs" / "final" / "b.yaml", ExperimentConfig)
    record = {
        "config": config.model_dump(mode="json"),
        "category": "FINAL",
        "weights_sha256": hashlib.sha256(b"frozen weights").hexdigest(),
        "metrics": {"val_accuracy": 0.5, "val_f1_macro": 0.4},
    }
    (experiments / RUN / "run.json").write_text(json.dumps(record), "utf-8")
    progress = {"category": "FINAL", "group": "FINAL", "status": "COMPLETE", "elapsed_seconds": 1.0}
    (experiments / RUN / "progress.json").write_text(json.dumps(progress), "utf-8")
    return experiments, artifacts


def _build(tmp_path: Path, experiments: Path, artifacts: Path) -> tuple[dict[str, Any], list[str]]:
    read: list[str] = []

    def thumbnail(source: Path, target: Path) -> None:
        read.append(source.name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"jpeg")

    def predict(model: Any, rows: Any, dataset_dir: Path, batch: int, size: int) -> Any:
        assert [row.split for row in rows] == ["val", "val", "val"]
        read.extend(Path(row.path).name for row in rows)
        return PROBABILITIES

    bundle = build(
        [RUN],
        ROWS,
        Path("data"),
        experiments,
        artifacts,
        tmp_path / "out",
        load_model=lambda path: object(),
        per_kind=8,
        thumbnail=thumbnail,
        predict=predict,
    )
    return bundle, read


def test_no_test_image_is_ever_read(tmp_path: Path) -> None:
    experiments, artifacts = _frozen_run(tmp_path)
    _, read = _build(tmp_path, experiments, artifacts)
    assert read and not {"6.jpg", "7.jpg"} & set(read)


def test_gallery_has_one_train_image_per_class_in_label_order(tmp_path: Path) -> None:
    experiments, artifacts = _frozen_run(tmp_path)
    bundle, _ = _build(tmp_path, experiments, artifacts)
    gallery = bundle["gallery"]
    assert [item["class_name"] for item in gallery] == ["a", "b"]
    assert [item["source_path"] for item in gallery] == ["a/1.jpg", "b/2.jpg"]
    assert all((tmp_path / "out" / item["file"]).is_file() for item in gallery)


def test_examples_follow_the_predictions_and_keep_the_recorded_metrics(tmp_path: Path) -> None:
    experiments, artifacts = _frozen_run(tmp_path)
    bundle, _ = _build(tmp_path, experiments, artifacts)
    (run,) = bundle["predictions"]
    assert (run["split"], run["images"], run["errors"]) == ("val", 3, 1)
    assert run["recomputed"]["accuracy"] == pytest.approx(2 / 3)
    assert run["recorded"] == {"accuracy": 0.5, "f1_macro": 0.4}
    cases = {case["source_path"]: case for case in run["examples"]}
    assert cases["b/5.jpg"]["correct"] is False
    assert (cases["b/5.jpg"]["true"], cases["b/5.jpg"]["predicted"]) == ("b", "a")
    assert cases["b/5.jpg"]["probability"] == pytest.approx(0.7)
    assert cases["b/4.jpg"]["correct"] is True
    written = json.loads((tmp_path / "out" / OUTPUT).read_text("utf-8"))
    assert written == bundle


def test_the_same_seed_draws_the_same_examples(tmp_path: Path) -> None:
    experiments, artifacts = _frozen_run(tmp_path)
    first, _ = _build(tmp_path, experiments, artifacts)
    second, _ = _build(tmp_path, experiments, artifacts)
    assert first == second


def test_other_weights_than_the_recorded_ones_are_refused(tmp_path: Path) -> None:
    experiments, artifacts = _frozen_run(tmp_path, weights=b"retrained")
    with pytest.raises(RunError, match="not the model recorded"):
        _build(tmp_path, experiments, artifacts)
