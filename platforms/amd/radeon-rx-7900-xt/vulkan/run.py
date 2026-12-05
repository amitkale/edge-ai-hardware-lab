"""Verify a pinned Vulkan build, diagnose placement, then run the matched capacity sweep."""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
SPEC = importlib.util.spec_from_file_location('shared_benchmark', ROOT/'platforms/qualcomm/snapdragon-x-elite/llamacpp/benchmark.py')
BENCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BENCH)
PCI = Path('/sys/bus/pci/devices/0000:03:00.0')
ERROR = re.compile(r'(amdgpu|03:00|pcie|aer:).*(error|timeout|timed out|reset|fault|failed|failure)|VM.*fault', re.I)


def journal():
    return subprocess.check_output(['journalctl', '-k', '-b', '--no-pager', '-o', 'short-monotonic'], text=True)


def sensors():
    values = {'monotonic': time.monotonic()}
    paths = [PCI/x for x in ('gpu_busy_percent', 'mem_info_vram_used')]
    for pattern in ('hwmon/hwmon*/temp*_input', 'hwmon/hwmon*/power*_average'):
        paths.extend(PCI.glob(pattern))
    for path in paths:
        try:
            values[str(path.relative_to(PCI))] = int(path.read_text())
        except (OSError, ValueError):
            pass
    return values


def monitored(command, env, directory, timeout):
    directory.mkdir(parents=True)
    before = journal()
    (directory/'kernel-before.log').write_text(before)
    samples = []
    reason = None
    start = time.monotonic()
    with (directory/'stdout.json').open('w') as out, (directory/'stderr.log').open('w') as err:
        child = subprocess.Popen(command, stdout=out, stderr=err, env=env, start_new_session=True)
        try:
            while child.poll() is None:
                samples.append(sensors())
                current = journal()
                if not current.startswith(before) or ERROR.search(current[len(before):]):
                    raise RuntimeError('Kernel log changed or new GPU/PCIe fault')
                if time.monotonic()-start > timeout:
                    raise RuntimeError('Process budget exceeded')
                time.sleep(0.2)
        except BaseException as exc:
            reason = str(exc)
            import signal
            os.killpg(child.pid, signal.SIGKILL)
            child.wait()
            raise
        finally:
            current = journal()
            delta = current[len(before):] if current.startswith(before) else current
            (directory/'kernel-new.log').write_text(delta)
            (directory/'monitor.json').write_text(json.dumps(dict(command=command, returncode=child.returncode,
                stop_reason=reason, wall_seconds=time.monotonic()-start, telemetry=samples), indent=2)+'\n')
    if child.returncode or not current.startswith(before) or ERROR.search(delta):
        raise RuntimeError('Process failed or GPU/PCIe fault; inspect '+str(directory))


def placement(log, device):
    splits = re.findall(r'^## SPLIT #\d+: (\S+) #', log, re.M)
    return bool(splits) and set(splits) == {device}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--binary', type=Path, required=True)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--execute', action='store_true')
    a = p.parse_args()
    os.chdir(ROOT)
    c = json.loads(Path(__file__).with_name('benchmark_config.json').read_text())
    c['binary'] = str(a.binary.resolve())
    if not a.execute:
        print(json.dumps(c, indent=2));return
    out = a.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = a.source.resolve()
    commit = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    if commit != c['runtime_commit']:
        raise ValueError('Unexpected source commit')
    diff = subprocess.check_output(['git', '-C', str(source), 'diff', 'HEAD', '--'], text=True)
    expected = (ROOT/'docs/dependency-provenance/llama.cpp.diff').read_text()
    if diff != expected:
        raise ValueError('Source diff does not match reviewed context/capacity patches')
    (out/'source.diff').write_text(diff)
    c['runtime_files'] = [dict(path=str(path), sha256=BENCH.digest(path))
        for path in sorted(a.binary.resolve().parent.glob('*.so*')) if path.is_file()]
    listing = subprocess.check_output([c['binary'], '--list-devices'], text=True, stderr=subprocess.STDOUT)
    (out/'devices.txt').write_text(listing)
    for name, command in [
        ('vulkan-summary', ['vulkaninfo', '--summary']),
        ('linked-libraries', ['ldd', c['binary']]),
        ('packages', ['dpkg-query', '-W', 'mesa-vulkan-drivers', 'libvulkan1', 'glslc', 'spirv-headers']),
    ]:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        (out/(name+'.txt')).write_text(result.stdout+result.stderr)
        if result.returncode:
            raise ValueError('Environment inventory failed: '+name)
    cache = a.binary.resolve().parents[1]/'CMakeCache.txt'
    if cache.exists():
        (out/'build-options.txt').write_text('\n'.join(line for line in cache.read_text().splitlines()
            if line.startswith(('GGML_VULKAN', 'GGML_OPENVINO', 'CMAKE_BUILD_TYPE:', 'CMAKE_CXX_COMPILER:', 'CMAKE_HOME_DIRECTORY:')))+'\n')
    driver = Path('/usr/lib/x86_64-linux-gnu/libvulkan_radeon.so')
    (out/'driver.json').write_text(json.dumps(dict(path=str(driver), sha256=BENCH.digest(driver)), indent=2)+'\n')
    matches = re.findall(r'^\s*(Vulkan\d+):.*AMD Radeon RX 7900 XT', listing, re.M)
    if len(matches) != 1:
        raise ValueError('Radeon not uniquely identified')
    device = matches[0]
    c['device_ids']['GPU'] = device
    c['extra_args'] = ['-ot', 'token_embd.weight='+device]
    for item in [dict(path=c['model'], sha256=c['model_sha256']), *c['additional_model_files']]:
        if BENCH.digest(item['path']) != item['sha256']:
            raise ValueError('Model shard hash mismatch')
    env = {k:v for k,v in os.environ.items() if not k.startswith(('GGML_', 'AI_HARNESS_'))}
    provenance = dict(utc=datetime.now(timezone.utc).isoformat(), commit=commit,
        source_file_sha256=BENCH.digest(source/'tools/llama-bench/llama-bench.cpp'),
        source_diff_sha256=BENCH.digest(out/'source.diff'), binary_sha256=BENCH.digest(c['binary']),
        kernel=os.uname().release, cmdline=Path('/proc/cmdline').read_text(),
        runtime_files=c['runtime_files'])
    for name in ('vendor', 'device', 'current_link_speed', 'current_link_width', 'mem_info_vram_total', 'power/runtime_status'):
        provenance[name] = (PCI/name).read_text().strip()
    provenance['amdgpu_runpm'] = Path('/sys/module/amdgpu/parameters/runpm').read_text().strip()
    (out/'provenance.json').write_text(json.dumps(provenance, indent=2)+'\n')
    for capacity in c['capacities']:
        diagnostic = dict(c, repetitions=1)
        cmd = BENCH.command(diagnostic, 'GPU', capacity)
        directory = out/f'placement-{capacity}'
        monitored(cmd, env | {'AI_HARNESS_CONTEXT_CAPACITY':str(capacity), 'GGML_SCHED_DEBUG':'2'}, directory, c['case_timeout_s'])
        if not placement((directory/'stderr.log').read_text(), device):
            raise ValueError('CPU or other device graph split found')
    config = out/'config.local.json'
    config.write_text(json.dumps(c, indent=2)+'\n')
    monitored([sys.executable, str(ROOT/'platforms/qualcomm/snapdragon-x-elite/llamacpp/benchmark.py'),
        '--config', str(config), '--output', str(out/'capacity'), '--execute'], env, out/'sweep', c['sweep_budget_s'])
    review_results(out, device)


def review_results(out, device):
    data = json.loads((out/'capacity/results.json').read_text())
    for case in data['cases']:
        diagnostic = out/f"placement-{case['capacity']}"/'stderr.log'
        row = case.get('raw_benchmark', {})
        log = Path(case['placement']['evidence_file']).read_text()
        if not placement(diagnostic.read_text(), device):
            raise ValueError('Diagnostic contains CPU or other device splits')
        if case['status'] != 'ok' or row.get('devices') != device or row.get('tensor_buft_overrides') != 'token_embd.weight='+device:
            raise ValueError('Effective device or tensor override mismatch')
        if ('offloaded 29/29 layers' not in log or re.search(r'graph:.*splits\s*=\s*1\b', log) is None):
            raise ValueError('Timed run did not retain single-partition full offload')
        case['placement'].update(verified=True, cpu_fallback=False,
            diagnostic_file=str(diagnostic), diagnostic_sha256=BENCH.digest(diagnostic),
            reviewed_log_sha256=BENCH.digest(case['placement']['evidence_file']),
            method='Separate full-shape scheduler diagnostics at each capacity show only Radeon splits; timed logs retain one split and explicit embedding override')
    data['provenance'] = json.loads((out/'provenance.json').read_text())
    (out/'reviewed.json').write_text(json.dumps(data, indent=2)+'\n')
    print('Completed verified Radeon capacity sweep:', out/'reviewed.json')


if __name__ == '__main__':
    main()
