"""The notebook bundle keeps COMPLETE runs only and counts the time of every run (T-032)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from deeplearning_redes_neurais.results import collect, main


def _run(root: Path, run_id: str, status: str, seconds: float, test: bool = False) -> None:
    directory = root / run_id
    directory.mkdir(parents=True)
    progress = {"category": "COMPARATIVE", "group": "E1", "status": status}
    (directory / "progress.json").write_text(json.dumps(progress | {"elapsed_seconds": seconds}))
    if status == "COMPLETE":
        record = {"category": "COMPARATIVE", "metrics": {"val_f1_macro": 0.5}, "secret": "x"}
        (directory / "run.json").write_text(json.dumps(record))
    if test:
        (directory / "test_evaluation.json").write_text(json.dumps({"split": "test"}))


def test_only_complete_runs_are_kept_but_every_run_spends_time(tmp_path: Path) -> None:
    _run(tmp_path, "b", "COMPLETE", 10.0, test=True)
    _run(tmp_path, "a", "INTERRUPTED", 5.0)
    _run(tmp_path, "c", "COMPLETE", 1.5)
    bundle = collect(tmp_path)
    assert [run["run_id"] for run in bundle["runs"]] == ["b", "c"]
    assert bundle["gpu_seconds_by_category"] == {"COMPARATIVE": 16.5}
    first = bundle["runs"][0]
    assert first["test"] == {"split": "test"}
    assert "secret" not in first  # only the listed fields leave experiments/
    assert "test" not in bundle["runs"][1]


def test_an_empty_directory_is_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(tmp_path)]) == 1
    assert "no COMPLETE run" in capsys.readouterr().err


def test_the_bundle_is_printed_as_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _run(tmp_path, "a", "COMPLETE", 2.0)
    assert main([str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out)["runs"][0]["run_id"] == "a"
