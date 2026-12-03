# OpenVINO precision experiment

Successful cases: 0/15.

Synchronous host-visible latency includes dispatch and output access. Profiling is enabled for all cases. Throughput uses 2BN² mathematical operations; quantized values are effective Gop/s, not hardware TOPS.

|Device|Format|Hint|N|Batch|Status|Median ms|Gop/s|Total relative L2|
|---|---|---|---:|---:|---|---:|---:|---:|
|CPU|fp32|default|512|1|failed||||
|GPU|fp32|default|512|1|failed||||
|NPU|fp32|default|512|1|failed||||
|CPU|fp16|default|512|1|failed||||
|GPU|fp16|default|512|1|failed||||
|NPU|fp16|default|512|1|failed||||
|CPU|bf16|default|512|1|failed||||
|GPU|bf16|default|512|1|failed||||
|NPU|bf16|default|512|1|failed||||
|CPU|int8|default|512|1|failed||||
|GPU|int8|default|512|1|failed||||
|NPU|int8|default|512|1|failed||||
|CPU|int4|default|512|1|failed||||
|GPU|int4|default|512|1|failed||||
|NPU|int4|default|512|1|failed||||

## Limitations

Graph types and precision hints do not establish accumulator precision. Runtime metadata and profiling are backend reports, not direct hardware measurements. INT8 uses FakeQuantize; INT4 is weight-only decompression and may be expanded or transformed by the compiler. Inspect runtime nodes before claiming integer execution or compressed residency.

Representation error compares the rounded/quantized operands in FP64 with the original FP32 operands multiplied in FP64. Execution error compares output with those represented operands multiplied in FP64; output rounding is included. Errors are not additive scalar quantities.

CPU usage is process CPU time over wall time (100% = one core); system load, CPU counters, temperatures, frequencies, and memory snapshots are contextual observations, not proof of thermal throttling. Peak RSS is cumulative for this process. Accelerator memory is unavailable. Runs are sequential in one process; retained compiler/plugin caches can affect memory and compilation times. No persistent model cache is requested.

Small sample counts and a single run are exploratory. Repeat runs in varied order under idle, thermally stable conditions before drawing performance conclusions. No energy measurements are collected.

- CPU / fp32 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_cpu/src/config.cpp:505:
NotFound: Unsupported property ENABLE_PROFILING by CPU plugin.




- GPU / fp32 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Check 'it != m_options_map.end()' failed at src/inference/dev_api/openvino/runtime/plugin_config.hpp:214:
Option not found: ENABLE_PROFILING




- NPU / fp32 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin_property_manager.cpp:929:
[ NOT_FOUND ] Option 'ENABLE_PROFILING' is not supported for current configuration




- CPU / fp16 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_cpu/src/config.cpp:505:
NotFound: Unsupported property ENABLE_PROFILING by CPU plugin.




- GPU / fp16 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Check 'it != m_options_map.end()' failed at src/inference/dev_api/openvino/runtime/plugin_config.hpp:214:
Option not found: ENABLE_PROFILING




- NPU / fp16 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin_property_manager.cpp:929:
[ NOT_FOUND ] Option 'ENABLE_PROFILING' is not supported for current configuration




- CPU / bf16 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_cpu/src/config.cpp:505:
NotFound: Unsupported property ENABLE_PROFILING by CPU plugin.




- GPU / bf16 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Check 'it != m_options_map.end()' failed at src/inference/dev_api/openvino/runtime/plugin_config.hpp:214:
Option not found: ENABLE_PROFILING




- NPU / bf16 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin_property_manager.cpp:929:
[ NOT_FOUND ] Option 'ENABLE_PROFILING' is not supported for current configuration




- CPU / int8 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_cpu/src/config.cpp:505:
NotFound: Unsupported property ENABLE_PROFILING by CPU plugin.




- GPU / int8 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Check 'it != m_options_map.end()' failed at src/inference/dev_api/openvino/runtime/plugin_config.hpp:214:
Option not found: ENABLE_PROFILING




- NPU / int8 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin_property_manager.cpp:929:
[ NOT_FOUND ] Option 'ENABLE_PROFILING' is not supported for current configuration




- CPU / int4 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_cpu/src/config.cpp:505:
NotFound: Unsupported property ENABLE_PROFILING by CPU plugin.




- GPU / int4 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Check 'it != m_options_map.end()' failed at src/inference/dev_api/openvino/runtime/plugin_config.hpp:214:
Option not found: ENABLE_PROFILING




- NPU / int4 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin_property_manager.cpp:929:
[ NOT_FOUND ] Option 'ENABLE_PROFILING' is not supported for current configuration



