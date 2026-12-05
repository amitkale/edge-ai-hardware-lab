# Direct synthetic decode capacity experiment

`benchmark.py` dry-runs by default and uses only Python's standard library. Edit a local configuration copy rather than overwrite historical data. Select exact binary/model paths and hashes, actual device IDs, native thread policy, KV formats, flash attention, warmup, repetitions, capacities and budgets. Set `validation.capacity_patch_verified` only after checking the actual source/build, not because this repository contains a patch.

```bash
python3 platforms/qualcomm/snapdragon-x-elite/llamacpp/prepare_source.py
python3 platforms/qualcomm/snapdragon-x-elite/llamacpp/benchmark.py --config artifacts/snapdragon.local.json --output artifacts/snapdragon-capacity
# On the validated target, add --execute, then --resume for interrupted sweeps.
```

Source acquisition pins 93cf736a8d1d46aa922e27eb64aa712bcd5ebc30, applies only context-capacity.patch and refuses an existing destination. Resolve it before starting the experiment session. The patch retains synthetic test_gen; capacity is independent of token history. Native llama-bench has no matching allocated-context option at this revision, so a patch is required. Source-level patch validation passed; native compilation and signed Hexagon runtime linking were not tested.

For a provisioned native build environment, inspect the pinned source's docs/backend/snapdragon/Windows instructions. The documented preset is `arm64-windows-snapdragon-release`; build then install with CMake, preserving the exact matching signed HTP libraries/catalog. Do not copy a generic self-signed HTP library over the official package. A reproducible fully validated Windows build is an outstanding target-validation task. If a patched executable is unavailable, collect GenieX compatibility evidence and defer the matched sweep rather than label a different workload equivalent.

The runner requests `--device none -ngl 0` for CPU, explicit enumerated IDs and layer offload for accelerators, `-p 0`, 128 decode tokens, five repetitions, batch/microbatch 256, FP16 KV and flash attention on. Four accelerator host threads is an explicit starting choice; set threads_by_device CPU to the actual homogeneous core count after inventory, without a thread sweep. It does not copy Intel's 14. Built-in warmup is default; `none` maps to --no-warmup. Effective n_ctx must match requested capacity or the case is failed. Profiling/placement checks remain independent from numeric timing success.

Default per-case timeout is 300 seconds and sweep budget is 50 minutes. Every attempt writes logs and checkpoints results; resume rejects a changed config/model/executable. Failures remain saved and are retried only with --retry-failed. The runner records unavailable metrics as null. Select one device/capacity for initial capability tests, and reserve at least ten minutes for collection. A process timeout does not terminate a cloud session.

Q4_0 7B has two pinned shards; both must be present and independently verified. Load the first shard or merge using a matching upstream utility and record the merged hash. Do not requantize the historical Q4_K_M blob to Q4_0 and call it the same model artifact. Use the official Q4_0 candidate on both platforms in a separate series.


## Current build gate

See [experiment readiness](../experiment1-readiness.md). build_with_release.ps1 now includes the returned successful Windows/MSVC cross-build fixes and preserves signed HTP kernels. Offline artifact verification passed; native execution remains unverified. No supported Ubuntu-to-Windows cross-build has been established. package_candidate.py checks the resulting PE architecture and all release component hashes before packaging. Do not equate local x86_64 smoke success with Windows ABI/loader or Snapdragon placement success.

The capacity patch now records initial sequence position outside timing. The runner requires -1 at each repetition (empty initial history), checks effective workload controls, can pin dependency hashes in runtime_files and stops further capacities on a failed device during an invocation. Native ARM64 Python is required by the default Snapdragon configuration. Placement still needs separate evidence review; comparison output omits unverified or fallback cases.
