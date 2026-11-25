"""Select the TensorFlow device and cap GPU memory (ADR-0004)."""

from __future__ import annotations

import os

DEFAULT_GPU_MEMORY_LIMIT_MIB = 10240
_LIMIT_VARIABLE = "GPU_MEMORY_LIMIT_MIB"


class DeviceConfigError(ValueError):
    """Invalid device configuration."""


def gpu_memory_limit_mib() -> int:
    """Return the VRAM cap from `GPU_MEMORY_LIMIT_MIB` (default 10240 MiB)."""
    raw = os.environ.get(_LIMIT_VARIABLE, str(DEFAULT_GPU_MEMORY_LIMIT_MIB))
    try:
        limit = int(raw)
    except ValueError:
        raise DeviceConfigError(f"{_LIMIT_VARIABLE} must be a positive integer (MiB)") from None
    if limit <= 0:
        raise DeviceConfigError(f"{_LIMIT_VARIABLE} must be a positive integer (MiB)")
    return limit


def select_device(*, force_cpu: bool = False) -> str:
    """Cap TensorFlow's VRAM and return "/GPU:0" or "/CPU:0" for use with `tf.device`.

    Call it before any TensorFlow operation. When GPUs are visible, each one is limited to
    `GPU_MEMORY_LIMIT_MIB` even with `force_cpu`: on initialization TensorFlow reserves almost all
    VRAM of every visible GPU, and this GPU also drives the desktop (T-015: without the cap the
    graphical session crashed).
    """
    import tensorflow as tf

    gpus = tf.config.list_physical_devices("GPU")
    if gpus:
        limit = gpu_memory_limit_mib()
        for gpu in gpus:
            try:
                tf.config.set_logical_device_configuration(
                    gpu, [tf.config.LogicalDeviceConfiguration(memory_limit=limit)]
                )
            except RuntimeError:
                # The runtime is already initialized: fine only if the same cap is in place.
                current = tf.config.get_logical_device_configuration(gpu)
                if not current or current[0].memory_limit != limit:
                    raise RuntimeError(
                        "GPU already initialized without the VRAM cap; call select_device() "
                        "before any TensorFlow operation"
                    ) from None
    if force_cpu or not gpus:
        return "/CPU:0"
    return "/GPU:0"
