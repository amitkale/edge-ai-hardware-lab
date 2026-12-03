param(
    [string]$Config = (Join-Path $PSScriptRoot 'bootstrap-config.json'),
    [ValidateSet('validate','runtime','model','all')][string]$Stage = 'validate',
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$c = Get-Content -Raw $Config | ConvertFrom-Json
foreach ($a in @($c.runtime,$c.model)) {
    if ($a.sha256 -notmatch '^[a-fA-F0-9]{64}$' -or $a.url -notmatch '^https://') { throw 'Invalid pinned URL/hash' }
}
if ($DryRun -or $Stage -eq 'validate') { $c | ConvertTo-Json -Depth 8; return }
if ([Environment]::OSVersion.Platform -ne 'Win32NT') { throw 'Windows is required' }
if ([System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString() -ne 'Arm64') { throw 'Expected native ARM64 OS; stop and inspect inventory' }
New-Item -ItemType Directory -Force 'results/setup' | Out-Null
$os = Get-CimInstance Win32_OperatingSystem
$drive = Get-PSDrive -Name ([IO.Path]::GetPathRoot((Get-Location).Path).TrimEnd(':\'))
if ($drive.Free -lt ([long]$c.minimum_free_bytes)) { throw 'Insufficient disk headroom' }
if (($os.FreePhysicalMemory * 1024) -lt ([long]$c.minimum_available_memory_bytes)) { throw 'Insufficient available RAM' }
@{ native_os=[System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString(); native_process=[System.Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture.ToString(); vc_runtime_present=(Test-Path (Join-Path $env:WINDIR 'System32/vcruntime140.dll')); note='VC runtime presence is discovery, not proof of all imports. Preserve bounded smoke loader errors; do not install system dependencies automatically.' } | ConvertTo-Json | Set-Content -Encoding UTF8 'results/setup/dependencies.json'
foreach ($kind in @('runtime','model')) {
    if ($Stage -ne 'all' -and $Stage -ne $kind) { continue }
    $a = $c.$kind; $start = Get-Date
    New-Item -ItemType Directory -Force (Split-Path -Parent $a.path) | Out-Null
    if (Test-Path $a.path) {
        if ((Get-FileHash -Algorithm SHA256 $a.path).Hash.ToLowerInvariant() -ne $a.sha256) { throw "Existing $kind hash mismatch; refusing overwrite" }
    } else {
        $partial = "$($a.path).partial"
        Invoke-WebRequest -Uri $a.url -OutFile $partial -TimeoutSec 240
        if ((Get-FileHash -Algorithm SHA256 $partial).Hash.ToLowerInvariant() -ne $a.sha256) { throw "Downloaded $kind hash mismatch" }
        Move-Item $partial $a.path
    }
    if ($kind -eq 'runtime') {
        $marker = Join-Path $a.extract_to '.verified-archive-sha256'
        if (-not (Test-Path $marker)) {
            Expand-Archive -LiteralPath $a.path -DestinationPath $a.extract_to -Force
            $a.sha256 | Set-Content $marker
        } elseif ((Get-Content -Raw $marker).Trim() -ne $a.sha256) { throw 'Runtime extraction belongs to another archive' }
        # Check actual PE machine type before any inference executable is run.
        $exe = @(Get-ChildItem $a.extract_to -Filter geniex-bench.exe -Recurse)
        if ($exe.Count -ne 1) { throw 'Expected exactly one geniex-bench.exe' }
        $bytes = [IO.File]::ReadAllBytes($exe[0].FullName)
        $pe = [BitConverter]::ToInt32($bytes,0x3c)
        if ([BitConverter]::ToUInt16($bytes,($pe+4)) -ne 0xaa64) { throw 'Runtime is not native ARM64' }
        $exe[0].FullName | Set-Content 'results/setup/benchmark-path.txt'
    }
    @{ stage=$kind; command="Verified HTTPS acquisition / SHA256 / extract: $($a.url)"; seconds=((Get-Date)-$start).TotalSeconds; utc=[DateTime]::UtcNow.ToString('o') } | ConvertTo-Json -Compress | Add-Content 'results/setup/timings.jsonl'
}
Write-Output 'No SDK/driver installers, reboots, administrator operations or persistent PATH changes performed. Discover DLL dependencies with a bounded smoke run.'
