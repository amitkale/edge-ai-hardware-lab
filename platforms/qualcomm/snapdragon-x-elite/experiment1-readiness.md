# Experiment 1: completed primary run, 5 December 2026

**Status: the matched Qwen2.5 7B Q4_0 CPU/NPU capacity sweep completed successfully on Snapdragon.** All eight cases passed. The matched Intel Q4_0 baseline also completed: twelve CPU/GPU/NPU cases. Both model shards were hash-verified locally and remotely. No further device work is required for this run.

See the [machine-readable primary results](setup/primary-results-2026-12-05.json), [native validation record](setup/native-validation-2026-12-05.json), and the [reviewed comparison report](../../../comparisons/results/matched-q4_0-2026-12-05/comparison.md). Detailed raw/reviewed files remain under ignored artifacts pending publication review; reviewed summaries are prepared for repository publication.

|Stack|Capacity 256, tokens/s|Capacity 1024, tokens/s|Observed change|
|---|---:|---:|---:|
|Snapdragon CPU|17.076|11.006|-35.55%|
|Snapdragon NPU|10.838|10.816|-0.21%|
|Intel CPU|8.211|8.099|-1.36%|
|Intel NPU|6.618|2.860|-56.79%|

Snapdragon GPU is **N/A** under the no-CPU-fallback rule. Full-model scheduler detail identifies a computed token-embedding `GET_ROWS` node on the host CPU before the OpenCL partition. A successful JSON record and 29/29 offloaded layers did not establish complete offload. NPU diagnostics show one HTP0 partition; every measured NPU case has HTP KV storage, one graph partition and matching controls. This establishes the GGML backend assignment, not which arithmetic unit is used inside Hexagon.

## Measurement and interpretation

Each case uses a fresh process, capacities 256/512/768/1024, 128 synthetic decode tokens, five timed repetitions after built-in warmup, batch/microbatch 256, f16 KV and flash attention on. Snapdragon logs confirm empty history before every timed repetition. Intel retains its previously reviewed KV-clear implementation and exact revalidated build. Both platforms use the same pinned Q4_0 shards. Intel uses 14 host threads; Snapdragon uses 12 for CPU and four for NPU.

The observed Snapdragon NPU series is nearly flat; the Intel NPU series declines substantially. Snapdragon CPU also declines in the ordered run. These are observations about complete stacks. The single fixed-order sweep does not isolate allocation effects from clocks, thermals or order, and five within-process samples do not establish between-session uncertainty. Do not attribute these differences to hardware alone. Historical Q4_K_M results remain separate and unchanged.

## Tooling and recovery

The unchanged returned ARM64 benchmark passes native startup, small-model patch checks and full-model controls. Windows PowerShell required retaining the process handle before waiting to preserve ExitCode. Array JSON output loses its final bracket; explicit JSONL parses strictly and passes both native validation and primary-runner integration. Truncated records are rejected, never repaired. CLI device-list stdout remains incomplete; a read-only C API query recovered CPU, GPUOpenCL and HTP0.

The primary run used a private reviewed CPU/NPU config, a 20-minute sweep cap and five-minute per-case caps. The reusable tracked template deliberately retains its false execution gate, so a future device/session must be reviewed again. GPU is explicitly excluded in the primary config and comparison report. The final recovery archive contains 88 hash-verified files, including original failures and diagnostics. A separate CPU-block checkpoint was also recovered and SHA-256 verified.

The owner reports a free 120-minute session. Portal termination and provider minute/allocation reconciliation remain owner-controlled; SSH closing does not end the session. See the [usage ledger](setup/cloud-usage.json). No driver, certificate, security setting or kernel was installed or changed.

## Historical preparation notes

The following sections preserve the 3 December preparation state. Their unverified/native-session and missing-model statements describe that earlier state; the completed-run status above supersedes them.

## Recovered Intel controls

The original reference source is `52f6e0247a5a7b0aecaa8e70ac128f6942899c4c`. The exact 4,683,073,952-byte Qwen2.5 7B Instruct Q4_K_M GGUF has verified SHA-256 `2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730`. The [original machine-readable aggregate](../../intel/core-ultra-5-245k/openvino/results/qwen-context-comparison/results.json) and [December revalidation](../../intel/core-ultra-5-245k/openvino/results/qwen-context-revalidation-2026-12-03/revalidation.md) are separate reference datasets; neither is Q4_0.

Original command controls: `-p 0 -n 128 -r 5 -b 256 -ub 256 -t 14 -ngl 99 -ctk f16 -ctv f16 -fa on -o json --offline -v`. Explicit OpenVINO device selection; stateful execution and fallback disabled, four NPU compilation threads, no persistent model cache requested. `AI_HARNESS_CONTEXT_CAPACITY` selects 256/512/768/1024. Warmup is one decode token; the KV memory is cleared before every measured repetition. Timings exclude load/compilation and warmup. A new process is used per device/capacity.

Snapdragon source is pinned to `93cf736a8d1d46aa922e27eb64aa712bcd5ebc30`, matching the GenieX v0.12.0 release. Its `test_gen` function is byte-identical to the Intel revision. The [capacity patch](llamacpp/context-capacity.patch) holds allocation independent of occupancy and logs sequence-0 position immediately before timing. The shared runner requires position -1 for each repetition, correct effective capacity, batch sizes, KV types, attention flag and thread count. Linux x86_64 compilation and 1-token/two-repetition control smoke at capacities 256 and 1024 passed. These are source validation, not Snapdragon benchmark results. Detailed hashes are in [preparation evidence](setup/experiment1-preparation.json).

Identical source does not imply identical random token IDs: `std::rand` can differ between Windows and Linux C runtimes. The experiment matches synthetic work and occupancy shape, not text output. OpenVINO stateless subgraph execution and direct llama.cpp KV-cache resets are different runtime implementations.

## Runtime decision

|Path|Decision for this experiment|
|---|---|
|Patched native ARM64 llama-bench|Preferred common GGUF/synthetic path; ARM64 linking verified; native CPU/OpenCL/HTP validation required|
|GenieX v0.12.0 portable package|Downloaded locally and archive hash verified; its llama_cpp DLLs are ARM64. Package contains signed-catalog HTP components but no llama-bench executable. Windows signature-chain/membership and target loader are still unverified|
|GenieX geniex-bench|Compatibility fallback only; generation loop and exposed controls differ from Intel. Cannot supply equivalent grid measurements|
|QAIRT/Genie SDK compiled bundles|NPU-specific graphs; no verified matching text-only Qwen2.5 bundle with these capacity/workload controls. Do not substitute equivalent-looking timings|

The pinned [GenieX runtime notes](https://github.com/qualcomm/GenieX/blob/v0.12.0/notes/run.md) warn of CPU tensor fallback for Q4_K_M; the [model guidance](https://github.com/qualcomm/GenieX/blob/v0.12.0/docs/en/models/supported.mdx) recommends Q4_0 for Hexagon. Prefer official Qwen Q4_0 files on **both** platforms; do not requantize Q4_K_M into the alternative or mix their measurements. Official prequantized artifact hashes are pinned; exact higher-precision conversion provenance beyond the publisher is not independently reproduced here.

The pinned [Windows guide](https://github.com/ggml-org/llama.cpp/blob/93cf736a8d1d46aa922e27eb64aa712bcd5ebc30/docs/backend/snapdragon/windows.md) assumes Windows MSVC/ARM64 runtime and UCRT plus LLVM. The documented Ubuntu Docker toolchains target Linux/Android, not Windows. No supported Ubuntu-to-Windows ARM64 build has been established. Installing Linux cross-compilers alone does not resolve Windows libraries or signing.

[build_with_release.ps1](llamacpp/build_with_release.ps1) now incorporates the returned Windows fixes: explicit MSVC 14.44 HostX64/ARM64 compiler/linker selection and a generated custom build metadata implementation. The final Windows attempt linked and produced an AA64 executable. All manifest hashes and unchanged vendor components passed offline verification. Future canonical scripts improve provenance but did not produce or replace the returned executable. Loader/ABI/driver/placement and native patch behaviour remain unverified; the release-DLL approach remains experimental. [Verification record](setup/windows-return-verification.json). No further Windows rebuild is required by current findings. No administrator installation, testsigning, certificate import or reboot is planned.

## Required artifacts and transfer budget

|Artifact|Bytes|Readiness|
|---|---:|---|
|Qwen Q4_0 shard 1|3,983,228,352|Not staged locally|
|Qwen Q4_0 shard 2|448,162,496|Not staged locally|
|Release llama_cpp libraries, kernels and catalog|23,374,587 uncompressed|Pinned package downloaded and inspected locally|
|Patched ARM64 benchmark|243,712|Returned, ARM64-linked and offline-verified; not natively executed|
|Code-only transfer bundle|See generated ZIP size/hash|Prepared by scripts/bundle_snapdragon.py|
|Portable ARM64 Python 3.14.4|11,384,553|Official package staged and hash/PE checked; target startup pending|
|Qwen2.5 0.5B Q4_0 smoke model|428,730,208|Staged and hash-verified for bounded ABI/control checks only|

Model total: **4,431,390,848 bytes** (4.43 GB decimal). With necessary runtime components: approximately **4.455 GB**, plus benchmark, small code bundle and Python if needed; ZIP compression changes runtime transfer size. The full downloaded vendor archive is 95,848,002 bytes but includes unused QAIRT components. The verified runtime is packaged locally as artifacts/snapdragon-capacity-runtime.zip (9,260,623 bytes). Do not upload the entire repository, the full source tree, Q4_K_M as an additional mandatory model, or the QAIRT SDK.

Both Q4_0 hashes and official revision URLs are in [models.json](models.json). Stage existing downloaded copies if available; otherwise acquisition requires `scripts/acquire_model.py qwen2.5-7b-q4_0 --download`. A pinned 0.5B model is now staged for the required minimal native validation; no small-model performance sweep is planned. Keep both shards adjacent and load shard 1.

## Go/no-go and session recommendation

For native validation, the candidate, small model and portable Python are ready: total payload 449,375,384 bytes plus the small code bundle. Recommend a **30-minute stages A–D session**, recovering results before expiry and ending early if complete or blocked. Follow [the exact commands](llamacpp/WINDOWS-BUILD.md). For the full matched experiment, resolve native validation and stage both 7B Q4_0 shards before allocating the longer session. Run the new [Intel Q4_0 configuration](../../intel/core-ultra-5-245k/openvino/matched-q4_0-config.json) locally first, with verified hashes/build and placement; it retains Intel's measured 14-host-thread policy. Historical Q4_K_M results stay intact.

After native validation and full-grid readiness gates pass, recommend **one 90-minute primary-experiment session**, ending early when complete. This is a bounded recommendation for this experiment, not an allocation plan. Reserve ten minutes for collection; the runner's 50-minute sweep budget and five-minute per-case cap bound inference. Use the initial short validation to estimate actual sweep time before launching all cases. If transfer is too slow to preserve collection time or a loader/ABI/SDK problem needs source investigation, recover logs and ask the owner to end the session. Do not extend or terminate it automatically.

Follow the [operation sequence](session1-checklist.md). Required connection information: portal-provided tunnel command, forwarded device SSH host/port, username, local private-key path, host-key verification information, session start/expiry and screen-mirroring access. Keep endpoints and credentials out of tracked files. SSH closing does not end billing.

## Reporting and remaining uncertainty

The runner checkpoints attempts, retains failures and does not retry an unchanged failed device during the same sweep. Placement remains unverified until logs are reviewed. The comparison tool omits unverified or CPU-fallback accelerator measurements, can import a matched Intel shared-runner series, and produces absolute/normalized plots and a Snapdragon table using the shared statistics utilities. Use the original authoritative Intel aggregate only as an explicitly quantization-mismatched reference if Q4_0 is used on Snapdragon.

Unknown until native validation: loader/C++ ABI, driver accessibility and signature acceptance, full Qwen operator placement, FP16 KV and flash-attention support, model memory mapping above a single HTP session window, effective capacity rounding, native portable Python startup and transfer throughput. The optional geniex_plugin.dll imports absent geniex.dll outside the benchmark static dependency closure; this package caveat is documented rather than silently repaired. A successful text response or Task Manager graph alone does not prove full offload. Keep unsupported cells N/A, not replacement workloads. No performance or hardware-cause conclusions can be made yet.

Cloud minutes used by this work: **0**. Recorded allocation remaining: **1,000**, subject to owner confirmation of any other usage; see [usage ledger](setup/cloud-usage.json). No commit or push has been performed.
