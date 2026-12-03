param([string]$Results = 'results', [switch]$CopyToQdcLogs)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path $Results).Path
$manifest = @(Get-ChildItem $root -Recurse -File | Where-Object { $_.Name -ne 'sha256.json' } | ForEach-Object {
    @{ path=$_.FullName.Substring($root.Length+1).Replace('\','/'); sha256=(Get-FileHash -Algorithm SHA256 $_.FullName).Hash.ToLowerInvariant() }
})
ConvertTo-Json -InputObject $manifest -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $root 'sha256.json')
if ($CopyToQdcLogs) {
    if (-not (Test-Path 'C:\Temp\QDC_Logs')) { throw 'QDC log directory absent; verify provisioned device mechanism and recover with SCP' }
    Copy-Item $root 'C:\Temp\QDC_Logs\edge-lab-results' -Recurse -Force
}
