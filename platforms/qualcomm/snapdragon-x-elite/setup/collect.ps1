param([string]$Results = 'results', [switch]$CopyToQdcLogs, [string]$Archive = '')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path $Results).Path
$manifest = @(Get-ChildItem $root -Recurse -File | Where-Object { $_.Name -ne 'sha256.json' } | ForEach-Object {
    @{ path=$_.FullName.Substring($root.Length+1).Replace('\','/'); sha256=(Get-FileHash -Algorithm SHA256 $_.FullName).Hash.ToLowerInvariant() }
})
ConvertTo-Json -InputObject $manifest -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $root 'sha256.json')
if ($Archive) {
    $archivePath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Archive)
    if ($archivePath.StartsWith($root + [IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) { throw 'Recovery archive must be outside results' }
    if (Test-Path $archivePath) { throw 'Choose a fresh recovery archive filename' }
    Compress-Archive -LiteralPath $root -DestinationPath $archivePath
}
if ($CopyToQdcLogs) {
    if (-not (Test-Path 'C:\Temp\QDC_Logs')) { throw 'QDC log directory absent; verify provisioned device mechanism and recover with SCP' }
    Copy-Item $root 'C:\Temp\QDC_Logs\edge-lab-results' -Recurse -Force
}
