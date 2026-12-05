# Supported and planned platforms

| Platform | Status | Runtime/evidence |
|---|---|---|
| Intel Core Ultra 5 245K, Ubuntu x86-64 | Historical experiments retained | OpenVINO CPU/iGPU/NPU, precision/MatMul, Qwen scaling, failed smoke and context diagnostics |
| Snapdragon X Elite, Windows ARM64 | Native CPU/NPU measurements retained | Matched Q4_0 series; GPU excluded because embedding lookup runs on CPU |
| AMD Radeon RX 7900 XT, Ubuntu x86-64 | Matched Q4_0 Vulkan capacity sweep completed | RADV, explicit embedding placement, scheduler diagnostics at all four capacities; [results](../platforms/amd/radeon-rx-7900-xt/vulkan/results/matched-q4_0-2026-12-05/summary.md) |
| Other Intel/Snapdragon, AMD Ryzen AI, other AMD/NVIDIA GPUs | Planned | No measurements or placeholder platform trees |

Hardware access and drivers are prerequisites. Framework architecture support does not promise every precision, quantization, graph shape or offload mode. Android work is maintained separately and was not accessed or modified.
