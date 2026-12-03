# Cross-platform reports

```bash
python3 comparisons/scripts/compare.py --output artifacts/comparison
python3 comparisons/scripts/compare.py --qualcomm artifacts/recovered-session/results/capacity/results.json --output artifacts/cross-platform
```

The authoritative Intel source is imported from its migrated qwen-context-comparison/results.json; values are never hardcoded in reporting. [Prepared table](results/intel-reference/comparison.md) has N/A Qualcomm entries, not fabricated measurements. JSON, CSV and Markdown include sample SD and configuration flags. Unknown placement/fallback remains a flag even after timing success.

The historical Intel Q4_K_M series must not be presented as a hardware-only Q4_0 comparison. Run a new Intel Q4_0 series first. Model representation, quantization, runtime/backend, context, cache precision, warmup/repetitions and fallback must all be reviewed. The current adapter reads historical Intel format and prepared Qualcomm format; a new matched Intel run must be explicitly adapted/reviewed rather than passed as historical data.
