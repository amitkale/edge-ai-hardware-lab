"""End-to-end mock process tests: no real model/runtime or hardware access."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
RUNNER=ROOT/'platforms/qualcomm/snapdragon-x-elite/llamacpp/benchmark.py'

@unittest.skipIf(os.name=='nt','Mock executable uses a POSIX shebang')
class Runner(unittest.TestCase):
    def test_incremental_resume_identity_and_failures(self):
        with tempfile.TemporaryDirectory() as d:
            t=Path(d);binary=t/'mock-bench';model=t/'mock-model';model.write_bytes(b'not-a-real-model')
            binary.write_text('#!'+sys.executable+'''\nimport json,os,sys
n=int(os.environ['AI_HARNESS_CONTEXT_CAPACITY'])
print('n_ctx = '+str(n),file=sys.stderr)
if n==512:raise SystemExit(7)
print(json.dumps([{'n_prompt':0,'n_gen':128,'samples_ns':[1000000000,2000000000]}]))
''');binary.chmod(0o755)
            c=json.loads((RUNNER.parent/'benchmark_config.json').read_text());c.update(binary=str(binary),model=str(model),model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),additional_model_files=[],runtime_commit='mock',devices=['CPU'],capacities=[256,512],repetitions=2,case_timeout_s=2,sweep_budget_s=10)
            c['validation']['capacity_patch_verified']=True
            config=t/'config.json';config.write_text(json.dumps(c));out=t/'out'
            cmd=[sys.executable,str(RUNNER),'--config',str(config),'--output',str(out),'--execute']
            a=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(a.returncode,1,a.stderr)
            data=json.loads((out/'results.json').read_text());self.assertEqual([x['status'] for x in data['cases']],['ok','failed'])
            self.assertAlmostEqual(data['cases'][0]['statistics']['mean'],96)
            self.assertIsNone(data['cases'][0]['metrics']['compile_s']);self.assertFalse(data['cases'][0]['placement']['verified'])
            subprocess.run(cmd+['--resume'],capture_output=True,check=False)
            self.assertEqual(len(json.loads((out/'results.json').read_text())['cases']),2)
            c['threads']=5;config.write_text(json.dumps(c));a=subprocess.run(cmd+['--resume'],capture_output=True,text=True)
            self.assertNotEqual(a.returncode,0);self.assertIn('mismatch',a.stderr)

    def test_timeout_is_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            t=Path(d);binary=t/'sleep-bench';model=t/'model';model.write_bytes(b'model')
            binary.write_text('#!'+sys.executable+'\nimport time\ntime.sleep(20)\n');binary.chmod(0o755)
            c=json.loads((RUNNER.parent/'benchmark_config.json').read_text());c.update(binary=str(binary),model=str(model),model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),additional_model_files=[],runtime_commit='mock',devices=['CPU'],capacities=[256],case_timeout_s=1,sweep_budget_s=5)
            c['validation']['capacity_patch_verified']=True
            config=t/'c.json';config.write_text(json.dumps(c));out=t/'out'
            a=subprocess.run([sys.executable,str(RUNNER),'--config',str(config),'--output',str(out),'--execute'],capture_output=True,text=True,timeout=5)
            self.assertEqual(a.returncode,1,a.stderr);self.assertEqual(json.loads((out/'results.json').read_text())['cases'][0]['status'],'timeout')
