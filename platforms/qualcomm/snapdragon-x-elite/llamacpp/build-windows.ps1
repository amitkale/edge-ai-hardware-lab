
# Entry point for the offline Windows build kit,
# using installed VS ARM64 tools. Defaults to the verified installed toolset.
param([string]$MsvcToolset = '14.44')

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

Start-Transcript -Path (Join-Path $PSScriptRoot 'build-transcript.txt') -Append | Out-Null

try {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
    if (-not (Test-Path $vswhere)) {
        throw 'Visual Studio Installer/vswhere not found'
    }

    $vs = (& $vswhere -latest -products '*' -property installationPath | Select-Object -First 1)
    if (-not $vs) {
        throw 'No Visual Studio installation detected'
    }

    # Explicitly select the installed ARM64-capable toolset.
    Import-Module "$vs\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"

    Enter-VsDevShell -VsInstallPath $vs `
        -SkipAutomaticLocation `
        -DevCmdArguments "-arch=arm64 -host_arch=amd64 -vcvars_ver=$MsvcToolset"

    # Verify the actual toolchain, not just environment variables.
    $compiler = (Get-Command cl.exe -ErrorAction Stop).Source
    $linker = (Get-Command link.exe -ErrorAction Stop).Source

    Write-Host "MSVC version: $env:VCToolsVersion"
    Write-Host "Host architecture: $env:VSCMD_ARG_HOST_ARCH"
    Write-Host "Target architecture: $env:VSCMD_ARG_TGT_ARCH"
    Write-Host "Compiler: $compiler"
    Write-Host "Linker: $linker"

    if ($env:VSCMD_ARG_TGT_ARCH -ne 'arm64') {
        throw 'ARM64 target environment was not initialized'
    }

    if ($env:VCToolsVersion -notlike "$MsvcToolset.*") {
        throw "Unexpected MSVC toolset: $env:VCToolsVersion"
    }

    if ($compiler -notmatch '\\HostX64\\arm64\\cl\.exe$') {
        throw "Incorrect ARM64 compiler: $compiler"
    }

    if ($linker -notmatch '\\HostX64\\arm64\\link\.exe$') {
        throw "Incorrect ARM64 linker: $linker"
    }

    # Build patched benchmark using release DLLs.
    & (Join-Path $PSScriptRoot 'build_with_release.ps1') `
        -Source (Join-Path $PSScriptRoot 'source') `
        -Archive (Join-Path $PSScriptRoot 'geniex-bench-windows-arm64-v0.12.0.zip') `
        -Output (Join-Path $PSScriptRoot 'candidate')

    # Verify executable architecture.
    $exe = Join-Path $PSScriptRoot 'candidate/bin/llama-bench.exe'

    $headers = & dumpbin /headers $exe

    if ($LASTEXITCODE -ne 0) {
        throw 'PE header inspection failed'
    }

    $headers | Select-String 'machine' | Out-Host

    if (-not ($headers | Select-String 'AA64 machine \(ARM64\)')) {
        throw 'Benchmark executable is not ARM64'
    }

    Compress-Archive `
        -Path (Join-Path $PSScriptRoot 'candidate/bin'),(Join-Path $PSScriptRoot 'candidate/build-manifest.json'),(Join-Path $PSScriptRoot 'candidate/provenance') `
        -DestinationPath (Join-Path $PSScriptRoot 'candidate-for-ubuntu.zip')

    Write-Output 'Copy candidate-for-ubuntu.zip and build-transcript.txt back to Ubuntu. Native Snapdragon validation is still required.'

} finally {
    Stop-Transcript | Out-Null
}
