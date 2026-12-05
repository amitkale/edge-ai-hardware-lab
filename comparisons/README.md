# Cross-platform reports

```bash
python3 comparisons/scripts/compare.py --output artifacts/comparison
python3 comparisons/scripts/compare.py --qualcomm artifacts/recovered-session/results/capacity/results.json --output artifacts/cross-platform
```

The authoritative Intel source is imported from its migrated qwen-context-comparison/results.json; values are never hardcoded in reporting. [Prepared table](results/intel-reference/comparison.md) has N/A Qualcomm entries, not fabricated measurements. JSON, CSV and Markdown include sample SD and configuration flags. Unknown placement/fallback remains a flag even after timing success.

The historical Intel Q4_K_M series must not be presented as a hardware-only Q4_0 comparison. Run a new Intel Q4_0 series first. Model representation, quantization, runtime/backend, context, cache precision, warmup/repetitions and fallback must all be reviewed. The current adapter reads historical Intel format and prepared Qualcomm format; a new matched Intel run must be explicitly adapted/reviewed rather than passed as historical data.

The [5 December matched Q4_0 comparison](results/matched-q4_0-2026-12-05/comparison.md) includes reviewed CPU/NPU Snapdragon results, the matched Intel baseline, charts and portable input JSON. Snapdragon GPU is N/A because its embedding lookup executed on the host CPU. Regenerate it with:

```bash
python3 comparisons/scripts/compare.py --intel comparisons/results/matched-q4_0-2026-12-05/intel-reviewed.json --qualcomm comparisons/results/matched-q4_0-2026-12-05/snapdragon-reviewed.json --output comparisons/results/matched-q4_0-2026-12-05
```

The [Radeon-inclusive matched comparison](results/matched-q4_0-amd-2026-12-05/comparison.md) adds the RX 7900 XT Vulkan series without changing the earlier Intel/Snapdragon records. Radeon diagnostics verify no CPU graph fallback after explicit embedding tensor placement. Regenerate it with:

```bash
python3 comparisons/scripts/compare.py --intel comparisons/results/matched-q4_0-2026-12-05/intel-reviewed.json --qualcomm comparisons/results/matched-q4_0-2026-12-05/snapdragon-reviewed.json --amd platforms/amd/radeon-rx-7900-xt/vulkan/results/matched-q4_0-2026-12-05/reviewed.json --output comparisons/results/matched-q4_0-amd-2026-12-05
```

The AMD adapter checks all shard hashes and matched workload controls for comparability flags, and excludes cases without verified placement, with CPU fallback, or with a mismatched effective capacity. This remains a comparison of complete software/hardware stacks. The [AMD platform notes](../platforms/amd/radeon-rx-7900-xt/README.md) explain the additional Vulkan tensor-placement control and retained evidence.
