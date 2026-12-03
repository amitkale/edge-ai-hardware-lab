# Qwen2.5 7B NPU decode: context capacity diagnostic

Same GGUF, pinned llama.cpp/OpenVINO backend and 128 synthetic decode tokens at every capacity. Five timed repetitions follow built-in warmup by default. No prefill benchmark or initial prompt history is included. Each capacity runs in a fresh process; compilation and warmup are outside timed samples but inside process wall time.

Controls: explicit NPU target, batch/microbatch 256, 14 host threads, f16 KV cache, flash attention on, stateless, four NPU compilation threads, no requested persistent model cache. Only AI_HARNESS_CONTEXT_CAPACITY changes. Runtime rounding is recorded. Profiling and tuning switches are not changed.

|Requested capacity|Effective capacity|Status|Mean tokens/s|Median tokens/s|Sample SD|Mean ms/token|Process wall s|
|---:|---:|---|---:|---:|---:|---:|---:|
|256|256|ok|6.431904936771854|6.443063894669556|0.020933293663974128|155.4762540453125|146.07851370700064|
|512|512|ok|6.0155698077995625|6.009682052550568|0.021692246200986007|166.2370195625|164.10622783000053|
|768|768|ok|5.509962539014613|5.515074157227461|0.018105591577091892|181.4910104234375|174.15349205700022|
|1024|1024|ok|2.818323598395907|2.818571807057335|0.0037485758350315596|354.8213610171875|271.7674413320001|

Smallest/largest-capacity decode mean ratio: 2.282×.

## Limits

This isolates allocated context capacity for a short decode workload; it does not measure long prompt history or conversational quality. The timed samples are within one process, with capacities run in the recorded order. No affinity, governor or thermal controls are imposed. Temperature/load/memory snapshots are retained, but no energy or throttling measurements are collected. Software-reported full layer offload and one scheduler partition do not establish internal NPU kernel efficiency or hardware precision. If capacity affects throughput, that supports a capacity-sensitive path; it does not by itself identify padding, attention, cache transfer or scheduling as the cause.

The original four-model dataset and original fixed-capacity binaries were preserved. This build adds an environment-controlled context value with default 1024, without invoking automatic fitting. Source patch and implementation-library hashes are in results.json. No drivers, models or system configuration were changed.

## Measured interpretation

Requested and effective capacities matched for all four cases. Each retained full reported layer offload, one graph partition and zero rejected operation kinds. Decode mean at capacity 256 was 2.282 times the fresh capacity-1024 mean. The fresh 1024 result (2.8183 tokens/s) differs from the earlier combined-prefill/decode result (2.8326 tokens/s) by -0.50%. Thus the earlier low 1024 result reproduced in a decode-only process; preceding prefill is not necessary to observe it.

The steepest observed drop was from capacity 768 to 1024: 5.51 to 2.82 tokens/s, approximately halving throughput for a one-third increase in capacity. This supports a capacity-sensitive execution path, with the cause still unresolved. A compiler/kernel strategy change, attention work on allocated capacity, cache layout, transfer and dispatch costs remain hypotheses. The data do not establish a specific hardware cache boundary or accumulator precision.

The 256 result narrows the historical throughput gap but is not a new matched CPU/iGPU comparison at capacity 256. The original CPU/iGPU values were measured at capacity 1024. Capacity 256 also cannot serve an actual long-history workload that requires 1024 positions.

Recommended next step: profile otherwise identical 768 and 1024 cases to locate the added time, then change one NPU decode execution setting at a time. Repeat selected cases in varied order before treating the difference as a stable hardware characteristic. No profiling or tuning switch was changed in this sweep.

## Subsequent CPU and iGPU controls

Matched CPU/iGPU capacity sweeps have now completed. CPU changed -0.11% and iGPU +2.37% from capacity 256 to 1024, versus NPU -56.18%. See the [three-device comparison](../qwen-context-comparison/summary.md) and its [normalized plot](../qwen-context-comparison/normalized.svg). The controls absent from the initial NPU-only experiment are available in that follow-up dataset.
