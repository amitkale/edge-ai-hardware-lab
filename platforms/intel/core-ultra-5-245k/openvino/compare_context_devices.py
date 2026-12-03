"""Compare the separate, matched 7B CPU/iGPU/NPU capacity sweeps."""
import argparse
import csv
from html import escape
import json
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cpu',type=Path,required=True)
    parser.add_argument('--gpu',type=Path,required=True)
    parser.add_argument('--npu',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--fresh-rerun',action='store_true',help='All three input sweeps were newly measured for this comparison')
    args=parser.parse_args()
    datasets={name:json.loads(path.read_text()) for name,path in [('CPU',args.cpu),('GPU',args.gpu),('NPU',args.npu)]}
    for key in ['source_commit','implementation_sha256']:
        if len({d[key] for d in datasets.values()})!=1:
            raise ValueError(f'Mismatched {key}; do not silently combine different builds')
    if len({d['model']['manifest_digest'] for d in datasets.values()})!=1:
        raise ValueError('Model artifacts differ')
    if len({d['host_environment']['packages']['openvino'] for d in datasets.values()})!=1:
        raise ValueError('OpenVINO runtime versions differ')
    for key in ['capacities','generate','repetitions']:
        if len({json.dumps(d['arguments'][key]) for d in datasets.values()})!=1:
            raise ValueError(f'Workload control differs: {key}')
    points={device:{c['effective_capacity']:c for c in d['cases'] if c['status']=='ok'} for device,d in datasets.items()}
    capacities=datasets['CPU']['arguments']['capacities']
    complete=all(set(points[device])==set(capacities) for device in points)
    args.output.mkdir(parents=True,exist_ok=True)
    aggregate=dict(complete=complete,source_files={k:str(v) for k,v in [('CPU',args.cpu),('GPU',args.gpu),('NPU',args.npu)]},
                   controls=dict(source_commit=datasets['CPU']['source_commit'],implementation_sha256=datasets['CPU']['implementation_sha256'],
                                 model_digest=datasets['CPU']['model']['manifest_digest'],capacities=capacities,
                                 generated_tokens=datasets['CPU']['arguments']['generate'],repetitions=datasets['CPU']['arguments']['repetitions']),
                   datasets=datasets)
    (args.output/'results.json').write_text(json.dumps(aggregate,indent=2)+'\n')
    lines=['# Qwen2.5 7B decode: context capacity across CPU, iGPU and NPU','',
           f"Complete matched grid: {complete}. The source commit, benchmark implementation-library hash, model manifest digest, capacity list, decode-token count and repetition count were checked before combining results.", '',
           'Controls: one existing GGUF, OpenVINO backend, 128 synthetic decode tokens, no initial prompt history or prefill benchmark, five timed repetitions after warmup in a fresh process for each case. Context capacities 256, 512, 768 and 1024; batch/microbatch 256, 14 host threads, FP16 KV cache, flash attention on, stateless, profiling off, no requested persistent model cache. The NPU compilation-thread limit was four; this setting does not control CPU/iGPU inference threading.', '',
           'Mean tokens/s ± sample standard deviation. All successful cases must also pass placement and control checks in raw logs.', '',
           '|Effective capacity|CPU|iGPU|NPU|', '|---:|---:|---:|---:|']
    rows=[]
    for capacity in capacities:
        values=[]
        for device in ['CPU','GPU','NPU']:
            case=points[device].get(capacity)
            if case:
                values.append(f"{case['mean_tokens_s']:.3f} ± {case['stdev_tokens_s']:.3f}")
                rows.append(dict(device=device,capacity=capacity,mean_tokens_s=case['mean_tokens_s'],
                                 median_tokens_s=case['median_tokens_s'],stdev_tokens_s=case['stdev_tokens_s'],
                                 mean_ms_per_token=case['mean_ms_per_token'],relative_to_256=case['mean_tokens_s']/points[device][256]['mean_tokens_s']))
            else:
                values.append('not available')
        lines.append('|'+str(capacity)+'|'+'|'.join(values)+'|')
    lines += ['', '## Capacity sensitivity', '', '|Device|1024 / 256 throughput|Change from 256 to 1024|', '|---|---:|---:|']
    for device in ['CPU','GPU','NPU']:
        if 256 in points[device] and 1024 in points[device]:
            ratio=points[device][1024]['mean_tokens_s']/points[device][256]['mean_tokens_s']
            lines.append(f'|{device}|{ratio:.4f}|{100*(ratio-1):+.2f}%|')
    lines += ['', '## Interpretation limits', '',
              'The three device sweeps were run in different time blocks, with capacities ascending within each block. No affinity, governor or thermal controls were imposed. Small within-process sample SD does not capture between-process variability or time-order effects. '+('All three device sweeps were newly measured for this rerun. ' if args.fresh_rerun else 'Earlier NPU data are reused with their original provenance; they are not a simultaneous rerun. ')+'No energy measurements or model-quality comparisons are included.', '',
              'Allocated context capacity is being varied while actual decode history remains short. These results do not show how the devices scale when real input history grows to 1024 tokens. The source backend has different CPU/GPU dynamic and NPU static execution paths; capacity sensitivity does not by itself isolate attention padding, cache transfers, compiler choices or dispatch as the cause.', '',
              'Source GGUF weights are identical, but runtime representations and arithmetic can differ, particularly NPU weight requantization. Software-reported full layer offload and one scheduler partition do not prove a single hardware kernel or accumulator precision.', '',
              '[Absolute throughput plot](./throughput.svg) and [normalized throughput plot](./normalized.svg). Raw per-device logs, timing samples, memory/load/thermal snapshots and metadata remain in the source directories.']
    (args.output/'summary.md').write_text('\n'.join(lines)+'\n')
    with (args.output/'results.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['device','capacity','mean_tokens_s','median_tokens_s','stdev_tokens_s','mean_ms_per_token','relative_to_256'])
        writer.writeheader()
        writer.writerows(rows)
    colors={'CPU':'#2563eb','GPU':'#059669','NPU':'#d97706'}
    for normalized in [False,True]:
        ymax=max(1.0,max(r['relative_to_256']+r['stdev_tokens_s']/points[r['device']][256]['mean_tokens_s'] for r in rows))*1.10 if normalized else max(r['mean_tokens_s']+r['stdev_tokens_s'] for r in rows)*1.15
        svg=['<svg xmlns="http://www.w3.org/2000/svg" width="940" height="540"><rect width="940" height="540" fill="white"/>',
             f'<text x="25" y="30" font-family="sans-serif" font-size="20">7B decode: {"throughput relative to capacity 256" if normalized else "mean tokens/s"}</text>',
             '<text x="25" y="55" font-family="sans-serif" font-size="13">Fixed 128-token synthetic decode; error bars show sample SD (five repetitions)</text>']
        x=lambda capacity:110+(capacity-256)/768*700
        y=lambda value:440-value/ymax*330
        for i in range(6):
            value=ymax*i/5
            svg += [f'<path d="M 100 {y(value):.2f} H 825" stroke="#e5e7eb"/>',f'<text x="30" y="{y(value)+5:.2f}" font-family="sans-serif">{value:.2f}</text>']
        for capacity in capacities:
            svg.append(f'<text x="{x(capacity)-18:.2f}" y="470" font-family="sans-serif">{capacity}</text>')
        svg.append('<text x="310" y="510" font-family="sans-serif">Effective allocated context capacity (tokens)</text>')
        for index,device in enumerate(['CPU','GPU','NPU']):
            curve=[]
            baseline=points[device].get(256,{}).get('mean_tokens_s',1)
            for capacity in capacities:
                case=points[device].get(capacity)
                if not case:
                    continue
                value=case['mean_tokens_s']/baseline if normalized else case['mean_tokens_s']
                sd=case['stdev_tokens_s']/baseline if normalized else case['stdev_tokens_s']
                px,py=x(capacity),y(value)
                curve.append(f'{px:.2f},{py:.2f}')
                svg += [f'<path d="M {px:.2f} {y(value-sd):.2f} V {y(value+sd):.2f}" stroke="{colors[device]}"/>',f'<circle cx="{px:.2f}" cy="{py:.2f}" r="4" fill="{colors[device]}"/>']
            svg.append(f'<polyline points="{" ".join(curve)}" fill="none" stroke="{colors[device]}" stroke-width="2"/>')
            svg.append(f'<text x="{180+index*230}" y="85" fill="{colors[device]}" font-family="sans-serif">{escape("iGPU" if device=="GPU" else device)}</text>')
        svg.append('</svg>')
        (args.output/('normalized.svg' if normalized else 'throughput.svg')).write_text('\n'.join(svg))
    print(args.output/'summary.md')


if __name__=='__main__':
    main()
