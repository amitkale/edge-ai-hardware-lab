# Qwen2.5 7B CPU decode: context capacity diagnostic

Same GGUF, pinned llama.cpp/OpenVINO backend and 128 synthetic decode tokens at every capacity. Five timed repetitions follow built-in warmup by default. No prefill benchmark or initial prompt history is included. Each capacity runs in a fresh process; compilation and warmup are outside timed samples but inside process wall time.

Controls: explicit CPU target, batch/microbatch 256, 14 host threads, f16 KV cache, flash attention on, stateless, four NPU compilation threads (applicable on NPU), no requested persistent model cache. Only AI_HARNESS_CONTEXT_CAPACITY changes. Runtime rounding is recorded. Profiling and tuning switches are not changed.

|Requested capacity|Effective capacity|Status|Mean tokens/s|Median tokens/s|Sample SD|Mean ms/token|Process wall s|
|---:|---:|---|---:|---:|---:|---:|---:|
|256|256|ok|8.018992195393176|8.01884508934801|0.011456867031706489|124.70415329375|91.99034133500027|
|512|512|ok|8.008784000138675|8.012729959802753|0.016421713192115963|124.8633209359375|92.19183805900047|
|768|768|ok|8.03345684877162|8.029640357467063|0.01663660847088044|124.47984069374999|91.79559953699936|
|1024|1024|ok|8.010513828636626|8.003831661825478|0.018230642925883986|124.8364534453125|92.188616808|

Smallest/largest-capacity decode mean ratio: 1.001×.

## Limits

This isolates allocated context capacity for a short decode workload; it does not measure long prompt history or conversational quality. The timed samples are within one process, with capacities run in the recorded order. No affinity, governor or thermal controls are imposed. Temperature/load/memory snapshots are retained, but no energy or throttling measurements are collected. Software-reported full layer offload and one scheduler partition do not establish internal backend kernel efficiency or hardware precision. If capacity affects throughput, that supports a capacity-sensitive path; it does not by itself identify padding, attention, cache transfer or scheduling as the cause.

The original four-model dataset and original fixed-capacity binaries were preserved. This build adds an environment-controlled context value with default 1024, without invoking automatic fitting. Source patch and implementation-library hashes are in results.json. No drivers, models or system configuration were changed.
