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

    def test_shared_reference_and_verified_placement_gate(self):
        m=load('compare_shared','comparisons/scripts/compare.py')
        historical=json.loads(m.INTEL.read_text());cases=[]
        for device,data in historical['datasets'].items():
            for c in data['cases']:
                cases.append(dict(c,device=device,capacity=c['effective_capacity'],
                                  placement={'verified':True,'cpu_fallback':False},
                                  statistics={'mean':c['mean_tokens_s'],'sample_stdev':c['stdev_tokens_s']}))
        c=json.loads((ROOT/'platforms/qualcomm/snapdragon-x-elite/llamacpp/benchmark_config.json').read_text())
        c['quantization']='Q4_K_M'
        c['unsupported_devices']={'GPU':'CPU embedding lookup in placement diagnostic'}
        shared={'config':c,'cases':cases,'model_sha256':historical['controls']['model_digest'].removeprefix('sha256:')}
        rows,flags=m.build(shared,shared)
        self.assertEqual(rows[0]['intel_CPU_mean'],rows[0]['qualcomm_CPU_mean'])
        self.assertFalse(any('Quantization' in f for f in flags))
        self.assertTrue(any('Qualcomm GPU N/A: CPU embedding lookup' in f for f in flags))
        self.assertIsNone(rows[0]['qualcomm_GPU_mean'])
        cases[0]['placement']['verified']=False
        rows,_=m.build(historical,shared)
        self.assertIsNone(rows[0]['qualcomm_CPU_mean'])
        with tempfile.TemporaryDirectory() as d:
            import xml.etree.ElementTree as ET
            output=Path(d)/'plot.svg';m.plot(rows,output,normalized=True)
            self.assertEqual(ET.parse(output).getroot().tag,'{http://www.w3.org/2000/svg}svg')

    def test_amd_placement_gate_and_plot(self):
        m=load('compare_amd','comparisons/scripts/compare.py')
        intel=json.loads((ROOT/'comparisons/results/matched-q4_0-2026-12-05/intel-reviewed.json').read_text())
        amd=json.loads(json.dumps(intel));amd['platform']='amd'
        amd['cases']=[c for c in amd['cases'] if c['device']=='GPU']
        rows,flags=m.build(intel,amd=amd)
        self.assertEqual(rows[0]['amd_GPU_mean'],rows[0]['intel_GPU_mean'])
        amd['cases'][0]['placement']['cpu_fallback']=True
        rows,flags=m.build(intel,amd=amd)
        self.assertIsNone(rows[0]['amd_GPU_mean'])
        self.assertTrue(any('AMD GPU placement/fallback' in f for f in flags))
        amd['cases'][1]['effective_capacity']=256
        rows,_=m.build(intel,amd=amd)
        self.assertIsNone(rows[1]['amd_GPU_mean'])
        amd['model_files'][1]['sha256']='different'
        _,flags=m.build(intel,amd=amd)
        self.assertTrue(any('AMD model shard hashes differ' in f for f in flags))
        with tempfile.TemporaryDirectory() as d:
            import xml.etree.ElementTree as ET
            path=Path(d)/'plot.svg';m.plot(rows,path)
            self.assertEqual(ET.parse(path).getroot().tag,'{http://www.w3.org/2000/svg}svg')

    def test_amd_scheduler_placement(self):
        m=load('amd_runner','platforms/amd/radeon-rx-7900-xt/vulkan/run.py')
        self.assertFalse(m.placement('', 'Vulkan1'))
        self.assertFalse(m.placement('## SPLIT #0: CPU # 0 inputs\n## SPLIT #1: Vulkan1 # 2 inputs', 'Vulkan1'))
        self.assertTrue(m.placement('## SPLIT #0: Vulkan1 # 2 inputs', 'Vulkan1'))
        c=json.loads((ROOT/'platforms/amd/radeon-rx-7900-xt/vulkan/benchmark_config.json').read_text())
        cmd=m.BENCH.command(c,'GPU',256)
        self.assertEqual(cmd[cmd.index('-ot')+1],'token_embd.weight=Vulkan1')
