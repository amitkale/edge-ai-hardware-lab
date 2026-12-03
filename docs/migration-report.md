# Migration and review report

## Isolation and Git

The verified effective directory is the newly copied edge-ai-hardware-lab, not the private project. Recursive lstat inspection found no regular files with link count greater than one. Symlinks were limited to environment Python/lib aliases and vendor shared-library/firmware aliases. Deletion removed only local directory entries and did not follow symlinks. Nested dependencies used their own ordinary Git directories; upstreams/commits/worktree metadata and tracked diffs were preserved before deletion.

The root .git was empty and protected by the session filesystem. After an approved sandbox escalation it was initialized independently on main. It has no commits or remotes and no inherited private Git configuration/history. Host-owned empty .agents/.codex/.aws directories were excluded rather than modified. The original private project, external caches and Android repository are not exposed here. No operation targeted them; their contents and backup status cannot be independently attested from this environment.

## Before and after

Original significant structure:

```text
root financial/RAG/query Python files, financial CSV, training DOCX
customized_system_prompt/  shared_assets/
.venv/  .venv-lora/  .venv-qwen/
models/qwen2.5-0.5b-executorch/
executorch_test.py  executorch_qwen.py  executorch_smoke.pte
experiments/
  repeat_embedding_rag.py  summarize_embedding_rag.py  results/
  lora-single-query/ (training, adapters, merged weights, GGUFs, CPU build)
  openvino/ (benchmarks, patches, diagnostics, results, two vendor repositories)
```

Revised significant structure:

```text
README.md  .gitignore
docs/ (methodology, result contract, dependency provenance, audit, migration)
common/benchmarks/  common/workloads/  common/models/  common/smoke/
platforms/intel/core-ultra-5-245k/openvino/ (source, patches, all results)
platforms/qualcomm/snapdragon-x-elite/
  setup/  inventory/  geniex/  llamacpp/  qairt/  models.json
  session1-checklist.md  results/README.md
comparisons/scripts/  comparisons/results/intel-reference/
scripts/ (acquisition, minimal bundle, audit)
tests/ (statistics, import/flags, mocked process/resume/failure/timeout)
```

No top-level experiments directory remains. Planned AMD/NVIDIA directories were not created. Empty proposed common directories are not release artifacts; only implemented functionality is retained.

## Changes and preservation

The cleanup inventory was written before deletion, based on source/data contents. Product-specific root scripts, private RAG repeats/results, prompts/assets, financial CSV, internal training notes and the domain-specific LoRA experiment were removed. Three copied environments, all copied model exports, generated binary/build trees and whole vendor sources were removed after provenance capture. The grouped original-tree inventory records byte/file counts; it intentionally excludes private source contents.

All OpenVINO source and 153 result files moved intact except documented identity redactions. Original-file SHA-256 values and redacted-file lists are retained. Redactions replace personal paths, hostname and DEVICE_UUID/LUID values; measurements, raw timing samples, workload text, timestamps, device/backend versions and placement evidence remain. A generic historical dividend-definition prompt is public compatibility evidence, not private RAG/IP; it is retained without relabeling. The executable's new default prompt is a neutral mountain description and is explicitly a new workload.

Existing scripts retain local imports and experiment names. Build helpers use configurable OPENVINO_VENV, write fresh build evidence under ignored artifacts, and refuse mismatched dependency commits. Model paths can be configured through EDGE_MODEL_PATH/EDGE_MODEL_DIR. Retained Qwen runners now reject output directories already containing results.json. Historical path strings are provenance placeholders, not operational paths.

Two generic ExecuTorch examples moved to common/smoke; compiled exports were removed, the export hash was recorded, and new output goes to ignored artifact storage. They have no pinned historical environment and require separately installed optional dependencies.

## Shared functionality

The common layer contains a versioned synthetic decode workload and statistical reductions from raw timing samples, reused by the prepared runner. It computes mean, median, sample SD, min/max and rejects missing/nonpositive samples. A schema defines null unavailable metrics and separates timing success from placement verification. Comparison reporting imports native historical results and generates Markdown/CSV/JSON with configuration warnings. Existing working Intel numerical/plotting/report scripts were kept in place to avoid risky fragmentation. No private RAG application logic was extracted. New synthetic/neutral workloads make no claim to reproduce deleted private-domain measurements.

## Dependency evidence

Intel llama.cpp is pinned at 52f6e0247a5a7b0aecaa8e70ac128f6942899c4c. Context then capacity patches reproduce its sole tracked modification exactly. The complete diff is retained. The baseline-bin untracked directory was compiled output. Linux NPU driver is pinned at ad10c532ab076ecd89473366a8e488a2944d524b; its only untracked item was a compiled intel-npu-smi, whose hash is recorded. Source licenses/notices are retained; firmware is not redistributed.

Snapdragon preparation pins GenieX v0.12.0 and its llama.cpp submodule 93cf736a8d1d46aa922e27eb64aa712bcd5ebc30, with a separately validated source capacity patch. The ARM64 portable benchmark archive and smoke model have verified official metadata hashes. Model payloads and native packages were not downloaded. See third-party-dependencies.md and the Qualcomm findings for full references and restrictions.

## Qualcomm outcome and limits

Use native GenieX llama_cpp Q4_0 for first-session CPU/Adreno/Hexagon discovery. Prefer direct patched llama-bench for later synthetic context sweeps, pending native build/runtime integration. Q4_K_M can have CPU fallback on Hexagon; Q4_0 is a planned separate matched series, not a replacement label for Intel history. Official Qwen Q4_0 7B consists of two shards with pinned revisions/hashes. Both must be verified. A text-only compatible 7B QAIRT W4A16 bundle was not confirmed; it remains a separate deferred study.

The prepared runner checks effective allocated capacity, preserves failed cases, supports fresh processes, budgets/timeouts, incremental output and identity-safe resume. Actual placement remains unverified until logs are reviewed. All unsupported telemetry is null, not invented. Portable setup avoids privileged SDK installs, driver changes and reboots. Transfers require user-supplied session settings; results are hash-checked and can also be copied to the documented compute QDC log directory. No remote access, session, commit or push occurred.

## Size, validation and publication

Original regular-file apparent bytes: 57,431,107,034 (~53.49 GiB); initial du approximately 55 GiB. Final source and workspace sizes are recorded in validation-report.json after artifact/bundle generation. Candidate source is approximately 15.9 MB, dominated by retained experimental evidence, rather than model/build artifacts.

Validation results and commands are in validation-report.json and validation.md. Native Windows/ARM64 execution, PowerShell parsing and new hardware inference are not claimed. The release-readiness checklist identifies owner review and hardware tasks. Recommend Apache-2.0 for explicit patent grants and contribution clarity; MIT is simpler and shorter. No project license was selected without owner approval. Third-party licenses remain in force.
