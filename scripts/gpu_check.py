"""ROCm GPU validation for TensorFlow (T-015/T-016, ADR-0004; isolation from ADR-0003).

Checks that TensorFlow is a ROCm build, sees the AMD GPU, runs a matmul on it, and that the result
matches the CPU within tolerance. Prints a JSON report; exit code 0 only if every check passes.

Usage (inside the `rocm` profile): python scripts/gpu_check.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import keras
import tensorflow as tf

from deeplearning_redes_neurais.device import (
    DeviceConfigError,
    gpu_memory_limit_mib,
    select_device,
)

# TensorFlow's build info has no ROCm version; the image records it here.
ROCM_VERSION_FILE = Path("/opt/rocm/.info/version")
SIZE = 2048
ATOL = 1e-2
RTOL = 1e-3


def _check(report: dict[str, Any]) -> bool:
    build = tf.sysconfig.get_build_info()
    report["tensorflow"] = tf.__version__
    report["keras"] = keras.__version__
    report["is_rocm_build"] = bool(build.get("is_rocm_build", False))
    report["is_cuda_build"] = bool(build.get("is_cuda_build", False))
    if ROCM_VERSION_FILE.is_file():
        report["rocm_version"] = ROCM_VERSION_FILE.read_text(encoding="utf-8").strip()
    if not report["is_rocm_build"] or report["is_cuda_build"]:
        report["error"] = "TensorFlow build is not ROCm"
        return False

    gpus = tf.config.list_physical_devices("GPU")
    report["device_count"] = len(gpus)
    if not gpus:
        return False
    details = tf.config.experimental.get_device_details(gpus[0])
    # The ROCm build reports no GPU architecture here (gfx1200 is confirmed with rocminfo).
    report["device_name"] = details.get("device_name")

    gen = tf.random.Generator.from_seed(0)
    with tf.device("/CPU:0"):
        a_cpu = gen.normal((SIZE, SIZE))
        b_cpu = gen.normal((SIZE, SIZE))
        expected = tf.linalg.matmul(a_cpu, b_cpu)

    with tf.device("/GPU:0"):
        a_gpu, b_gpu = tf.identity(a_cpu), tf.identity(b_cpu)
        start = time.perf_counter()
        result = tf.linalg.matmul(a_gpu, b_gpu)
        _ = result.numpy()  # forces completion
        report["gpu_matmul_ms"] = round((time.perf_counter() - start) * 1000, 2)

    report["result_device"] = result.device
    memory = tf.config.experimental.get_memory_info("GPU:0")
    report["gpu_mem_current_mib"] = round(memory["current"] / 2**20, 1)
    result_cpu = result.numpy()
    expected_cpu = expected.numpy()
    report["finite"] = bool(tf.reduce_all(tf.math.is_finite(result)).numpy())
    report["max_abs_diff_vs_cpu"] = float(abs(result_cpu - expected_cpu).max())
    report["matches_cpu"] = bool(
        (abs(result_cpu - expected_cpu) <= ATOL + RTOL * abs(expected_cpu)).all()
    )
    return bool(
        "GPU:0" in report["result_device"]
        and report["gpu_mem_current_mib"] > 0
        and report["finite"]
        and report["matches_cpu"]
    )


def main() -> int:
    report: dict[str, Any] = {"size": SIZE, "atol": ATOL, "rtol": RTOL}
    try:
        report["gpu_memory_limit_mib"] = gpu_memory_limit_mib()
        select_device()  # caps VRAM before any GPU op
        ok = _check(report)
    except DeviceConfigError as exc:
        report["error"] = str(exc)
        ok = False
    except (RuntimeError, tf.errors.OpError) as exc:  # driver/runtime errors
        report["error"] = str(exc)
        ok = False
    report["ok"] = ok
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
