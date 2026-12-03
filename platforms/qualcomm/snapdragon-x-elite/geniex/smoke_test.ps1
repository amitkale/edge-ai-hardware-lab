param(
    [string]$Binary = '',
    [string]$Model = 'artifacts/models/qwen2.5-0.5b-q4_0.gguf',
    [string]$Output = 'results/smoke',
    [int]$TimeoutSeconds = 120,
    [string[]]$Devices = @('cpu','gpu','npu'),
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
if ($TimeoutSeconds -lt 1 -or $TimeoutSeconds -gt 180) { throw 'Timeout must be 1..180 seconds' }
if (-not $Binary) {
    if (Test-Path 'results/setup/benchmark-path.txt') { $Binary = (Get-Content -Raw 'results/setup/benchmark-path.txt').Trim() }
    else { $Binary = 'artifacts/geniex/bin/geniex-bench.exe' }
}
New-Item -ItemType Directory -Force $Output | Out-Null
$prompt = Join-Path $Output 'prompt.txt'
[IO.File]::WriteAllText((Join-Path (Get-Location) $prompt), 'Describe a mountain in one short sentence.', [Text.UTF8Encoding]::new($false))
$records = @()
foreach ($device in $Devices) {
    if ($device -notin @('cpu','gpu','npu')) { throw 'Explicit CPU/GPU/NPU only' }
    $dir = Join-Path $Output $device
    if (Test-Path $dir) { throw "Output already exists: $dir; select a new output directory" }
    New-Item -ItemType Directory $dir | Out-Null
    $argsList = @('--plugin','llama_cpp','--device',$device,'-m',$Model,'--prompt-file',$prompt,'--chat-template','-n','16','-c','256','-r','1','--warmup','0','--log','debug','--output-json',(Join-Path $dir 'raw.json'))
    $record = @{ device=$device; command=@($Binary)+$argsList; status='planned'; workload='neutral real-prompt smoke; NOT Intel synthetic decode'; placement_verified=$false; cpu_fallback=$null; load_s=$null; compile_s=$null; prefill_tokens_s=$null; decode_tokens_s=$null; ttft_s=$null }
    if (-not $DryRun) {
        try {
        $record.model_sha256 = (Get-FileHash -Algorithm SHA256 $Model).Hash.ToLowerInvariant()
        $record.binary_sha256 = (Get-FileHash -Algorithm SHA256 $Binary).Hash.ToLowerInvariant()
        if ($argsList -match '"') { throw 'Quote in argument unsupported; use a simple experiment path' }
        $quoted = ($argsList | ForEach-Object { '"' + $_ + '"' }) -join ' '
        $start = Get-Date
        $oldPath = $env:PATH
        $binDir = Split-Path -Parent (Resolve-Path $Binary).Path
        $runtimeRoot = Split-Path -Parent $binDir
        $env:PATH = "$binDir;$runtimeRoot/lib;$runtimeRoot/lib/llama_cpp;$oldPath"
        try {
        $proc = Start-Process -FilePath $Binary -ArgumentList $quoted -PassThru -NoNewWindow -RedirectStandardOutput (Join-Path $dir 'stdout.log') -RedirectStandardError (Join-Path $dir 'stderr.log')
        if (-not $proc.WaitForExit($TimeoutSeconds * 1000)) {
            & taskkill /PID $proc.Id /T /F | Out-Null
            $record.status = 'timeout'
        } else {
            $proc.WaitForExit()
            $record.exit_code = $proc.ExitCode
            $record.status = if ($proc.ExitCode -eq 0) { 'completed-placement-unverified' } else { 'failed' }
        }
        } finally { $env:PATH = $oldPath }
        $record.wall_seconds = ((Get-Date)-$start).TotalSeconds
        # Preserve native JSON rather than infer metrics from undocumented text formats.
        $record.native_metrics_file = Join-Path $dir 'raw.json'
        $record.placement_evidence_file = Join-Path $dir 'stderr.log'
        } catch {
            $record.status = 'failed'
            $record.error = $_.Exception.Message
        }
    }
    $records += $record
    ConvertTo-Json -InputObject $records -Depth 8 | Set-Content -Encoding UTF8 (Join-Path $Output 'smoke.json')
}
Write-Output 'Review stderr and native raw.json for actual layers/operators, CPU partitions, unsupported ops and timings. Text generation alone does not prove placement. Debug timing is diagnostic only.'
