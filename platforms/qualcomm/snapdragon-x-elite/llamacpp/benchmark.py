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
import platform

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
          '-t',str(c.get('threads_by_device',{}).get(device,c['threads'])),'-ngl','0' if device=='CPU' else str(c['offload_layers']),
          '-ctk',c['kv_k'],'-ctv',c['kv_v'],'-fa',c['flash_attention'],'-o',c.get('output_format','json'),'-v']
    if c.get('backend')=='openvino':
        args[args.index('-ngl')+1]='99'
    else:
        args+=['--device','none' if device=='CPU' else c['device_ids'][device]]
    args+=['--offline']
    args+=c.get('extra_args',[])
    if c['warmup']=='none':args+=['--no-warmup']
    return args


def validate(c):
    if not isinstance(c.get('extra_args',[]),list) or any(not isinstance(x,str) for x in c.get('extra_args',[])):
        raise ValueError('extra_args must be a list of strings')
    for k in ['decode_tokens','repetitions','batch','microbatch','threads','case_timeout_s','sweep_budget_s']:
        if not isinstance(c[k],int) or c[k]<1:raise ValueError(k+' must be a positive integer')
    if not c['capacities'] or min(c['capacities'])<max(256,c['decode_tokens']):raise ValueError('Invalid capacities')
    if len(set(c['capacities']))!=len(c['capacities']):raise ValueError('Duplicate capacities')
    if c.get('output_format','json') not in ['json','jsonl']:raise ValueError('Unsupported output format')
    if c['warmup'] not in ['builtin','none']:raise ValueError('Unsupported warmup policy')
    if not c['devices'] or not set(c['devices'])<=set(['CPU','GPU','NPU']) or len(set(c['devices']))!=len(c['devices']):raise ValueError('Invalid/duplicate device')
    if any(k not in ['CPU','GPU','NPU'] or not isinstance(v,int) or v<1 for k,v in c.get('threads_by_device',{}).items()):raise ValueError('Invalid device thread policy')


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
    if c['validation'].get('native_arm64_required') and (platform.machine().lower() not in ['arm64','aarch64'] or os.name!='nt'):
        p.error('This configuration requires native Windows ARM64 Python and OS; do not use x64 emulation')
    for k in ['runtime_commit','quantization']:
        if not c.get(k):p.error('Record '+k)
    model_hash=digest(c['model']);binary_hash=digest(c['binary'])
    native_reports={}
    if c['validation'].get('native_arm64_required'):
        for device in c['devices']:
            report_path=c['validation'].get('native_patch_reports',{}).get(device)
            if not report_path:p.error('Record a successful native patch report for '+device)
            report=json.loads(Path(report_path).read_text(encoding='utf-8-sig'))
            if not (report.get('stage')=='patch' and report.get('device')==device and report.get('patch_controls_passed')
                    and report.get('executable_sha256')==binary_hash and report.get('native_machine','').lower() in ['arm64','aarch64']):
                p.error('Native patch report does not validate this binary/device: '+device)
            native_reports[device]=dict(path=report_path,sha256=digest(report_path))
    runtime_files=[]
    for item in c.get('runtime_files',[]):
        actual=digest(item['path'])
        if actual!=item['sha256']:p.error('Runtime dependency hash mismatch: '+item['path'])
        runtime_files.append(dict(path=item['path'],sha256=actual))
    model_files=[{'path':c['model'],'sha256':model_hash}]
    for shard in c.get('additional_model_files',[]):
        actual=digest(shard['path'])
        if actual!=shard['sha256']:p.error('Additional shard hash mismatch')
        model_files.append({'path':shard['path'],'sha256':actual})
    if c.get('model_sha256')!=model_hash:p.error('Expected model SHA-256 must match actual file')
    identity=hashlib.sha256(json.dumps(c,sort_keys=True).encode()+model_hash.encode()+binary_hash.encode()+json.dumps(model_files+runtime_files,sort_keys=True).encode()+json.dumps(native_reports,sort_keys=True).encode()).hexdigest()
    a.output.mkdir(parents=True,exist_ok=True);dst=a.output/'results.json'
    if dst.exists():
        if not a.resume:p.error('Output exists; use --resume or a new output directory')
        data=json.loads(dst.read_text())
        if data['identity']!=identity:p.error('Resume configuration/model/binary mismatch')
    else:
        data=dict(schema_version=1,platform=c.get('platform','qualcomm'),identity=identity,started_utc=datetime.now(timezone.utc).isoformat(),
                  config=c,model_sha256=model_hash,model_files=model_files,runtime_files=runtime_files,native_patch_reports=native_reports,
                  native_environment=dict(os=platform.system(),machine=platform.machine(),python=sys.version),binary_sha256=binary_hash,cases=[])
    started=time.monotonic()
    blocked_devices=set()
    for device,capacity,cmd in plan:
        previous=[x for x in data['cases'] if x['device']==device and x['capacity']==capacity]
        if previous and (not a.retry_failed or previous[-1]['status']=='ok'):continue
        if device in blocked_devices:continue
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
        env.update(c.get('environment',{}))
        if c.get('backend')=='openvino':
            env={k:v for k,v in env.items() if not k.startswith('GGML_OPENVINO_')}
            env.update(GGML_OPENVINO_DEVICE=device,GGML_OPENVINO_STATEFUL_EXECUTION='0',GGML_OPENVINO_ENABLE_FALLBACK='0',GGML_OPENVINO_COMPILATION_NUM_THREADS='4')
        stdout_name='stdout.'+c.get('output_format','json')
        start=time.monotonic()
        try:
            with (directory/stdout_name).open('w') as out,(directory/'stderr.log').open('w') as err:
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
            case['initial_position_max']=[int(x) for x in re.findall(r'edge-lab: repetition=\d+ initial_position_max=(-?\d+)',log)]
            case['initial_history_tokens']=0 if case['initial_position_max']==[-1]*c['repetitions'] else None
            # Hardware placement remains a separate manual/software-evidence review.
            if case.get('returncode')==0:
                text=(directory/stdout_name).read_text()
                rows=([json.loads(line) for line in text.splitlines() if line.strip()]
                      if c.get('output_format','json')=='jsonl' else json.loads(text))
                if not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],dict):raise ValueError('Expected one decode-only object')
                samples=decode_samples(rows[0],c['decode_tokens'],c['repetitions'])
                if case['effective_capacity']!=capacity:raise ValueError('Capacity missing or rounded: keep unsupported')
                if c['validation'].get('empty_history_required') and case['initial_history_tokens']!=0:
                    raise ValueError('Missing empty-history evidence from patched benchmark')
                if c['validation'].get('workload_controls_required'):
                    expected=dict(n_batch=c['batch'],n_ubatch=c['microbatch'],n_threads=c.get('threads_by_device',{}).get(device,c['threads']),
                                  type_k=c['kv_k'],type_v=c['kv_v'],flash_attn=1 if c['flash_attention']=='on' else 0)
                    for key,value in expected.items():
                        if rows[0].get(key)!=value:raise ValueError('Effective workload control mismatch: '+key)
                case.update(status='ok',samples_tokens_s=samples,statistics=summarize(samples),raw_benchmark=rows[0])
        except (OSError,ValueError,KeyError) as e:case['error']=str(e)
        data['cases'].append(case)
        tmp=dst.with_suffix('.tmp');tmp.write_text(json.dumps(data,indent=2)+'\n');tmp.replace(dst)
        print(device,capacity,case['status'],flush=True)
        if case['status']!='ok' and c.get('stop_device_on_failure',False):blocked_devices.add(device)
    return 0 if len({(x['device'],x['capacity']) for x in data['cases'] if x['status']=='ok'})==len(plan) else 1


if __name__=='__main__':raise SystemExit(main())
