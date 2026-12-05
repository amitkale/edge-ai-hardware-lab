#!/usr/bin/env bash
# No connections occur without an explicit operation and user-provided session values.
set -euo pipefail
operation=${1:?Use upload-bundle, upload-runtime, upload-python, upload-model, download-results, or check-model}
: "${QDC_HOST:?Set QDC_HOST from the current Connect dialog/tunnel}"
: "${QDC_PORT:?Set QDC_PORT}"
: "${QDC_USER:?Set QDC_USER}"
: "${QDC_IDENTITY:?Set QDC_IDENTITY to a local key path}"
[[ $QDC_PORT =~ ^[0-9]+$ && $QDC_HOST =~ ^[a-zA-Z0-9.:-]+$ && $QDC_USER =~ ^[a-zA-Z0-9._-]+$ ]] || { echo 'Invalid host/user/port' >&2; exit 2; }
ssh_args=(-p "$QDC_PORT" -i "$QDC_IDENTITY" -o ConnectTimeout=15 -o BatchMode=yes)
scp_args=(-P "$QDC_PORT" -i "$QDC_IDENTITY" -o ConnectTimeout=15 -o BatchMode=yes)
# Host-key verification is preserved. Use the portal's fingerprint/troubleshooting guide.
remote="$QDC_USER@$QDC_HOST"
start=$SECONDS
case $operation in
 upload-python)
    file=${2:-artifacts/downloads/python-3.14.4-embed-arm64.zip}
    hash=$(sha256sum "$file"); hash=${hash%% *}
    [[ $hash == 55bc0d232f16a8450e6c37c774e4cf397f5212d5e4603e5b92bd1fe85451eead ]] || { echo 'Portable Python hash mismatch' >&2; exit 2; }
    scp "${scp_args[@]}" "$file" "$remote:python-arm64.zip"
    ssh "${ssh_args[@]}" "$remote" "powershell -NoProfile -Command \"if ((Get-FileHash -Algorithm SHA256 python-arm64.zip).Hash.ToLower() -ne '$hash') { throw 'Python hash mismatch' }; Expand-Archive python-arm64.zip -DestinationPath edge-lab/artifacts/python-arm64 -Force\""
    ;;
 upload-runtime)
    file=${2:-artifacts/snapdragon-capacity-runtime.zip}
    scp "${scp_args[@]}" "$file" "$remote:snapdragon-capacity-runtime.zip"
    hash=$(sha256sum "$file"); hash=${hash%% *}
    ssh "${ssh_args[@]}" "$remote" "powershell -NoProfile -Command \"if ((Get-FileHash -Algorithm SHA256 snapdragon-capacity-runtime.zip).Hash.ToLower() -ne '$hash') { throw 'Runtime hash mismatch' }; Expand-Archive snapdragon-capacity-runtime.zip -DestinationPath edge-lab/artifacts/runtime -Force\""
    ;;
 upload-bundle)
    file=${2:-artifacts/snapdragon-session1.zip}
    scp "${scp_args[@]}" "$file" "$remote:snapdragon-session1.zip"
    hash=$(sha256sum "$file"); hash=${hash%% *}
    ssh "${ssh_args[@]}" "$remote" "powershell -NoProfile -Command \"if ((Get-FileHash -Algorithm SHA256 snapdragon-session1.zip).Hash.ToLower() -ne '$hash') { throw 'Bundle hash mismatch' }; Expand-Archive snapdragon-session1.zip -DestinationPath edge-lab -Force\""
    ;;
 upload-model)
    file=${2:?Supply one selected model path}; name=$(basename "$file")
    [[ $name =~ ^[a-zA-Z0-9._-]+$ ]] || { echo 'Use a simple model filename' >&2; exit 2; }
    ssh "${ssh_args[@]}" "$remote" "powershell -NoProfile -Command \"New-Item -ItemType Directory -Force edge-lab/artifacts/models | Out-Null\""
    scp "${scp_args[@]}" "$file" "$remote:edge-lab/artifacts/models/$name"
    hash=$(sha256sum "$file"); hash=${hash%% *}
    ssh "${ssh_args[@]}" "$remote" "powershell -NoProfile -Command \"if ((Get-FileHash -Algorithm SHA256 edge-lab/artifacts/models/$name).Hash.ToLower() -ne '$hash') { throw 'Model hash mismatch' }\""
    ;;
 check-model)
    name=${2:?Supply remote model filename}; [[ $name =~ ^[a-zA-Z0-9._-]+$ ]] || exit 2
    ssh "${ssh_args[@]}" "$remote" "powershell -NoProfile -Command \"Get-FileHash -Algorithm SHA256 edge-lab/artifacts/models/$name\""
    ;;
 download-results)
    destination=${2:-artifacts/recovered}; mkdir -p "$destination"
    scp "${scp_args[@]}" -r "$remote:edge-lab/results" "$destination/"
    # Validate per-file manifest prepared by collect.ps1.
    python3 - "$destination/results" <<'PY'
import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]); manifest=root/'sha256.json'
for item in json.loads(manifest.read_text(encoding='utf-8-sig')):
 p=root/Path(item['path'].replace('\\','/'))
 if not p.resolve().is_relative_to(root.resolve()):raise SystemExit('Unsafe manifest path')
 with p.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
 if actual!=item['sha256'].lower():raise SystemExit('Integrity mismatch: '+item['path'])
print('Recovered result hashes verified')
PY
    ;;
 *) echo 'Unknown operation' >&2; exit 2 ;;
esac
mkdir -p artifacts
printf '%s %s %ss\n' "$(date -u +%FT%TZ)" "$operation" "$((SECONDS-start))" >> artifacts/transfer-timings.log
