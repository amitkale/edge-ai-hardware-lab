# Release review checklist

- [x] Copy identified; no multiple-hard-link files; external symlinks not followed.
- [x] No operation targeted original private project, Android repository, shared caches or system frameworks.
- [x] Independent root Git initialized; no inherited commits/remotes, no new commit or push.
- [x] Product/RAG/query/orchestration source, domain data/prompts/training and private results removed from copy.
- [x] All 153 Intel result files retained; measurements and historical prompt definitions preserved.
- [x] Path/hostname/UUID identity redactions documented with original-file hashes.
- [x] Upstream commits, notices and full local tracked diff preserved before vendor removal.
- [x] Two Intel patches verified against the modified dependency source; no missing tracked modifications.
- [x] Generated weights, environments, builds and vendor trees removed; patterns ignored without excluding JSON/CSV/log evidence globally.
- [x] Small release/model metadata fetched; no model weights or SDK binaries downloaded.
- [x] Common processing tests, mocked incremental runner, failure/resume/timeout cases validated.
- [x] Authoritative Intel means/SD imported and summary reproduced.
- [x] Minimal code-only Snapdragon bundle and bounded first-session plan prepared.
- [x] Candidate-file credential/artifact/path pattern scan run; no findings at final audit.
- [ ] Owner reviews candidate source and historical logs for unknown sensitive content; automated patterns are not proof of absence.
- [ ] Owner verifies original private copy/backup remains available (not exposed in this filesystem).
- [x] Owner selected Apache-2.0; complete license text added at the repository root in [LICENSE](../LICENSE).
- [x] Confirm historical Ollama payload hash: copied 4,683,073,952-byte GGUF independently hashed on 3 December 2026; SHA-256 matches the recorded `2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730` manifest digest.
- [ ] On suitable tooling, parse PowerShell and execute native ARM64 setup/smoke; neither is validated here.
- [ ] Build/integrate capacity-patched native llama-bench with exact matching signed Hexagon components; verify effective capacities and full placement.
- [ ] Review cross-revision synthetic token semantics before publishing matched comparisons.
- [ ] Collect actual Snapdragon evidence; new Q4_0 Intel baselines required for matched quantization.

No credential values were printed into reports. Known public model/runtime digests are retained. Session endpoints, private keys and model/runtime downloads stay outside tracked source. A public GitHub repository was not created. No cloud minutes were consumed.
