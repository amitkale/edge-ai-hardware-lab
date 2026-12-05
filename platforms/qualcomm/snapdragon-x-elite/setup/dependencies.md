# Qualcomm compatibility research — checked 2026-12-03

Confirmed from official documentation/source; no Snapdragon execution has been performed.

| Path | CPU | Adreno | Hexagon | Decision |
|---|---|---|---|---|
| GenieX llama_cpp | Supported API | Supported API | Supported API, best documented with Q4_0 | First-session native prebuilt smoke |
| Direct llama.cpp | ARM64 CPU | OpenCL GPU backend | Experimental Hexagon HTP backend | Preferred matched synthetic decode controls |
| Genie SDK / QAIRT through GenieX qairt | Not the selected LLM bundle path | Not the selected LLM bundle path | Target-compiled bundle | Separate optimized study after compatibility discovery |

GenieX [v0.12.0](https://github.com/qualcomm/GenieX/releases/tag/v0.12.0) ships Microsoft-signed HTP components against llama.cpp 93cf736a8d1d46aa922e27eb64aa712bcd5ebc30, and notes QAIRT 2.51. Its benchmark ARM64 ZIP is about 95.8 MB; size/hash/official URL are pinned in bootstrap-config.json. A standalone benchmark avoids Python installation and its architecture/dependency ambiguity. CLI and Python bindings also exist; they add no first-session requirement. No administrator-dependent installer is assumed.

The [official CLI reference](https://github.com/qualcomm/GenieX/blob/v0.12.0/docs/en/run/cli/reference.mdx) exposes CPU/GPU/NPU selection. The qairt model path is NPU-only and may ignore CPU/GPU requests with warnings. [GenieX platforms](https://github.com/qualcomm/GenieX/blob/v0.12.0/docs/en/get-started/platforms.mdx) distinguishes the GGUF backend from chipset-specific compiled bundles. These are API capabilities, not proof that Qwen's exact configuration executes on the provisioned device.

[Supported precision documentation](https://github.com/qualcomm/GenieX/blob/main/docs/en/models/supported.mdx) recommends Q4_0 for Hexagon; K-quants are documented primarily for CPU/GPU. [Runtime notes](https://github.com/qualcomm/GenieX/blob/main/notes/run.md) specifically warn that Q4_K_M can fall back to CPU. Therefore the Intel historical Q4_K_M run can be attempted diagnostically, but Q4_0 is the planned matched CPU/GPU/NPU quantization. It is not correct to claim Q4_K_M can never load or that Q4_0 guarantees complete NPU placement. Confirm each layer/operator path in logs.

The pinned [GenieX benchmark parser](https://github.com/qualcomm/GenieX/blob/v0.12.0/sdk/benchmark/options.c) accepts explicit device, model, repetitions, prompt length/file, generated tokens, context, threads, layer count, warmup, logs and JSON output. It does not expose the full matched batch/microbatch/KV precision/flash-attention control set. Its [run loop](https://github.com/qualcomm/GenieX/blob/v0.12.0/sdk/benchmark/run.c) invokes generation/sampling after prompt input, with random-ID prefill or text input. This is not the Intel test_gen loop. Its timings must remain separate, even if token counts are similar. Context support alone does not establish an equivalent experiment.

Direct llama-bench in the pinned Snapdragon source sets context from prompt+generation+depth; the prepared patch adds the same capacity environment variable as Intel, with a bound check. Its test_gen retains synthetic random-ID decode rather than prompt generation; exact cross-revision equivalence must be reviewed before publication. Patch application was validated locally, but native build/linking and signed HTP integration are still pending. Use the existing official signed runtime for first-session discovery. Do not enable test-signing, change Secure Boot, install drivers or reboot to rescue a first-session test.

[Upstream Snapdragon guidance](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/snapdragon/README.md) documents CPU/OpenCL/HTP device selection and layer offload. HTP is controlled through accelerator-style layer options. Large 7B weights can encounter per-session address-space/buffer mapping overhead; record dynamic mapping and any multiple-session configuration as another variable. Device IDs must come from the actual binary, not an assumed model name. FP16 KV and flash attention are requested controls requiring validation on the exact backend.

The [Windows build guide](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/snapdragon/windows.md) describes OpenCL SDK 2.3.2, Hexagon SDK 6.7.0.0 and native CMake presets. Generic source builds may require signed HTP catalogs and privileged test-signing procedures. These instructions are not blindly automated here. A patched llama-bench executable can potentially link the matching release libraries without rebuilding HTP kernels, but that integration must be validated; do not mix arbitrary DLL revisions. ARM64 PE checking in bootstrap rejects an x64 executable even if Windows can emulate it.

[QAIRT overview](https://docs.qualcomm.com/bundle/publicresource/topics/80-63442-10/general_overview.html) describes separate conversion/compilation and inference workflows. [Windows runtime support](https://docs.qualcomm.com/nav/home/QNN_general_overview.html?product=924033590759186372) includes SC8380XP/V73 native ARM64 and ARM64X. Genie extends QNN for generative applications. Existing runtime APIs do not imply a compatible precompiled Qwen2.5 text-only 7B W4A16 bundle. The visible [AI Hub Qwen2.5-VL page](https://aihub.qualcomm.com/compute/models/qwen2_5_vl_7b_instruct) is a different multimodal architecture and has conflicting availability text; it is not a replacement. No compatible text-only bundle was confirmed. Revisit exact target/runtime/graph constraints outside the first discovery session.

QAIRT and bundled SDK/driver components have their own distribution terms; no installer, firmware or runtime binary is included in tracked source. Source licenses and model licenses do not grant blanket redistribution rights.

## Device Cloud operations

The [Compute Session guide](https://qdc.qualcomm.com/support/user-guide/interactive-sessions/interact-with-devices/compute-session) uses a portal-provided SSH tunnel followed by device SSH/RDP. Keep the tunnel alive; use the session's actual endpoints/ports and verify host fingerprints. The transfer helper preserves SSH host verification and never embeds credentials. Screen mirroring/Task Manager can corroborate activity and help installer diagnostics but does not establish operator placement.

The [QDC FAQ](https://qdc.qualcomm.com/support/faq) confirms SCP for compute-device transfers, device cleanup, optional preservation requests and custom logs at C:\Temp\QDC_Logs for compute interactive sessions/jobs. Treat persistence as absent. Confirm outbound internet access and image restrictions on the actual device; public docs do not guarantee arbitrary download endpoints, installed tools or administrator rights. Automated jobs exist but are outside this interactive first-session plan.

For a future [PowerShell automated job](https://qdc.qualcomm.com/support/user-guide/powershell-test-package), QDC extracts the package to C:\Temp\TestContent and uses C:\Temp\QDCTestDone.txt for completion. Do not create that marker as a substitute for ending an interactive session. Export results with SCP and the optional QDC log copy, then explicitly terminate the session in the portal and verify completion. A local timeout only stops a process, not cloud billing.


## Experiment 1 update — 3 December 2026

The earlier discovery-only session plan is superseded by [the experiment runbook](../session1-checklist.md). The exact pinned runtime archive was downloaded locally and independently hashed. Its llama_cpp DLLs have ARM64 PE machine type; the package contains no llama-bench executable or its import libraries. Its signed catalog has not been cryptographically validated on Windows here. Component hashes and source/control checks are recorded in [experiment1-preparation.json](experiment1-preparation.json).

The two source revisions have identical test_gen function text. Both clear KV memory before each timed repetition, but std::rand token sequences can differ across OS C runtimes. The lab patch emits initial-position evidence before the timer. Compiling it and running two short capacity checks on Ubuntu passed; native ARM64 linking/loading/placement remains unvalidated.

The Windows guide assumes native Windows build prerequisites; Linux/Android Docker targets are not proof of a supported Windows cross-build. The new release-DLL build recipe is a candidate for an off-cloud Windows MSVC environment, not a validated portable executable. Resolve this gate before paid cloud use. No driver/system-security changes are part of the experiment.


## Returned Windows candidate — 3 December 2026

The final returned build successfully linked with MSVC 14.44.35207 for ARM64 after fixing default x64 compiler selection and supplying missing custom build metadata. Offline checks passed: AA64 executable, all 18 manifest entries and 17 unchanged vendor files, matching patched source hash and resolved packaged imports. The generated metadata source hash was independently reconstructed. The original returns remain private and unchanged. Canonical future-build provenance was strengthened separately; the returned executable was not rebuilt. See [verified facts and remaining gaps](windows-return-verification.json) and [native validation commands](../llamacpp/WINDOWS-BUILD.md).

A portable official ARM64 Python package and pinned 0.5B Q4_0 smoke model are staged locally. This supersedes the earlier missing-build gate for a bounded native validation session, not for the full 7B experiment. No native startup, inference, placement or capacity-patch success is claimed.
