"""Export a tiny PyTorch network to ExecuTorch and verify CPU inference."""

from pathlib import Path

import torch
from executorch.backends.xnnpack.partition.xnnpack_partitioner import (
    XnnpackPartitioner,
)
from executorch.exir import to_edge_transform_and_lower
from executorch.runtime import Runtime


torch.manual_seed(0)

model = torch.nn.Sequential(
    torch.nn.Linear(8, 16),
    torch.nn.ReLU(),
    torch.nn.Linear(16, 4),
).eval()

inputs = (torch.randn(1, 8),)

with torch.inference_mode():
    expected = model(*inputs)

exported = torch.export.export(model, inputs)

program = to_edge_transform_and_lower(
    exported,
    partitioner=[XnnpackPartitioner()],
).to_executorch()

path = Path("artifacts/executorch_smoke.pte")
path.parent.mkdir(parents=True, exist_ok=True)
path.write_bytes(program.buffer)

runtime_program = Runtime.get().load_program(str(path))
method = runtime_program.load_method("forward")
actual = method.execute(list(inputs))[0]

torch.testing.assert_close(actual, expected, rtol=1e-4, atol=1e-5)

print("PASS: exported and executed with ExecuTorch")
print("Output:", actual)
print("Program size:", path.stat().st_size, "bytes")
