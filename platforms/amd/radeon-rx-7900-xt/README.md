# AMD Radeon RX 7900 XT

The Radeon is installed alongside the Intel Core Ultra 5 245K (32 GB RAM) on Ubuntu 26.04.1 LTS. The Intel iGPU drives the display; Radeon is used for inference. The measured path is llama.cpp Vulkan with Mesa RADV, not HIP/ROCm. The discrete GPU is retained as a higher-throughput reference alongside the lower-power integrated accelerators; the comparison measures complete inference stacks.

## Measured experiment

The [matched 7B Q4_0 capacity sweep](vulkan/results/matched-q4_0-2026-12-05/summary.md) repeats the workload in the Intel/Snapdragon comparison: capacities 256/512/768/1024, zero prefill, 128 synthetic decode tokens, built-in warmup, five timed repetitions per fresh process, batch/microbatch 256, 14 host threads, flash attention, FP16 K/V. Both model shards have the same hashes as the Intel/Snapdragon inputs. The [three-platform comparison](../../../comparisons/results/matched-q4_0-amd-2026-12-05/comparison.md) preserves the earlier measurements.

The default Vulkan placement runs token embedding lookups on CPU even when all 29 layers are reported offloaded. The measured configuration explicitly sets `-ot token_embd.weight=Vulkan1` (the runner discovers the current Radeon device ID). Full-shape scheduler diagnostics at each capacity show exclusively Radeon graph splits, including embedding lookup. Separate timed runs retain the same override and one reserved graph split. Host buffers, orchestration and transfers remain; this does not claim zero host activity.

## Installation evidence and current state

Installation source: [Radeon hardware installation notes](https://docs.google.com/document/d/1nl23t6ZrPvznWMv_IiCIwnKAaXoeP_lj5tM_m7zS5dY/edit), in the Edge AI Drive folder, read on 5 December 2026. The notes describe a prior 0.5B Vulkan baseline and smoke test. Those numbers are background evidence and are not substituted for the new 7B experiment.

The card is Navi 31, PCI 0000:03:00.0, 20,464 MiB VRAM, PCIe 4.0 x16. The current boot has `amdgpu.runpm=0`, parameter value 0 and runtime status active. The installation notes attribute earlier resume failures to a suspected runtime power-management problem; root cause is not established. No new GPU/PCIe faults appeared during this short sweep. This does not establish sustained-load stability. No boot, firmware or driver settings were changed for this experiment.

## Reproduction

Use the existing Intel llama.cpp source at commit `52f6e0247a5a7b0aecaa8e70ac128f6942899c4c` with the [context](../../intel/core-ultra-5-245k/openvino/llama-bench-context.patch) then [capacity](../../intel/core-ultra-5-245k/openvino/llama-bench-capacity.patch) patches. The runner checks the entire source diff against the [retained diff](../../../docs/dependency-provenance/llama.cpp.diff). Build Vulkan separately so the OpenVINO build is preserved. Required tools include CMake, a C++ compiler, Vulkan headers/loader, glslc and SPIR-V headers. Obtain model files using the existing [model manifest](../../qualcomm/snapdragon-x-elite/models.json); weights are not distributed here.

```bash
cmake -S platforms/intel/core-ultra-5-245k/openvino/vendor/llama.cpp \
  -B artifacts/amd-vulkan-build -DCMAKE_BUILD_TYPE=Release \
  -DGGML_VULKAN=ON -DGGML_OPENVINO=OFF
cmake --build artifacts/amd-vulkan-build --target llama-bench -j 8
python3 platforms/amd/radeon-rx-7900-xt/vulkan/run.py \
  --binary artifacts/amd-vulkan-build/bin/llama-bench \
  --source platforms/intel/core-ultra-5-245k/openvino/vendor/llama.cpp \
  --output artifacts/amd-capacity-new
# Add --execute to run; choose a new output directory for each execution.
```

The recorded run reused the existing installation's Vulkan build, verified its source revision/diff, and recorded binary/library hashes, build settings and loader dependencies. It did not rebuild or install software. The source check verifies the supplied source tree; executable hashes identify the reused binary, but are not a reproducible-build attestation.

Hardware execution needs render-node/sysfs and kernel-journal access. The runner verifies both model shards, discovers Radeon by name, performs a full 128-token placement diagnostic at each capacity, then invokes the shared bounded benchmark runner. Diagnostic timings are excluded from the reported statistics. It saves original logs, per-run telemetry, kernel deltas and incremental timing results under the requested output. Faults or failed controls stop the run. Existing output directories are refused.

[Configuration](vulkan/benchmark_config.json) and [runner](vulkan/run.py) contain the reproducible workload controls. Vulkan tensor placement is the only new shared-runner command extension. Model quality, energy, long-context occupancy, HIP/ROCm, training and other historical Intel-only microbenchmarks were not measured by this matched-capacity experiment.
