# OpenVINO precision experiment

Successful cases: 14/15.

Synchronous host-visible latency includes dispatch and output access. Profiling is enabled for all cases. Throughput uses 2BN² mathematical operations; quantized values are effective Gop/s, not hardware TOPS.

|Device|Format|Hint|N|Batch|Status|Median ms|Gop/s|Total relative L2|
|---|---|---|---:|---:|---|---:|---:|---:|
|CPU|fp32|default|512|1|ok|0.02579300007710117|20.326755260449865|4.092657705675246e-07|
|GPU|fp32|default|512|1|ok|0.10024700009125809|5.229961989114125|0.0010613888965024017|
|NPU|fp32|default|512|1|ok|0.3511760000947106|1.4929494038846671|0.00035179367790179057|
|CPU|fp16|default|512|1|ok|0.02673900007721386|19.60761428946559|0.00028698386931232084|
|GPU|fp16|default|512|1|ok|0.07586800006720296|6.910528807080614|0.0010613888965024017|
|NPU|fp16|default|512|1|ok|0.5579459998443781|0.9396751659591324|0.00035179367790179057|
|CPU|bf16|default|512|1|ok|0.024649000124554732|21.270152839900273|0.003021202735493261|
|GPU|bf16|default|512|1|ok|0.08544899992557475|6.135683278407585|0.0027502822004344396|
|NPU|bf16|default|512|1|failed||||
|CPU|int8|default|512|1|ok|0.0318749998768908|16.448251043919406|0.005851745460324635|
|GPU|int8|default|512|1|ok|0.07357599997703801|7.125801894145137|0.005626976862746669|
|NPU|int8|default|512|1|ok|0.5648669998663536|0.9281618507083004|0.005642910508341674|
|CPU|int4|default|512|1|ok|0.0213639998491999|24.540722884326133|0.07531226044213898|
|GPU|int4|default|512|1|ok|0.06276700014495873|8.352924288068104|nan|
|NPU|int4|default|512|1|ok|0.6132940000043163|0.8548722146251392|0.07535056326207812|

## Limitations

Graph types and precision hints do not establish accumulator precision. Runtime metadata and profiling are backend reports, not direct hardware measurements. INT8 uses FakeQuantize; INT4 is weight-only decompression and may be expanded or transformed by the compiler. Inspect runtime nodes before claiming integer execution or compressed residency.

Representation error compares the rounded/quantized operands in FP64 with the original FP32 operands multiplied in FP64. Execution error compares output with those represented operands multiplied in FP64; output rounding is included. Errors are not additive scalar quantities.

CPU usage is process CPU time over wall time (100% = one core); system load, CPU counters, temperatures, frequencies, and memory snapshots are contextual observations, not proof of thermal throttling. Peak RSS is cumulative for this process. Accelerator memory is unavailable. Runs are sequential in one process; retained compiler/plugin caches can affect memory and compilation times. No persistent model cache is requested.

Small sample counts and a single run are exploratory. Repeat runs in varied order under idle, thermally stable conditions before drawing performance conclusions. No energy measurements are collected.

- NPU / bf16 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin.cpp:560:
Exception from src/plugins/intel_npu/src/compiler_adapter/src/ze_graph_ext_wrappers.cpp:425:
Compilation failed. Level0 pfnCreate2 result: ZE_RESULT_ERROR_INVALID_ARGUMENT, code 0x78000004 - generic error code for invalid arguments . [NPU_DRV] Driver reports a failure from vclAllocatedExecutableCreate4, return code: 2013265924
[NPU_VCL] Compiler returned msg:
Failed to create a valid MLIR module for the IR model





