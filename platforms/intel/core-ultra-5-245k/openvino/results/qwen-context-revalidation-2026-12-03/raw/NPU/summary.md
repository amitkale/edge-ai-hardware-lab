# Qwen2.5 7B NPU decode: context capacity diagnostic

Same GGUF, pinned llama.cpp/OpenVINO backend and 128 synthetic decode tokens at every capacity. Five timed repetitions follow built-in warmup by default. No prefill benchmark or initial prompt history is included. Each capacity runs in a fresh process; compilation and warmup are outside timed samples but inside process wall time.

Controls: explicit NPU target, batch/microbatch 256, 14 host threads, f16 KV cache, flash attention on, stateless, four NPU compilation threads (applicable on NPU), no requested persistent model cache. Only AI_HARNESS_CONTEXT_CAPACITY changes. Runtime rounding is recorded. Profiling and tuning switches are not changed.

|Requested capacity|Effective capacity|Status|Mean tokens/s|Median tokens/s|Sample SD|Mean ms/token|Process wall s|
|---:|---:|---|---:|---:|---:|---:|---:|
|256|256|ok|6.348885182076442|6.354931594397006|0.038186823705166906|157.5125387890625|144.86253958300017|
|512|512|ok|5.921452128316178|5.925792310831691|0.03944742665429679|168.8835201484375|152.09719917300026|
|768|768|ok|5.41901479274363|5.40167697109985|0.0521415647608992|184.54899729218752|162.14420253199978|
|1024|1024|ok|2.714228276141303|2.7118476470441126|0.010050915067157941|368.43287492812505|279.5926300629999|

Smallest/largest-capacity decode mean ratio: 2.339×.

## Limits

This isolates allocated context capacity for a short decode workload; it does not measure long prompt history or conversational quality. The timed samples are within one process, with capacities run in the recorded order. No affinity, governor or thermal controls are imposed. Temperature/load/memory snapshots are retained, but no energy or throttling measurements are collected. Software-reported full layer offload and one scheduler partition do not establish internal backend kernel efficiency or hardware precision. If capacity affects throughput, that supports a capacity-sensitive path; it does not by itself identify padding, attention, cache transfer or scheduling as the cause.

The original four-model dataset and original fixed-capacity binaries were preserved. This build adds an environment-controlled context value with default 1024, without invoking automatic fitting. Source patch and implementation-library hashes are in results.json. No drivers, models or system configuration were changed.
