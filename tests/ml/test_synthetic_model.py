"""Contract tests for a minimal trainable model on synthetic tensors."""

from pathlib import Path

import pytest
import torch
from torch import nn

from deeplearning_redes_neurais.device import select_device
from deeplearning_redes_neurais.seeding import set_seed


@pytest.mark.parametrize(
    "use_gpu",
    [pytest.param(False, id="cpu"), pytest.param(True, id="rocm", marks=pytest.mark.gpu)],
)
def test_model_contract(tmp_path: Path, use_gpu: bool) -> None:
    device = select_device(force_cpu=not use_gpu)
    if use_gpu and device.type == "cpu":
        pytest.skip("ROCm device unavailable")

    set_seed(42)
    inputs = torch.rand((4, 3), device=device, dtype=torch.float32)
    model = nn.Linear(3, 2, device=device, dtype=inputs.dtype)
    output = model(inputs)

    assert output.shape == (4, 2)
    assert output.dtype == inputs.dtype
    assert output.device == inputs.device
    assert torch.isfinite(output).all()

    output.square().mean().backward()
    for parameter in model.parameters():
        assert parameter.grad is not None
        assert parameter.grad.shape == parameter.shape
        assert torch.isfinite(parameter.grad).all()

    checkpoint = tmp_path / "weights.pt"
    torch.save(model.state_dict(), checkpoint)
    restored = nn.Linear(3, 2, device=device, dtype=inputs.dtype)
    restored.load_state_dict(torch.load(checkpoint, map_location=device, weights_only=True))
    torch.testing.assert_close(restored(inputs), output, rtol=0, atol=0)
