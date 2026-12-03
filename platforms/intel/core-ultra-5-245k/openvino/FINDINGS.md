# Measured findings and next experiments

## Scope and validation

The host OpenVINO environment was activated successfully outside the restricted sandbox. Measured versions: Python 3.14.4, OpenVINO 2026.4.1, NumPy 2.5.5; Intel NPU compiler, firmware package, and Level Zero packages report 1.38.0.20260910-34487311128~ubuntu26.04. Firmware package version does not establish the loaded firmware build. CPU identifies as Core Ultra 5 245K with 14 cores. Device names and all readable supported properties are saved in JSON. BIOS F11 and loaded firmware build were user-supplied and were not independently verified.

The original script SHA256 remains `66b5f7b7ed2d4ac46edf979543e7c9e4e4a24a2e60b0e33d41a2bc9b110caeff`. Numerical helper checks passed in both project and host environments. Initial smoke tests exposed and resolved an invalid profiling property (use PERF_COUNT) and the NPU plugin returning EXECUTION_DEVICES as a string rather than a sequence.

The representative run tested N={512,2048,4096}, B={1,32,128}, five formats, and three devices: 126/135 cases succeeded. The nine failures were all NPU BF16 compilation failures. The explicit-hint run tested N={512,2048}, B={1,128}, FP32/FP16 graphs, and f32/f16 hints: 40/48 succeeded; all eight failures were NPU f32-hint rejections. The full 540-case default grid was not run. Each successful case used ten warmups and fifty measured iterations; the earlier verified smoke used two warmups and five samples.

## Performance scaling

Effective Gop/s at the smallest and largest representative workloads (single run, profiling enabled):

|Graph|CPU N512 B1|GPU N512 B1|NPU N512 B1|CPU N4096 B128|GPU N4096 B128|NPU N4096 B128|
|---|---:|---:|---:|---:|---:|---:|
|fp32|27.5|4.5|1.4|733.9|1670.2|1436.6|
|fp16|25.9|7.8|1.5|739.1|1845.9|1630.2|
|bf16|25.5|6.6|compile failed|702.1|1709.2|compile failed|
|int8|29.7|7.8|0.8|2332.0|2156.6|1958.1|
|int4|30.2|8.0|1.4|1617.2|1792.6|1952.1|

These data support workload-dependent placement: CPU dispatch is competitive for small work; GPU/NPU become useful with larger batches and matrices. They do not establish generative decode performance or validate assigning generation to the NPU. Shared memory, graph fusion, and backend implementation make synthetic matrix throughput insufficient to predict end-to-end DAG performance.

[Throughput plot](./results/representative/effective_gops.svg) · [Accuracy plot](./results/representative/error.svg) · [Full case summary](./results/representative/summary.md).

## Numerical evidence

GPU hint comparison for N2048 B128 (relative L2 errors):

|Graph|Hint|Median ms|Total error|Execution error against represented operands|
|---|---|---:|---:|---:|
|fp32|f32|1.5089|2.18888e-07|2.18888e-07|
|fp32|f16|0.9470|0.00180936|0.00180936|
|fp16|f32|1.4893|0.000294615|2.14716e-07|
|fp16|f16|0.7170|0.00180936|0.00178485|

The default GPU property reports f16 inference precision. Profiling reports `fully_connected_gpu_bf_tiled__f16` under default/f16 settings and the corresponding f32 kernel with an explicit f32 hint. For the FP16 graph, changing the hint to f32 reduces execution error from about 1.78e-3 to 2.15e-7 at N2048 B128. FP32-graph total error similarly falls from 1.81e-3 to 2.19e-7. This is direct evidence that backend precision selection strongly affects the observed deviations. The FP16 graph still starts from rounded operands, so its total error remains about 2.95e-4 with the f32 hint.

CPU default profiling reports `gemm_mlas_f32` for FP16 and FP32 graphs in the representative cases. NPU profiles report DPU MatMul, but do not identify accumulator precision. NPU accepts FP32 graph operands with its default f16 hint, while an explicit f32 hint is rejected with supported values f16 and i8. BF16 graph success on CPU/GPU does not imply native BF16 arithmetic: CPU reports AVX2 BF16 kernels and GPU selects f16 kernels after conversions.

The remaining GPU f16 error may involve accumulation, rounding, and kernel optimization. These experiments do not isolate those contributions and do not prove FP16 accumulators. CPU/NPU error equality in the original experiment cannot establish identical arithmetic. OpenVINO documents precision hints as runtime controls; supported combinations vary by device ([precision control](https://docs.openvino.ai/2026/openvino-workflow/running-inference/optimize-inference/precision-control.html)).

## Quantized and compressed graphs

CPU and GPU INT8 profiles identify `brgemm_avx2_i8` and `fully_connected_gpu_imad__i8` respectively at the largest workload. This supports integer-kernel lowering, without establishing accumulator type. NPU reports DPU MatMul/FakeQuantize without a precision-specific kernel label. CPU/GPU INT4 runtime profiles identify FullyConnectedCompressed with floating-point execution labels. NPU executes the graph but its profile does not prove persistent compressed weights. All INT4 results remain weight-only compression results.

At N4096 B128, total relative L2 error is approximately 0.00555 for INT8 and 0.0715 for this simple INT4 scheme. These largely reflect representation choices; the JSON separates representation, execution, and total error. Per-tensor random-weight compression is not a prediction of LLM accuracy, and production groupwise quantization should be evaluated separately.

## Measurement limits

The representative process reached about 1.35 GiB cumulative peak RSS, well below installed RAM; this is neither per-case incremental memory nor accelerator memory. Thermal snapshots ranged across heterogeneous sensors from 16.8 to 60.05 degrees C. Sensor labels were not captured, so this is contextual data, not a CPU junction-temperature claim. No throttling counters or energy were measured. CPU utilization, raw process/system memory, load, frequencies, and thermal snapshots are retained per successful case. Samples are short and sequential and are not independent repeated benchmark runs. Timing comparisons may include scheduling/background effects. Compilation time is in-process and not guaranteed cold.

## Recommended sequence

1. Repeat selected cases in separate processes and varied order, with longer timing windows and labeled thermal/throttling counters. Compare profiling enabled/disabled overhead before producing stable speed rankings.
2. Probe accumulation with cancellation-heavy, long-reduction, wide-dynamic-range, and power-of-two operands. Compare FP64 references with explicit software rounding models and shape-dependent kernel choices; retain runtime evidence. Do not infer accumulator precision solely from output error.
3. Test native INT8 MatMul with explicit integer operands and int32 outputs, separately from the present FakeQuantize graph, and production-style groupwise INT4 compression. Recheck memory residency with device-specific tools.
4. Build a pinned llama.cpp OpenVINO backend only after checking the existing compiler/SDK tools. Reuse Ollama blobs directly; inspect tensor types and architecture before any inference. Begin with Qwen2.5 0.5B or 1.5B, context 1024, one session, fixed prompt and sampling. Verify actual device use and CPU graph operations before describing a run as NPU inference.
5. Repeat the same GGUF/context/sampling on CPU/GPU/NPU, recording prefill and decode separately and validating outputs. Preserve both file quantization and runtime requantization details. Then compare embedding correctness, dimensions, normalization, batching, latency, and retrieval quality before concurrency and energy experiments.

## llama.cpp and existing weights: preliminary compatibility review

No standalone llama-cli or llama-bench executable was found on the current PATH. A read-only manifest/header inventory found fourteen existing GGUF v3 model blobs, including the requested Qwen and embedding artifacts. [Inventory JSON](./results/ollama-inventory.json) records blob paths, sizes, manifest identifiers, and header counts. It does not parse every tensor or verify compatibility. No weights were copied or downloaded and no generative inference was attempted.

Current upstream documentation describes direct GGUF use on CPU/GPU/NPU, Qwen2.5 validation, Q8_0 and Q4_K support, and NPU runtime requantization to grouped 4-bit layouts. It also lists nomic embedding validation as CPU/GPU successful and NPU unsupported. Arrow Lake 245K is not the documented validation machine. These are upstream claims, not local measurements; pin a backend revision and verify each local blob before inference. See the [upstream backend documentation](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/OPENVINO.md).

The recommended architecture remains a hypothesis. The next decisive evidence is matched generative and embedding inference, followed by transfer costs and concurrent end-to-end DAG measurements.
