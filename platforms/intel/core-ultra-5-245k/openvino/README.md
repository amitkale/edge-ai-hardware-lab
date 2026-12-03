# OpenVINO precision and scaling experiment

The original [benchmark](./matmul_benchmark.py) is unchanged. [Original results](./original_results.csv) were transcribed from the user's earlier measurements; they are not new measurements. Their original raw latency/error records were not supplied.

The extended [benchmark](./precision_benchmark.py) separates graph construction and FP64 references (`build`), property inspection (`properties`), measurement (`run_case`), and CSV/JSON/Markdown/SVG reporting (`save`, `plots`). It requires only NumPy and OpenVINO. No installation, model download, persistent cache, AUTO target, or HETERO target is used.

Run from the repository root with the host environment activated:

```bash
source "${OPENVINO_VENV:?Set OPENVINO_VENV}/bin/activate"
python platforms/intel/core-ultra-5-245k/openvino/validate_precision_helpers.py
python platforms/intel/core-ultra-5-245k/openvino/precision_benchmark.py \
  --sizes 512 --batches 1 --iterations 5 --warmup 2 \
  --output platforms/intel/core-ultra-5-245k/openvino/results/new-smoke
python platforms/intel/core-ultra-5-245k/openvino/precision_benchmark.py \
  --sizes 512 2048 4096 --batches 1 32 128 \
  --output platforms/intel/core-ultra-5-245k/openvino/results/new-representative
python platforms/intel/core-ultra-5-245k/openvino/precision_benchmark.py \
  --sizes 512 2048 --batches 1 128 --formats fp32 fp16 \
  --hints f32 f16 --output platforms/intel/core-ultra-5-245k/openvino/results/new-hints
```

Omitting sizes/batches selects all requested dimensions (512–4096) and nine batches (1–256). `--devices`, `--formats`, `--hints`, `--seed`, `--warmup`, `--iterations`, and `--max-case-mib` select subsets and controls. The memory budget is an estimate for host arrays, not an enforced process/compiler memory cap. Results are checkpointed after every case. Exit status 1 indicates at least one failed/skipped case; 2 indicates an environment blocker. Unsupported combinations are intentionally retained.

Each output directory contains comprehensive `results.json`, a flat summary `results.csv`, `summary.md`, and throughput/accuracy SVGs when successful results exist. JSON retains timing samples, properties, runtime nodes, profiling, error families, and OS observations. CSV contains selected summary fields. Use new output directories to retain each run.

## Precision contracts

|Graph|Weights|Activations|Output|Accumulator|
|---|---|---|---|---|
|FP32|FP32|FP32|FP32|Unknown until independently established|
|FP16|FP16|FP16|FP16 MatMul converted to FP32|Unknown|
|BF16|BF16|BF16 via FP32 host interface|BF16 MatMul converted to FP32|Unknown|
|INT8|Symmetric 255-level FakeQuantize grid|Same grid, FP32 host interface|FP32|Unknown; integer lowering inspected through profiling|
|INT4|Stored i4, symmetric scale, decompressed to FP32|FP32|FP32|Unknown; weight-only compression|

INT8 has scale 0.1/127 and represented values -127…127; INT4 uses scale 0.1/7 and -7…7. These deliberately simple per-tensor symmetric graphs are not replicas of production groupwise LLM quantization. A backend may fuse quantization/decompression or use a different internal representation. INT4 is never labeled fully integer inference. Hints request runtime precision; unsupported hints and precision conversions are findings.

Inputs and weights are uniform [-0.1, 0.1], initially FP32. Independent deterministic RNG streams keep weights identical across batches and formats, and input prefixes identical across batches. All formats use the same mathematical operands before representation changes. FP64 matrix products provide (1) the original-operand reference and (2) the rounded/quantized-operand reference. The latter isolates execution error, including output rounding. Their difference measures representation error. BF16 reference rounding is nearest-even.

Measurements use synchronous calls, one request, profiling enabled, separate compilation/first inference/warmup/steady-state phases, and 50 steady samples by default. First latency excludes the explicit result copy. Host-visible steady latency includes Python dispatch and output handling. Effective throughput counts 2BN² operations and is not a hardware instruction rate. Device verification rejects any reported execution device outside the explicit requested target. Execution-device reports cannot expose every internal plugin implementation detail.

## Completed runs

- [Representative results](./results/representative/summary.md): 135 cases, 126 successful, nine NPU BF16 compilation failures.
- [Precision-hint comparison](./results/precision-hints/summary.md): 48 cases, 40 successful, eight NPU FP32-hint rejections.
- [Verified smoke](./results/host-smoke-verified/summary.md): 14/15 successful.
- [Findings and subsequent work](./FINDINGS.md).
- [Ollama blob inventory](./results/ollama-inventory.json).

Earlier `environment-smoke` and `representative-attempt` directories record sandbox visibility failures. `host-smoke` records the corrected implementation's initial wrong profiling-property spelling; `host-smoke-fixed` records the discovered NPU string-valued EXECUTION_DEVICES handling issue. They are diagnostic attempts, not valid hardware comparison runs. Completed representative and hint runs include decoded runtime metadata.

CPU utilization uses process CPU time; memory uses Linux process/system snapshots and cumulative peak RSS. Integrated-accelerator memory remains unavailable through a portable per-process API. Temperature/frequency/load snapshots provide context but do not prove absence of throttling or background interference. Runs are sequential, without CPU affinity or frequency control; compiler caches may persist in-process. Repeat with varied case order for stronger conclusions. The benchmark does not implement per-case process isolation or timeout protection; interrupt a stuck compilation manually and retain completed checkpoints.

## Qwen2.5 CPU, iGPU and NPU comparison

The [build script](./build_llama_openvino.sh) uses the existing OpenVINO C++ SDK from the Python environment and pins llama.cpp to `52f6e0247a5a7b0aecaa8e70ac128f6942899c4c`. It does not install system packages, drivers or model weights. The [context patch](./llama-bench-context.patch) fixes minimum context capacity at 1024 for both benchmark phases without automatic memory fitting. Generated source/build files live under the ignored `vendor/` directory.

[Model inspection](./inspect_qwen_gguf.py) reads GGUF metadata and tensor descriptors without loading tensor payloads. [Inspection results](./results/qwen-model-inspection.json) identify the four existing Ollama blobs. The 0.5B model contains mixed Q5_0/Q4_K/Q6_K/Q8_0/F32 tensors; the others contain Q4_K/Q6_K/F32. OpenVINO may convert these representations differently across devices, especially on NPU.

```bash
source "${OPENVINO_VENV:?Set OPENVINO_VENV}/bin/activate"
bash platforms/intel/core-ultra-5-245k/openvino/build_llama_openvino.sh
python platforms/intel/core-ultra-5-245k/openvino/qwen_openvino_benchmark.py \
  --output platforms/intel/core-ultra-5-245k/openvino/results/new-qwen-comparison
python platforms/intel/core-ultra-5-245k/openvino/render_qwen_results.py \
  platforms/intel/core-ultra-5-245k/openvino/results/new-qwen-comparison
python platforms/intel/core-ultra-5-245k/openvino/qwen_generation_check.py \
  --output platforms/intel/core-ultra-5-245k/openvino/results/new-generation-check
```

The [benchmark runner](./qwen_openvino_benchmark.py) defaults to all four models and all three devices, 256 prefill tokens, 128 decode tokens, and five measured repetitions. Both tests have a 1024-token context capacity, batch/microbatch 256, f16 KV cache, flash attention on, and 14 host threads. Synthetic decode starts from a seed token rather than the prefill prompt. The [generation check](./qwen_generation_check.py) separately uses an identical ChatML prompt, greedy sampling (temperature 0), seed 42, and a maximum of 32 new tokens. Neither experiment is an accuracy or perplexity benchmark.

The initial flash-attention-disabled NPU smoke failure is retained in `results/qwen-smoke/`. The backend requires flash attention for NPU; the corrected smoke is in `results/qwen-smoke-flash/`. Placement checks retain the selected device, full layer-offload counts, graph-partition counts and supported-operation summaries. Generic llama.cpp logs say “offloaded ... to GPU” for every selected OpenVINO device, including CPU and NPU; the explicit OpenVINO selection identifies the target. NPU's pinned configuration restricts its wrapper to NPU. These are software-reported placement observations, not measurements of individual hardware instructions.

Results retain raw per-case stdout/stderr and JSON/CSV summaries. Sampled process peak RSS is not a separate accelerator-memory measurement. Process wall time includes compilation and warmup and must not be interpreted as compilation time alone. Runs are sequential, use no requested persistent compilation cache, and do not unload or reconfigure the Ollama service. Historical Ollama CPU/Vulkan numbers are context rather than matched-framework speedup baselines.

Completed Qwen results: [comparison and limitations](./results/qwen-comparison/comparison.md), [raw CSV](./results/qwen-comparison/results.csv), [prefill plot](./results/qwen-comparison/prefill.svg), [decode plot](./results/qwen-comparison/decode.svg), and [real-prompt outputs](./results/qwen-generation/summary.md). All twelve throughput cases completed, with five samples per phase and verified verbose placement evidence. All twelve real-prompt requests returned text, but outputs differed and 3B had unexpected prefixes also seen in a separate native CPU control. Execution success does not establish model accuracy.

## 7B NPU context-capacity diagnostic

The [diagnostic runner](./qwen_context_diagnostic.py) holds synthetic decode at 128 tokens with five timed repetitions and varies only requested capacity: 256, 512, 768, 1024. It records effective capacities from runtime logs. The [incremental capacity patch](./llama-bench-capacity.patch) adds `AI_HARNESS_CONTEXT_CAPACITY`; when unset, capacity remains 1024. The original four-model dataset is unchanged, and the original binary directory was preserved under the ignored vendor checkout.

```bash
source "${OPENVINO_VENV:?Set OPENVINO_VENV}/bin/activate"
bash platforms/intel/core-ultra-5-245k/openvino/build_context_diagnostic.sh
python platforms/intel/core-ultra-5-245k/openvino/qwen_context_diagnostic.py \
  --output platforms/intel/core-ultra-5-245k/openvino/results/new-context-diagnostic
```

The [build helper](./build_context_diagnostic.sh) installs no packages or drivers and downloads no models. A missing source checkout is fetched by the existing pinned build workflow. The diagnostic writes JSON, CSV, Markdown and an SVG plot after each case. It is NPU-only; CPU/iGPU rates in the earlier comparison are historical references at capacity 1024, not new capacity controls. This first diagnostic changes capacity only, without profiling or backend tuning changes.

[Completed context diagnostic](./results/qwen-context-diagnostic/summary.md): mean NPU decode was 6.43, 6.02, 5.51 and 2.82 tokens/s at effective capacities 256, 512, 768 and 1024. All twenty timed samples completed; effective capacities matched requests. The fresh 1024 decode-only result reproduced the original approximately 2.83 tokens/s. This supports a capacity-sensitive performance path, with a particularly steep decline between 768 and 1024, without establishing its internal cause. CPU/iGPU capacity controls were not part of this initial NPU-only run; the subsequent matched controls are linked below. Energy remains unmeasured. See the [capacity plot](./results/qwen-context-diagnostic/capacity.svg) and [raw CSV](./results/qwen-context-diagnostic/results.csv).

## Matched CPU and iGPU capacity controls

The same context diagnostic accepts `--device CPU`, `--device GPU`, or `--device NPU` (the default). Separate output directories preserve the original NPU results:

```bash
source "${OPENVINO_VENV:?Set OPENVINO_VENV}/bin/activate"
python platforms/intel/core-ultra-5-245k/openvino/qwen_context_diagnostic.py --device CPU \
  --output platforms/intel/core-ultra-5-245k/openvino/results/qwen-context-cpu
python platforms/intel/core-ultra-5-245k/openvino/qwen_context_diagnostic.py --device GPU \
  --output platforms/intel/core-ultra-5-245k/openvino/results/qwen-context-gpu
python platforms/intel/core-ultra-5-245k/openvino/compare_context_devices.py \
  --cpu platforms/intel/core-ultra-5-245k/openvino/results/qwen-context-cpu/results.json \
  --gpu platforms/intel/core-ultra-5-245k/openvino/results/qwen-context-gpu/results.json \
  --npu platforms/intel/core-ultra-5-245k/openvino/results/qwen-context-diagnostic/results.json \
  --output platforms/intel/core-ultra-5-245k/openvino/results/qwen-context-comparison
```

The [comparison renderer](./compare_context_devices.py) checks the source revision, benchmark implementation-library hash, OpenVINO version, model identifier and workload controls before combining results. It reports absolute throughput and throughput relative to each device's capacity-256 result, keeping the temporal separation of the sweeps explicit. Allocated capacity is changed while actual history stays short; these are not long-prompt scaling tests.

[Completed three-device capacity comparison](./results/qwen-context-comparison/summary.md): CPU was effectively flat (-0.11%), iGPU varied slightly (+2.37%), and NPU declined 56.18% from capacity 256 to 1024. All twelve cases and sixty timed samples passed the recorded placement and workload-control checks. See the [normalized plot](./results/qwen-context-comparison/normalized.svg) and [raw CSV](./results/qwen-context-comparison/results.csv). This varies allocated capacity while actual history stays short, rather than measuring growing real prompts.

## Public migration notes

Historical generation checks use a simple public dividend-definition prompt, not a private retrieval dataset or proprietary instruction. Their original prompt/output is retained as hardware compatibility evidence; no result is relabeled. New generation checks use a neutral mountain prompt and must write to a new directory. Identity-only path/hostname/UUID redactions are listed in docs/historical-redactions.json; historical measurements remain unchanged. Historical path placeholders do not denote executable locations in this repository.
