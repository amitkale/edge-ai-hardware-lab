# Qwen2.5 7B CPU decode: context capacity diagnostic

Same GGUF, pinned llama.cpp/OpenVINO backend and 128 synthetic decode tokens at every capacity. Five timed repetitions follow built-in warmup by default. No prefill benchmark or initial prompt history is included. Each capacity runs in a fresh process; compilation and warmup are outside timed samples but inside process wall time.

Controls: explicit CPU target, batch/microbatch 256, 14 host threads, f16 KV cache, flash attention on, stateless, four NPU compilation threads (applicable on NPU), no requested persistent model cache. Only AI_HARNESS_CONTEXT_CAPACITY changes. Runtime rounding is recorded. Profiling and tuning switches are not changed.

|Requested capacity|Effective capacity|Status|Mean tokens/s|Median tokens/s|Sample SD|Mean ms/token|Process wall s|
|---:|---:|---|---:|---:|---:|---:|---:|
|256|256|ok|7.892057741022242|7.884476358695647|0.013856903516702868|126.7099782953125|93.34937533900006|
|512|512|ok|7.898277147052757|7.901231725408735|0.012502170428065135|126.610144015625|93.35207839400005|
|768|768|ok|7.858046861986727|7.883500876969691|0.09246614405310412|127.272253596875|93.75741560899996|
|1024|1024|ok|7.942752268622325|7.9508268871857855|0.03320426259094385|125.90271202812501|92.75586618199986|

Smallest/largest-capacity decode mean ratio: 0.994×.

## Limits

This isolates allocated context capacity for a short decode workload; it does not measure long prompt history or conversational quality. The timed samples are within one process, with capacities run in the recorded order. No affinity, governor or thermal controls are imposed. Temperature/load/memory snapshots are retained, but no energy or throttling measurements are collected. Software-reported full layer offload and one scheduler partition do not establish internal backend kernel efficiency or hardware precision. If capacity affects throughput, that supports a capacity-sensitive path; it does not by itself identify padding, attention, cache transfer or scheduling as the cause.

The original four-model dataset and original fixed-capacity binaries were preserved. This build adds an environment-controlled context value with default 1024, without invoking automatic fitting. Source patch and implementation-library hashes are in results.json. No drivers, models or system configuration were changed.
