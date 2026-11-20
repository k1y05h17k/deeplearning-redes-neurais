import json
import logging
import random
import traceback
from pathlib import Path

import pytest
import torch
from pydantic import BaseModel

from deeplearning_redes_neurais.config import ConfigError, load_config
from deeplearning_redes_neurais.device import select_device
from deeplearning_redes_neurais.logging import JsonFormatter, configure_logging
from deeplearning_redes_neurais.seeding import set_seed


class SampleConfig(BaseModel):
    seed: int


def test_load_config(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("seed: 42\n", encoding="utf-8")

    assert load_config(path, SampleConfig) == SampleConfig(seed=42)


@pytest.mark.parametrize(
    "content",
    ["- example-secret", "seed: example-secret", "seed: [example-secret"],
)
def test_load_config_rejects_invalid_yaml_without_echoing_values(
    tmp_path: Path, content: str
) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ConfigError, match=r"config\.yaml") as raised:
        load_config(path, SampleConfig)

    assert "example-secret" not in "".join(traceback.format_exception(raised.value))


def test_seed_repeats_python_and_cpu_torch_sequences() -> None:
    set_seed(42)
    expected_python = random.getstate()
    expected_tensor = torch.rand(8, device="cpu")

    set_seed(42)

    assert random.getstate() == expected_python
    assert torch.equal(torch.rand(8, device="cpu"), expected_tensor)


@pytest.mark.parametrize(
    ("hip", "available", "force_cpu", "expected"),
    [
        (None, True, False, "cpu"),
        ("6.4", False, False, "cpu"),
        ("6.4", True, True, "cpu"),
        ("6.4", True, False, "cuda"),
    ],
)
def test_select_device(
    monkeypatch: pytest.MonkeyPatch,
    hip: str | None,
    available: bool,
    force_cpu: bool,
    expected: str,
) -> None:
    monkeypatch.setattr(torch.version, "hip", hip)
    monkeypatch.setattr(torch.cuda, "is_available", lambda: available)

    assert select_device(force_cpu=force_cpu).type == expected


def test_json_formatter_includes_run_id() -> None:
    record = logging.LogRecord("training", logging.INFO, __file__, 1, "epoch %d", (1,), None)
    record.run_id = "run-1"

    event = json.loads(JsonFormatter().format(record))

    assert event["message"] == "epoch 1"
    assert event["level"] == "INFO"
    assert event["logger"] == "training"
    assert event["run_id"] == "run-1"


def test_invalid_log_level_hides_config_value(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "example-secret")

    with pytest.raises(ValueError, match=r"^Invalid LOG_LEVEL$"):
        configure_logging()
