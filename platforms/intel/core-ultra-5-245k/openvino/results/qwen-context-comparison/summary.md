# Qwen2.5 7B decode: context capacity across CPU, iGPU and NPU

Complete matched grid: True. The source commit, benchmark implementation-library hash, model manifest digest, capacity list, decode-token count and repetition count were checked before combining results.

Controls: one existing GGUF, OpenVINO backend, 128 synthetic decode tokens, no initial prompt history or prefill benchmark, five timed repetitions after warmup in a fresh process for each case. Context capacities 256, 512, 768 and 1024; batch/microbatch 256, 14 host threads, FP16 KV cache, flash attention on, stateless, profiling off, no requested persistent model cache. The NPU compilation-thread limit was four; this setting does not control CPU/iGPU inference threading.

Mean tokens/s ± sample standard deviation. All successful cases must also pass placement and control checks in raw logs.

|Effective capacity|CPU|iGPU|NPU|
|---:|---:|---:|---:|
|256|8.019 ± 0.011|9.940 ± 0.036|6.432 ± 0.021|
|512|8.009 ± 0.016|10.143 ± 0.029|6.016 ± 0.022|
|768|8.033 ± 0.017|10.006 ± 0.076|5.510 ± 0.018|
|1024|8.011 ± 0.018|10.175 ± 0.048|2.818 ± 0.004|

## Capacity sensitivity

|Device|1024 / 256 throughput|Change from 256 to 1024|
|---|---:|---:|
|CPU|0.9989|-0.11%|
|GPU|1.0237|+2.37%|
|NPU|0.4382|-56.18%|

## Interpretation limits

The three device sweeps were run in different time blocks, with capacities ascending within each block. No affinity, governor or thermal controls were imposed. Small within-process sample SD does not capture between-process variability or time-order effects. Earlier NPU data are reused with their original provenance; they are not a simultaneous rerun. No energy measurements or model-quality comparisons are included.

Allocated context capacity is being varied while actual decode history remains short. These results do not show how the devices scale when real input history grows to 1024 tokens. The source backend has different CPU/GPU dynamic and NPU static execution paths; capacity sensitivity does not by itself isolate attention padding, cache transfers, compiler choices or dispatch as the cause.

Source GGUF weights are identical, but runtime representations and arithmetic can differ, particularly NPU weight requantization. Software-reported full layer offload and one scheduler partition do not prove a single hardware kernel or accumulator precision.

[Absolute throughput plot](./throughput.svg) and [normalized throughput plot](./normalized.svg). Raw per-device logs, timing samples, memory/load/thermal snapshots and metadata remain in the source directories.

## Measured conclusion

Only NPU exhibited a large allocated-capacity penalty in this experiment. From 256 to 1024, CPU throughput changed by -0.11%, iGPU by +2.37%, and NPU by -56.18%. CPU was effectively flat and iGPU had a small non-monotonic variation, while NPU had a strong decline and its largest drop between 768 and 1024. These CPU/iGPU controls strengthen the evidence for an NPU-path-specific sensitivity under the tested workload. They do not establish a general hardware limit or pinpoint an internal cause.

The appropriate next diagnostic is profiling otherwise identical NPU 768 and 1024 cases, examining where inference time increases. Dynamic CPU/GPU versus static NPU execution is a plausible explanation, but needs direct profiling before attributing the effect specifically to padding, cache traffic, compiler strategy or request scheduling. Repeat selected cases in varied order to test reproducibility beyond five within-process samples.

## Qualitative NPU monitor observations — 2026-11-25

In a subsequent observation-only run, the user watched `intel-npu-smi` while the existing Qwen2.5 7B workload ran with explicit NPU selection, context capacity 1024, FP16 KV cache, no prefill benchmark, and three requested repetitions of 128 synthetic decode tokens. No new timing dataset or monitor trace was saved. These are approximate user-reported readings, separate from the controlled throughput results above:

|Monitor reading|User observation|
|---|---|
|NPU utilization|Stayed at 100%|
|Reported bandwidth|A little above 20 GiB/s, described by the user as DDR bandwidth|
|Reported power|Approximately 0.5 W|
|Reported memory usage|A little above 10 GiB|

The monitor derives utilization from driver busy time, power from an NPU energy counter, bandwidth from a NoC/memory telemetry counter, and memory usage from driver allocation accounting. Busy time does not establish peak arithmetic utilization. The bandwidth counter's scope and scaling have not been independently validated on this machine. Reported NPU power is not a measurement of total inference power including host CPU, DRAM and platform overhead. Memory allocation is shared system RAM, not dedicated on-chip NPU memory. See Intel's [monitor implementation](https://github.com/intel/linux-npu-driver/blob/main/tools/intel-npu-smi/src/main.cpp) and [telemetry implementation](https://github.com/intel/linux-npu-driver/blob/main/tools/intel-npu-smi/src/pmt_telemetry.cpp); the locally run tool revision was not recorded for this observation.

### Working hypothesis: power saving as a possible primary manufacturer objective

Intel may prioritize sustained low-power AI execution and CPU/GPU offload over maximum single-stream LLM decoding speed in this NPU design. This interpretation is consistent with Intel's desktop Series 2 product brief, which positions the NPU as low power and suitable for sustained AI workloads: [Intel product brief](https://www.intel.com/content/www/us/en/products/docs/processors/core-ultra/core-ultra-desktop-processors-series-2-brief.html). That positioning does not establish that energy efficiency is the sole design objective or explain the context-capacity slowdown.

The user noted that CPU and iGPU active power is substantially above 1 W, making an NPU energy advantage plausible despite lower throughput. No matched CPU/iGPU power observations were collected in this run, and the measurement domains must be aligned before comparing them. Lower joules per token remains a hypothesis, not a measured conclusion; slower execution can offset lower power. Compare energy over identical completed work, with both total and idle-subtracted energy reported using a common measurement boundary.

### Planned phone comparison

The user has ordered a new phone and would like to compare CPU, GPU and NPU execution when it arrives. Record the actual chipset, runtime and supported execution paths before designing that experiment. Where supported, match model weights, context capacity, actual prompt history, output-token count and sampling settings, and measure throughput, energy per token, sustained thermal behavior and host overhead. Record any device-specific quantization conversions. No phone measurements or chipset conclusions are available yet.
