# Stages A/B only. No model, Python, installer, driver or security changes.
param(
    [string]$Runtime = 'artifacts/runtime',
    [string]$Output = 'results/native-startup',
    [string]$ExpectedExecutableSha256 = 'e41e66fc460cd926895e2264cb002f3602d1f1bdde167501a879bfc306aca051'
)
$ErrorActionPreference = 'Stop'
if ([System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString() -ne 'Arm64') { throw 'Native Windows ARM64 OS required' }
if (Test-Path $Output) { throw 'Choose a fresh output directory' }
New-Item -ItemType Directory $Output | Out-Null
$Output = (Resolve-Path $Output).Path
$Runtime = (Resolve-Path $Runtime).Path
$binary = Join-Path $Runtime 'bin/llama-bench.exe'
if ((Get-FileHash $binary -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedExecutableSha256) { throw 'Unexpected executable; stop before startup' }
$manifest = Get-Content -Raw (Join-Path $Runtime 'build-manifest.json') | ConvertFrom-Json
foreach ($row in $manifest.files) {
    if ($row.path -match '[\\/]' -or $row.path -eq '..') { throw 'Unsafe manifest filename' }
    $path = Join-Path $Runtime "bin/$($row.path)"
    if ((Get-FileHash $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $row.sha256) { throw "Runtime hash mismatch: $($row.path)" }
    if ((Get-Item $path).Length -ne $row.bytes) { throw 'Runtime size mismatch' }
    if ($path -match '\.(dll|exe)$') {
        $bytes = [IO.File]::ReadAllBytes($path)
        $pe = [BitConverter]::ToInt32($bytes,0x3c)
        if ([BitConverter]::ToUInt16($bytes,$pe+4) -ne 0xaa64) { throw 'Non-ARM64 Windows image' }
    }
}
$signature = Get-AuthenticodeSignature (Join-Path $Runtime 'bin/libggml-htp.cat')
$report = [ordered]@{
    utc=[DateTime]::UtcNow.ToString('o'); os_architecture=[System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString();
    shell_architecture=[System.Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture.ToString();
    executable_sha256=$ExpectedExecutableSha256; catalog_signature_status=$signature.Status.ToString();
    catalog_note='Read-only signature observation; does not establish successful HTP load or operator placement';
    tests=@(); native_startup=$false; backend_discovery_command_completed=$false; backend_ids_reviewed=$false; native_inference=$false; placement_verified=$false; capacity_patch_verified=$false
}
function Save-Report { $report | ConvertTo-Json -Depth 8 | Set-Content -Encoding UTF8 (Join-Path $Output 'startup.json') }
Save-Report
$oldPath = $env:PATH
try {
    $env:PATH = "$(Join-Path $Runtime 'bin');$oldPath"
    foreach ($test in @(@{name='help';arg='--help'},@{name='version';arg='--version'},@{name='devices';arg='--list-devices'})) {
        $stdout = Join-Path $Output "$($test.name).stdout.txt"
        $stderr = Join-Path $Output "$($test.name).stderr.txt"
        $watch = [Diagnostics.Stopwatch]::StartNew()
        $proc = Start-Process -FilePath $binary -ArgumentList $test.arg -NoNewWindow -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr
        # Retain the process handle before waiting so Windows PowerShell preserves ExitCode.
        $null = $proc.Handle
        $timedOut = -not $proc.WaitForExit(30000)
        if ($timedOut) { & taskkill /PID $proc.Id /T /F | Out-Null } else { $proc.WaitForExit() }
        $watch.Stop()
        $report.tests += @{ name=$test.name; command=@($binary,$test.arg); exit_code=$proc.ExitCode; timeout=$timedOut; wall_seconds=$watch.Elapsed.TotalSeconds }
        Save-Report
        if ($timedOut -or $proc.ExitCode -ne 0) { throw "Native $($test.name) failed; collect logs and stop" }
        if ($test.name -eq 'version') {
            $text = (Get-Content -Raw $stdout) + (Get-Content -Raw $stderr)
            if (-not $text.Contains('custom patched ARM64 build') -or -not $text.Contains($manifest.source_commit) -or -not $text.Contains('upstream build number: unavailable')) { throw 'Custom metadata missing or unexpected' }
            $report.native_startup=$true
        }
        if ($test.name -eq 'devices') { $report.backend_discovery_command_completed=$true }
        Save-Report
    }
} finally { $env:PATH=$oldPath; Save-Report }
Write-Output 'Inspect devices stdout/stderr for actual CPU/OpenCL/HTP IDs. Enumeration is not inference or full-offload proof.'
