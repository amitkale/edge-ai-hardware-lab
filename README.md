# Edge AI Hardware Lab

Reproducible experiments measuring complete Edge AI hardware and software inference stacks. This repository supports articles on the [Edge AI Hardware Lab website](https://edge-ai-hardware-lab.rationallotus16.chatgpt.site) and associated public reports.

The current evidence covers Intel Core Ultra 5 245K CPU/iGPU/NPU with OpenVINO, Snapdragon X Elite CPU/NPU, and AMD Radeon RX 7900 XT with Vulkan/RADV. The matched Qwen2.5 7B Q4_0 comparison includes all three platforms; Snapdragon GPU remains unavailable under the no-CPU-fallback rule. Future work may cover other Intel and Snapdragon systems, AMD Ryzen AI, other discrete GPUs, memory bandwidth, quantization, heterogeneous execution, utilization, energy and generic training. A separate Android repository remains independent; cross-platform reports may cite its results later.

## Start here

- [Intel platform and reproduction](platforms/intel/core-ultra-5-245k/README.md)
- [Historical Intel capacity comparison](platforms/intel/core-ultra-5-245k/openvino/results/qwen-context-comparison/summary.md)
- [Snapdragon preparation and first session](platforms/qualcomm/snapdragon-x-elite/README.md)
- [AMD Radeon platform and reproduction](platforms/amd/radeon-rx-7900-xt/README.md)
- [Matched three-platform results](comparisons/results/matched-q4_0-amd-2026-12-05/comparison.md)
- [Cross-platform reporting](comparisons/README.md)
- [Methodology](docs/methodology.md), [result contract](docs/result-schema.md), [supported platforms](docs/supported-platforms.md)
- [Dependencies and licenses](docs/third-party-dependencies.md), [release checklist](docs/release-readiness.md)
- [Migration and audit report](docs/migration-report.md)

## Reproduce local processing

Python 3.11+ and standard library are sufficient for the common runner, reporting and tests. Inference requires separately installed platform tools and model files. The existing Intel precision scripts additionally require NumPy and OpenVINO; historical versions are recorded with each run.

```bash
python3 -m unittest discover -s tests -v
python3 comparisons/scripts/compare.py --output artifacts/comparison
python3 scripts/bundle_snapdragon.py
```

Weights, drivers, SDK installers, virtual environments and third-party source/build directories are not distributed. [Model manifests](platforms/qualcomm/snapdragon-x-elite/models.json) pin available candidate revisions and hashes; unresolved provenance is explicit. Run acquisition helpers without download flags first. Use ignored local configuration and artifact storage; never commit session credentials.

Advertised TOPS describe peak operation rates under vendor-specific precision and sparsity assumptions. They do not directly predict decode tokens/s, memory behavior, compilation overhead, energy, model quality or operator placement. The experiments measure actual workloads with their software constraints. Identical source GGUF files do not establish identical internal arithmetic. Cross-vendor comparisons describe complete stacks, and materially different quantizations are explicitly separated.

Historical results include failed/unsupported configurations and identity-only redactions. Their measured values and workload text are preserved. No energy-efficiency claims are currently supported. See each result's controls and limitations before reuse.

This project is licensed under the [Apache License 2.0](LICENSE). Third-party components and notices retain their existing license terms. See the [release checklist](docs/release-readiness.md) for remaining publication review items.
