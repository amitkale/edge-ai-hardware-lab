"""Hold Qwen2.5 7B decode work fixed while varying explicit-device context capacity."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
from qwen_openvino_benchmark import ROOT, run
from precision_benchmark import environment


def save(out, data):
    (out/'results.json').write_text(json.dumps(data,indent=2)+'\n')
    fields=['requested_capacity','effective_capacity','status','mean_tokens_s','median_tokens_s','stdev_tokens_s','mean_ms_per_token','wall_seconds','sampled_peak_rss_kib']
    with (out/'results.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fields)
        writer.writeheader()
        writer.writerows({k:c.get(k) for k in fields} for c in data['cases'])
    device=data['arguments'].get('device','NPU')
    lines=[f'# Qwen2.5 7B {device} decode: context capacity diagnostic','',
           'Same GGUF, pinned llama.cpp/OpenVINO backend and 128 synthetic decode tokens at every capacity. Five timed repetitions follow built-in warmup by default. No prefill benchmark or initial prompt history is included. Each capacity runs in a fresh process; compilation and warmup are outside timed samples but inside process wall time.', '',
           f'Controls: explicit {device} target, batch/microbatch 256, 14 host threads, f16 KV cache, flash attention on, stateless, four NPU compilation threads (applicable on NPU), no requested persistent model cache. Only AI_HARNESS_CONTEXT_CAPACITY changes. Runtime rounding is recorded. Profiling and tuning switches are not changed.', '',
           '|Requested capacity|Effective capacity|Status|Mean tokens/s|Median tokens/s|Sample SD|Mean ms/token|Process wall s|',
           '|---:|---:|---|---:|---:|---:|---:|---:|']
    for c in data['cases']:
        lines.append('|'+ '|'.join(str(c.get(k,'')) for k in fields[:8])+'|')
    ok=[c for c in data['cases'] if c['status']=='ok']
    if len(ok)>1:
        small=min(ok,key=lambda c:c['effective_capacity'])
        large=max(ok,key=lambda c:c['effective_capacity'])
        lines += ['',f"Smallest/largest-capacity decode mean ratio: {small['mean_tokens_s']/large['mean_tokens_s']:.3f}×."]
    lines += ['', '## Limits', '',
              'This isolates allocated context capacity for a short decode workload; it does not measure long prompt history or conversational quality. The timed samples are within one process, with capacities run in the recorded order. No affinity, governor or thermal controls are imposed. Temperature/load/memory snapshots are retained, but no energy or throttling measurements are collected. Software-reported full layer offload and one scheduler partition do not establish internal backend kernel efficiency or hardware precision. If capacity affects throughput, that supports a capacity-sensitive path; it does not by itself identify padding, attention, cache transfer or scheduling as the cause.', '',
              'The original four-model dataset and original fixed-capacity binaries were preserved. This build adds an environment-controlled context value with default 1024, without invoking automatic fitting. Source patch and implementation-library hashes are in results.json. No drivers, models or system configuration were changed.']
    (out/'summary.md').write_text('\n'.join(lines)+'\n')
    if ok:
        maximum=max(c['mean_tokens_s'] for c in ok)*1.15
        svg=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="460"><rect width="900" height="460" fill="white"/>',
             f'<text x="25" y="30" font-family="sans-serif" font-size="20">7B {device} decode versus context capacity</text>',
             '<text x="25" y="55" font-family="sans-serif" font-size="13">128 synthetic decode tokens; mean ± sample SD; compilation and warmup excluded</text>']
        for i,c in enumerate(ok):
            y=100+i*72
            w=c['mean_tokens_s']/maximum*580
            sd=c['stdev_tokens_s']/maximum*580
            x=220+w
            svg += [f'<text x="25" y="{y+20}" font-family="sans-serif">Capacity {c["effective_capacity"]}</text>',
                    f'<rect x="220" y="{y}" height="30" width="{w:.2f}" fill="#d97706"/>',
                    f'<path d="M {x-sd:.2f} {y+15} H {x+sd:.2f}" stroke="black"/>',
                    f'<text x="{x+sd+10:.2f}" y="{y+20}" font-family="sans-serif">{c["mean_tokens_s"]:.2f} tokens/s</text>']
        svg += ['</svg>']
        (out/'capacity.svg').write_text('\n'.join(svg))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--device',choices=['CPU','GPU','NPU'],default='NPU')
    p.add_argument('--capacities',nargs='+',type=int,default=[256,512,768,1024])
    p.add_argument('--repetitions',type=int,default=5)
    p.add_argument('--generate',type=int,default=128)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if min(args.capacities)<256 or args.generate>min(args.capacities) or args.generate<1 or args.repetitions<1:
        p.error('capacities must be >=256 and hold a positive decode workload; repetitions positive')
    out=args.output.resolve()
    if (out/'results.json').exists():
        p.error('Output already contains results; select a new directory')
    out.mkdir(parents=True,exist_ok=True)
    binary=ROOT/'vendor/llama.cpp/build-openvino/bin/llama-bench'
    implementation=binary.with_name('libllama-bench-impl.so')
    model=next(m for m in json.loads((ROOT/'results/qwen-model-inspection.json').read_text()) if m['model']=='qwen2.5:7b')
    model=dict(model,blob=os.environ.get('EDGE_MODEL_PATH',model['blob']))
    model['sha256']=hashlib.file_digest(Path(model['blob']).open('rb'),'sha256').hexdigest()
    if model['sha256'] != model['manifest_digest'].removeprefix('sha256:'):
        p.error('Model payload does not match the historical manifest digest')
    source_commit=subprocess.check_output(['git','-C',str(ROOT/'vendor/llama.cpp'),'rev-parse','HEAD'],text=True).strip()
    data=dict(started_utc=datetime.now(timezone.utc).isoformat(),source_commit=source_commit,
              runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              patch=(ROOT/'llama-bench-capacity.patch').read_text(),
              binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
              implementation_sha256=hashlib.sha256(implementation.read_bytes()).hexdigest(),
              host_environment=environment(),model=model,arguments=vars(args)|{'output':str(out)},cases=[])
    for capacity in args.capacities:
        env={k:v for k,v in os.environ.items() if not k.startswith('GGML_OPENVINO_')}
        env.update(AI_HARNESS_CONTEXT_CAPACITY=str(capacity),GGML_OPENVINO_DEVICE=args.device,
                   GGML_OPENVINO_STATEFUL_EXECUTION='0',GGML_OPENVINO_ENABLE_FALLBACK='0',
                   GGML_OPENVINO_LOG_UNSUPPORTED_OPS='1',GGML_OPENVINO_LOG_SUPPORTS_OP='1',
                   GGML_OPENVINO_COMPILATION_NUM_THREADS='4')
        cmd=[str(binary),'-m',model['blob'],'-p','0','-n',str(args.generate),'-r',str(args.repetitions),
             '-b','256','-ub','256','-t','14','-ngl','99','-ctk','f16','-ctv','f16','-fa','on','-o','json','--offline','-v']
        print('START',args.device,'capacity',capacity,flush=True)
        directory=out/f'capacity-{capacity}'
        c=run(cmd,env,directory,1800)
        c.update(device=args.device,requested_capacity=capacity,status='failed',environment_overrides={k:v for k,v in env.items() if k.startswith(('GGML_OPENVINO_','AI_HARNESS_'))})
        try:
            raw=json.loads(Path(c['stdout']).read_text())
            log=Path(c['stderr']).read_text()
            effective=[int(x) for x in re.findall(r'n_ctx\s+= (\d+)',log)]
            c.update(benchmarks=raw,effective_capacity=effective[-1] if effective else None,
                     placement=dict(selected=f'OpenVINO: using device {args.device}\n' in log,
                         partitions=re.findall(r'graph: nodes = \d+, splits = (\d+)',log),
                         offloaded_layers=re.findall(r'offloaded (\d+)/(\d+) layers',log),
                         support=re.findall(r'ov-supports-op: \d+ op kind.*',log)))
            if c['returncode']==0 and len(raw)==1 and raw[0]['n_gen']==args.generate and c['placement']['selected']:
                test=raw[0]
                samples=[args.generate*1e9/ns for ns in test['samples_ns']]
                c.update(status='ok',mean_tokens_s=statistics.mean(samples),median_tokens_s=statistics.median(samples),
                         stdev_tokens_s=statistics.stdev(samples) if len(samples)>1 else 0,
                         mean_ms_per_token=statistics.mean(test['samples_ns'])/args.generate/1e6)
        except (OSError,ValueError,KeyError) as exc:
            c['parse_error']=str(exc)
        data['cases'].append(c)
        save(out,data)
        print('END',args.device,'capacity',capacity,c['status'],c.get('mean_tokens_s'),f"{c['wall_seconds']:.1f}s",flush=True)
    return 0 if all(c['status']=='ok' for c in data['cases']) else 1


if __name__=='__main__':
    raise SystemExit(main())
