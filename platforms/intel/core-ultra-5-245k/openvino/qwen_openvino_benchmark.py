"""Sequential llama-bench OpenVINO runs using existing GGUF files only."""
import argparse
import csv
import hashlib
from precision_benchmark import environment
from datetime import datetime, timezone
import json
import os
import re
from pathlib import Path
import statistics
import subprocess
import time

ROOT = Path(__file__).resolve().parent


def observations(pid=None):
    paths = ['/proc/meminfo', '/proc/loadavg']
    if pid:
        paths += [f'/proc/{pid}/status']
    paths += [str(p) for p in Path('/sys/class/thermal').glob('thermal_zone*/temp')]
    result = {}
    for path in paths:
        try:
            result[path] = Path(path).read_text().strip()
        except OSError:
            pass
    return result


def run(cmd, env, directory, timeout):
    directory.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    before = observations()
    peak = 0
    timed_out = False
    with (directory/'stdout.txt').open('w') as stdout, (directory/'stderr.txt').open('w') as stderr:
        child = subprocess.Popen(cmd, stdout=stdout, stderr=stderr, env=env)
        while child.poll() is None:
            try:
                for line in Path(f'/proc/{child.pid}/status').read_text().splitlines():
                    if line.startswith(('VmRSS:', 'VmHWM:')):
                        peak = max(peak, int(line.split()[1]))
            except OSError:
                pass
            if time.monotonic()-start > timeout:
                child.terminate()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                timed_out = True
                break
            time.sleep(.2)
    return dict(command=cmd, returncode=child.returncode, timed_out=timed_out,
                wall_seconds=time.monotonic()-start, sampled_peak_rss_kib=peak,
                before=before, after=observations(), stdout=str(directory/'stdout.txt'),
                stderr=str(directory/'stderr.txt'))


def save(out, data):
    (out/'results.json').write_text(json.dumps(data, indent=2)+'\n')
    fields=['model','device','status','test','mean_tokens_s','median_tokens_s','stdev_tokens_s','wall_seconds','sampled_peak_rss_kib']
    flat=[]
    for case in data['cases']:
        for test in case.get('benchmarks', [None]):
            row={k:case.get(k) for k in fields}
            if test:
                samples=test.get('samples_ts', [])
                row.update(test=f"pp{test['n_prompt']}" if test['n_prompt'] else f"tg{test['n_gen']}",
                           mean_tokens_s=test.get('avg_ts'), stdev_tokens_s=test.get('stddev_ts'),
                           median_tokens_s=statistics.median(samples) if samples else None)
            flat.append(row)
    with (out/'results.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fields)
        writer.writeheader()
        writer.writerows(flat)
    lines=['# Qwen2.5 OpenVINO comparison','',
           'One pinned llama.cpp build; explicit OpenVINO target per process. Same GGUF per model. Context capacity fixed at 1024 by the accompanying source patch. Batch/microbatch 256, 14 host threads, f16 KV cache, flash attention on, stateless, NPU compilation threads capped at four, built-in warmup enabled, profiling disabled. No persistent compilation cache requested.', '',
           'Prefill and decode are separate synthetic llama-bench tests; decode starts from its seed token, not a 256-token real prompt. Sampling is not part of this synthetic benchmark. Startup/compilation and warmup are excluded from reported timed samples but included in process wall time. The five samples are within one process, not five independent cold runs.', '',
           '|Model|Requested device|Status|Test|Mean tok/s|Median tok/s|Sample SD|',
           '|---|---|---|---|---:|---:|---:|']
    for r in flat:
        lines.append('|'+ '|'.join(str(r.get(k,'')) for k in fields[:7])+'|')
    lines += ['', 'Device selection logs and placement must be checked before interpreting a row as accelerator execution. Unsupported operations and CPU graph partitions are findings. NPU may requantize weights internally; matched files do not imply matched internal arithmetic. Memory is sampled process RSS, not accelerator allocation. No energy measurements. Historical Ollama measurements use another framework/backend and are not controlled speedup baselines.']
    (out/'summary.md').write_text('\n'.join(lines)+'\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--models',nargs='+',default=['0.5b','1.5b','3b-instruct-q4_K_M','7b'])
    p.add_argument('--devices',nargs='+',choices=['CPU','GPU','NPU'],default=['CPU','GPU','NPU'])
    p.add_argument('--prompt',type=int,default=256)
    p.add_argument('--generate',type=int,default=128)
    p.add_argument('--repetitions',type=int,default=5)
    p.add_argument('--timeout',type=int,default=1800)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if not (0 < args.prompt <= 1024 and 0 < args.generate <= 1024 and args.repetitions > 0 and args.timeout > 0):
        p.error('prompt and generation counts must be 1..1024; repetitions and timeout must be positive')
    args.output=args.output.resolve()
    if (args.output/'results.json').exists():
        p.error('Output already contains results; select a new directory')
    args.output.mkdir(parents=True,exist_ok=True)
    binary=ROOT/'vendor/llama.cpp/build-openvino/bin/llama-bench'
    models=json.loads((ROOT/'results/qwen-model-inspection.json').read_text())
    data=dict(started_utc=datetime.now(timezone.utc).isoformat(), protocol=vars(args)|{'output':str(args.output)},
              host_environment=environment(),
              binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
              runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              source_commit=(ROOT/'results/llama-source-commit.txt').read_text().strip(),
              context_patch=(ROOT/'llama-bench-context.patch').read_text(),cases=[])
    for tag in args.models:
        model=next(r for r in models if r['model']=='qwen2.5:'+tag)
        if os.environ.get('EDGE_MODEL_DIR'):
            model=dict(model,blob=str(Path(os.environ['EDGE_MODEL_DIR'])/Path(model['blob']).name))
        for device in args.devices:
            env={k:v for k,v in os.environ.items() if not k.startswith('GGML_OPENVINO_')}
            env.update(AI_HARNESS_CONTEXT_CAPACITY='1024',GGML_OPENVINO_DEVICE=device,GGML_OPENVINO_STATEFUL_EXECUTION='0',
                       GGML_OPENVINO_ENABLE_FALLBACK='0',GGML_OPENVINO_LOG_UNSUPPORTED_OPS='1',
                       GGML_OPENVINO_LOG_SUPPORTS_OP='1',GGML_OPENVINO_COMPILATION_NUM_THREADS='4')
            cmd=[str(binary),'-m',model['blob'],'-p',str(args.prompt),'-n',str(args.generate),
                 '-r',str(args.repetitions),'-b','256','-ub','256','-t','14','-ngl','99',
                 '-ctk','f16','-ctv','f16','-fa','on','-o','json','--offline','-v']
            directory=args.output/(tag+'-'+device)
            print('START',tag,device,flush=True)
            result=run(cmd,env,directory,args.timeout)
            result.update(model=model['model'],device=device,artifact=model,environment_overrides={k:v for k,v in env.items() if k.startswith('GGML_OPENVINO_')})
            try:
                raw=json.loads((directory/'stdout.txt').read_text())
                result['benchmarks']=raw
                log=(directory/'stderr.txt').read_text()
                result['placement_evidence']=dict(selected_device_verified=f'OpenVINO: using device {device}\n' in log,
                    graph_splits=re.findall(r'graph: nodes = \d+, splits = (\d+)',log),
                    support_summary=re.findall(r'ov-supports-op: \d+ op kind.*',log),
                    offloaded_layers=re.findall(r'offloaded (\d+)/(\d+) layers',log),
                    context_capacities=re.findall(r'n_ctx\s+= (\d+)',log))
                result['status']='ok' if result['returncode']==0 and len(raw)==2 and result['placement_evidence']['selected_device_verified'] else 'failed'
            except (ValueError,OSError) as exc:
                result.update(status='failed',parse_error=str(exc))
            data['cases'].append(result)
            save(args.output,data)
            print('END',tag,device,result['status'],f"{result['wall_seconds']:.1f}s",flush=True)
    return 0 if all(c['status']=='ok' for c in data['cases']) else 1


if __name__=='__main__':
    raise SystemExit(main())
