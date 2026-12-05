# Experiment 1 — 90-minute matched capacity session

The returned candidate is ready for a preceding **30-minute native-validation session** using [these exact stages A–D commands](llamacpp/WINDOWS-BUILD.md). This 90-minute runbook applies only to the later primary grid. Do not start the primary session until the [readiness gates](experiment1-readiness.md) are resolved. No session has been used. The owner creates and ends sessions; SSH disconnection is not termination.

## Before starting the clock

- Stage both pinned 7B Q4_0 shards, native Python if needed, and a capacity-patched ARM64 benchmark candidate with unchanged matching release DLLs/catalog.
- Validate candidate loading off-cloud if a Windows ARM64 device is available. At minimum complete compilation/link checks on a Windows ARM64-targeting toolchain; source-only Linux checks do not prove native compatibility.
- Run the matched Intel Q4_0 series locally, retaining its own model/build hashes and reviewed placement. Keep the original Q4_K_M series as historical evidence.
- Run repository tests and `python3 scripts/bundle_snapdragon.py` on Ubuntu. Package the runtime with `llamacpp/package_candidate.py`. No SDK/kernel rebuilds, administrator installation, testsigning changes or driver updates are planned remotely.
- Obtain the current portal tunnel command, forwarded SSH host/port, user, key path, fingerprint instructions and session expiry. Store these only in ignored private configuration. Confirm screen mirroring is available.

## Minute 0–5: connect and discover

Use the provided SSH tunnel; preserve host-key verification. Set QDC_HOST/QDC_PORT/QDC_USER/QDC_IDENTITY locally and upload the code-only bundle:

```bash
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh upload-bundle
```

On the device, start native PowerShell, change to `$HOME/edge-lab` and run:

```powershell
$lab = 'platforms/qualcomm/snapdragon-x-elite'
& "$lab/inventory/inventory.ps1"
Get-Content results/inventory/summary.md
python -c "import platform,sys; print(platform.machine()); print(sys.version)"
```

Verify Windows ARM64 OS and Python process architecture, exact CPU/core count, RAM, disk, GPU/NPU drivers and runtimes. If OS differs, stop this Windows path and recover inventory. Do not install toolchains to rescue the session. Collect useful errors and ask the owner to end early if SSH/inventory is still blocked after five minutes.

## Minute 5–20: runtime, models and short validation

From Ubuntu upload the prepared minimum runtime and both shards, keeping both files adjacent:

```bash
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh upload-runtime artifacts/snapdragon-capacity-runtime.zip
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh upload-model artifacts/models/qwen2.5-7b-instruct-q4_0-00001-of-00002.gguf
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh upload-model artifacts/models/qwen2.5-7b-instruct-q4_0-00002-of-00002.gguf
```

Transfers are hash-checked. Stop if speed cannot preserve at least ten minutes for final recovery. Do not transfer the full repository or an additional 7B quantization merely for discovery.

Use the exact candidate's help/device listing and runtime loader logs. Check its PE machine type, build manifest and unchanged signed catalog. Never assume device IDs. An `HTP0` alias and `HTP0:0` may differ by build; use enumerated IDs. Task Manager GPU/NPU activity in screen mirroring is corroboration, not sufficient placement evidence.

Create ignored `artifacts/snapdragon.local.json` from `llamacpp/benchmark_config.json` with actual binary/model/device paths. Hash every release DLL/kernel/catalog in runtime_files to bind resume to the whole runtime. Verify source commit, patch and binary build manifest; complete native patch tests for every selected device before setting capacity_patch_verified. Populate validation.native_patch_reports with the corresponding validation.json files. Do not change that flag based only on a patch file or cross-build.

Select CPU threads from the actual homogeneous Oryon core count (one thread per physical core initially); use four host threads for GPU/NPU as an explicit starting policy. Record `threads_by_device`, without thread scaling. Use the same policy for all four capacities within each device. Intel keeps its independently validated 14-host-thread policy.

Make a separate validation config: capacities=[256], decode_tokens=16, repetitions=1. Run each explicitly selected device. Check effective n_ctx=256, initial_position_max=-1, full/partial offload, CPU fallback, f16 KV and flash attention. Unsupported controls stay unsupported. Do not enable CPU fallback to obtain a clean-looking NPU row. If a loader/ABI/SDK issue needs source investigation, recover logs and ask the owner to end the session now.

## Minute 20–75: fixed-work sweep

Restore decode_tokens=128, repetitions=5, capacities=[256,512,768,1024] and built-in warmup. Save separate configuration/output from validation. Confirm the short test predicts enough remaining time for the full grid. Keep profiling off; no persistent compilation cache is requested. Retain ambient backend settings in the private session record and explicitly pin any required HTP mapping/session choice.

```powershell
python "$lab/llamacpp/benchmark.py" --config artifacts/snapdragon.local.json --output results/qwen-context-comparison
python "$lab/llamacpp/benchmark.py" --config artifacts/snapdragon.local.json --output results/qwen-context-comparison --execute
```

Dry-run first, then execute. Fresh process per case; built-in warmup excluded from the five timing samples. Each case has a five-minute cap and the sweep has a 50-minute budget. A device's first failure prevents repeated unchanged failing capacities during that invocation. All attempts/logs are retained; skipped cells are unmeasured. Resume requires identical config/model/binary/runtime hashes and skips prior attempts by default. Retry only after a justified change in a separately identified configuration.

After completed device blocks, run collect.ps1 and recover results from Ubuntu. Record placement verification separately from timing success. Do not count successful JSON or layer-offload labels alone as proof of no CPU fallback. Retain scheduler/backend logs and relevant Task Manager observations with timestamps if needed. Stop inference early enough to collect evidence.

## Minute 75–85: recover and verify

```powershell
& "$lab/setup/collect.ps1"
```

```bash
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh download-results artifacts/recovered-experiment1
```

The helper verifies recovered file hashes. If necessary use the portal file browser or collect.ps1 -CopyToQdcLogs as another recovery route. Check local results, inventory and logs before ending access. Never create the automated-job completion marker for this interactive session.

## Minute 85–90: owner ends session

Ask the owner to terminate the compute session and confirm portal completion. Record provider-reported charged minutes in setup/cloud-usage.json; no endpoint, credential or serial number goes there. Ending early conserves allocation. Do not start, extend or terminate a session automatically.

## Offline reporting

Preserve originals under ignored artifacts; sanitize only publication copies. Annotate placement after evidence review. Generate reports using comparisons/scripts/compare.py with an explicit --intel input: the matched Q4_0 shared-runner result for matched comparisons, or the original Q4_K_M aggregate clearly labelled unmatched. Unverified placement is omitted from comparison numbers. Copy reviewed Snapdragon reports/raw evidence under platform results and cross-platform outputs under comparisons. Keep failures and N/A cells visible; no synthetic replacement values.

Report absolute/normalized throughput, 256→1024 change, configurations and methodological differences. Compare complete stacks, not hardware alone. Do not add energy, model-size, extended-context, operator-profiling or other follow-up experiments.
