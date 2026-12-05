# Snapdragon X Elite experiments

Status: the matched Qwen2.5 7B Q4_0 CPU/NPU capacity sweep completed on 5 December 2026. All eight Snapdragon cases and all twelve matched Intel baseline cases passed. Snapdragon GPU remains N/A because scheduler logs identify measured token-embedding lookup on the host CPU.

See [current results and interpretation](experiment1-readiness.md), [machine-readable results](setup/primary-results-2026-12-05.json), and the [reviewed matched comparison](../../../comparisons/results/matched-q4_0-2026-12-05/comparison.md). Raw/reviewed detailed evidence remains ignored locally pending publication review. Reviewed summaries are prepared for repository publication.

The unchanged ARM64 candidate works with explicit strict JSONL output; its array JSON footer and CLI device listing remain incomplete. Both pinned 7B shards and portable ARM64 Python were staged and verified. Native controls, full-model validation and the primary runner passed; see [native validation evidence](setup/native-validation-2026-12-05.json). The preparation/runbooks below remain references for future reviewed sessions.

Use [direct llama-bench tooling](llamacpp/README.md) with pinned release libraries. The historical Intel Q4_K_M file is verified, but Qualcomm documents potential CPU fallback for that quantization. Prepare a separate Q4_0 series on both Intel and Snapdragon; do not relabel or replace historical evidence. [QAIRT](qairt/README.md) remains a separate non-equivalent path if its graph/workload constraints differ.

## Prepare locally before a session

```bash
python3 -m unittest discover -s tests -v
python3 scripts/acquire_model.py qwen2.5-7b-q4_0
python3 scripts/bundle_snapdragon.py
```

Acquisition is a dry-run unless --download is supplied. Prefer existing verified copies of both model shards. No weights or SDK binaries belong in Git.

Prepare the patched source with llamacpp/prepare_source.py, then resolve the Windows build using the candidate recipe in llamacpp/build_with_release.ps1. The returned build linked successfully on Windows after the documented compiler/metadata fixes; it has passed bounded small-model native controls; this does not establish full-model placement or primary-grid readiness. No rebuild is required now. Package only its benchmark and the unchanged release llama_cpp components with llamacpp/package_candidate.py. The full vendor archive is staged locally for this work; its QAIRT files are not required for transfer.

Use setup/transfer.sh upload-bundle, upload-runtime and upload-model only after the owner supplies current session SSH/tunnel details. Preserve host-key verification. The minimal code bundle retains repository paths and shared statistics/workload files; it excludes models, environments, Intel logs, private configuration and vendor source/build trees. Results are recovered incrementally with collect.ps1 and download-results and kept in ignored artifacts until publication review.

Source review, artifact hashes, Linux control smoke and remaining native-build limitations are recorded in [preparation evidence](setup/experiment1-preparation.json). The [usage ledger](setup/cloud-usage.json) records the owner-created 5 December session; charged minutes remain pending owner confirmation.
