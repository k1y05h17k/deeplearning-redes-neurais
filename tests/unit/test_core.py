import json
import logging
import random
import traceback
from pathlib import Path

import numpy as np
import pytest
import tensorflow as tf
from pydantic import BaseModel

from deeplearning_redes_neurais.config import ConfigError, load_config
from deeplearning_redes_neurais.device import (
    DeviceConfigError,
    gpu_memory_limit_mib,
    select_device,
)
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


def test_seed_repeats_python_numpy_and_tensorflow_sequences() -> None:
    set_seed(42)
    expected_python = random.getstate()
    expected_numpy = np.random.get_state()[1].copy()
    expected_tensor = tf.random.uniform((8,)).numpy()

    set_seed(42)

    assert random.getstate() == expected_python
    np.testing.assert_array_equal(np.random.get_state()[1], expected_numpy)
    np.testing.assert_array_equal(tf.random.uniform((8,)).numpy(), expected_tensor)


class _FakeConfig:
    def __init__(self, gpus: list[str], *, initialized: bool = False) -> None:
        self.gpus = gpus
        self.initialized = initialized
        self.calls: list[tuple[str, int]] = []
        self.current: list[tf.config.LogicalDeviceConfiguration] = []

    def list_physical_devices(self, kind: str) -> list[str]:
        assert kind == "GPU"
        return self.gpus

    def set_logical_device_configuration(
        self, gpu: str, config: list[tf.config.LogicalDeviceConfiguration]
    ) -> None:
        if self.initialized:
            raise RuntimeError("Virtual devices cannot be modified after being initialized")
        self.calls.append((gpu, config[0].memory_limit))
        self.current = config

    def get_logical_device_configuration(
        self, gpu: str
    ) -> list[tf.config.LogicalDeviceConfiguration]:
        return self.current


def _patch_config(monkeypatch: pytest.MonkeyPatch, fake: _FakeConfig) -> None:
    for name in (
        "list_physical_devices",
        "set_logical_device_configuration",
        "get_logical_device_configuration",
    ):
        monkeypatch.setattr(tf.config, name, getattr(fake, name))


@pytest.mark.parametrize(
    ("gpus", "force_cpu", "expected", "capped"),
    [
        ([], False, "/CPU:0", []),
        (["gpu0"], True, "/CPU:0", ["gpu0"]),
        (["gpu0"], False, "/GPU:0", ["gpu0"]),
        (["gpu0", "gpu1"], False, "/GPU:0", ["gpu0", "gpu1"]),
    ],
)
def test_select_device_caps_vram_whenever_a_gpu_is_visible(
    monkeypatch: pytest.MonkeyPatch,
    gpus: list[str],
    force_cpu: bool,
    expected: str,
    capped: list[str],
) -> None:
    monkeypatch.setenv("GPU_MEMORY_LIMIT_MIB", "2048")
    fake = _FakeConfig(gpus)
    _patch_config(monkeypatch, fake)

    assert select_device(force_cpu=force_cpu) == expected
    assert fake.calls == [(gpu, 2048) for gpu in capped]


def test_select_device_accepts_an_existing_identical_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GPU_MEMORY_LIMIT_MIB", raising=False)
    fake = _FakeConfig(["gpu0"])
    _patch_config(monkeypatch, fake)
    assert select_device() == "/GPU:0"
    fake.initialized = True

    assert select_device() == "/GPU:0"
    assert fake.calls == [("gpu0", 10240)]


def test_select_device_refuses_an_uncapped_initialized_gpu(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_config(monkeypatch, _FakeConfig(["gpu0"], initialized=True))

    with pytest.raises(RuntimeError, match="without the VRAM cap"):
        select_device()


@pytest.mark.gpu
def test_vram_cap_is_applied_before_tests_run() -> None:
    gpus = tf.config.list_physical_devices("GPU")
    if not gpus:
        pytest.skip("ROCm device unavailable")
    limit = gpu_memory_limit_mib()
    for gpu in gpus:
        assert [c.memory_limit for c in tf.config.get_logical_device_configuration(gpu)] == [limit]


@pytest.mark.parametrize("value", ["", "ten", "1.5", "0", "-1"])
def test_invalid_gpu_memory_limit_is_rejected(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("GPU_MEMORY_LIMIT_MIB", value)

    with pytest.raises(DeviceConfigError, match=r"^GPU_MEMORY_LIMIT_MIB must be a positive"):
        gpu_memory_limit_mib()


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
