# OpenVINO precision experiment

Successful cases: 10/15.

Synchronous host-visible latency includes dispatch and output access. Profiling is enabled for all cases. Throughput uses 2BN² mathematical operations; quantized values are effective Gop/s, not hardware TOPS.

|Device|Format|Hint|N|Batch|Status|Median ms|Gop/s|Total relative L2|
|---|---|---|---:|---:|---|---:|---:|---:|
|CPU|fp32|default|512|1|ok|0.0260560000242549|20.121584261281587|4.092657705675246e-07|
|GPU|fp32|default|512|1|ok|0.11091199985457934|4.7270629029087265|0.0010613888965024017|
|NPU|fp32|default|512|1|failed||||
|CPU|fp16|default|512|1|ok|0.02038100001300336|25.72435109491669|0.00028698386931232084|
|GPU|fp16|default|512|1|ok|0.06542200003423204|8.013940260549456|0.0010613888965024017|
|NPU|fp16|default|512|1|failed||||
|CPU|bf16|default|512|1|ok|0.02455200001350022|21.354187019864526|0.003021202735493261|
|GPU|bf16|default|512|1|ok|0.08084999990387587|6.484700069552704|0.0027502822004344396|
|NPU|bf16|default|512|1|failed||||
|CPU|int8|default|512|1|ok|0.022430000171880238|23.374409094177487|0.005851745460324635|
|GPU|int8|default|512|1|ok|0.0691010000082315|7.587270805596813|0.005626976862746669|
|NPU|int8|default|512|1|failed||||
|CPU|int4|default|512|1|ok|0.023783999949955614|22.043726921592867|0.07531226044213898|
|GPU|int4|default|512|1|ok|0.09095600012187788|5.764193668339332|nan|
|NPU|int4|default|512|1|failed||||

## Limitations

Graph types and precision hints do not establish accumulator precision. Runtime metadata and profiling are backend reports, not direct hardware measurements. INT8 uses FakeQuantize; INT4 is weight-only decompression and may be expanded or transformed by the compiler. Inspect runtime nodes before claiming integer execution or compressed residency.

Representation error compares the rounded/quantized operands in FP64 with the original FP32 operands multiplied in FP64. Execution error compares output with those represented operands multiplied in FP64; output rounding is included. Errors are not additive scalar quantities.

CPU usage is process CPU time over wall time (100% = one core); system load, CPU counters, temperatures, frequencies, and memory snapshots are contextual observations, not proof of thermal throttling. Peak RSS is cumulative for this process. Accelerator memory is unavailable. Runs are sequential in one process; retained compiler/plugin caches can affect memory and compilation times. No persistent model cache is requested.

Small sample counts and a single run are exploratory. Repeat runs in varied order under idle, thermally stable conditions before drawing performance conclusions. No energy measurements are collected.

- NPU / fp32 / N=512 / B=1: RuntimeError: Unexpected execution devices: ['N', 'P', 'U']

- NPU / fp16 / N=512 / B=1: RuntimeError: Unexpected execution devices: ['N', 'P', 'U']

- NPU / bf16 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin.cpp:560:
Exception from src/plugins/intel_npu/src/compiler_adapter/src/ze_graph_ext_wrappers.cpp:425:
Compilation failed. Level0 pfnCreate2 result: ZE_RESULT_ERROR_INVALID_ARGUMENT, code 0x78000004 - generic error code for invalid arguments . [NPU_DRV] Driver reports a failure from vclAllocatedExecutableCreate4, return code: 2013265924
[NPU_VCL] Compiler returned msg:
Failed to create a valid MLIR module for the IR model






- NPU / int8 / N=512 / B=1: RuntimeError: Unexpected execution devices: ['N', 'P', 'U']

- NPU / int4 / N=512 / B=1: RuntimeError: Unexpected execution devices: ['N', 'P', 'U']
