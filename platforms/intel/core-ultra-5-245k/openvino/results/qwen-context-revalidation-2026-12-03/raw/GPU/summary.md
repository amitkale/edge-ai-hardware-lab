# Qwen2.5 7B GPU decode: context capacity diagnostic

Same GGUF, pinned llama.cpp/OpenVINO backend and 128 synthetic decode tokens at every capacity. Five timed repetitions follow built-in warmup by default. No prefill benchmark or initial prompt history is included. Each capacity runs in a fresh process; compilation and warmup are outside timed samples but inside process wall time.

Controls: explicit GPU target, batch/microbatch 256, 14 host threads, f16 KV cache, flash attention on, stateless, four NPU compilation threads (applicable on NPU), no requested persistent model cache. Only AI_HARNESS_CONTEXT_CAPACITY changes. Runtime rounding is recorded. Profiling and tuning switches are not changed.

|Requested capacity|Effective capacity|Status|Mean tokens/s|Median tokens/s|Sample SD|Mean ms/token|Process wall s|
|---:|---:|---|---:|---:|---:|---:|---:|
|256|256|ok|9.593031021604856|9.57069279368916|0.10124211528897258|104.2516313765625|79.94488395899998|
|512|512|ok|10.377539645836064|10.409556592190128|0.13267990990168113|96.37457205625|75.36015251699996|
|768|768|ok|10.238863559653613|10.378698120260971|0.3219760353302299|97.7473856203125|76.35101077700006|
|1024|1024|ok|10.76215761465356|10.716027453854203|0.1704287914046274|92.93677618125001|72.16576582199991|

Smallest/largest-capacity decode mean ratio: 0.891×.

## Limits

This isolates allocated context capacity for a short decode workload; it does not measure long prompt history or conversational quality. The timed samples are within one process, with capacities run in the recorded order. No affinity, governor or thermal controls are imposed. Temperature/load/memory snapshots are retained, but no energy or throttling measurements are collected. Software-reported full layer offload and one scheduler partition do not establish internal backend kernel efficiency or hardware precision. If capacity affects throughput, that supports a capacity-sensitive path; it does not by itself identify padding, attention, cache transfer or scheduling as the cause.

The original four-model dataset and original fixed-capacity binaries were preserved. This build adds an environment-controlled context value with default 1024, without invoking automatic fitting. Source patch and implementation-library hashes are in results.json. No drivers, models or system configuration were changed.
