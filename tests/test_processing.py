import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from common.benchmarks.statistics import summarize, decode_samples
ROOT=Path(__file__).resolve().parents[1]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

class Processing(unittest.TestCase):
    def test_sample_statistics(self):
        s=summarize([1,2,3]);self.assertEqual(s['mean'],2);self.assertEqual(s['sample_stdev'],1)
        self.assertIsNone(summarize([2])['sample_stdev'])
        for samples in [[],[0],[float('nan')]]:
            with self.assertRaises(ValueError):summarize(samples)

    def test_decode_contract(self):
        self.assertEqual(decode_samples({'n_prompt':0,'n_gen':128,'samples_ns':[1e9,2e9]},128,2),[128,64])
        with self.assertRaises(ValueError):decode_samples({'n_prompt':10,'n_gen':128,'samples_ns':[1e9]},128,1)
        with self.assertRaises(ValueError):decode_samples({'n_prompt':0,'n_gen':128,'samples_ns':[]},128,5)

    def test_authoritative_import_and_flags(self):
        m=load('compare','comparisons/scripts/compare.py');intel=json.loads(m.INTEL.read_text())
        rows,flags=m.build(intel);self.assertEqual(len(rows),4)
        for row,capacity in zip(rows,intel['controls']['capacities']):
            source=next(c for c in intel['datasets']['NPU']['cases'] if c['effective_capacity']==capacity)
            self.assertEqual(row['intel_NPU_mean'],source['mean_tokens_s'])
            self.assertIsNone(row['qualcomm_NPU_mean'])
        q={'config':{'quantization':'Q4_0'},'model_sha256':'different','cases':[{'device':'NPU','capacity':256,'status':'failed','placement':{'verified':False}}]}
        _,flags=m.build(intel,q);self.assertTrue(any('Quantization' in s for s in flags));self.assertTrue(any('Placement' in s for s in flags))

    def test_command_controls(self):
        m=load('benchmark','platforms/qualcomm/snapdragon-x-elite/llamacpp/benchmark.py')
        c=json.loads((ROOT/'platforms/qualcomm/snapdragon-x-elite/llamacpp/benchmark_config.json').read_text());m.validate(c)
        cmd=m.command(c,'CPU',256);self.assertEqual(cmd[cmd.index('-p')+1],'0');self.assertEqual(cmd[cmd.index('-ngl')+1],'0')
        self.assertEqual(cmd[cmd.index('--device')+1],'none');self.assertNotIn('--ctx-size',cmd)
        c['threads']=0
        with self.assertRaises(ValueError):m.validate(c)
