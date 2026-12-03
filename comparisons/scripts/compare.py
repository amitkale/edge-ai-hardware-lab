"""Import authoritative Intel results and optionally compare a Qualcomm sweep."""
import argparse
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
INTEL=ROOT/'platforms/intel/core-ultra-5-245k/openvino/results/qwen-context-comparison/results.json'


def build(intel, qualcomm=None):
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
        if c.get('quantization')!='Q4_K_M':flags.append('Quantization differs from historical Intel Q4_K_M')
        flags+=['Runtime/backend/internal arithmetic differ: OpenVINO versus Snapdragon stack; compare complete stacks',
                'Allocated capacity and actual KV occupancy must be verified from each runtime log',
                'Independent cold processes per case; measured samples within each process; no persistent cache requested']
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
            cases=[x for x in (qualcomm or {}).get('cases',[]) if x['device']==device and x['capacity']==n and x['status']=='ok']
            s=cases[-1]['statistics'] if cases else {}
            row[f'qualcomm_{device}_mean']=s.get('mean');row[f'qualcomm_{device}_sd']=s.get('sample_stdev')
        rows.append(row)
    return rows,list(dict.fromkeys(flags))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--intel',type=Path,default=INTEL)
    p.add_argument('--qualcomm',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    rows,flags=build(json.loads(a.intel.read_text()),json.loads(a.qualcomm.read_text()) if a.qualcomm else None)
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/'comparison.json').write_text(json.dumps({'schema_version':1,'sources':{'intel':str(a.intel.relative_to(ROOT)) if a.intel.is_relative_to(ROOT) else a.intel.name,'qualcomm':a.qualcomm.name if a.qualcomm else None},'comparability_flags':flags,'rows':rows},indent=2)+'\n')
    with (a.output/'comparison.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows({k:('N/A' if v is None else v) for k,v in r.items()} for r in rows)
    lines=['# Complete inference stack comparison','','Mean tok/s ± sample standard deviation. N/A means unmeasured or unavailable.','',
           '|Context capacity|Intel CPU|Qualcomm CPU|Intel iGPU|Qualcomm iGPU|Intel NPU|Qualcomm NPU|','|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        cells=[str(r['context_capacity'])]
        for device in ['CPU','GPU','NPU']:
            for platform in ['intel','qualcomm']:
                mean=r[f'{platform}_{device}_mean'];sd=r[f'{platform}_{device}_sd']
                cells.append('N/A' if mean is None else f'{mean:.3f} ± '+('N/A' if sd is None else f'{sd:.3f}'))
        lines.append('|'+ '|'.join(cells)+'|')
    lines+=['','## Comparability review','']+['- '+x for x in flags]
    (a.output/'comparison.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':main()
