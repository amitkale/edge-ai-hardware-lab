# Qwen2.5 7B decode: context capacity across CPU, iGPU and NPU

Complete matched grid: True. The source commit, benchmark implementation-library hash, model manifest digest, capacity list, decode-token count and repetition count were checked before combining results.

Controls: one existing GGUF, OpenVINO backend, 128 synthetic decode tokens, no initial prompt history or prefill benchmark, five timed repetitions after warmup in a fresh process for each case. Context capacities 256, 512, 768 and 1024; batch/microbatch 256, 14 host threads, FP16 KV cache, flash attention on, stateless, profiling off, no requested persistent model cache. The NPU compilation-thread limit was four; this setting does not control CPU/iGPU inference threading.

Mean tokens/s ± sample standard deviation. All successful cases must also pass placement and control checks in raw logs.

|Effective capacity|CPU|iGPU|NPU|
|---:|---:|---:|---:|
|256|7.892 ± 0.014|9.593 ± 0.101|6.349 ± 0.038|
|512|7.898 ± 0.013|10.378 ± 0.133|5.921 ± 0.039|
|768|7.858 ± 0.092|10.239 ± 0.322|5.419 ± 0.052|
|1024|7.943 ± 0.033|10.762 ± 0.170|2.714 ± 0.010|

## Capacity sensitivity

|Device|1024 / 256 throughput|Change from 256 to 1024|
|---|---:|---:|
|CPU|1.0064|+0.64%|
|GPU|1.1219|+12.19%|
|NPU|0.4275|-57.25%|

## Interpretation limits

The three device sweeps were run in different time blocks, with capacities ascending within each block. No affinity, governor or thermal controls were imposed. Small within-process sample SD does not capture between-process variability or time-order effects. All three device sweeps were newly measured for this rerun. No energy measurements or model-quality comparisons are included.

Allocated context capacity is being varied while actual decode history remains short. These results do not show how the devices scale when real input history grows to 1024 tokens. The source backend has different CPU/GPU dynamic and NPU static execution paths; capacity sensitivity does not by itself isolate attention padding, cache transfers, compiler choices or dispatch as the cause.

Source GGUF weights are identical, but runtime representations and arithmetic can differ, particularly NPU weight requantization. Software-reported full layer offload and one scheduler partition do not prove a single hardware kernel or accumulator precision.

[Absolute throughput plot](./throughput.svg) and [normalized throughput plot](./normalized.svg). Raw per-device logs, timing samples, memory/load/thermal snapshots and metadata remain in the source directories.
