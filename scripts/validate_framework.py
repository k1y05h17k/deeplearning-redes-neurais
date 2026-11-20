"""Exercise the local framework with one step over synthetic data."""

import argparse
import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

import torch
from pydantic import BaseModel
from torch import nn

from deeplearning_redes_neurais.config import load_config
from deeplearning_redes_neurais.data_manifest import collect_manifest
from deeplearning_redes_neurais.device import select_device
from deeplearning_redes_neurais.logging import configure_logging
from deeplearning_redes_neurais.runs import RunMetadata, record_run
from deeplearning_redes_neurais.seeding import set_seed


class DemoConfig(BaseModel):
    seed: int
    learning_rate: float


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--dirty", action="store_true")
    args = parser.parse_args()

    configure_logging()
    logger = logging.getLogger(__name__)
    run_id = f"demo-{uuid4().hex}"
    started = perf_counter()
    extra = {"run_id": run_id}
    logger.info("Starting synthetic CPU demonstration", extra=extra)

    with TemporaryDirectory() as temporary:
        workspace = Path(temporary)
        config_path = workspace / "demo.yaml"
        config_path.write_text("seed: 42\nlearning_rate: 0.01\n", encoding="utf-8")
        config = load_config(config_path, DemoConfig)
        raw = workspace / "raw"
        raw.mkdir()
        sample = raw / "synthetic.json"
        sample.write_text(json.dumps([[0.0, 1.0], [1.0, 0.0]]), encoding="utf-8")
        manifest = collect_manifest(raw)

        device = select_device(force_cpu=True)
        set_seed(config.seed)
        inputs = torch.tensor(json.loads(sample.read_text(encoding="utf-8")), device=device)
        model = nn.Linear(2, 2, device=device)
        optimizer = torch.optim.SGD(model.parameters(), lr=config.learning_rate)
        loss = nn.functional.mse_loss(model(inputs), inputs)
        loss.backward()
        optimizer.step()
        if collect_manifest(raw) != manifest:
            raise RuntimeError("Synthetic raw data changed during the demo")

    record = record_run(
        Path("experiments"),
        run_id,
        RunMetadata(
            seed=config.seed,
            config=config.model_dump(mode="json"),
            commit=args.commit,
            dirty=args.dirty,
            data_hashes={entry.path: entry.sha256 for entry in manifest},
            device=str(device),
            duration_seconds=perf_counter() - started,
            metrics={"synthetic_loss": loss.item()},
        ),
    )
    logger.info("Run saved to %s", record / "run.json", extra=extra)


if __name__ == "__main__":
    main()
