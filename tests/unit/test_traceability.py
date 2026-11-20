import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from deeplearning_redes_neurais.data_manifest import collect_manifest, main
from deeplearning_redes_neurais.runs import RunMetadata, record_run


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
    assert set(payload["versions"]) == {"python", "torch", "package"}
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
