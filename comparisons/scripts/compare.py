"""Import authoritative Intel results and compare reviewed Qualcomm/AMD sweeps."""
import argparse
import csv
import json
from html import escape
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
INTEL=ROOT/'platforms/intel/core-ultra-5-245k/openvino/results/qwen-context-comparison/results.json'


def reference(data):
    """Accept historical Intel aggregates or a new shared-runner Intel series."""
    if 'datasets' in data:return data
    c=data['config'];datasets={}
    for device in ['CPU','GPU','NPU']:
        cases=[]
        for x in data['cases']:
            if x['device']!=device:continue
            verified=x['placement'].get('verified') and x['placement'].get('cpu_fallback') is False
            cases.append(dict(x,effective_capacity=x.get('effective_capacity'),
                              status='ok' if x['status']=='ok' and verified else 'unverified',
                              mean_tokens_s=(x.get('statistics') or {}).get('mean'),
                              stdev_tokens_s=(x.get('statistics') or {}).get('sample_stdev')))
        datasets[device]=dict(cases=cases,arguments=dict(generate=c['decode_tokens'],repetitions=c['repetitions']),
                             model=dict(manifest_digest='sha256:'+data['model_sha256'],quantization=c['quantization']))
    return dict(datasets=datasets,controls=dict(capacities=c['capacities']))


def build(intel, qualcomm=None, amd=None):
    intel_source=intel
    intel=reference(intel)
    datasets=intel['datasets'];capacities=intel['controls']['capacities']
    rows=[];flags=[]
    if qualcomm:
        c=qualcomm['config'];ref=datasets['CPU'];cmd=ref['cases'][0]['command']
        expected={'workload_id':'llama-bench-synthetic-decode-v1','decode_tokens':ref['arguments']['generate'],'repetitions':ref['arguments']['repetitions'],
                  'batch':int(cmd[cmd.index('-b')+1]),'microbatch':int(cmd[cmd.index('-ub')+1]),
                  'kv_k':cmd[cmd.index('-ctk')+1],'kv_v':cmd[cmd.index('-ctv')+1],
                  'flash_attention':cmd[cmd.index('-fa')+1],'warmup':'builtin','capacities':capacities}
        for k,v in expected.items():
            if c.get(k)!=v:flags.append(f'{k}: Intel {v!r}; Qualcomm {c.get(k)!r}')
        digest=ref['model']['manifest_digest'].removeprefix('sha256:')
        if digest!=qualcomm.get('model_sha256'):flags.append('Model hashes differ; source weights/revision require review')
        quantization=ref['model'].get('quantization','Q4_K_M')
        if c.get('quantization')!=quantization:flags.append('Quantization differs from Intel '+quantization)
        flags+=['Runtime/backend/internal arithmetic differ: OpenVINO versus Snapdragon stack; compare complete stacks',
                'Allocated capacity and actual KV occupancy must be verified from each runtime log',
                'Fresh processes per case; measured samples within each process; no persistent cache requested; cold filesystem caches are not established',
                'Synthetic decode matches workload shape; std::rand token IDs can differ between Windows and Linux C runtimes',
                'Five samples within a process do not establish between-session uncertainty; fixed case order does not isolate clock or thermal effects']
        flags += [f'Qualcomm {device} N/A: {reason}' for device,reason in c.get('unsupported_devices',{}).items()]
        flags.append(f"Host threads: Intel reference {int(cmd[cmd.index('-t')+1])}; Qualcomm policy {c.get('threads_by_device') or c.get('threads')}; stack-specific policies retained")
        for case in qualcomm['cases']:
            if not case['placement'].get('verified'):flags.append(f"Placement/fallback unverified: {case['device']} capacity {case['capacity']}")
            elif case['placement'].get('cpu_fallback') is not False:flags.append(f"CPU fallback unknown or present: {case['device']} {case['capacity']}")
    else:flags=['Qualcomm measurements unavailable; no cross-platform performance claim']
    for n in capacities:
        row={'context_capacity':n}
        for device in ['CPU','GPU','NPU']:
            cases=[x for x in datasets[device]['cases'] if x.get('effective_capacity')==n and x['status']=='ok']
            x=cases[0] if cases else {}
            row[f'intel_{device}_mean']=x.get('mean_tokens_s');row[f'intel_{device}_sd']=x.get('stdev_tokens_s')
            cases=[x for x in (qualcomm or {}).get('cases',[]) if x['device']==device and x['capacity']==n and x['status']=='ok'
                   and device not in (qualcomm or {}).get('config',{}).get('unsupported_devices',{})
                   and x.get('placement',{}).get('verified') and x['placement'].get('cpu_fallback') is False]
            s=cases[-1]['statistics'] if cases else {}
            row[f'qualcomm_{device}_mean']=s.get('mean');row[f'qualcomm_{device}_sd']=s.get('sample_stdev')
        rows.append(row)
    if amd:
        c=amd['config'];ref=intel_source.get('config',{})
        for key in ['workload_id','decode_tokens','repetitions','batch','microbatch','kv_k','kv_v','flash_attention','warmup','capacities','quantization','threads']:
            if c.get(key)!=ref.get(key):flags.append(f'{key}: Intel {ref.get(key)!r}; AMD {c.get(key)!r}')
        intel_hashes=[x['sha256'] for x in intel_source.get('model_files',[])]
        amd_hashes=[x['sha256'] for x in amd.get('model_files',[])]
        if not intel_hashes or intel_hashes!=amd_hashes:flags.append('AMD model shard hashes differ or are unavailable; review source model identity')
        flags+=['AMD uses llama.cpp Vulkan/RADV with explicit token_embd.weight placement on Radeon; host orchestration and transfers remain',
                'AMD Vulkan and Intel OpenVINO differ in backend/internal arithmetic; compare complete stacks',
                'AMD placement diagnostics are separate from timing at every capacity; only verified cases without CPU graph fallback are included']
        if c.get('runtime_commit')!=ref.get('runtime_commit'):
            flags.append('AMD and Intel runtime commits differ or are unavailable; review source equivalence')
        for row in rows:
            cases=[x for x in amd['cases'] if x['device']=='GPU' and x['capacity']==row['context_capacity']
                   and x.get('effective_capacity')==row['context_capacity'] and x['status']=='ok'
                   and x.get('placement',{}).get('verified') and x['placement'].get('cpu_fallback') is False
                   and 'GPU' not in c.get('unsupported_devices',{})]
            stat=cases[-1]['statistics'] if cases else {}
            row['amd_GPU_mean']=stat.get('mean');row['amd_GPU_sd']=stat.get('sample_stdev')
        for case in amd['cases']:
            if not case.get('placement',{}).get('verified') or case['placement'].get('cpu_fallback') is not False:
                flags.append(f"AMD GPU placement/fallback unverified or CPU fallback present at capacity {case['capacity']}")
    return rows,list(dict.fromkeys(flags))


def plot(rows, path, normalized=False, qualcomm_only=False):
    colors=['#2563eb','#16a34a','#d97706','#9333ea','#0891b2','#dc2626','#be123c'];series=[]
    for platform in (['qualcomm'] if qualcomm_only else ['intel','qualcomm']+(['amd'] if 'amd_GPU_mean' in rows[0] else [])):
        for device in (['GPU'] if platform=='amd' else ['CPU','GPU','NPU']):
            base=rows[0][f'{platform}_{device}_mean'] if normalized else 1
            if not base:continue
            points=[(r['context_capacity'],r[f'{platform}_{device}_mean']/base,(r[f'{platform}_{device}_sd'] or 0)/base)
                    for r in rows if r[f'{platform}_{device}_mean'] is not None]
            if points:series.append((platform+' '+device,points))
    ymax=max([v+sd for _,ps in series for _,v,sd in ps]+[1])*1.15
    x=lambda n:100+(n-256)/768*650
    y=lambda v:400-v/ymax*270
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="940" height="500"><rect width="940" height="500" fill="white"/>',
         f'<text x="25" y="30" font-family="sans-serif" font-size="20">{escape("Throughput relative to capacity 256" if normalized else "Decode throughput (tokens/s)")}</text>',
         '<text x="25" y="55" font-family="sans-serif">Mean ± sample SD; unverified placement and unavailable measurements omitted</text>']
    for i in range(6):
        v=ymax*i/5;svg += [f'<path d="M100 {y(v):.2f} H750" stroke="#ddd"/>',f'<text x="25" y="{y(v):.2f}" font-family="sans-serif">{v:.2f}</text>']
    for n in [256,512,768,1024]:svg.append(f'<text x="{x(n)-12}" y="430" font-family="sans-serif">{n}</text>')
    for i,(label,points) in enumerate(series):
        color=colors[i];coords=' '.join(f'{x(n):.2f},{y(v):.2f}' for n,v,_ in points)
        svg += [f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2"/>',f'<text x="770" y="{130+i*30}" fill="{color}" font-family="sans-serif">{label}</text>']
        for n,v,sd in points:svg += [f'<circle cx="{x(n):.2f}" cy="{y(v):.2f}" r="4" fill="{color}"/>',f'<path d="M{x(n):.2f} {y(v-sd):.2f} V{y(v+sd):.2f}" stroke="{color}"/>']
    if not series:svg.append('<text x="180" y="200" font-family="sans-serif">No verified measurements available</text>')
    svg.append('<text x="210" y="475" font-family="sans-serif">Allocated context capacity (tokens); fixed short decode history</text></svg>')
    path.write_text('\n'.join(svg)+'\n')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--intel',type=Path,default=INTEL)
    p.add_argument('--amd',type=Path);p.add_argument('--qualcomm',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    rows,flags=build(json.loads(a.intel.read_text()),json.loads(a.qualcomm.read_text()) if a.qualcomm else None,json.loads(a.amd.read_text()) if a.amd else None)
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/'comparison.json').write_text(json.dumps({'schema_version':1,'sources':{'intel':str(a.intel.relative_to(ROOT)) if a.intel.is_relative_to(ROOT) else a.intel.name,'qualcomm':a.qualcomm.name if a.qualcomm else None,'amd':a.amd.name if a.amd else None},'comparability_flags':flags,'rows':rows},indent=2)+'\n')
    with (a.output/'comparison.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows({k:('N/A' if v is None else v) for k,v in r.items()} for r in rows)
    lines=['# Complete inference stack comparison','','Mean tok/s ± sample standard deviation. N/A means unmeasured or unavailable.','',
           '|Context capacity|Intel CPU|Qualcomm CPU|Intel iGPU|Qualcomm iGPU|Intel NPU|Qualcomm NPU|','|---:|---:|---:|---:|---:|---:|---:|']
    if a.amd:
        lines[-2]=lines[-2][:-1]+'|AMD Radeon dGPU|'
        lines[-1]+='---:|'
    for r in rows:
        cells=[str(r['context_capacity'])]
        for device in ['CPU','GPU','NPU']:
            for platform in ['intel','qualcomm']:
                mean=r[f'{platform}_{device}_mean'];sd=r[f'{platform}_{device}_sd']
                cells.append('N/A' if mean is None else f'{mean:.3f} ± '+('N/A' if sd is None else f'{sd:.3f}'))
        if a.amd:
            mean=r['amd_GPU_mean'];sd=r['amd_GPU_sd']
            cells.append('N/A' if mean is None else f'{mean:.3f} ± '+('N/A' if sd is None else f'{sd:.3f}'))
        lines.append('|'+ '|'.join(cells)+'|')
    lines+=['','## Comparability review','']+['- '+x for x in flags]
    lines+=['','## Capacity sensitivity','','|Stack/device|1024 / 256|Change|','|---|---:|---:|']
    for platform in ['intel','qualcomm']+(['amd'] if a.amd else []):
        for device in (['GPU'] if platform=='amd' else ['CPU','GPU','NPU']):
            small=rows[0][f'{platform}_{device}_mean'];large=rows[-1][f'{platform}_{device}_mean']
            if small and large:lines.append(f'|{platform} {device}|{large/small:.4f}|{100*(large/small-1):+.2f}%|')
    lines+=['','[Absolute throughput](throughput.svg) · [Normalized throughput](normalized.svg)']
    (a.output/'comparison.md').write_text('\n'.join(lines)+'\n')
    plot(rows,a.output/'throughput.svg');plot(rows,a.output/'normalized.svg',normalized=True)
    if a.qualcomm:
        qout=a.output/'snapdragon';qout.mkdir(exist_ok=True)
        plot(rows,qout/'throughput.svg',qualcomm_only=True);plot(rows,qout/'normalized.svg',normalized=True,qualcomm_only=True)
        qlines=['# Snapdragon context capacity results','','Only successful cases with verified placement and no CPU fallback appear below. Other cases remain in the original raw evidence.','','|Capacity|CPU|iGPU|NPU|','|---:|---:|---:|---:|']
        qrows=[]
        for r in rows:
            cells=[str(r['context_capacity'])]
            for device in ['CPU','GPU','NPU']:
                mean=r[f'qualcomm_{device}_mean'];sd=r[f'qualcomm_{device}_sd']
                cells.append('N/A' if mean is None else f'{mean:.3f} ± '+('N/A' if sd is None else f'{sd:.3f}'))
                qrows.append(dict(capacity=r['context_capacity'],device=device,mean_tokens_s=mean,sample_stdev=sd))
            qlines.append('|'+ '|'.join(cells)+'|')
        (qout/'summary.md').write_text('\n'.join(qlines)+'\n')
        (qout/'results.json').write_text(json.dumps(qrows,indent=2)+'\n')
        with (qout/'results.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(qrows[0]),lineterminator="\n");w.writeheader();w.writerows({k:("N/A" if v is None else v) for k,v in row.items()} for row in qrows)


if __name__=='__main__':main()
