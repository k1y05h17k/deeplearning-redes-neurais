"""Record experiments in local directories: progress while training, `run.json` once complete."""

import json
import os
import platform
import re
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    Field,
    FiniteFloat,
    JsonValue,
    Strict,
    StrictBool,
    StrictInt,
    model_validator,
)

from deeplearning_redes_neurais import __version__
from deeplearning_redes_neurais._local_files import publish_new_file
from deeplearning_redes_neurais.data_manifest import Sha256
from deeplearning_redes_neurais.device import gpu_memory_limit_mib

Commit = Annotated[str, Field(pattern=r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")]
Duration = Annotated[FiniteFloat, Field(ge=0)]
Category = Literal["PRELIMINARY", "COMPARATIVE", "FINAL"]
Count = Annotated[StrictInt, Field(ge=0)]
StrictFinite = Annotated[FiniteFloat, Strict()]
Group = Literal["BASELINE", "E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8", "E9", "FINAL"]
Epochs = Annotated[StrictInt, Field(ge=1)]
# Metrics every training run records per epoch (T-024): early stopping reads val_loss, selection
# reads val_f1_macro (ADR-0006).
REQUIRED_HISTORY = frozenset({"loss", "val_loss", "val_f1_macro"})

RUN_FILE = "run.json"
PROGRESS_FILE = "progress.json"
# GPU hours per budget (RNF-05). E9 is paid from the reserve.
CEILING_HOURS: dict[str, float] = {
    "PRELIMINARY": 0.5,
    "COMPARATIVE": 5.5,
    "FINAL": 3.5,
    "RESERVE": 0.5,
}


class RunError(ValueError):
    """The run may not start or be recorded under its category."""


class RunMetadata(BaseModel):
    """Provenance supplied by the caller. Configuration must omit credentials."""

    seed: int
    config: dict[str, JsonValue]
    commit: Commit
    dirty: bool
    data_hashes: dict[str, Sha256]
    device: str
    duration_seconds: Duration
    metrics: dict[str, FiniteFloat]


class ExperimentMetadata(RunMetadata):
    """Record of one training run (T-022). `config` must be a valid `ExperimentConfig`."""

    # Strict here, unlike the older records: a FINAL run must not pass with `dirty: "false"` or 0.
    seed: StrictInt
    dirty: StrictBool
    category: Category
    group: Group
    split_sha256: Sha256
    # Gate 1 (dataset accepted by the professor), stated by the caller. Required by FINAL only.
    gate_1_passed: StrictBool
    parameters: Count
    # One value per phase: unfreezing layers changes it.
    trainable_parameters: Annotated[list[Count], Field(min_length=1)]
    # One value per epoch for each metric, over all phases (each phase runs at least one epoch).
    history: Annotated[dict[str, list[StrictFinite]], Field(min_length=1)]
    # Epochs run in each phase: where one phase ends and the next starts in `history`.
    phase_epochs: Annotated[list[Epochs], Field(min_length=1)]
    # Index in `history` of the kept weights: the lowest validation loss over all phases.
    best_epoch: Count
    weights_sha256: Sha256
    # Machine of the run (`describe_machine`), shown with the stored results (RNF-08).
    hardware: dict[str, JsonValue]

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        # Imported here: experiment.py imports Category and Group from this module.
        from deeplearning_redes_neurais.experiment import ExperimentConfig

        check_category(self.category, dirty=self.dirty, gate_1_passed=self.gate_1_passed)
        config = ExperimentConfig.model_validate(self.config)
        for field in ("category", "group", "seed", "split_sha256"):
            if getattr(config, field) != getattr(self, field):
                raise ValueError(f"{field} differs from the recorded configuration")
        if self.split_sha256 not in self.data_hashes.values():
            raise ValueError("data_hashes must include the split")
        if max(self.trainable_parameters) > self.parameters:
            raise ValueError("trainable_parameters cannot exceed parameters")
        phases = config.training.phases
        if len(self.trainable_parameters) != len(phases):
            raise ValueError("trainable_parameters needs one value per phase")
        if missing := REQUIRED_HISTORY - self.history.keys():
            raise ValueError(f"history needs {sorted(missing)}")
        lengths = {len(values) for values in self.history.values()}
        if len(lengths) != 1:
            raise ValueError("history needs the same number of epochs for every metric")
        epochs = lengths.pop()
        if len(self.phase_epochs) != len(phases):
            raise ValueError("phase_epochs needs one value per phase")
        if any(
            ran > phase.max_epochs for ran, phase in zip(self.phase_epochs, phases, strict=True)
        ):
            raise ValueError("a phase ran more than its max_epochs")
        if sum(self.phase_epochs) != epochs:
            raise ValueError("phase_epochs must add up to the epochs in history")
        losses = self.history["val_loss"]
        if self.best_epoch >= epochs or losses[self.best_epoch] != min(losses):
            raise ValueError("best_epoch must be the epoch of the lowest val_loss")
        return self


_EXPERIMENT_FIELDS = ExperimentMetadata.model_fields.keys() - RunMetadata.model_fields.keys()


def check_category(category: Category, *, dirty: bool, gate_1_passed: bool) -> None:
    """Refuse a FINAL run from uncommitted code or before Gate 1 (ADR-0006).

    Call it before training: refusing only when recording would waste the run.
    """
    if category != "FINAL":
        return
    if dirty is not False:
        raise RunError("FINAL runs need a clean working tree")
    if gate_1_passed is not True:
        raise RunError("FINAL runs need Gate 1 passed")


def load_run(directory: Path) -> RunMetadata:
    """Read a run record of either kind. Records made before T-022 have none of its fields."""
    payload = json.loads((directory / RUN_FILE).read_text("utf-8"))
    schema = ExperimentMetadata if _EXPERIMENT_FIELDS & payload.keys() else RunMetadata
    return schema.model_validate(payload)


def _check_run_id(run_id: str) -> None:
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", run_id) is None:
        raise ValueError("Run ID must contain 1-128 letters, digits, dots, underscores or hyphens")


def _record(metadata: RunMetadata, run_id: str) -> bytes:
    # Validated again: a record changed after validation must not be written unreadable.
    type(metadata).model_validate(metadata.model_dump())

    # Module versions, not distribution metadata: the ROCm image ships TensorFlow and Keras as
    # `tensorflow_rocm` and `keras-nightly`, so `importlib.metadata.version("tensorflow")` fails.
    import keras
    import tensorflow as tf

    payload = {
        **metadata.model_dump(mode="json"),
        "run_id": run_id,
        "recorded_at": datetime.now(UTC).isoformat(),
        "versions": {
            "python": platform.python_version(),
            "tensorflow": str(tf.__version__),
            "keras": str(keras.__version__),
            "package": __version__,
        },
    }
    return (json.dumps(payload, allow_nan=False, indent=2) + "\n").encode("utf-8")


def record_run(root: Path, run_id: str, metadata: RunMetadata) -> Path:
    """Create a run record once and return its directory."""
    _check_run_id(run_id)
    contents = _record(metadata, run_id)
    root.mkdir(parents=True, exist_ok=True)
    directory = root / run_id
    directory.mkdir()
    try:
        publish_new_file(directory / RUN_FILE, contents)
    except OSError:
        directory.rmdir()
        raise
    return directory


# --- Training runs (T-024): progress, failures and the GPU budget -----------------------------

Status = Literal["RUNNING", "COMPLETE", "FAILED", "INTERRUPTED", "OVER_BUDGET"]


class Progress(BaseModel):
    """State of a run while it trains. Every run spends budget; only COMPLETE ones are results."""

    category: Category
    group: Group
    status: Status
    elapsed_seconds: Duration
    reason: str = ""


def budget_of(category: Category, group: Group) -> str:
    return "RESERVE" if group == "E9" else category


def start_run(root: Path, run_id: str, category: Category, group: Group) -> Path:
    """Claim a new run directory before training, so a run ID is never trained twice."""
    _check_run_id(run_id)
    root.mkdir(parents=True, exist_ok=True)
    directory = root / run_id
    directory.mkdir()
    write_progress(
        directory, Progress(category=category, group=group, status="RUNNING", elapsed_seconds=0.0)
    )
    return directory


def write_progress(directory: Path, progress: Progress) -> None:
    """Replace `progress.json` atomically: a reader sees the old state or the new one."""
    contents = (progress.model_dump_json(indent=2) + "\n").encode("utf-8")
    with NamedTemporaryFile(dir=directory, delete=False) as temporary:
        temporary.write(contents)
    os.replace(temporary.name, directory / PROGRESS_FILE)


def read_progress(directory: Path) -> Progress:
    return Progress.model_validate_json((directory / PROGRESS_FILE).read_bytes())


def finish_run(directory: Path, metadata: ExperimentMetadata, files: Mapping[str, bytes]) -> None:
    """Write the result files and then `run.json`, which makes the run a result."""
    contents = _record(metadata, directory.name)
    progress = read_progress(directory)
    if progress.status != "RUNNING":
        raise RunError(f"{directory.name} is {progress.status}, not RUNNING")
    if (progress.category, progress.group) != (metadata.category, metadata.group):
        raise RunError(f"{directory.name} was started as another category or group")
    for name, data in files.items():
        if name in (RUN_FILE, PROGRESS_FILE) or Path(name).name != name:
            raise ValueError(f"invalid result file name {name!r}")
        publish_new_file(directory / name, data)
    publish_new_file(directory / RUN_FILE, contents)
    write_progress(
        directory,
        progress.model_copy(
            update={"status": "COMPLETE", "elapsed_seconds": metadata.duration_seconds}
        ),
    )


def used_seconds(root: Path, budget: str) -> float:
    """Seconds spent by every run of `budget` under `root`, complete or not."""
    total = 0.0
    if not root.exists():
        return total
    for directory in sorted(path for path in root.iterdir() if path.is_dir()):
        if (directory / RUN_FILE).exists():
            run = load_run(directory)
            if isinstance(run, ExperimentMetadata) and budget_of(run.category, run.group) == budget:
                total += run.duration_seconds
        elif (directory / PROGRESS_FILE).exists():
            progress = read_progress(directory)
            if budget_of(progress.category, progress.group) == budget:
                total += progress.elapsed_seconds
    return total


def check_budget(root: Path, category: Category, group: Group) -> float:
    """Seconds left in the budget of a new run; refuse it when nothing is left."""
    budget = budget_of(category, group)
    left = CEILING_HOURS[budget] * 3600 - used_seconds(root, budget)
    if left <= 0:
        raise RunError(f"the {budget} budget of {CEILING_HOURS[budget]:g} h is spent")
    return left


# --- Machine description (RF-08, RNF-08) ---------------------------------------------------


def _first_line(path: Path, prefix: str = "") -> str | None:
    try:
        lines = path.read_text("utf-8", errors="replace").splitlines()
    except OSError:
        return None
    return next((line for line in lines if line.startswith(prefix)), None)


def _value(line: str | None, separator: str) -> str | None:
    return line.split(separator, 1)[1].strip().strip('"') if line and separator in line else None


def _gib(kib: str | None) -> float | None:
    return round(int(kib.split()[0]) / 2**20, 1) if kib else None


def describe_machine(root: Path = Path("/")) -> dict[str, JsonValue]:
    """CPU, cores, RAM, GPU, VRAM, OS and ROCm of the machine, read where TensorFlow is not needed.

    Unknown values are None. In a container, /proc shows the host's CPU and RAM; the container's own
    limits are recorded apart.
    """
    import tensorflow as tf

    gpus: list[JsonValue] = []
    for gpu in tf.config.list_physical_devices("GPU"):
        details = tf.config.experimental.get_device_details(gpu)
        gpus.append(str(details.get("device_name", gpu.name)))
    vram = [
        int(path.read_text("utf-8"))
        for path in sorted(root.glob("sys/class/drm/card*/device/mem_info_vram_total"))
    ]
    quota = _first_line(root / "sys/fs/cgroup/cpu.max")
    memory = _first_line(root / "sys/fs/cgroup/memory.max")
    parts = quota.split() if quota else []
    return {
        "cpu": _value(_first_line(root / "proc/cpuinfo", "model name"), ":"),
        "cores": os.cpu_count(),
        "ram_gib": _gib(_value(_first_line(root / "proc/meminfo", "MemTotal"), ":")),
        "container_cpus": (
            round(int(parts[0]) / int(parts[1]), 2)
            if len(parts) == 2 and parts[0] != "max"
            else None
        ),
        "container_memory_gib": (
            round(int(memory) / 2**30, 1) if memory and memory.isdigit() else None
        ),
        "gpus": gpus,
        "vram_gib": round(max(vram) / 2**30, 1) if gpus and vram else None,
        "gpu_memory_limit_mib": gpu_memory_limit_mib() if gpus else None,
        "host_os": os.environ.get("HOST_OS") or None,
        "container_os": _value(_first_line(root / "etc/os-release", "PRETTY_NAME"), "="),
        "kernel": platform.release(),
        "rocm": _first_line(root / "opt/rocm/.info/version"),
    }
