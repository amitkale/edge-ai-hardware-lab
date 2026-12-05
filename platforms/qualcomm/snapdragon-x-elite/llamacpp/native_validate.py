"""Bounded native smoke/patch checks; never enables the primary benchmark gate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import time

EXE_HASH='e41e66fc460cd926895e2264cb002f3602d1f1bdde167501a879bfc306aca051'
SMALL_MODEL_HASH='7671c0c304e6ce5a7fc577bcb12aba01e2c155cc2efd29b2213c95b18edaf6ed'


def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def check_case(row, log, case):
    caps=[int(x) for x in re.findall(r'n_ctx\s*=\s*(\d+)',log)]
    positions=[int(x) for x in re.findall(r'edge-lab: repetition=\d+ initial_position_max=(-?\d+)',log)]
    expected=dict(n_prompt=case['prompt'],n_gen=case['generate'],n_depth=case['depth'],
                  n_batch=256,n_ubatch=256,n_threads=case['threads'],type_k='f16',type_v='f16',flash_attn=1)
    for key,value in expected.items():
        if row.get(key)!=value:raise ValueError('Effective control mismatch: '+key)
    if not caps or caps[-1]!=case['capacity']:raise ValueError('Effective capacity differs or is absent')
    if positions!=[case['depth']-1]:raise ValueError('Initial occupancy differs or is absent')
    samples=row.get('samples_ns',[])
    if len(samples)!=1 or samples[0]<=0:raise ValueError('Expected one positive sample')
    return dict(effective_capacity=caps[-1],initial_position_max=positions[0],
                initial_history_tokens=case['depth'],offloaded_layers=re.findall(r'offloaded (\d+)/(\d+) layers',log),
                scheduler_partitions=re.findall(r'graph: nodes = \d+, splits = (\d+)',log))


def parse_rows(text, output_format):
    """Parse complete records; never repair truncated JSON."""
    rows = ([json.loads(line) for line in text.splitlines() if line.strip()]
            if output_format == "jsonl" else json.loads(text))
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise ValueError("Expected exactly one diagnostic object")
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',choices=['smoke','patch'],required=True)
    p.add_argument('--device',choices=['CPU','GPU','NPU'],required=True)
    p.add_argument('--device-id',help='Exact GPU/HTP device ID from native --list-devices')
    p.add_argument('--runtime',type=Path,default=Path('artifacts/runtime'))
    p.add_argument('--model',type=Path,default=Path('artifacts/models/qwen2.5-0.5b-instruct-q4_0.gguf'))
    p.add_argument('--model-sha256',default=SMALL_MODEL_HASH)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--output-format',choices=['json','jsonl'],default='json',help='Explicit format; JSONL avoids the observed native array-footer loss')
    p.add_argument('--plan-only',action='store_true')
    a=p.parse_args()
    if a.threads<1:p.error('Positive thread count required')
    if a.device!='CPU' and not a.device_id:p.error('Supply the enumerated device ID; no assumed GPU/NPU alias')
    tests=[dict(name='empty-256',capacity=256,prompt=0,generate=8,depth=0,threads=a.threads)]
    if a.stage=='patch':
        tests += [dict(name='empty-512',capacity=512,prompt=0,generate=8,depth=0,threads=a.threads),
                  dict(name='occupied-512',capacity=512,prompt=0,generate=8,depth=16,threads=a.threads)]
        if a.device=='CPU':tests += [dict(name='prefill-control',capacity=256,prompt=16,generate=0,depth=0,threads=a.threads)]
    if a.plan_only:
        print(json.dumps(dict(stage=a.stage,device=a.device,cases=tests,capacity_patch_verified=False),indent=2));return 0
    if os.name!='nt' or platform.machine().lower() not in ['arm64','aarch64']:
        p.error('Native Windows ARM64 Python is required; no Ubuntu or x64 emulation execution')
    binary=(a.runtime/'bin/llama-bench.exe').resolve()
    if digest(binary)!=EXE_HASH:p.error('Executable differs from the verified returned candidate')
    if digest(a.model)!=a.model_sha256:p.error('Model hash mismatch')
    manifest=json.loads((a.runtime/'build-manifest.json').read_text(encoding='utf-8-sig'))
    for row in manifest['files']:
        if Path(row['path']).name!=row['path']:p.error('Unsafe manifest filename')
        if digest(a.runtime/'bin'/row['path'])!=row['sha256']:p.error('Runtime hash mismatch')
    if a.output.exists():p.error('Choose a fresh output directory')
    a.output.mkdir(parents=True)
    data=dict(output_format=a.output_format,stage=a.stage,device=a.device,device_id=a.device_id,native_machine=platform.machine(),
              executable_sha256=EXE_HASH,model_sha256=a.model_sha256,source_commit=manifest['source_commit'],
              case_timeout_s=90,stage_budget_s=300,cases=[],native_inference=False,
              patch_controls_passed=False,placement_verified=False,capacity_patch_verified=False,
              note='Diagnostic samples only. No configuration gate is modified. Review native placement separately before primary measurements.')
    def save():(a.output/'validation.json').write_text(json.dumps(data,indent=2)+'\n')
    save();started=time.monotonic()
    for case in tests:
        if time.monotonic()-started>=270:break
        directory=a.output/case['name'];directory.mkdir()
        cmd=[str(binary),'-m',str(a.model.resolve()),'-p',str(case['prompt']),'-n',str(case['generate']),
             '-d',str(case['depth']),'-r','1','-b','256','-ub','256','-t',str(a.threads),
             '-ngl','0' if a.device=='CPU' else '99','--device','none' if a.device=='CPU' else a.device_id,
             '-ctk','f16','-ctv','f16','-fa','on','-o',a.output_format,'--offline','-v']
        env=os.environ.copy();env['AI_HARNESS_CONTEXT_CAPACITY']=str(case['capacity'])
        env['PATH']=str(binary.parent)+os.pathsep+env.get('PATH','')
        record=dict(case,command=cmd,status='failed',capacity_environment=case['capacity'])
        stdout_name='stdout.'+a.output_format
        before=time.monotonic()
        try:
            with (directory/stdout_name).open('w',encoding='utf-8') as out,(directory/'stderr.log').open('w',encoding='utf-8') as err:
                proc=subprocess.Popen(cmd,stdout=out,stderr=err,env=env)
                try:record['returncode']=proc.wait(timeout=min(90,300-(time.monotonic()-started)))
                except subprocess.TimeoutExpired:
                    subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
                    proc.kill();proc.wait();record['status']='timeout'
            if record.get('returncode')==0:
                rows=parse_rows((directory/stdout_name).read_text(encoding='utf-8'),a.output_format)
                if len(rows)!=1:raise ValueError('Expected exactly one diagnostic row')
                log=(directory/'stderr.log').read_text(encoding='utf-8',errors='replace')
                record.update(evidence=check_case(rows[0],log,case),raw_benchmark=rows[0],status='controls-passed-placement-unverified')
        except (OSError,ValueError,KeyError) as exc:record['error']=str(exc)
        record['wall_seconds']=time.monotonic()-before;data['cases'].append(record);save()
        print(a.device,case['name'],record['status'],flush=True)
        if record['status']!='controls-passed-placement-unverified':return 1
    complete=len(data['cases'])==len(tests)
    data['native_inference']=complete
    data['patch_controls_passed']=complete and a.stage=='patch'
    save();return 0 if complete else 1


if __name__=='__main__':raise SystemExit(main())
