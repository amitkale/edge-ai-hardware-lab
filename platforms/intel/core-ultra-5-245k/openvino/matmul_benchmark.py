import time
import numpy as np
import openvino as ov
from openvino import opset13 as ops


def benchmark(core, batch, size):
    rng = np.random.default_rng(42)

    x = rng.uniform(-0.1, 0.1, (batch, size)).astype(np.float16)
    w = rng.uniform(-0.1, 0.1, (size, size)).astype(np.float16)

    inputs = ops.parameter([batch, size], ov.Type.f16)
    weights = ops.constant(w)
    output = ops.matmul(inputs, weights, False, False)

    model = ov.Model([output], [inputs], "FP16_MatMul")

    reference = x.astype(np.float32) @ w.astype(np.float32)

    print(f"\nMatrix dimensions: {batch} x {size} x {size}")

    for device in core.available_devices:
        try:
            start = time.perf_counter()

            compiled = core.compile_model(
                model,
                device,
                {"PERFORMANCE_HINT": "LATENCY"}
            )

            compile_ms = (time.perf_counter() - start) * 1000
            request = compiled.create_infer_request()

            # Warm-up
            for _ in range(10):
                result = request.infer({0: x})[0]

            error = np.max(
                np.abs(result.astype(np.float32) - reference)
            )

            timings = []

            for _ in range(50):
                start = time.perf_counter()
                request.infer({0: x})
                timings.append(
                    (time.perf_counter() - start) * 1000
                )

            median = np.median(timings)
            gflops = (2 * batch * size * size) / (median * 1e6)

            print(
                f"{device:5s} "
                f"compile={compile_ms:9.2f} ms  "
                f"latency={median:8.3f} ms  "
                f"GFLOPS={gflops:9.2f}  "
                f"max_error={error:.6f}"
            )

        except Exception as exc:
            print(f"{device}: FAILED: {exc}")


def main():
    core = ov.Core()

    print("OpenVINO:", ov.__version__)
    print("Devices:", core.available_devices)

    for size in [512, 1024, 2048]:
        for batch in [1, 32, 128]:
            benchmark(core, batch, size)


if __name__ == "__main__":
    main()
