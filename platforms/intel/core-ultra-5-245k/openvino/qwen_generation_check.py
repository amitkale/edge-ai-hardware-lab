"""Real-prompt greedy generation checks; separate from synthetic speed results."""
import argparse
import json
import os
from pathlib import Path
from qwen_openvino_benchmark import ROOT, run

PROMPT = '<|im_start|>system\nYou are a helpful assistant.<|im_end|>\n<|im_start|>user\nDescribe a mountain in one sentence.<|im_end|>\n<|im_start|>assistant\n'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--models',nargs='+',default=['0.5b','1.5b','3b-instruct-q4_K_M','7b'])
    p.add_argument('--devices',nargs='+',default=['CPU','GPU','NPU'],choices=['CPU','GPU','NPU'])
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    out=args.output.resolve()
    if (out/'results.json').exists():
        p.error('Output already contains results; select a new directory')
    out.mkdir(parents=True,exist_ok=True)
    prompt_path=out/'prompt.txt'
    prompt_path.write_text(PROMPT)
    models=json.loads((ROOT/'results/qwen-model-inspection.json').read_text())
    cases=[]
    for tag in args.models:
        model=next(r for r in models if r['model']=='qwen2.5:'+tag)
        if os.environ.get('EDGE_MODEL_DIR'):
            model=dict(model,blob=str(Path(os.environ['EDGE_MODEL_DIR'])/Path(model['blob']).name))
        for device in args.devices:
            env={k:v for k,v in os.environ.items() if not k.startswith('GGML_OPENVINO_')}
            env.update(GGML_OPENVINO_DEVICE=device,GGML_OPENVINO_STATEFUL_EXECUTION='0',
                       GGML_OPENVINO_ENABLE_FALLBACK='0',GGML_OPENVINO_LOG_UNSUPPORTED_OPS='1',
                       GGML_OPENVINO_LOG_SUPPORTS_OP='1',GGML_OPENVINO_COMPILATION_NUM_THREADS='4')
            cmd=[str(ROOT/'vendor/llama.cpp/build-openvino/bin/llama-completion'),
                 '-m',model['blob'],'-c','1024','-b','256','-ub','256','-t','14','-ngl','99',
                 '-fa','on','-ctk','f16','-ctv','f16','--temp','0','--seed','42',
                 '-n','32','--no-display-prompt','--no-conversation','-f',str(prompt_path)]
            print('GENERATION START',tag,device,flush=True)
            result=run(cmd,env,out/(tag+'-'+device),1800)
            result.update(model=model['model'],device=device,text=Path(result['stdout']).read_text().strip())
            result['status']='ok' if result['returncode']==0 and result['text'] else 'failed'
            cases.append(result)
            (out/'results.json').write_text(json.dumps(dict(prompt=PROMPT,max_new_tokens=32,temperature=0,seed=42,cases=cases),indent=2)+'\n')
            lines=['# Real-prompt generation checks','',
                   'Greedy generation, seed 42, maximum 32 new tokens, context 1024, batch/microbatch 256, flash attention on. A single request per model/device; process wall time includes compilation. Output agreement is a smoke check, not a quality benchmark. Model quantization may be transformed differently across devices.', '']
            for case in cases:
                lines += [f"## {case['model']} / {case['device']} ({case['status']})",'',case['text'],'']
            (out/'summary.md').write_text('\n'.join(lines))
            print('GENERATION END',tag,device,result['status'],f"{result['wall_seconds']:.1f}s",flush=True)
    return 0 if all(c['status']=='ok' for c in cases) else 1


if __name__=='__main__':
    raise SystemExit(main())
