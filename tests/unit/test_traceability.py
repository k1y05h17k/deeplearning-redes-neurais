import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from deeplearning_redes_neurais.data_manifest import collect_manifest, main
from deeplearning_redes_neurais.runs import (
    CEILING_HOURS,
    PROGRESS_FILE,
    RUN_FILE,
    Category,
    ExperimentMetadata,
    Progress,
    RunError,
    RunMetadata,
    check_budget,
    check_category,
    describe_machine,
    finish_run,
    load_run,
    read_progress,
    record_run,
    start_run,
    used_seconds,
    write_progress,
)


@pytest.fixture
def metadata() -> RunMetadata:
    return RunMetadata(
        seed=42,
        config={"seed": 42},
        commit="a" * 40,
        dirty=True,
        data_hashes={"sample": "a" * 64},
        device="cpu",
        duration_seconds=0.1,
        metrics={"loss": 0.5},
    )


def test_record_run_and_refuse_reuse(tmp_path: Path, metadata: RunMetadata) -> None:
    directory = record_run(tmp_path, "run-1", metadata)
    record = directory / "run.json"
    original = record.read_bytes()
    payload = json.loads(original)
    assert payload["run_id"] == "run-1"
    assert set(payload["versions"]) == {"python", "tensorflow", "keras", "package"}
    for key, value in metadata.model_dump().items():
        assert payload[key] == value

    with pytest.raises(FileExistsError):
        record_run(tmp_path, "run-1", metadata)

    assert record.read_bytes() == original


@pytest.mark.parametrize("run_id", ["../escape", "bad/name", "", ".."])
def test_record_run_rejects_path_components(
    tmp_path: Path, metadata: RunMetadata, run_id: str
) -> None:
    with pytest.raises(ValueError, match="Run ID"):
        record_run(tmp_path, run_id, metadata)
    assert not list(tmp_path.iterdir())


def test_only_one_concurrent_writer_owns_a_run(tmp_path: Path, metadata: RunMetadata) -> None:
    def attempt() -> bool:
        try:
            record_run(tmp_path, "run-1", metadata)
        except FileExistsError:
            return False
        return True

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(attempt)
        second = executor.submit(attempt)
        assert sorted((first.result(), second.result())) == [False, True]


def _config(**identity: Any) -> dict[str, Any]:
    """A valid ExperimentConfig: model B, two phases of up to 5 epochs."""
    return {
        **identity,
        "model": {"architecture": "RESNET50", "dropout": 0.0},
        "optimizer": {"name": "adam"},
        "loss": {"name": "cross_entropy", "class_weights": False, "label_smoothing": 0.0},
        "training": {
            "batch_size": 32,
            "image_size": 224,
            "augmentation": True,
            "patience": 5,
            "train_fraction": 1.0,
            "phases": [
                {"trainable": "head", "max_epochs": 5, "learning_rate": 0.001},
                {"trainable": "all", "max_epochs": 5, "learning_rate": 0.0001},
            ],
        },
    }


def _experiment(**changes: Any) -> dict[str, Any]:
    identity = {"category": "COMPARATIVE", "group": "E1", "seed": 42, "split_sha256": "b" * 64}
    identity |= {key: value for key, value in changes.items() if key in identity}
    return {
        **identity,
        "config": _config(**identity),
        "commit": "a" * 40,
        "dirty": True,
        "data_hashes": {"split-color.csv": identity["split_sha256"]},
        "device": "/GPU:0",
        "duration_seconds": 12.5,
        "metrics": {"val_f1_macro": 0.5},
        "gate_1_passed": False,
        "parameters": 100,
        "trainable_parameters": [10, 100],
        "history": _history(2),
        "phase_epochs": [1, 1],
        "best_epoch": 1,
        "weights_sha256": "c" * 64,
        "hardware": {"cpu": "Example CPU", "cores": 8, "gpus": []},
        **changes,
    }


def _history(epochs: int, best: int | None = None) -> dict[str, list[Any]]:
    """Losses that fall every epoch, or that are lowest at `best`."""
    best = epochs - 1 if best is None else best
    val_loss = [1.0 + abs(epoch - best) for epoch in range(epochs)]
    return {"loss": [2.0] * epochs, "val_loss": val_loss, "val_f1_macro": [0.5] * epochs}


FINAL = {"category": "FINAL", "group": "FINAL", "dirty": False, "gate_1_passed": True}


def test_experiment_record_keeps_every_field_and_is_never_overwritten(tmp_path: Path) -> None:
    metadata = ExperimentMetadata.model_validate(_experiment())
    directory = record_run(tmp_path, "run-1", metadata)
    original = (directory / "run.json").read_bytes()

    payload = json.loads(original)
    for key, value in _experiment().items():
        assert payload[key] == value
    assert load_run(directory) == metadata

    with pytest.raises(FileExistsError):
        record_run(tmp_path, "run-1", metadata)
    assert (directory / "run.json").read_bytes() == original


def test_records_without_category_stay_readable(tmp_path: Path, metadata: RunMetadata) -> None:
    loaded = load_run(record_run(tmp_path, "run-1", metadata))
    assert type(loaded) is RunMetadata
    assert loaded == metadata


@pytest.mark.parametrize(
    "field",
    [
        "category",
        "group",
        "split_sha256",
        "gate_1_passed",
        "parameters",
        "trainable_parameters",
        "history",
        "duration_seconds",
        "phase_epochs",
        "best_epoch",
        "weights_sha256",
        "hardware",
    ],
)
def test_experiment_fields_are_required(field: str) -> None:
    payload = _experiment()
    del payload[field]
    with pytest.raises(ValidationError, match=field):
        ExperimentMetadata.model_validate(payload)


@pytest.mark.parametrize(
    "changes",
    [
        {"category": "final"},
        {"group": "E10"},
        {"parameters": -1},
        {"parameters": 99},
        {"trainable_parameters": []},
        {"trainable_parameters": [10, 101]},
        {"trainable_parameters": [-1, 100]},
        {"trainable_parameters": [100]},
        {"trainable_parameters": [10, 100, 100]},
        {"history": _history(1)},
        {"history": _history(11), "phase_epochs": [5, 6], "best_epoch": 10},
        {"seed": True},
        {"seed": 42.0},
        {"dirty": "true"},
        {"history": {}},
        {"history": {"loss": []}},
        {"history": {"loss": [1.0], "val_loss": [1.0, 2.0]}},
        {"history": {"loss": [1.0] * 2, "val_loss": [1.0] * 3}},
        {"history": {**_history(2), "val_loss": [1.0, 2.0, 3.0]}},
        {"history": {key: v for key, v in _history(2).items() if key != "val_f1_macro"}},
        {"history": {key: v for key, v in _history(2).items() if key != "val_loss"}},
        {"history": {key: v for key, v in _history(2).items() if key != "loss"}},
        {"phase_epochs": [2]},
        {"phase_epochs": [1, 1, 1], "history": _history(3)},
        {"phase_epochs": [0, 2]},
        {"phase_epochs": [1, 2]},
        {"phase_epochs": [6, 1], "history": _history(7)},
        {"phase_epochs": [1, True]},
        {"best_epoch": 0},
        {"best_epoch": 2},
        {"best_epoch": -1},
        {"weights_sha256": "x"},
        {"hardware": None},
        {"trainable_parameters": [101, 100]},
        {"parameters": True},
        {"parameters": "100"},
        {"parameters": 100.0},
        {"trainable_parameters": [10, "100"]},
        {"history": {"loss": [1.0, "1.0"]}},
        {"history": {"loss": [1.0, float("nan")]}},
        {"history": {"loss": [1.0, float("inf")]}},
        {"gate_1_passed": "true"},
        {"gate_1_passed": None},
        {"data_hashes": {}},
        {"data_hashes": {"split-color.csv": "c" * 64}},
    ],
)
def test_inconsistent_experiments_are_refused(changes: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        ExperimentMetadata.model_validate(_experiment(**changes))


@pytest.mark.parametrize(
    ("field", "other"),
    [("category", "PRELIMINARY"), ("group", "E2"), ("seed", 7), ("split_sha256", "c" * 64)],
)
def test_record_must_agree_with_its_configuration(field: str, other: object) -> None:
    payload = _experiment()
    payload["config"][field] = other
    with pytest.raises(ValidationError, match=f"{field} differs"):
        ExperimentMetadata.model_validate(payload)


def test_history_may_stop_early_but_needs_an_epoch_per_phase() -> None:
    for phases in ([1, 1], [5, 5], [1, 5], [5, 1]):
        epochs = sum(phases)
        ExperimentMetadata.model_validate(
            _experiment(history=_history(epochs), phase_epochs=phases, best_epoch=epochs - 1)
        )


def test_best_epoch_may_be_in_any_phase() -> None:
    for best in range(4):
        ExperimentMetadata.model_validate(
            _experiment(history=_history(4, best), phase_epochs=[2, 2], best_epoch=best)
        )


@pytest.mark.parametrize("field", ["model", "optimizer", "loss", "training"])
def test_configuration_must_be_complete(field: str) -> None:
    payload = _experiment()
    del payload["config"][field]
    with pytest.raises(ValidationError, match=rf"(?s){field}\n  Field required"):
        ExperimentMetadata.model_validate(payload)


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("model", "architecture"), "VGG16"),
        (("group",), "FINAL"),
        (("training", "image_size"), 160),
        (("extra",), 1),
        (("seed",), "42"),
        (("model", "dropout"), "0"),
        (("training", "batch_size"), 32.0),
    ],
)
def test_configuration_must_be_valid(path: tuple[str, ...], value: object) -> None:
    payload = _experiment()
    target = payload["config"]
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(ValidationError):
        ExperimentMetadata.model_validate(payload)


def test_record_seed_is_a_real_integer() -> None:
    payload = _experiment(seed=1)
    payload["seed"] = True  # equal to 1 in Python, so only the strict type refuses it
    with pytest.raises(ValidationError, match="seed"):
        ExperimentMetadata.model_validate(payload)


@pytest.mark.parametrize("dirty", ["false", 0])
def test_final_needs_a_real_boolean_for_a_clean_tree(dirty: object) -> None:
    with pytest.raises(ValidationError):
        ExperimentMetadata.model_validate(_experiment(**{**FINAL, "dirty": dirty}))


@pytest.mark.parametrize(
    "missing",
    [
        ["category"],
        ["history"],
        ["category", "history"],
        ["category", "group", "split_sha256", "gate_1_passed", "parameters", "history"],
    ],
)
def test_experiment_record_missing_fields_is_not_read_as_an_older_record(
    tmp_path: Path, missing: list[str]
) -> None:
    payload = _experiment()
    for field in missing:
        del payload[field]
    (tmp_path / "run.json").write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValidationError, match=missing[0]):
        load_run(tmp_path)


def test_parameter_counts_may_be_zero() -> None:
    ExperimentMetadata.model_validate(_experiment(parameters=0, trainable_parameters=[0, 0]))


def test_history_accepts_whole_numbers() -> None:
    history = {"loss": [2, 1], "val_loss": [2, 1], "val_f1_macro": [0, 1]}
    ExperimentMetadata.model_validate(_experiment(history=history))


def test_a_record_changed_after_validation_is_not_written(tmp_path: Path) -> None:
    metadata = ExperimentMetadata.model_validate(_experiment(**FINAL))
    metadata.dirty = True
    with pytest.raises(ValidationError, match="clean working tree"):
        record_run(tmp_path, "run-1", metadata)
    assert not list(tmp_path.iterdir())


def test_final_is_accepted_only_from_clean_code_after_gate_1() -> None:
    ExperimentMetadata.model_validate(_experiment(**FINAL))
    with pytest.raises(ValidationError, match="clean working tree"):
        ExperimentMetadata.model_validate(_experiment(**{**FINAL, "dirty": True}))
    with pytest.raises(ValidationError, match="Gate 1"):
        ExperimentMetadata.model_validate(_experiment(**{**FINAL, "gate_1_passed": False}))


def test_final_is_refused_before_training() -> None:
    check_category("FINAL", dirty=False, gate_1_passed=True)
    with pytest.raises(RunError, match="clean working tree"):
        check_category("FINAL", dirty=True, gate_1_passed=True)
    with pytest.raises(RunError, match="Gate 1"):
        check_category("FINAL", dirty=False, gate_1_passed=False)


@pytest.mark.parametrize("category", ["PRELIMINARY", "COMPARATIVE"])
def test_other_categories_may_run_before_gate_1(category: Category) -> None:
    check_category(category, dirty=True, gate_1_passed=False)


def test_manifest_hashes_relative_regular_files(tmp_path: Path) -> None:
    (tmp_path / ".gitkeep").touch()
    (tmp_path / "nested").mkdir()
    (tmp_path / "nested" / "sample").write_bytes(b"sample")

    [marker, entry] = collect_manifest(tmp_path)

    assert marker.path == ".gitkeep"
    assert marker.size == 0

    assert entry.path == "nested/sample"
    assert entry.size == 6
    assert entry.sha256 == hashlib.sha256(b"sample").hexdigest()


def test_manifest_rejects_symlinks(tmp_path: Path) -> None:
    (tmp_path / "link").symlink_to(tmp_path / "missing")

    with pytest.raises(ValueError, match="only directories and regular files"):
        collect_manifest(tmp_path)


@pytest.mark.parametrize("change", ["edit", "remove", "add"])
def test_manifest_cli_detects_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    root = tmp_path / "raw"
    root.mkdir()
    sample = root / "sample"
    sample.write_bytes(b"old")
    manifest = tmp_path / "manifest.json"

    monkeypatch.setattr(sys, "argv", ["manifest", "create", str(root), str(manifest)])
    assert main() == 0
    assert main() == 1

    monkeypatch.setattr(sys, "argv", ["manifest", "verify", str(root), str(manifest)])
    assert main() == 0

    if change == "edit":
        sample.write_bytes(b"new")
    elif change == "remove":
        sample.unlink()
    else:
        (root / "new").touch()

    assert main() == 1


def test_manifest_can_retry_after_publish_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "raw"
    root.mkdir()
    destination = tmp_path / "manifest.json"
    monkeypatch.setattr(sys, "argv", ["manifest", "create", str(root), str(destination)])

    def fail_publish(*args: object) -> None:
        raise PermissionError("publication failed")

    with monkeypatch.context() as patch:
        patch.setattr(os, "link", fail_publish)
        assert main() == 1

    assert set(tmp_path.iterdir()) == {root}
    assert main() == 0
    assert destination.is_file()


# --- Training runs (T-024) ------------------------------------------------------------------


def _progress(status: str = "RUNNING", seconds: float = 0.0, **identity: Any) -> Progress:
    values = {"category": "COMPARATIVE", "group": "E1", **identity}
    return Progress(status=status, elapsed_seconds=seconds, **values)


def test_a_started_run_is_claimed_once_and_is_not_a_result(tmp_path: Path) -> None:
    directory = start_run(tmp_path, "r1", "COMPARATIVE", "E1")
    assert read_progress(directory) == _progress()
    assert not (directory / RUN_FILE).exists()
    with pytest.raises(FileExistsError):
        start_run(tmp_path, "r1", "COMPARATIVE", "E1")
    with pytest.raises(ValueError, match="Run ID"):
        start_run(tmp_path, "../r2", "COMPARATIVE", "E1")


def test_progress_is_replaced_whole(tmp_path: Path) -> None:
    directory = start_run(tmp_path, "r1", "COMPARATIVE", "E1")
    write_progress(directory, _progress("FAILED", 12.5, reason="nan"))
    assert read_progress(directory) == _progress("FAILED", 12.5, reason="nan")
    assert sorted(path.name for path in directory.iterdir()) == [PROGRESS_FILE]


def test_finish_run_writes_the_results_then_the_record(tmp_path: Path) -> None:
    directory = start_run(tmp_path, "r1", "COMPARATIVE", "E1")
    metadata = ExperimentMetadata.model_validate(_experiment())
    finish_run(directory, metadata, {"evaluation.json": b"{}"})

    assert load_run(directory) == metadata
    assert (directory / "evaluation.json").read_bytes() == b"{}"
    assert read_progress(directory) == _progress("COMPLETE", metadata.duration_seconds)
    with pytest.raises(RunError, match="COMPLETE"):
        finish_run(directory, metadata, {})


@pytest.mark.parametrize("name", [RUN_FILE, PROGRESS_FILE, "../x.json", "sub/x.json"])
def test_finish_run_refuses_reserved_or_outside_names(tmp_path: Path, name: str) -> None:
    directory = start_run(tmp_path, "r1", "COMPARATIVE", "E1")
    with pytest.raises(ValueError, match="invalid result file name"):
        finish_run(directory, ExperimentMetadata.model_validate(_experiment()), {name: b"{}"})
    assert not (directory / RUN_FILE).exists()


@pytest.mark.parametrize("status", ["FAILED", "INTERRUPTED", "OVER_BUDGET", "COMPLETE"])
def test_only_a_running_run_can_be_finished(tmp_path: Path, status: str) -> None:
    directory = start_run(tmp_path, "r1", "COMPARATIVE", "E1")
    write_progress(directory, _progress(status, 1.0))
    with pytest.raises(RunError, match=status):
        finish_run(directory, ExperimentMetadata.model_validate(_experiment()), {})
    assert not (directory / RUN_FILE).exists()


def test_a_run_is_finished_under_the_category_it_started_with(tmp_path: Path) -> None:
    directory = start_run(tmp_path, "r1", "COMPARATIVE", "E2")
    with pytest.raises(RunError, match="another category or group"):
        finish_run(directory, ExperimentMetadata.model_validate(_experiment()), {})


def test_budget_counts_every_run_of_its_category(tmp_path: Path, metadata: RunMetadata) -> None:
    complete = start_run(tmp_path, "complete", "COMPARATIVE", "E1")
    finish_run(complete, ExperimentMetadata.model_validate(_experiment()), {})  # 12.5 s
    for run_id, status, seconds, identity in [
        ("failed", "FAILED", 100.0, {}),
        ("interrupted", "INTERRUPTED", 1000.0, {}),
        ("running", "RUNNING", 10000.0, {}),
        ("e9", "COMPLETE", 7.0, {"group": "E9"}),
        ("preliminary", "FAILED", 3.0, {"category": "PRELIMINARY", "group": "BASELINE"}),
    ]:
        directory = start_run(tmp_path, run_id, "COMPARATIVE", "E1")
        write_progress(directory, _progress(status, seconds, **identity))
    record_run(tmp_path, "older", metadata)  # records before T-022 spend no budget
    (tmp_path / "notes.txt").write_text("not a run", "utf-8")
    (tmp_path / "empty").mkdir()

    assert used_seconds(tmp_path, "COMPARATIVE") == 12.5 + 100 + 1000 + 10000
    assert used_seconds(tmp_path, "RESERVE") == 7.0
    assert used_seconds(tmp_path, "PRELIMINARY") == 3.0
    assert used_seconds(tmp_path, "FINAL") == 0.0
    assert used_seconds(tmp_path / "missing", "FINAL") == 0.0


def test_budget_ceilings_are_those_of_rnf_05() -> None:
    # Gate 7 (user decision, 2026-11-25): model A gets up to 20 epochs on the sample; T-027 (user
    # decision, 2026-11-25): 0.5 h moved from FINAL to COMPARATIVE once GELU won E3.
    assert CEILING_HOURS == {"PRELIMINARY": 0.5, "COMPARATIVE": 5.5, "FINAL": 3.5, "RESERVE": 0.5}
    assert sum(CEILING_HOURS.values()) == 10


def test_a_spent_budget_refuses_new_runs(tmp_path: Path) -> None:
    assert check_budget(tmp_path, "PRELIMINARY", "BASELINE") == 1800
    directory = start_run(tmp_path, "r1", "PRELIMINARY", "BASELINE")
    write_progress(directory, _progress("FAILED", 1799, category="PRELIMINARY", group="BASELINE"))
    assert check_budget(tmp_path, "PRELIMINARY", "BASELINE") == 1
    write_progress(directory, _progress("FAILED", 1800, category="PRELIMINARY", group="BASELINE"))
    with pytest.raises(RunError, match=r"PRELIMINARY budget of 0\.5 h is spent"):
        check_budget(tmp_path, "PRELIMINARY", "BASELINE")
    assert check_budget(tmp_path, "COMPARATIVE", "E9") == 1800
    assert check_budget(tmp_path, "COMPARATIVE", "E1") == 5.5 * 3600


def test_machine_is_read_from_proc_sys_and_os_release(tmp_path: Path) -> None:
    files = {
        "proc/cpuinfo": "processor\t: 0\nmodel name\t: Example CPU 9000\n",
        "proc/meminfo": "MemTotal:       65536000 kB\nMemFree: 1 kB\n",
        "sys/fs/cgroup/cpu.max": "1200000 100000\n",
        "sys/fs/cgroup/memory.max": f"{24 * 2**30}\n",
        "etc/os-release": 'NAME="Ubuntu"\nPRETTY_NAME="Ubuntu 24.04.3 LTS"\n',
        "opt/rocm/.info/version": "7.1.0-1\n",
    }
    for name, contents in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(contents, "utf-8")

    machine = describe_machine(tmp_path)

    assert machine["cpu"] == "Example CPU 9000"
    assert machine["cores"] == os.cpu_count()
    assert machine["ram_gib"] == 62.5
    assert (machine["container_cpus"], machine["container_memory_gib"]) == (12.0, 24.0)
    assert machine["container_os"] == "Ubuntu 24.04.3 LTS"
    assert machine["rocm"] == "7.1.0-1"
    # The test container sees no GPU: no GPU, VRAM or cap are claimed.
    assert (machine["gpus"], machine["vram_gib"], machine["gpu_memory_limit_mib"]) == (
        [],
        None,
        None,
    )


def test_unknown_machine_values_are_none(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "sys/fs/cgroup").mkdir(parents=True)
    (tmp_path / "sys/fs/cgroup/cpu.max").write_text("max 100000\n", "utf-8")
    (tmp_path / "sys/fs/cgroup/memory.max").write_text("max\n", "utf-8")
    monkeypatch.delenv("HOST_OS", raising=False)
    machine = describe_machine(tmp_path)
    for key in (
        "cpu",
        "ram_gib",
        "container_cpus",
        "container_memory_gib",
        "container_os",
        "rocm",
        "host_os",
    ):
        assert machine[key] is None, key


def test_host_os_comes_from_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOST_OS", "Ubuntu 26.04 LTS")
    assert describe_machine(tmp_path)["host_os"] == "Ubuntu 26.04 LTS"


def test_gpu_vram_and_cap_are_recorded_when_a_gpu_is_visible(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import tensorflow as tf

    gpu = tf.config.PhysicalDevice("/physical_device:GPU:0", "GPU")
    monkeypatch.setattr(tf.config, "list_physical_devices", lambda kind=None: [gpu])
    monkeypatch.setattr(
        tf.config.experimental, "get_device_details", lambda device: {"device_name": "Example GPU"}
    )
    monkeypatch.setenv("GPU_MEMORY_LIMIT_MIB", "10240")
    for card, size in (("card0", 512 * 2**20), ("card1", 16 * 2**30)):
        path = tmp_path / f"sys/class/drm/{card}/device/mem_info_vram_total"
        path.parent.mkdir(parents=True)
        path.write_text(f"{size}\n", "utf-8")

    machine = describe_machine(tmp_path)

    assert machine["gpus"] == ["Example GPU"]
    assert (machine["vram_gib"], machine["gpu_memory_limit_mib"]) == (16.0, 10240)
