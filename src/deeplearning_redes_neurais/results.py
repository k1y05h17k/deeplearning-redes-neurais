"""Bundle the stored run results for the report notebook (T-032, RF-08, RNF-08).

Usage: python -m deeplearning_redes_neurais.results [EXPERIMENTS_DIR] > reports/results/results.json

`experiments/` is not versioned; this writes, to standard output, the part of every COMPLETE run
that the notebook shows (configuration, metrics, history, time, parameters, the machine it ran on
and, for the frozen runs, the single test evaluation), plus the GPU time of every run by category,
finished or not. The notebook reads only this file: it neither trains nor predicts.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

KEPT = (
    "run_id",
    "category",
    "group",
    "seed",
    "config",
    "metrics",
    "history",
    "best_epoch",
    "phase_epochs",
    "duration_seconds",
    "parameters",
    "trainable_parameters",
    "device",
    "hardware",
    "versions",
    "commit",
    "dirty",
    "recorded_at",
)
TEST_FILE = "test_evaluation.json"


def collect(experiments: Path) -> dict[str, Any]:
    """Every COMPLETE run (sorted by ID) and the seconds spent per category by all runs."""
    runs: list[dict[str, Any]] = []
    seconds: dict[str, float] = {}
    for directory in sorted(path for path in experiments.iterdir() if path.is_dir()):
        progress_file = directory / "progress.json"
        if not progress_file.is_file():
            continue
        progress = json.loads(progress_file.read_text("utf-8"))
        category = progress["category"]
        seconds[category] = seconds.get(category, 0.0) + float(progress["elapsed_seconds"])
        if progress["status"] != "COMPLETE":
            continue
        record = json.loads((directory / "run.json").read_text("utf-8"))
        run = {key: record[key] for key in KEPT if key in record}
        run["run_id"] = directory.name
        test = directory / TEST_FILE
        if test.is_file():
            run["test"] = json.loads(test.read_text("utf-8"))
        runs.append(run)
    if not runs:
        raise ValueError(f"no COMPLETE run in {experiments}")
    return {"runs": runs, "gpu_seconds_by_category": dict(sorted(seconds.items()))}


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    experiments = Path(args[0] if args else "experiments")
    try:
        bundle = collect(experiments)
    except (OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    sys.stdout.write(json.dumps(bundle, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
