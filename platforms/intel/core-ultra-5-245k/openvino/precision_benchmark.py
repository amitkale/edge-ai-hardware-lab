#!/usr/bin/env python3
"""Explicit-device MatMul experiment; no downloads or automatic device fallback."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import resource
import statistics
import subprocess
import sys
import time


def metrics(actual, reference):
    import numpy as np
    a, r = np.asarray(actual, dtype=np.float64), np.asarray(reference, dtype=np.float64)
    d = a - r
    nr, na = np.linalg.norm(r), np.linalg.norm(a)
    return dict(max_abs=float(np.max(np.abs(d))), mean_abs=float(np.mean(np.abs(d))),
                rmse=float(np.sqrt(np.mean(d*d))), relative_l2=float(np.linalg.norm(d)/nr) if nr else None,
                cosine=float(np.sum(a*r)/(na*nr)) if na and nr else None)


def snapshot():
    def read(path):
        try:
            return Path(path).read_text().strip()
        except OSError:
            return None
    return dict(process_status=read('/proc/self/status'), system_memory=read('/proc/meminfo'),
                load=os.getloadavg(), cpu_stat=read('/proc/stat'),
                temperatures={str(p): read(p) for p in Path('/sys/class/thermal').glob('thermal_zone*/temp')},
                frequencies={str(p): read(p) for p in Path('/sys/devices/system/cpu').glob('cpu*/cpufreq/scaling_cur_freq')},
                accelerator_memory=None,
                accelerator_memory_note='Unavailable: integrated shared memory has no portable per-process OpenVINO counter.')


def properties(obj, device=None):
    def get(name):
        return obj.get_property(device, name) if device else obj.get_property(name)
    result = {}
    try:
        supported = get('SUPPORTED_PROPERTIES')
    except Exception as exc:
        return {'error': str(exc)}
    for p in supported:
        key = str(p)
        try:
            result[key] = str(get(key))
        except Exception as exc:
            result[key] = {'unreadable': str(exc)}
    return result


def environment():
    packages = {}
    for name in ['openvino', 'numpy', 'nncf', 'psutil', 'matplotlib']:
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    commands = {}
    for cmd in [['uname', '-a'], ['lscpu'], ['ollama', '--version'], ['dpkg-query', '-W', '*npu*', '*level-zero*', '*openvino*']]:
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            commands[' '.join(cmd)] = dict(returncode=p.returncode, stdout=p.stdout, stderr=p.stderr)
        except (OSError, subprocess.TimeoutExpired) as exc:
            commands[' '.join(cmd)] = str(exc)
    return dict(python=sys.version, executable=sys.executable, platform=platform.platform(), packages=packages,
                commands=commands, snapshot=snapshot(),
                device_nodes={p: Path(p).exists() for p in ['/dev/dri', '/dev/accel']})


def bf16_round(a):
    import numpy as np
    bits = a.view(np.uint32)
    return ((bits + np.uint32(0x7fff) + ((bits >> 16) & 1)) & np.uint32(0xffff0000)).view(np.float32)


def build(ov, np, size, batch, fmt, seed):
    from openvino import opset13 as ops
    # Independent streams ensure identical weights across batch sizes and formats.
    w = np.random.default_rng(seed + size).uniform(-.1, .1, (size, size)).astype(np.float32)
    x = np.random.default_rng(seed).uniform(-.1, .1, (batch, size)).astype(np.float32)
    original = x.astype(np.float64) @ w.astype(np.float64)
    precision = dict(weight=fmt, activation=fmt, accumulator='unknown; inspect runtime evidence', output='f32')
    if fmt in ('fp32', 'fp16', 'bf16'):
        typ = {'fp32': ov.Type.f32, 'fp16': ov.Type.f16, 'bf16': ov.Type.bf16}[fmt]
        if fmt == 'fp16':
            xr, wr = x.astype(np.float16), w.astype(np.float16)
        elif fmt == 'bf16':
            xr, wr = bf16_round(x), bf16_round(w)
        else:
            xr, wr = x, w
        # f32 host interface for BF16 avoids requiring a NumPy BF16 dtype.
        param = ops.parameter([batch, size], ov.Type.f32 if fmt == 'bf16' else typ)
        a = ops.convert(param, typ) if fmt == 'bf16' else param
        weights = ops.convert(ops.constant(wr), typ) if fmt == 'bf16' else ops.constant(wr)
        feed = xr
    elif fmt == 'int8':
        # Symmetric per-tensor FakeQuantize is a quantized graph, not a guarantee
        # of integer execution. Backends may fuse, convert, or retain float ops.
        scale = np.float32(.1 / 127)
        xr = np.clip(np.round(x / scale), -127, 127).astype(np.float32)*scale
        wr = np.clip(np.round(w / scale), -127, 127).astype(np.float32)*scale
        param = ops.parameter([batch, size], ov.Type.f32)
        lo, hi = ops.constant(np.float32(-.1)), ops.constant(np.float32(.1))
        a = ops.fake_quantize(param, lo, hi, lo, hi, 255)
        weights = ops.fake_quantize(ops.constant(w), lo, hi, lo, hi, 255)
        feed = x
        precision.update(weight='signed 8-bit grid, 255 levels', activation='signed 8-bit grid, 255 levels',
                         output='f32', graph='f32 FakeQuantize -> MatMul; integer lowering unverified')
    else:
        scale = np.float32(.1 / 7)
        q = np.clip(np.round(w / scale), -7, 7).astype(np.int8)
        xr, wr = x, q.astype(np.float32)*scale
        param = ops.parameter([batch, size], ov.Type.f32)
        a = param
        compressed = ops.constant(q, dtype=ov.Type.i4)
        decomp = ops.convert(compressed, ov.Type.f32)
        decomp.set_rt_info(True, 'disable_constant_folding')
        weights = ops.multiply(decomp, ops.constant(scale))
        feed = x
        precision.update(weight='i4 stored, symmetric per-tensor scale', activation='f32', output='f32',
                         graph='i4 -> Convert(f32) -> scale -> MatMul; weight-only compression')
    product = ops.matmul(a, weights, False, False)
    output = ops.convert(product, ov.Type.f32)
    model = ov.Model([output], [param], f'{fmt}_matmul')
    represented = xr.astype(np.float64) @ wr.astype(np.float64)
    return model, feed, original, represented, precision


def run_case(core, ov, np, args, device, size, batch, fmt, hint):
    row = dict(device=device, size=size, batch=batch, format=fmt, precision_hint=hint,
               status='failed', accumulator_precision='unknown', accelerator_memory_bytes=None)
    stage = 'graph construction'
    try:
        model, feed, reference, represented, precision = build(ov, np, size, batch, fmt, args.seed)
        row['precision_contract'] = precision
        row['representation_error'] = metrics(represented, reference)
        row['before'] = snapshot()
        config = {'PERFORMANCE_HINT': 'LATENCY', 'PERF_COUNT': True}
        if hint != 'default':
            config['INFERENCE_PRECISION_HINT'] = {'f32': ov.Type.f32, 'f16': ov.Type.f16, 'bf16': ov.Type.bf16}[hint]
        stage = 'compile'
        start = time.perf_counter()
        compiled = core.compile_model(model, device, config)
        row['compile_ms'] = (time.perf_counter()-start)*1000
        row['compiled_properties'] = properties(compiled)
        stage = 'execution-device verification'
        reported_devices = compiled.get_property('EXECUTION_DEVICES')
        actual_devices = [reported_devices] if isinstance(reported_devices, str) else list(reported_devices)
        row['execution_devices'] = actual_devices
        if not actual_devices or any(str(d).split('.')[0] != device for d in actual_devices):
            raise RuntimeError(f'Unexpected execution devices: {actual_devices}')
        request = compiled.create_infer_request()
        stage = 'first inference'
        start = time.perf_counter()
        first_result = request.infer({0: feed})[0]
        row['first_ms'] = (time.perf_counter()-start)*1000
        result = first_result.copy()
        stage = 'warmup'
        for _ in range(args.warmup):
            request.infer({0: feed})
        stage = 'steady inference'
        cpu_start, wall_start = time.process_time(), time.perf_counter()
        timings = []
        for _ in range(args.iterations):
            start = time.perf_counter()
            request.infer({0: feed})
            timings.append((time.perf_counter()-start)*1000)
        wall = time.perf_counter()-wall_start
        row['process_cpu_percent_one_core_100'] = 100*(time.process_time()-cpu_start)/wall
        row['latency_ms'] = dict(median=statistics.median(timings), mean=statistics.mean(timings),
                                 min=min(timings), max=max(timings), p95=float(np.percentile(timings, 95)))
        row['samples_ms'] = timings
        row['effective_gops'] = 2*batch*size*size/(row['latency_ms']['median']*1e6)
        row['total_error'] = metrics(result, reference)
        row['execution_error'] = metrics(result, represented)
        row['profiling'] = [dict(node=p.node_name, node_type=p.node_type, execution_type=p.exec_type,
                                  status=str(p.status), real_us=p.real_time.total_seconds()*1e6,
                                  cpu_us=p.cpu_time.total_seconds()*1e6) for p in request.profiling_info]
        runtime = compiled.get_runtime_model()
        row['runtime_nodes'] = [dict(name=n.friendly_name, type=n.get_type_name(),
                                    outputs=[str(o.get_element_type()) for o in n.outputs()],
                                    info={str(k): str(v.value) for k, v in n.get_rt_info().items()}) for n in runtime.get_ordered_ops()]
        row['after'] = snapshot()
        row['process_peak_rss_kib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        row['status'] = 'ok'
    except Exception as exc:
        row.update(failure_stage=stage, error=f'{type(exc).__name__}: {exc}')
    return row


def plots(out, rows):
    # Standalone SVG avoids requiring a plotting package on the experiment host.
    for metric, title, logarithmic in [('effective_gops', 'Effective throughput (Gop/s)', False),
                                       ('error', 'Total relative L2 error (log10)', True)]:
        valid = [r for r in rows if r['status']=='ok']
        values = []
        for r in valid:
            value = r['total_error']['relative_l2'] if metric == 'error' else r[metric]
            if value is not None:
                values.append((r, math.log10(max(value, 1e-16)) if logarithmic else value))
        if not values:
            continue
        low = min(v for _, v in values) if logarithmic else 0
        high = max(v for _, v in values)
        high = max(high, low+1e-9)
        width, height = 1000, 120+22*len(values)
        lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><rect width="100%" height="100%" fill="white"/>',
                 f'<text x="10" y="25" font-family="sans-serif">{title}; bars scaled {low:.3g} to {high:.3g}</text>']
        for i, (r, v) in enumerate(values):
            y = 55+i*22
            label = f"{r['device']} {r['format']} hint={r['precision_hint']} N={r['size']} B={r['batch']}"
            lines.append(f'<text x="10" y="{y}" font-size="12">{label}</text><rect x="440" y="{y-12}" width="{500*(v-low)/(high-low):.2f}" height="15" fill="#2563eb"/><text x="945" y="{y}" font-size="11">{v:.3g}</text>')
        lines.append('</svg>')
        (out/f'{metric}.svg').write_text('\n'.join(lines))


def save(out, data):
    out.mkdir(parents=True, exist_ok=True)
    (out/'results.json').write_text(json.dumps(data, indent=2, default=str))
    rows = data['cases']
    with (out/'results.csv').open('w', newline='') as f:
        fields = ['device','size','batch','format','precision_hint','status','compile_ms','first_ms','median_ms','p95_ms','effective_gops','total_relative_l2','execution_relative_l2','error']
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            flat = {k:r.get(k) for k in fields}
            flat.update(median_ms=r.get('latency_ms',{}).get('median'), p95_ms=r.get('latency_ms',{}).get('p95'),
                        total_relative_l2=r.get('total_error',{}).get('relative_l2'), execution_relative_l2=r.get('execution_error',{}).get('relative_l2'))
            writer.writerow(flat)
    lines = ['# OpenVINO precision experiment', '', f"Successful cases: {sum(r['status']=='ok' for r in rows)}/{len(rows)}.", '',
             'Synchronous host-visible latency includes dispatch and output access. Profiling is enabled for all cases. Throughput uses 2BN² mathematical operations; quantized values are effective Gop/s, not hardware TOPS.', '',
             '|Device|Format|Hint|N|Batch|Status|Median ms|Gop/s|Total relative L2|', '|---|---|---|---:|---:|---|---:|---:|---:|']
    for r in rows:
        lines.append(f"|{r['device']}|{r['format']}|{r['precision_hint']}|{r['size']}|{r['batch']}|{r['status']}|{r.get('latency_ms',{}).get('median','')}|{r.get('effective_gops','')}|{r.get('total_error',{}).get('relative_l2','')}|")
    lines += ['', '## Limitations', '', 'Graph types and precision hints do not establish accumulator precision. Runtime metadata and profiling are backend reports, not direct hardware measurements. INT8 uses FakeQuantize; INT4 is weight-only decompression and may be expanded or transformed by the compiler. Inspect runtime nodes before claiming integer execution or compressed residency.', '',
              'Representation error compares the rounded/quantized operands in FP64 with the original FP32 operands multiplied in FP64. Execution error compares output with those represented operands multiplied in FP64; output rounding is included. Errors are not additive scalar quantities.', '',
              'CPU usage is process CPU time over wall time (100% = one core); system load, CPU counters, temperatures, frequencies, and memory snapshots are contextual observations, not proof of thermal throttling. Peak RSS is cumulative for this process. Accelerator memory is unavailable. Runs are sequential in one process; retained compiler/plugin caches can affect memory and compilation times. No persistent model cache is requested.', '',
              'Small sample counts and a single run are exploratory. Repeat runs in varied order under idle, thermally stable conditions before drawing performance conclusions. No energy measurements are collected.']
    if data.get('fatal_error'):
        lines += ['', '## Environment blocker', '', data['fatal_error']]
    for r in rows:
        if r['status'] != 'ok':
            lines += ['', f"- {r['device']} / {r['format']} / N={r['size']} / B={r['batch']}: {r.get('error')}"]
    (out/'summary.md').write_text('\n'.join(lines)+'\n')
    plots(out, rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--devices', nargs='+', choices=['CPU','GPU','NPU'], default=['CPU','GPU','NPU'])
    p.add_argument('--sizes', nargs='+', type=int, default=[512,1024,2048,4096])
    p.add_argument('--batches', nargs='+', type=int, default=[1,2,4,8,16,32,64,128,256])
    p.add_argument('--formats', nargs='+', choices=['fp32','fp16','bf16','int8','int4'], default=['fp32','fp16','bf16','int8','int4'])
    p.add_argument('--hints', nargs='+', choices=['default','f32','f16','bf16'], default=['default'])
    p.add_argument('--warmup', type=int, default=10)
    p.add_argument('--iterations', type=int, default=50)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--max-case-mib', type=int, default=1024)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.iterations < 1 or args.warmup < 0 or min(args.sizes+args.batches) < 1:
        p.error('sizes, batches, and iterations must be positive; warmup nonnegative')
    data = dict(started_utc=datetime.now(timezone.utc).isoformat(), command=sys.argv,
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                environment=environment(), arguments=vars(args), cases=[],
                original_sha256=hashlib.sha256(Path(__file__).with_name('matmul_benchmark.py').read_bytes()).hexdigest())
    try:
        import numpy as np
        import openvino as ov
        core = ov.Core()
        data['available_devices'] = core.available_devices
        data['device_properties'] = {d:properties(core,d) for d in args.devices}
        data['plugin_versions'] = {}
        for d in args.devices:
            try:
                data['plugin_versions'][d] = {k: str(v) for k, v in core.get_versions(d).items()}
            except Exception as exc:
                data['plugin_versions'][d] = {'error': str(exc)}
    except Exception as exc:
        data['fatal_error'] = f'{type(exc).__name__}: {exc}. Hardware sweep was not executed.'
        save(args.output, data)
        print(data['fatal_error'], file=sys.stderr)
        return 2
    for size in args.sizes:
        for batch in args.batches:
            for fmt in args.formats:
                for hint in args.hints:
                    for device in args.devices:
                        # Conservative host-array estimate; compiler allocations are unbounded.
                        estimate = 32*size*size + 64*batch*size
                        if estimate > args.max_case_mib*1024**2:
                            row = dict(device=device,size=size,batch=batch,format=fmt,precision_hint=hint,status='skipped',error='Host-array memory estimate exceeds configured budget')
                        else:
                            row = run_case(core,ov,np,args,device,size,batch,fmt,hint)
                        data['cases'].append(row)
                        save(args.output,data)
                        print(device,size,batch,fmt,hint,row['status'],row.get('error',''),flush=True)
    return 0 if all(r['status']=='ok' for r in data['cases']) else 1


if __name__ == '__main__':
    raise SystemExit(main())
