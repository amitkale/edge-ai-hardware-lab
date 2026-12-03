param([string]$Output = 'results/inventory')
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force $Output | Out-Null
# Explicit allowlists: never serialize whole CIM objects or all environment variables.
$os = Get-CimInstance Win32_OperatingSystem
$cpu = @(Get-CimInstance Win32_Processor | Select-Object Name, Manufacturer, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed, CurrentClockSpeed)
$gpu = @(Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion, DriverDate, AdapterRAM)
$npu = @(Get-CimInstance Win32_PnPSignedDriver | Where-Object { $_.DeviceName -match 'Hexagon|Neural|Qualcomm.*NPU' } | Select-Object DeviceName, DriverVersion, DriverDate, Manufacturer)
$tools = @{}
foreach ($name in @('python','py','geniex','geniex-bench','llama-bench','cmake','cl','clang')) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    $tools[$name] = if ($cmd) { @{ available = $true; path = $cmd.Source } } else { @{ available = $false } }
}
$sdks = @()
foreach ($base in @('C:\Qualcomm','C:\Program Files\Qualcomm')) {
    if (Test-Path $base) { $sdks += @(Get-ChildItem $base -Directory | Select-Object -ExpandProperty Name) }
}
$counters = @()
try { $counters = @(Get-Counter -ListSet * -ErrorAction Stop | Where-Object { $_.CounterSetName -match 'GPU|NPU|Neural|Power|Memory' } | Select-Object -ExpandProperty CounterSetName) } catch { $counters = @('Counter discovery unavailable') }
$data = [ordered]@{
    collected_utc = [DateTime]::UtcNow.ToString('o')
    os = @{ caption=$os.Caption; version=$os.Version; build=$os.BuildNumber; architecture=$os.OSArchitecture }
    native_architecture = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
    process_architecture = [System.Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture.ToString()
    cpu = $cpu; gpu = $gpu; npu = $npu
    memory = @{ total_bytes=([long]$os.TotalVisibleMemorySize * 1024); available_bytes=([long]$os.FreePhysicalMemory * 1024) }
    disks = @(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | Select-Object DeviceID, Size, FreeSpace)
    software = $tools; sdk_directory_names = $sdks; monitoring_interfaces = $counters
    topology_limit = 'Core count and nominal clocks only; hybrid topology/per-core clocks require additional supported tooling'
    available_backends = $null
}
$data | ConvertTo-Json -Depth 8 | Set-Content -Encoding UTF8 (Join-Path $Output 'inventory.json')
@('# Device inventory', '', "OS: $($os.Caption) $($os.Version)", "CPU: $($cpu.Name -join ', ')", "GPU: $($gpu.Name -join ', ')", "NPU drivers: $($npu.DeviceName -join ', ')", '', 'Backend availability requires runtime enumeration and smoke evidence. Review local tool paths before publishing inventory.json.') | Set-Content -Encoding UTF8 (Join-Path $Output 'summary.md')
