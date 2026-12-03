# OpenVINO precision experiment

Successful cases: 40/48.

Synchronous host-visible latency includes dispatch and output access. Profiling is enabled for all cases. Throughput uses 2BN² mathematical operations; quantized values are effective Gop/s, not hardware TOPS.

|Device|Format|Hint|N|Batch|Status|Median ms|Gop/s|Total relative L2|
|---|---|---|---:|---:|---|---:|---:|---:|
|CPU|fp32|f32|512|1|ok|0.018366000062997045|28.54666221287404|4.092657705675246e-07|
|GPU|fp32|f32|512|1|ok|0.070866499982003|7.398248821843131|4.092657705675246e-07|
|NPU|fp32|f32|512|1|failed||||
|CPU|fp32|f16|512|1|ok|0.019915500047318346|26.32562570632497|0.00035176155429021314|
|GPU|fp32|f16|512|1|ok|0.08146000004671805|6.436140433333121|0.0010613888965024017|
|NPU|fp32|f16|512|1|ok|0.5787444999896252|0.9059058012808737|0.00035179367790179057|
|CPU|fp16|f32|512|1|ok|0.020031500071127084|26.17317715290309|0.00028698386931232084|
|GPU|fp16|f32|512|1|ok|0.06893750003200694|7.6052656356348685|0.00028698386931232084|
|NPU|fp16|f32|512|1|failed||||
|CPU|fp16|f16|512|1|ok|0.01961450004728249|26.72961323185181|0.00035176155429021314|
|GPU|fp16|f16|512|1|ok|0.059127499980604625|8.86707539084149|0.0010613888965024017|
|NPU|fp16|f16|512|1|ok|0.6551420001414954|0.8002662016582146|0.00035179367790179057|
|CPU|fp32|f32|512|128|ok|0.48417249990961864|138.60527810341839|4.05586251703779e-07|
|GPU|fp32|f32|512|128|ok|0.21386100002018793|313.79664358468864|1.2906413469582307e-07|
|NPU|fp32|f32|512|128|failed||||
|CPU|fp32|f16|512|128|ok|0.2998700000489407|223.7931903459746|0.0003584967582183507|
|GPU|fp32|f16|512|128|ok|0.13354850000268925|502.5055616397686|0.0010990445974203718|
|NPU|fp32|f16|512|128|ok|0.6980800000064846|96.13348613250146|0.0003588088988069755|
|CPU|fp16|f32|512|128|ok|0.4136705000519214|162.22782139789254|0.00029302955790067053|
|GPU|fp16|f32|512|128|ok|0.20931449989802786|320.61259030164445|0.0002930317192612585|
|NPU|fp16|f32|512|128|failed||||
|CPU|fp16|f16|512|128|ok|0.70103299992752|95.72853775348436|0.0003584967582183507|
|GPU|fp16|f16|512|128|ok|0.128815500033852|520.9688584243679|0.0010990445974203718|
|NPU|fp16|f16|512|128|ok|0.7003494999935356|95.82196317784111|0.00035862357703923044|
|CPU|fp32|f32|2048|1|ok|0.22642049998466973|37.04880079572286|4.2056646986396097e-07|
|GPU|fp32|f32|2048|1|ok|0.3816925001274285|21.97739802904027|7.638076665165506e-07|
|NPU|fp32|f32|2048|1|failed||||
|CPU|fp32|f16|2048|1|ok|0.257182500035924|32.61733593393117|0.0003760910197693045|
|GPU|fp32|f16|2048|1|ok|0.1778079999894544|47.17789975983937|0.0018241749805615055|
|NPU|fp32|f16|2048|1|ok|0.9265960001130225|9.053145058878725|0.00037525269794073224|
|CPU|fp16|f32|2048|1|ok|0.3225045001045146|26.010824646730477|0.00030818579938063893|
|GPU|fp16|f32|2048|1|ok|0.3578734998654909|23.440148552918597|0.0003081923448051458|
|NPU|fp16|f32|2048|1|failed||||
|CPU|fp16|f16|2048|1|ok|0.2587505000519741|32.419678409568355|0.0003760910197693045|
|GPU|fp16|f16|2048|1|ok|0.16349299994544708|51.308667666499716|0.0018241749805615055|
|NPU|fp16|f16|2048|1|ok|0.6071989998872596|13.81525332149351|0.00037621605171884293|
|CPU|fp32|f32|2048|128|ok|1.6843619999917792|637.4768749266728|4.0777928356529524e-07|
|GPU|fp32|f32|2048|128|ok|1.508915000044908|711.5986148776063|2.188875189613002e-07|
|NPU|fp32|f32|2048|128|failed||||
|CPU|fp32|f16|2048|128|ok|2.201773000024332|487.6714465969626|0.00036012841603041794|
|GPU|fp32|f16|2048|128|ok|0.9469529999250881|1133.8913590061406|0.0018093631975549859|
|NPU|fp32|f16|2048|128|ok|1.4622329999838257|734.316503602283|0.0003604204794092014|
|CPU|fp16|f32|2048|128|ok|1.5630445000169857|686.9553771427055|0.0002946159555449084|
|GPU|fp16|f32|2048|128|ok|1.4893199999050921|720.961125928897|0.0002946154007394912|
|NPU|fp16|f32|2048|128|failed||||
|CPU|fp16|f16|2048|128|ok|2.1639244999960283|496.2011493478496|0.00036012841603041794|
|GPU|fp16|f16|2048|128|ok|0.7170190000351795|1497.5081886913993|0.0018093631975549859|
|NPU|fp16|f16|2048|128|ok|1.4713885000219307|729.7473264090321|0.00036012590248411997|

## Limitations

Graph types and precision hints do not establish accumulator precision. Runtime metadata and profiling are backend reports, not direct hardware measurements. INT8 uses FakeQuantize; INT4 is weight-only decompression and may be expanded or transformed by the compiler. Inspect runtime nodes before claiming integer execution or compressed residency.

Representation error compares the rounded/quantized operands in FP64 with the original FP32 operands multiplied in FP64. Execution error compares output with those represented operands multiplied in FP64; output rounding is included. Errors are not additive scalar quantities.

CPU usage is process CPU time over wall time (100% = one core); system load, CPU counters, temperatures, frequencies, and memory snapshots are contextual observations, not proof of thermal throttling. Peak RSS is cumulative for this process. Accelerator memory is unavailable. Runs are sequential in one process; retained compiler/plugin caches can affect memory and compilation times. No persistent model cache is requested.

Small sample counts and a single run are exploratory. Repeat runs in varied order under idle, thermally stable conditions before drawing performance conclusions. No energy measurements are collected.

- NPU / fp32 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/config.hpp:398:
Failed to parse 'INFERENCE_PRECISION_HINT' option : Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/options.hpp:155:
Wrong value f32 for property key INFERENCE_PRECISION_HINT. Supported values: f16, i8





- NPU / fp16 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/config.hpp:398:
Failed to parse 'INFERENCE_PRECISION_HINT' option : Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/options.hpp:155:
Wrong value f32 for property key INFERENCE_PRECISION_HINT. Supported values: f16, i8





- NPU / fp32 / N=512 / B=128: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/config.hpp:398:
Failed to parse 'INFERENCE_PRECISION_HINT' option : Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/options.hpp:155:
Wrong value f32 for property key INFERENCE_PRECISION_HINT. Supported values: f16, i8





- NPU / fp16 / N=512 / B=128: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/config.hpp:398:
Failed to parse 'INFERENCE_PRECISION_HINT' option : Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/options.hpp:155:
Wrong value f32 for property key INFERENCE_PRECISION_HINT. Supported values: f16, i8





- NPU / fp32 / N=2048 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/config.hpp:398:
Failed to parse 'INFERENCE_PRECISION_HINT' option : Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/options.hpp:155:
Wrong value f32 for property key INFERENCE_PRECISION_HINT. Supported values: f16, i8





- NPU / fp16 / N=2048 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/config.hpp:398:
Failed to parse 'INFERENCE_PRECISION_HINT' option : Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/options.hpp:155:
Wrong value f32 for property key INFERENCE_PRECISION_HINT. Supported values: f16, i8





- NPU / fp32 / N=2048 / B=128: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/config.hpp:398:
Failed to parse 'INFERENCE_PRECISION_HINT' option : Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/options.hpp:155:
Wrong value f32 for property key INFERENCE_PRECISION_HINT. Supported values: f16, i8





- NPU / fp16 / N=2048 / B=128: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/config.hpp:398:
Failed to parse 'INFERENCE_PRECISION_HINT' option : Exception from src/plugins/intel_npu/src/al/include/intel_npu/config/options.hpp:155:
Wrong value f32 for property key INFERENCE_PRECISION_HINT. Supported values: f16, i8




