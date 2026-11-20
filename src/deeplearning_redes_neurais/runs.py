"""Record a completed experiment in a new local directory."""

import json
import platform
import re
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, Field, FiniteFloat, JsonValue

from deeplearning_redes_neurais import __version__
from deeplearning_redes_neurais._local_files import publish_new_file
from deeplearning_redes_neurais.data_manifest import Sha256

Commit = Annotated[str, Field(pattern=r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")]
Duration = Annotated[FiniteFloat, Field(ge=0)]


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


def record_run(root: Path, run_id: str, metadata: RunMetadata) -> Path:
    """Create a run record once and return its directory."""
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", run_id) is None:
        raise ValueError("Run ID must contain 1-128 letters, digits, dots, underscores or hyphens")

    payload = {
        **metadata.model_dump(mode="json"),
        "run_id": run_id,
        "recorded_at": datetime.now(UTC).isoformat(),
        "versions": {
            "python": platform.python_version(),
            "torch": version("torch"),
            "package": __version__,
        },
    }
    contents = (json.dumps(payload, allow_nan=False, indent=2) + "\n").encode("utf-8")
    root.mkdir(parents=True, exist_ok=True)
    directory = root / run_id
    directory.mkdir()
    try:
        publish_new_file(directory / "run.json", contents)
    except OSError:
        directory.rmdir()
        raise
    return directory
