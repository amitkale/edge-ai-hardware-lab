# Session 1 — 60-minute compatibility discovery

Do all local preparation before starting cloud minutes. You have 1,000 minutes total, with at most 120 per session; this plan budgets 60. Do not rely on filesystem persistence. Use portal screen mirroring for Task Manager, device/driver monitoring and diagnostics. Export results by minute 50 even if a test fails.

## Before the session (Ubuntu)

```bash
python3 -m unittest discover -s tests -v
python3 scripts/bundle_snapdragon.py
```

Optionally stage the pinned smoke model and runtime archive locally if outbound access may be blocked. Runtime URL/hash are in setup/bootstrap-config.json. Model acquisition is explicit via scripts/acquire_model.py. No 7B weights are needed for session 1. Keep session endpoint/key settings outside tracked source.

## 0–5 minutes — connect

1. Start an interactive compute session in QDC. Choose at most 60 minutes if the UI permits. Note the wall-clock end time separately; local commands do not stop billing.
2. Run the exact tunnel command from the current Connect dialog and keep it alive. Verify the host fingerprint using portal guidance. Connect to the forwarded device SSH port using its provided user and identity. Do not reuse an old session's endpoint.
3. Upload from a separate Ubuntu terminal after setting QDC_HOST/QDC_PORT/QDC_USER/QDC_IDENTITY:

```bash
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh upload-bundle
```

The helper verifies the ZIP SHA-256 and extracts it into edge-lab. Open PowerShell on the device if SSH opens cmd.exe:

```powershell
powershell -NoProfile
cd $HOME\edge-lab
$lab = 'platforms/qualcomm/snapdragon-x-elite'
```

Stop after five minutes of unresolved SSH/tunnel failure: collect the portal error, terminate the session and troubleshoot offline. Screen mirroring can confirm shell/OS and connectivity.

## 5–10 minutes — inventory

```powershell
& "$lab/inventory/inventory.ps1"
Get-Content results/inventory/summary.md
[System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture
[System.Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture
Get-Command python,py,geniex,geniex-bench -ErrorAction SilentlyContinue
```

Stop the Windows workflow if OS/native architecture is different. Record exact Snapdragon SKU, driver versions, RAM and available disk. No serials, network identifiers or entire environment dumps. Check Task Manager GPU/NPU pages in the mirrored screen. Lack of a monitoring graph alone does not establish runtime unavailability.

## 10–20 minutes — portable runtime

```powershell
& "$lab/setup/bootstrap.ps1" -Stage validate -DryRun
& "$lab/setup/bootstrap.ps1" -Stage runtime
$bench = (Get-Content -Raw results/setup/benchmark-path.txt).Trim()
& $bench --help 2>&1 | Set-Content results/setup/geniex-bench-help.log
```

Bootstrap verifies the package hash and ARM64 PE architecture without administrator installation, reboot or persistent system changes. If already staged, put the ZIP at the configured artifacts/downloads path and rerun. A missing DLL is a runtime dependency finding: retain the error and inspect package layout. Give recovery at most five minutes. Do not install full SDKs or rebuild on the cloud clock. If prebuilt tools fail, inventory available native llama.cpp binaries; capture help/device listings, but do not relabel another runtime's measurements as this baseline.

## 20–30 minutes — small model

```powershell
& "$lab/setup/bootstrap.ps1" -Stage model
Get-FileHash -Algorithm SHA256 artifacts/models/qwen2.5-0.5b-q4_0.gguf
```

If internet is restricted, upload only the staged small model from Ubuntu with transfer.sh upload-model, then rename to the configured name:

```powershell
Move-Item artifacts/models/qwen2.5-0.5b-instruct-q4_0.gguf artifacts/models/qwen2.5-0.5b-q4_0.gguf
& "$lab/setup/bootstrap.ps1" -Stage model
```

Estimate transfer time from the first minute. If download/transfer cannot finish within the ten-minute stage, stop it and use a pre-existing small compatible model only with its own manifest/hash; label the changed model. Otherwise finish inventory and logs, end early and stage offline for session 2.

## 30–45 minutes — device smoke

```powershell
& "$lab/geniex/smoke_test.ps1" -Binary $bench -Devices cpu -Output results/smoke-cpu -TimeoutSeconds 120
& "$lab/geniex/smoke_test.ps1" -Binary $bench -Devices gpu -Output results/smoke-gpu -TimeoutSeconds 120
& "$lab/geniex/smoke_test.ps1" -Binary $bench -Devices npu -Output results/smoke-npu -TimeoutSeconds 120
```

Each uses the same short neutral text, 16 output tokens and context 256. It is a real-prompt compatibility diagnostic, not the Intel synthetic benchmark. Debug logs help identify backend, selected device, offloaded layers, CPU tensors/partitions, unsupported operators and actual HTP/OpenCL execution. Retain native JSON metrics and errors; distinguish load/compile time from wall time and mark unavailable values N/A. No performance conclusions from debug timing.

Decision points:

- CPU succeeds, GPU/NPU fail: preserve errors and proceed to discovery/collection; successful text alone never proves offload.
- Q4_0 unsupported or memory/driver error: record exact error and package/model hashes; do not start a 7B download.
- Runtime asks for privileged driver install, testsigning, certificate import or reboot: stop that path and retain evidence. Use available CPU tooling or end early.
- Native binaries unavailable: record the limitation; do not silently benchmark x64 emulation as ARM64.
- No administrator access: expected for this portable workflow; defer system changes to provider support.

## 45–50 minutes — capabilities

If Python is present, check architecture and version without installing packages:

```powershell
python -c "import platform,sys; print(platform.machine()); print(sys.version)"
python "$lab/llamacpp/benchmark.py"
```

The latter prints a plan only. If a direct native llama-bench exists, capture --help and the matching runtime's --list-devices command. Do not set capacity_patch_verified or launch the 7B sweep. Inspect common controls and profiling availability; record whether effective allocated capacity, cache types and actual placement are observable. Unknown metrics stay null.

## 50–55 minutes — recover results

```powershell
& "$lab/setup/collect.ps1"
# Also copy if the compute image exposes the documented location:
& "$lab/setup/collect.ps1" -CopyToQdcLogs
```

From Ubuntu:

```bash
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh download-results artifacts/recovered-session1
```

The helper checks recovered files against the remote SHA-256 manifest. Inspect local inventory/smoke/error logs before ending access. If SCP fails, use the portal file browser and QDC logs. CopyToQdcLogs is an additional recovery route; it is not a reason to omit local collection.

## 55–60 minutes — reserve and terminate

Stop any remaining inference/transfer process. Explicitly end the interactive session in QDC, verify terminal/completed status and record consumed minutes privately. Closing SSH alone is not session termination. Do not create the automated-job completion marker for an interactive session.

Offline after recovery: redact identifiers and endpoints, review placement/fallback, pin any changed model/tool artifacts, and plan the next bounded session. Session 2 should not begin until missing runtime/shard/build prerequisites have been addressed off the cloud clock.
