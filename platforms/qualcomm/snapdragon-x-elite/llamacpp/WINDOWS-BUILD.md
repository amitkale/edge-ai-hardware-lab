# Windows ARM64 benchmark build and native validation

## Current decision

Latest result: the 5 December full 7B CPU/NPU primary sweep completed successfully using JSONL; GPU was excluded for computed host CPU embedding lookup. See [current interpretation](../experiment1-readiness.md). Earlier preparation statements below are historical.

Update, 5 December: bounded 0.5B CPU/GPU/NPU smoke and patch controls passed using `--output-format jsonl`. The original JSON array footer and CLI device listing remain incomplete; runtime C API enumeration recovered exact IDs. See [current readiness](../experiment1-readiness.md) and [machine-readable native evidence](../setup/native-validation-2026-12-05.json). The original preparation instructions/history below precede this validation. Use JSONL for the native validation commands; the primary runner now supports JSONL and passed one small-model integration case per device. Full 7B prerequisites and placement gates still apply.

**The returned candidate is ready for bounded native Snapdragon validation. No further Windows build is required by the offline findings.** Native startup and bounded small-model inference/capacity/occupancy controls now pass with JSONL. Full-model placement remains unverified. The experimental release-DLL linking approach is not a validated measurement stack yet.

Original returns remain unchanged under ignored from_windows/. Extracted copies, reconstructed metadata and local checks remain under ignored artifacts/windows-return-2026-12-03/. The [verification record](../setup/windows-return-verification.json) publishes hashes and checks without the private transcript or personal paths.

## Windows build history and corrections

The build machine was an Intel Core i5-10210U, 8 GB RAM, Windows 11 Home, PowerShell 5.1 and Visual Studio Community 2026. The pinned llama.cpp revision is 93cf736a8d1d46aa922e27eb64aa712bcd5ebc30, linked to original GenieX v0.12.0 llama_cpp release DLLs using import libraries derived from their exports.

1. The default MSVC 14.52.37025 selected HostX64/x64, despite an ARM64 environment request. The owner reports LNK1112 architecture conflict. The first transcript shows the x64 compiler and a failed link, but does not capture the detailed linker diagnostics. Explicitly selecting installed MSVC 14.44 with Enter-VsDevShell -DevCmdArguments '-arch=arm64 -host_arch=amd64 -vcvars_ver=14.44' selected HostX64/ARM64 compiler and linker.
2. The next ARM64 link failed. The owner reports three unresolved build metadata functions: llama_build_number, llama_commit and llama_print_build_info. Offline export inspection agrees that these are not available from the release libraries; the minimal snapshot included their header but no implementation. The returned script generated build-info.cpp and compiled it as a third translation unit. It reports the pinned source commit, custom patched ARM64 benchmark and GenieX release runtime. Build number zero means unavailable, never an official upstream build number.
3. The final transcript segment, 20:58:21–20:58:38 on 3 December 2026 (Windows local timestamps; timezone not recorded), reports successful build, AA64 PE architecture and packaging. The returned executable confirms ARM64, independently of the transcript. No native execution occurred on the Intel build machine.

The generated metadata source was omitted from the returned ZIP, but its hash is present. Reconstruction from the returned script and revision, with LF internal line endings plus the PowerShell CRLF terminator, exactly matches that hash. This supports provenance; it is not a reproducible rebuild or proof that every instruction corresponds to source.

Canonical scripts now incorporate both successful fixes. Additional **future-build-only** improvements record release archive identity/hash, generated metadata and source manifest/script hashes, actual toolset, zero-build-number meaning and separate cross-build/native status. Future packages preserve a provenance directory and refuse overwriting an earlier candidate ZIP. These canonical refinements did not produce or replace the returned executable; the hashes of the actual returned scripts are retained separately.

## Offline verification

- Returned archive: 9,260,623 bytes; SHA-256 92a5b520a09aac41fa9c8eac0f776089428e385a841c8f90547b2e463634e17b. ZIP CRC passes.
- Executable: 243,712 bytes; SHA-256 e41e66fc460cd926895e2264cb002f3602d1f1bdde167501a879bfc306aca051. PE32+, machine 0xAA64, not x64 or ARM64EC.
- All 18 bin entries are covered by the manifest and match size/hash. All 17 other files match the pinned Qualcomm archive byte for byte, including DSP libraries, catalog and INF. DSP libraries are Qualcomm DSP ELF objects, not Windows PE images.
- Source revision and patched benchmark hash match the local source/snapshot records. The executable contains the capacity variable, occupancy-log marker, custom metadata and pinned commit strings. It is not an older release executable.
- A standard-library PE parser inspected normal/delay import tables because this Ubuntu objdump cannot read ARM64 PE. All imports from packaged DLLs resolve to their named/ordinal exports. This does not prove C++ ABI, forwarded-export or dynamic-loader compatibility.
- Windows/API-set DLLs, VC runtime libraries and the OpenCL driver interface are target dependencies. They are not bundled or installed automatically. geniex_plugin.dll imports absent geniex.dll; that extra SDK bridge is outside the benchmark/CPU/OpenCL/Hexagon static closure. The source GGML loader searches ggml-prefixed backends. Retain this caveat and check native discovery; no vendor file was removed or silently repaired.
- Catalog bytes match the original; Windows trust-chain/catalog membership and HTP acceptance remain native checks. No kernel, driver, signing or security configuration was changed.

Deployment repack: artifacts/snapdragon-capacity-runtime.zip, 9,260,623 bytes, SHA-256 66fe82341eb4f9a130a6e75c33c34686396a574a356c17eea2a6c6a94ecdfca6. Its ZIP hash differs because paths/compression metadata differ; the executable and all runtime file bytes are identical to the return.

## Next session: stages A–D

Recommend **30 minutes for native validation**, with five minutes reserved for recovery. The full 7B performance session remains conditional on these checks and staged matched Q4_0 weights/Intel baseline. No cloud time has been used by this work. The owner creates and ends sessions. Do not extend, terminate or deploy autonomously before session details are supplied.

Locally staged files: code bundle, 9.26 MB candidate runtime, 428,730,208-byte pinned Qwen2.5 0.5B Q4_0 smoke model, and 11,384,553-byte official portable Python 3.14.4 ARM64 ZIP. Total binary/model payload is 449,375,384 bytes, plus the small code bundle. Python is pinned to the local orchestration version, runs without installation and is not the inference runtime. Its official URL/hash and ARM64 PE check are in [python-arm64.json](../setup/python-arm64.json). It has not been started on Snapdragon here.

From Ubuntu, after setting the current portal-provided QDC_HOST/QDC_PORT/QDC_USER/QDC_IDENTITY and tunnel, upload only:

```bash
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh upload-bundle
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh upload-runtime
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh upload-python
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh upload-model artifacts/models/qwen2.5-0.5b-instruct-q4_0.gguf
```

Stage A/B, on the device in native PowerShell, from the expanded edge-lab directory:

```powershell
$lab = 'platforms/qualcomm/snapdragon-x-elite'
& "$lab/inventory/inventory.ps1"
& "$lab/llamacpp/native-startup.ps1"
$py = (Resolve-Path artifacts/python-arm64/python.exe).Path
& $py -c "import platform,sys; print(platform.machine()); print(sys.version)"
Get-Content results/native-startup/devices.stdout.txt
Get-Content results/native-startup/devices.stderr.txt
```

The startup script verifies runtime hashes/PE types, observes catalog signature status and runs help/version/device listing with 30-second caps. Confirm custom metadata, unknown upstream build number and actual device IDs. If startup or enumeration fails, recover logs and stop; do not install or replace drivers, certificates or kernels. The original GenieX benchmark in the locally staged vendor archive is an optional diagnostic comparison only if needed; its timings are a different workload.

Stage C, run CPU first, then GPU and NPU individually with **IDs observed above**. Replace the two device-ID placeholders before running those commands:

```powershell
& $py "$lab/llamacpp/native_validate.py" --stage smoke --device CPU --output results/native-smoke/CPU
& $py "$lab/llamacpp/native_validate.py" --stage smoke --device GPU --device-id '<enumerated GPU ID>' --output results/native-smoke/GPU
& $py "$lab/llamacpp/native_validate.py" --stage smoke --device NPU --device-id '<enumerated HTP ID>' --output results/native-smoke/NPU
```

Review logs after every command. Each uses the small model, context 256, eight synthetic decode tokens and one repetition after built-in warmup. No full sweep or profiling. Check loader/ABI errors, selected backend, offloaded layers, graph/scheduler information and fallback. Task Manager in screen mirroring is corroboration, not proof of complete operator placement. A successful diagnostic is labelled controls-passed-placement-unverified until reviewed.

Stage D, after CPU smoke and placement review:

```powershell
& $py "$lab/llamacpp/native_validate.py" --stage patch --device CPU --output results/native-patch/CPU
& $py "$lab/llamacpp/native_validate.py" --stage patch --device GPU --device-id '<enumerated GPU ID>' --output results/native-patch/GPU
& $py "$lab/llamacpp/native_validate.py" --stage patch --device NPU --device-id '<enumerated HTP ID>' --output results/native-patch/NPU
```

Checks hold decode at eight tokens while varying allocated capacity 256/512 at empty history, then hold capacity 512 while changing initial occupancy from zero to 16 tokens using -d 16. CPU additionally checks a 16-token prefill-only row. The source logs occupancy after depth construction and before the timer; expected max positions are -1 and 15. Depth prefill is outside decode timing. The evidence parser and prefill/depth control were tested using the locally compiled Linux binary; this does not substitute for native checks. Each test has a 90-second cap, each stage a five-minute cap; stop on first failure and retain partial output. No unchanged failed configuration is retried.

These scripts never edit capacity_patch_verified. Keep the primary configuration false until native reports pass and placement has been reviewed. Then record each device's native patch report in validation.native_patch_reports and deliberately enable the gate. The primary runner verifies report/binary/device identity. Do not equate patch control success with full offload or validated steady-state performance.

Recover incrementally and before expiry:

```powershell
& "$lab/setup/collect.ps1" -Archive results-recovery.zip
```

```bash
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh download-results artifacts/recovered-native-validation
```

collect.ps1 also creates one downloadable results-recovery.zip outside the results tree for portal/SCP recovery. Use a fresh archive name for later checkpoints. The normal download helper verifies the per-file SHA-256 manifest. Originals stay under ignored artifacts; redact publication copies. Ask the owner to end the session after recovery and record provider-charged minutes in the usage ledger. Closing SSH does not stop billing.

## Stage E: primary experiment

Only after successful native validation and placement review, use the existing matrix: Qwen2.5 7B Q4_0 on both stacks, capacities 256/512/768/1024, 128 synthetic decode tokens, no initial prompt history, five timed repetitions after warmup, fresh process per device/capacity, batch/microbatch 256, f16 KV and flash attention on wherever supported. Do not substitute QAIRT/generation-loop timings, change quantization silently or label unsupported controls equivalent. The 7B Q4_0 shards and matching Intel run remain outstanding; historical Intel Q4_K_M results stay separate.

## Future Windows rebuilds, only if needed

Use the refreshed offline kit on Windows 11 with MSVC 14.44 ARM64 tools and a Windows SDK. Run powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\build-windows.ps1. The entry point accepts -MsvcToolset for an explicitly selected alternative; defaults to the toolset that produced the returned candidate and verifies actual compiler/linker paths and PE architecture. No model, CMake or Qualcomm SDK installation is needed. Preserve transcripts and use fresh output directories. A rebuild is needed only for a concrete source/ABI/runtime problem discovered later.
