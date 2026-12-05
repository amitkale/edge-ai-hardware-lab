# Candidate off-cloud build: compile only the patched benchmark against the pinned
# release DLLs. Requires an ARM64-targeting MSVC developer shell on Windows.
# No Hexagon kernels are rebuilt, signed, installed or replaced.
param(
    [Parameter(Mandatory=$true)][string]$Source,
    [Parameter(Mandatory=$true)][string]$Archive,
    [string]$Output = 'artifacts/snapdragon-bench-candidate'
)
$ErrorActionPreference = 'Stop'
foreach ($tool in @('cl.exe','lib.exe','dumpbin.exe')) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { throw "Missing $tool; use an ARM64-targeting MSVC developer shell" }
}
if ($env:VSCMD_ARG_TGT_ARCH -ne 'arm64') { throw 'Select the ARM64 target developer environment' }
$compiler = (Get-Command cl.exe).Source
$linker = (Get-Command link.exe).Source
if ($compiler -notmatch '\\HostX64\\ARM64\\cl\.exe$' -or $linker -notmatch '\\HostX64\\ARM64\\link\.exe$') { throw 'Actual compiler/linker must target ARM64' }
if ((Get-FileHash $Archive -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'c1326c1d220fa7a04ca95876513146d5bef34477ab04c247dd32ef437dc7ab4c') { throw 'Release archive hash mismatch' }
$Source = (Resolve-Path $Source).Path
$snapshot = Join-Path $Source 'source-manifest.json'
if (Test-Path $snapshot) {
    $sourceManifest = Get-Content -Raw $snapshot | ConvertFrom-Json
    $revision = $sourceManifest.source_commit
    foreach ($entry in $sourceManifest.files) {
        if ($entry.path -match '(^|[\\/])\.\.([\\/]|$)' -or [IO.Path]::IsPathRooted($entry.path)) { throw 'Unsafe snapshot path' }
        $file = Join-Path $Source $entry.path
        if ((Get-FileHash $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.sha256) { throw "Source snapshot hash mismatch: $($entry.path)" }
    }
} else {
    if (-not (Get-Command git.exe -ErrorAction SilentlyContinue)) { throw 'Git required for a checkout without a source manifest' }
    $revision = (& git -C $Source rev-parse HEAD).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Unable to read source revision' }
}
if ($revision -ne '93cf736a8d1d46aa922e27eb64aa712bcd5ebc30') { throw 'Source revision mismatch' }
$benchSource = Join-Path $Source 'tools/llama-bench/llama-bench.cpp'
$code = Get-Content -Raw $benchSource
if (-not $code.Contains('AI_HARNESS_CONTEXT_CAPACITY') -or -not $code.Contains('edge-lab: repetition=')) { throw 'Apply the lab capacity/occupancy patch first' }
if (Test-Path $Output) { throw 'Choose a fresh output directory' }
New-Item -ItemType Directory $Output | Out-Null
$Output = (Resolve-Path $Output).Path
Expand-Archive $Archive -DestinationPath (Join-Path $Output 'release')
$runtime = @(Get-ChildItem (Join-Path $Output 'release') -Filter llama.dll -Recurse)
if ($runtime.Count -ne 1) { throw 'Ambiguous release runtime' }
$runtimeDir = $runtime[0].Directory.FullName
$bin = Join-Path $Output 'bin'
New-Item -ItemType Directory $bin | Out-Null
Copy-Item "$runtimeDir/*" $bin -Recurse
# The SDK archive omits import libraries. Generate them from the actual release
# exports, including decorated C++ exports used by llama-common.
$imports = @()
foreach ($name in @('llama','llama-common','ggml','ggml-base','ggml-cpu')) {
    $dll = Join-Path $bin "$name.dll"
    $exports = @(& dumpbin /nologo /exports $dll)
    if ($LASTEXITCODE -ne 0) { throw "Cannot inspect $dll" }
    $symbols = @($exports | ForEach-Object { if ($_ -match '^\s+\d+\s+[0-9A-F]+\s+[0-9A-F]+\s+(\S+)') { $Matches[1] } })
    if ($symbols.Count -eq 0) { throw "No exports in $dll" }
    $def = Join-Path $Output "$name.def"
    @("LIBRARY $name.dll",'EXPORTS') + $symbols | Set-Content -Encoding ASCII $def
    $import = Join-Path $Output "$name.lib"
    & lib /nologo /machine:arm64 "/def:$def" "/out:$import"
    if ($LASTEXITCODE -ne 0) { throw 'Import-library generation failed' }
    $imports += $import
}
# Generate build metadata for the locally compiled benchmark.
# This does not modify the release DLLs or source snapshot.

$buildInfoSource = Join-Path $Output 'build-info.cpp'

@"
#include "build-info.h"
#include <cstdio>

int llama_build_number(void) {
    // Official upstream build number is unavailable.
    return 0;
}

const char * llama_commit(void) {
    return "$revision";
}

void llama_print_build_info(const char * version, FILE * stream) {
    std::fprintf(stream,
        "version: %s\n"
        "benchmark: custom patched ARM64 build\n"
        "source commit: %s\n"
        "upstream build number: unavailable\n"
        "runtime: Qualcomm GenieX v0.12.0 release DLLs\n",
        version ? version : "unknown",
        llama_commit());
}
"@ | Set-Content -Encoding ASCII $buildInfoSource

Push-Location $Output
try {
    & cl /nologo /std:c++17 /O2 /EHsc /MD /DGGML_BACKEND_SHARED /DGGML_SHARED /DLLAMA_SHARED `
        "/I$Source/include" "/I$Source/common" "/I$Source/ggml/include" "/I$Source/tools/llama-bench" `
        "$Source/tools/llama-bench/main.cpp" `
        $benchSource $buildInfoSource $imports `
        "/Fe:$bin/llama-bench.exe" /link /MACHINE:ARM64

    if ($LASTEXITCODE -ne 0) {
        throw 'Benchmark link failed; preserve output and resolve off the cloud clock'
    }
} finally {
    Pop-Location
}
$manifest = @(Get-ChildItem $bin -File | ForEach-Object {
    @{ path=$_.Name; sha256=(Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant(); bytes=$_.Length }
})
# Future-build provenance: preserve the generated metadata implementation,
# source manifest and exact scripts, without changing the original snapshot.
$provenance = Join-Path $Output 'provenance'
New-Item -ItemType Directory $provenance | Out-Null
Copy-Item $buildInfoSource $provenance
Copy-Item $PSCommandPath (Join-Path $provenance 'build_with_release.ps1')
Copy-Item (Join-Path $PSScriptRoot 'build-windows.ps1') $provenance
if (Test-Path $snapshot) { Copy-Item $snapshot $provenance }
$bytes = [IO.File]::ReadAllBytes((Join-Path $bin 'llama-bench.exe'))
$pe = [BitConverter]::ToInt32($bytes,0x3c)
if ([BitConverter]::ToUInt16($bytes,$pe+4) -ne 0xaa64) { throw 'Result is not an ARM64 PE executable' }
@{ source_commit=$revision;
   source_sha256=(Get-FileHash $benchSource -Algorithm SHA256).Hash.ToLowerInvariant();
   build_info_sha256=(Get-FileHash $buildInfoSource -Algorithm SHA256).Hash.ToLowerInvariant();
   build_info_type='Custom benchmark metadata';
   upstream_build_number_known=$false;
   msvc_version=$env:VCToolsVersion;
   release_archive='geniex-bench-windows-arm64-v0.12.0.zip';
   release_archive_sha256=(Get-FileHash $Archive -Algorithm SHA256).Hash.ToLowerInvariant();
   compiler_target='HostX64/ARM64';
   build_info_number=0;
   build_info_number_meaning='Unavailable upstream build number; zero is a placeholder, not an official build ID';
   cross_build_completed=$true;
   native_validation_completed=$false;
   provenance_files=@(Get-ChildItem $provenance -File | ForEach-Object { @{ path=$_.Name; sha256=(Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant() } });
   validation='Candidate only: ARM64 loader, C++ ABI, capacity/occupancy controls and CPU/OpenCL/HTP placement require native target validation';
   files=$manifest } | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 (Join-Path $Output 'build-manifest.json')
Write-Output "Candidate built at $bin. Do not mark capacity_patch_verified until native validation succeeds."
