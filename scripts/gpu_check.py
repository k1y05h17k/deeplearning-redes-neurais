"""ROCm GPU validation (T-007, ADR-0003).

Checks that PyTorch sees the AMD GPU through HIP, runs a matmul on it, and that the result
matches the CPU within tolerance. Prints a JSON report; exit code 0 only if every check passes.

Usage (inside the `rocm` profile): python scripts/gpu_check.py
"""

from __future__ import annotations

import json
import sys
import time
from typing import Any

import torch

SIZE = 2048
ATOL = 1e-2
RTOL = 1e-3


def _check(report: dict[str, Any]) -> bool:
    report["torch"] = torch.__version__
    report["hip"] = torch.version.hip
    report["cuda_build"] = torch.version.cuda
    report["available"] = torch.cuda.is_available()
    if not report["available"]:
        return False
    if torch.version.hip is None:  # never accept a CUDA (NVIDIA) build here
        report["error"] = "torch build is not HIP/ROCm"
        return False

    props = torch.cuda.get_device_properties(0)
    report["device_count"] = torch.cuda.device_count()
    report["device_name"] = props.name
    report["gcn_arch"] = getattr(props, "gcnArchName", None)
    report["vram_gib"] = round(props.total_memory / 2**30, 2)

    gen = torch.Generator().manual_seed(0)
    a_cpu = torch.randn(SIZE, SIZE, generator=gen)
    b_cpu = torch.randn(SIZE, SIZE, generator=gen)
    expected = a_cpu @ b_cpu

    a_gpu, b_gpu = a_cpu.to("cuda"), b_cpu.to("cuda")
    torch.cuda.synchronize()
    start = time.perf_counter()
    result = a_gpu @ b_gpu
    torch.cuda.synchronize()
    report["gpu_matmul_ms"] = round((time.perf_counter() - start) * 1000, 2)

    report["result_device"] = str(result.device)
    report["gpu_mem_allocated_mib"] = round(torch.cuda.memory_allocated() / 2**20, 1)
    report["finite"] = bool(torch.isfinite(result).all().item())
    report["max_abs_diff_vs_cpu"] = float((result.cpu() - expected).abs().max().item())
    report["matches_cpu"] = bool(torch.allclose(result.cpu(), expected, atol=ATOL, rtol=RTOL))
    return bool(
        report["result_device"].startswith("cuda")
        and report["gpu_mem_allocated_mib"] > 0
        and report["finite"]
        and report["matches_cpu"]
    )


def main() -> int:
    report: dict[str, Any] = {"size": SIZE, "atol": ATOL, "rtol": RTOL}
    try:
        ok = _check(report)
    except RuntimeError as exc:  # HIP/driver errors surface as RuntimeError
        report["error"] = str(exc)
        ok = False
    report["ok"] = ok
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
