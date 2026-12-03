# Supported and planned platforms

| Platform | Status | Runtime/evidence |
|---|---|---|
| Intel Core Ultra 5 245K, Ubuntu x86-64 | Historical experiments retained | OpenVINO CPU/iGPU/NPU, precision/MatMul, Qwen scaling, failed smoke and context diagnostics |
| Snapdragon X Elite, expected Windows ARM64 | Prepared, hardware validation pending | GenieX native smoke and direct llama.cpp context-capacity tooling |
| Other Intel/Snapdragon, AMD Ryzen AI, AMD/NVIDIA GPUs | Planned | No measurements or placeholder platform trees |

Hardware access and drivers are prerequisites. Framework architecture support does not promise every precision, quantization, graph shape or offload mode. Android work is maintained separately and was not accessed or modified.
