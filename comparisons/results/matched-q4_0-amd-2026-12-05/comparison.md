# Complete inference stack comparison

Mean tok/s ± sample standard deviation. N/A means unmeasured or unavailable.

|Context capacity|Intel CPU|Qualcomm CPU|Intel iGPU|Qualcomm iGPU|Intel NPU|Qualcomm NPU|AMD Radeon dGPU|
|---:|---:|---:|---:|---:|---:|---:|---:|
|256|8.211 ± 0.145|17.076 ± 2.728|13.014 ± 0.204|N/A|6.618 ± 0.012|10.838 ± 0.026|138.321 ± 0.239|
|512|8.247 ± 0.098|15.608 ± 2.182|13.138 ± 0.112|N/A|6.157 ± 0.016|10.833 ± 0.003|138.345 ± 0.109|
|768|8.136 ± 0.095|13.201 ± 0.403|13.185 ± 0.119|N/A|5.639 ± 0.017|10.835 ± 0.011|138.165 ± 0.131|
|1024|8.099 ± 0.144|11.006 ± 3.974|13.219 ± 0.089|N/A|2.860 ± 0.003|10.816 ± 0.026|138.078 ± 0.167|

## Comparability review

- Runtime/backend/internal arithmetic differ: OpenVINO versus Snapdragon stack; compare complete stacks
- Allocated capacity and actual KV occupancy must be verified from each runtime log
- Fresh processes per case; measured samples within each process; no persistent cache requested; cold filesystem caches are not established
- Synthetic decode matches workload shape; std::rand token IDs can differ between Windows and Linux C runtimes
- Five samples within a process do not establish between-session uncertainty; fixed case order does not isolate clock or thermal effects
- Qualcomm GPU N/A: Full-model scheduler shows measured token-embedding GET_ROWS on CPU before OpenCL; excluded by no-CPU-fallback rule
- Host threads: Intel reference 14; Qualcomm policy {'CPU': 12, 'GPU': 4, 'NPU': 4}; stack-specific policies retained
- AMD uses llama.cpp Vulkan/RADV with explicit token_embd.weight placement on Radeon; host orchestration and transfers remain
- AMD Vulkan and Intel OpenVINO differ in backend/internal arithmetic; compare complete stacks
- AMD placement diagnostics are separate from timing at every capacity; only verified cases without CPU graph fallback are included

## Capacity sensitivity

|Stack/device|1024 / 256|Change|
|---|---:|---:|
|intel CPU|0.9864|-1.36%|
|intel GPU|1.0158|+1.58%|
|intel NPU|0.4321|-56.79%|
|qualcomm CPU|0.6445|-35.55%|
|qualcomm NPU|0.9979|-0.21%|
|amd GPU|0.9982|-0.18%|

[Absolute throughput](throughput.svg) · [Normalized throughput](normalized.svg)
