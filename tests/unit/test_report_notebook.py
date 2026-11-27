"""The report notebook reads only the versioned results: it neither trains nor predicts (RF-08)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "notebooks" / "relatorio.ipynb"
RESULTS = ROOT / "reports" / "results" / "results.json"


def _code() -> str:
    cells = json.loads(NOTEBOOK.read_text("utf-8"))["cells"]
    return "\n".join("".join(cell["source"]) for cell in cells if cell["cell_type"] == "code")


def test_the_notebook_does_not_train_predict_or_read_experiments() -> None:
    code = _code()
    for forbidden in ("tensorflow", "keras", ".fit(", ".predict(", "experiments", "artifacts"):
        assert forbidden not in code, forbidden
    assert '"results" / "results.json"' in code


def test_the_versioned_results_hold_the_frozen_runs_and_their_single_test() -> None:
    bundle = json.loads(RESULTS.read_text("utf-8"))
    runs = {run["run_id"]: run for run in bundle["runs"]}
    assert runs["t029-final-b"]["category"] == "FINAL"
    tested = sorted(run_id for run_id, run in runs.items() if "test" in run)
    assert tested == ["t029-a-frac-0.5", "t029-final-b"]
    for run_id in tested:
        assert runs[run_id]["test"]["split"] == "test"
        assert runs[run_id]["test"]["images"] == 10709


def test_the_versioned_leaf_samples_never_come_from_the_test_split() -> None:
    samples_dir = ROOT / "reports" / "samples"
    samples = json.loads((samples_dir / "samples.json").read_text("utf-8"))
    with (ROOT / "reports" / "data" / "split-color.csv").open(encoding="utf-8") as stream:
        split = {row["path"]: row["split"] for row in csv.DictReader(stream)}
    assert {split[item["source_path"]] for item in samples["gallery"]} == {"train"}
    assert len(samples["gallery"]) == 38
    for run in samples["predictions"]:
        assert run["split"] == "val"
        assert {split[case["source_path"]] for case in run["examples"]} == {"val"}
        assert run["recomputed"]["f1_macro"] == pytest.approx(run["recorded"]["f1_macro"], abs=1e-3)
    files = [path for path in samples_dir.rglob("*") if path.is_file()]
    assert all(path.suffix in {".jpg", ".json", ".md"} for path in files)
    assert sum(path.stat().st_size for path in files) < 2 * 1024 * 1024
