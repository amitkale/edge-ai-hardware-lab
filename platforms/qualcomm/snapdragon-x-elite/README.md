# Snapdragon X Elite preparation

Status: prepared on Ubuntu; Windows ARM64 and hardware execution remain unvalidated. The first session discovers OS, tool, driver, model and placement compatibility. It does not run the 7B capacity sweep. See [official-source findings](setup/dependencies.md) and [60-minute checklist](session1-checklist.md).

Use the pinned GenieX v0.12.0 native ARM64 portable benchmark with Qwen2.5 0.5B Q4_0 for CPU, Adreno and Hexagon smoke tests. The portable package avoids administrator installation and Python. Each device test has a hard timeout, records commands/hashes, retains native metrics and logs, and starts with placement unverified. Runtime failure is useful evidence; do not spend the session upgrading drivers or changing boot security.

For later matched decode measurements, use [direct llama-bench tooling](llamacpp/README.md). The 7B Q4_0 manifests and an Intel matched rerun config are prepared. The historical Q4_K_M series is preserved; it cannot be relabeled Q4_0. [QAIRT](qairt/README.md) is a separate deferred optimized path.

## Prepare on Ubuntu before starting a session

From the repository root:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/acquire_model.py qwen2.5-0.5b-q4_0
# Optional, only if staging the 429 MB smoke model locally is preferred:
python3 scripts/acquire_model.py qwen2.5-0.5b-q4_0 --download
python3 scripts/bundle_snapdragon.py
```

The code-only bundle contains Qualcomm scripts/configuration/runbook plus common statistics and workload definitions. It excludes Intel logs, dependencies, credentials and all weights. It preserves repository paths for imports. It is uploaded to the remote home and expanded under edge-lab.

After receiving actual session details, establish the portal-supplied tunnel in another terminal. Set QDC_HOST, QDC_PORT, QDC_USER and QDC_IDENTITY in your shell or a private ignored local environment file. QDC_HOST is normally localhost when using the forwarded device port, but use the portal details. Do not disable host-key verification globally.

```bash
export QDC_HOST=localhost
export QDC_PORT=YOUR_FORWARDED_SSH_PORT
export QDC_USER=YOUR_DEVICE_USER
export QDC_IDENTITY=/your/private/key
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh upload-bundle
# Optional staged smoke model; remote bootstrap will skip a matching artifact:
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh upload-model artifacts/models/qwen2.5-0.5b-instruct-q4_0.gguf
# If uploaded under its upstream filename, edit bootstrap model path or rename on device.
# After collect.ps1 on the device:
bash platforms/qualcomm/snapdragon-x-elite/setup/transfer.sh download-results artifacts/recovered-session1
```

Transfers are explicit, timed and hash-checked. No remote connection or cloud session has been attempted during preparation. Downloaded/recovered artifacts stay ignored until privacy and methodology review.
