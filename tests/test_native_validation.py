"""Static inspection and capacity/occupancy evidence checks, without Windows execution."""
import importlib.util
from pathlib import Path
import struct
import unittest

ROOT=Path(__file__).resolve().parents[1]


def load(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/'platforms/qualcomm/snapdragon-x-elite/llamacpp'/file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


class NativeValidation(unittest.TestCase):
    def test_arm64_pe_imports_and_not_arm64ec(self):
        m=load('candidate_pe','verify_candidate.py')
        image=bytearray(1024);image[:2]=b'MZ';struct.pack_into('<I',image,0x3c,0x80)
        image[0x80:0x84]=b'PE\0\0';struct.pack_into('<HH',image,0x84,0xaa64,1)
        struct.pack_into('<H',image,0x94,240);opt=0x98;struct.pack_into('<H',image,opt,0x20b)
        struct.pack_into('<I',image,opt+60,512)
        struct.pack_into('<II',image,opt+120,0x1000,40)
        struct.pack_into('<IIII',image,opt+240+8,512,0x1000,512,512)
        struct.pack_into('<IIIII',image,512,0x1060,0,0,0x1040,0x1060)
        image[576:588]=b'runtime.dll\0';struct.pack_into('<Q',image,608,0x1080)
        image[642:651]=b'exported\0'
        parsed=m.pe(bytes(image));self.assertEqual(parsed['machine'],'0xaa64')
        self.assertEqual(parsed['imports'],{'runtime.dll':['exported']})
        struct.pack_into('<H',image,0x84,0xa641)
        self.assertEqual(m.pe(bytes(image))['machine'],'0xa641')

    def test_archive_path_normalization_rejects_traversal(self):
        m=load('candidate_paths','verify_candidate.py')
        self.assertEqual(m.safe_name('bin\\llama-bench.exe'),'bin/llama-bench.exe')
        for value in ['../escape','bin/../../escape','C:/escape','/escape']:
            with self.assertRaises(ValueError):m.safe_name(value)

    def test_formats_reject_incomplete_or_multiple_records(self):
        m=load("native_formats","native_validate.py")
        self.assertEqual(m.parse_rows('[ {"samples_ns":[123]} ]',"json"),[{"samples_ns":[123]}])
        self.assertEqual(m.parse_rows('{"samples_ns":[123]}\n',"jsonl"),[{"samples_ns":[123]}])
        for text,fmt in [('[ {"samples_ns":[123]}',"json"),('{"samples_ns":[123]',"jsonl"),("{}\n{}\n","jsonl"),("[]","json")]:
            with self.assertRaises(ValueError):m.parse_rows(text,fmt)

    def test_capacity_and_occupancy_are_separate(self):
        m=load('native_checks','native_validate.py')
        row=dict(n_prompt=0,n_gen=8,n_depth=16,n_batch=256,n_ubatch=256,n_threads=4,type_k='f16',type_v='f16',flash_attn=1,samples_ns=[1234])
        case=dict(capacity=512,prompt=0,generate=8,depth=16,threads=4)
        log='n_ctx = 512\nedge-lab: repetition=1 initial_position_max=15\n'
        self.assertEqual(m.check_case(row,log,case)['initial_history_tokens'],16)
        with self.assertRaises(ValueError):m.check_case(row,log.replace('=15','=-1'),case)
        with self.assertRaises(ValueError):m.check_case(row,log.replace('512','1024'),case)


if __name__=='__main__':unittest.main()
