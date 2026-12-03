"""Bounded decode-only sweeps. Dry-run by default; requires capacity-patched llama-bench."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

# Works in both repository and minimal transfer bundle.
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from common.benchmarks.statistics import summarize, decode_samples


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def command(c, device, capacity):
    args=[c['binary'],'-m',c['model'],'-p','0','-n',str(c['decode_tokens']),
          '-r',str(c['repetitions']),'-b',str(c['batch']),'-ub',str(c['microbatch']),
          '-t',str(c['threads']),'-ngl','0' if device=='CPU' else str(c['offload_layers']),
          '-ctk',c['kv_k'],'-ctv',c['kv_v'],'-fa',c['flash_attention'],'-o','json','-v']
    if c.get('backend')=='openvino':
        args[args.index('-ngl')+1]='99'
    else:
        args+=['--device','none' if device=='CPU' else c['device_ids'][device]]
    args+=['--offline']
    if c['warmup']=='none':args+=['--no-warmup']
    return args


def validate(c):
    for k in ['decode_tokens','repetitions','batch','microbatch','threads','case_timeout_s','sweep_budget_s']:
        if not isinstance(c[k],int) or c[k]<1:raise ValueError(k+' must be a positive integer')
    if not c['capacities'] or min(c['capacities'])<max(256,c['decode_tokens']):raise ValueError('Invalid capacities')
    if len(set(c['capacities']))!=len(c['capacities']):raise ValueError('Duplicate capacities')
    if c['warmup'] not in ['builtin','none']:raise ValueError('Unsupported warmup policy')
    if not c['devices'] or not set(c['devices'])<=set(['CPU','GPU','NPU']) or len(set(c['devices']))!=len(c['devices']):raise ValueError('Invalid/duplicate device')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,default=Path(__file__).with_name('benchmark_config.json'))
    p.add_argument('--output',type=Path,default=Path('results/capacity'))
    p.add_argument('--execute',action='store_true')
    p.add_argument('--resume',action='store_true')
    p.add_argument('--retry-failed',action='store_true')
    a=p.parse_args();c=json.loads(a.config.read_text());validate(c)
    plan=[(d,n,command(c,d,n)) for d in c['devices'] for n in c['capacities']]
    if not a.execute:
        print(json.dumps({'plan':plan,'capacity_environment':'AI_HARNESS_CONTEXT_CAPACITY','validation_required':c['validation']},indent=2));return 0
    if not c['validation']['capacity_patch_verified']:
        p.error('Verify capacity patch in the exact binary source before setting capacity_patch_verified')
    for k in ['runtime_commit','quantization']:
        if not c.get(k):p.error('Record '+k)
    model_hash=digest(c['model']);binary_hash=digest(c['binary'])
    model_files=[{'path':c['model'],'sha256':model_hash}]
    for shard in c.get('additional_model_files',[]):
        actual=digest(shard['path'])
        if actual!=shard['sha256']:p.error('Additional shard hash mismatch')
        model_files.append({'path':shard['path'],'sha256':actual})
    if c.get('model_sha256')!=model_hash:p.error('Expected model SHA-256 must match actual file')
    identity=hashlib.sha256(json.dumps(c,sort_keys=True).encode()+model_hash.encode()+binary_hash.encode()+json.dumps(model_files,sort_keys=True).encode()).hexdigest()
    a.output.mkdir(parents=True,exist_ok=True);dst=a.output/'results.json'
    if dst.exists():
        if not a.resume:p.error('Output exists; use --resume or a new output directory')
        data=json.loads(dst.read_text())
        if data['identity']!=identity:p.error('Resume configuration/model/binary mismatch')
    else:
        data=dict(schema_version=1,platform=c.get('platform','qualcomm'),identity=identity,started_utc=datetime.now(timezone.utc).isoformat(),
                  config=c,model_sha256=model_hash,model_files=model_files,binary_sha256=binary_hash,cases=[])
    started=time.monotonic()
    for device,capacity,cmd in plan:
        previous=[x for x in data['cases'] if x['device']==device and x['capacity']==capacity]
        if previous and (not a.retry_failed or previous[-1]['status']=='ok'):continue
        remaining=c['sweep_budget_s']-(time.monotonic()-started)
        if remaining<min(c['case_timeout_s'],30):break
        attempt=len(previous)+1
        directory=a.output/f'{device}-{capacity}-attempt{attempt}'
        while directory.exists():
            attempt+=1;directory=a.output/f'{device}-{capacity}-attempt{attempt}'
        directory.mkdir()
        case=dict(device=device,capacity=capacity,status='failed',command=cmd,metrics={k:None for k in
                  ['load_s','compile_s','prefill_tokens_s','ttft_s','peak_memory_bytes','utilization','power_w']},
                  placement={'verified':False,'cpu_fallback':None,'layers':None},samples_tokens_s=[],statistics=None)
        env=os.environ.copy();env['AI_HARNESS_CONTEXT_CAPACITY']=str(capacity)
        if c.get('backend')=='openvino':
            env={k:v for k,v in env.items() if not k.startswith('GGML_OPENVINO_')}
            env.update(GGML_OPENVINO_DEVICE=device,GGML_OPENVINO_STATEFUL_EXECUTION='0',GGML_OPENVINO_ENABLE_FALLBACK='0',GGML_OPENVINO_COMPILATION_NUM_THREADS='4')
        start=time.monotonic()
        try:
            with (directory/'stdout.json').open('w') as out,(directory/'stderr.log').open('w') as err:
                proc=subprocess.Popen(cmd,stdout=out,stderr=err,env=env)
                try:case['returncode']=proc.wait(timeout=min(c['case_timeout_s'],remaining))
                except subprocess.TimeoutExpired:
                    if os.name=='nt':subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
                    proc.kill();proc.wait();case['status']='timeout'
            case['wall_seconds']=time.monotonic()-start
            log=(directory/'stderr.log').read_text(errors='replace')
            caps=[int(x) for x in re.findall(r'n_ctx\s*=\s*(\d+)',log)]
            case['effective_capacity']=caps[-1] if caps else None
            case['placement']['layers']=re.findall(r'offloaded (\d+)/(\d+) layers',log)
            case['placement']['evidence_file']=str(directory/'stderr.log')
            # Hardware placement remains a separate manual/software-evidence review.
            if case.get('returncode')==0:
                rows=json.loads((directory/'stdout.json').read_text())
                if len(rows)!=1:raise ValueError('Expected one decode-only row')
                samples=decode_samples(rows[0],c['decode_tokens'],c['repetitions'])
                if case['effective_capacity']!=capacity:raise ValueError('Capacity missing or rounded: keep unsupported')
                case.update(status='ok',samples_tokens_s=samples,statistics=summarize(samples),raw_benchmark=rows[0])
        except (OSError,ValueError,KeyError) as e:case['error']=str(e)
        data['cases'].append(case)
        tmp=dst.with_suffix('.tmp');tmp.write_text(json.dumps(data,indent=2)+'\n');tmp.replace(dst)
        print(device,capacity,case['status'],flush=True)
    return 0 if len({(x['device'],x['capacity']) for x in data['cases'] if x['status']=='ok'})==len(plan) else 1


if __name__=='__main__':raise SystemExit(main())
