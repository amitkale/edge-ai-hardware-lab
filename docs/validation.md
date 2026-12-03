# Local validation

Validated on the available Ubuntu x86-64 workspace without accessing Qualcomm devices:

- Six standard-library tests: finite positive reductions/sample SD, decode-only workload rejection, authoritative Intel import/comparability flags, explicit command controls, mocked process success/failure with incremental checkpoint and resume identity rejection, and bounded timeout preservation.
- Python AST syntax across retained/new scripts; JSON decoding across all candidate manifests/results/configuration.
- bash -n across acquisition/build/transfer shell helpers.
- Intel context then capacity patches applied against the exact inherited source; resulting bytes identical to its sole tracked modified file before deletion.
- New Snapdragon capacity patch applies to the exact GenieX v0.12.0 llama.cpp source; no native compilation claimed.
- Existing Intel summary regenerated into isolated output, preserving table values including sample SD.
- Candidate-only copy and code-only bundle extraction used for independent tests and dry-run; no original project, venv, external framework or cache required for processing.
- Markdown local file links checked; release candidates scanned for known credential/private-path and binary/size patterns.
- Independent Git reports no remote, commits or additional worktrees; no staging or commit performed.

The retained Intel numerical helper test could not run because NumPy is absent from the available system Python. PowerShell/pwsh is absent, so PowerShell parsing and execution are unvalidated. No system package install was attempted merely to claim validation. Intel inference/build reproduction and Windows ARM64 linking, signed runtime dependencies, SDK/driver compatibility, GPU/NPU placement, energy and telemetry were not tested. The public original model digest remains a historical blob-name value pending payload verification against external storage.

Commands:

```bash
python3 -m unittest discover -s tests -v
python3 comparisons/scripts/compare.py --output artifacts/comparison
python3 scripts/public_audit.py
python3 scripts/bundle_snapdragon.py
python3 platforms/qualcomm/snapdragon-x-elite/llamacpp/benchmark.py
bash -n platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh
```

Machine-readable final counts, size information and statuses are in validation-report.json. Review release-readiness.md before publication. No cloud minutes were used and no remote transfer was attempted.
