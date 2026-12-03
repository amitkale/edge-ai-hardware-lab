"""Render completed Qwen OpenVINO runs as a comparison table and SVG plots."""
import argparse
from html import escape
import json
import os
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--generation-results', type=Path)
    args=parser.parse_args()
    data=json.loads((args.directory/'results.json').read_text())
    models=list(dict.fromkeys(c['model'] for c in data['cases']))
    lines=['# Qwen2.5: matched OpenVINO device comparison', '',
           f"Source commit: {data['source_commit']}. Same source GGUF per model; runtime representations can differ.", '',
           'Settings: context capacity 1024, batch and microbatch 256, 14 host threads, f16 KV cache, flash attention on, stateless execution, no persistent compilation cache requested. Prefill 256 tokens and decode 128 tokens are separate synthetic llama-bench workloads. Five timed repetitions follow built-in warmup. Decode starts with a synthetic seed token, without a 256-token prompt. Token sampling and text quality are outside this benchmark.', '',
           'Entries are mean tokens/s ± sample standard deviation. Repetitions are within one process, not independent cold runs.', '',
           '|Model|CPU prefill|iGPU prefill|NPU prefill|CPU decode|iGPU decode|NPU decode|',
           '|---|---:|---:|---:|---:|---:|---:|']
    for model in models:
        values=[]
        for phase in ['n_prompt','n_gen']:
            for device in ['CPU','GPU','NPU']:
                case=next((c for c in data['cases'] if c['model']==model and c['device']==device),None)
                test=next((t for t in (case or {}).get('benchmarks',[]) if t[phase]>0),None)
                values.append(f"{test['avg_ts']:.2f} ± {test['stddev_ts']:.2f}" if test and case['status']=='ok' else 'failed / not run')
        lines.append('|'+model.replace('qwen2.5:','')+'|'+'|'.join(values)+'|')
    lines += ['', '## Execution and resource evidence', '',
              '|Model|Device|Status|Process wall s|Sampled peak RSS GiB|Graph partitions|',
              '|---|---|---|---:|---:|---|']
    for c in data['cases']:
        p=c.get('placement_evidence',{})
        lines.append(f"|{c['model']}|{c['device']}|{c['status']}|{c['wall_seconds']:.1f}|{c['sampled_peak_rss_kib']/1024**2:.2f}|{', '.join(p.get('graph_splits',[]))}|")
    lines += ['', 'Process wall time includes model loading, graph compilation, warmups, measured iterations and teardown. It is not compilation time or time to first token. RSS is sampled at 0.2 s intervals and can miss brief peaks; it does not measure accelerator memory separately. Context, layer-offload and supported-operation evidence are retained in raw logs and results.json.', '',
              '## Interpretation limits', '',
              'These are backend-reported execution results. The built-in CPU backend remains linked for orchestration; full offload and graph partition logs must support any claim about model execution placement. The pinned NPU code sets NPUW_DEVICES=NPU, rather than permitting its wrapper to choose CPU. Runtime accumulator precision is not established.', '',
              'The 0.5B source has Q5_0, Q4_K, Q6_K, Q8_0 and F32 tensors; the other three files contain Q4_K, Q6_K and F32 tensors. CPU/GPU and NPU may convert or requantize these differently. This measures each backend’s supported deployment path from the same artifacts, rather than identical internal quantized arithmetic. No claim about output equivalence follows from throughput.', '',
              'Historical Ollama CPU/Vulkan numbers used different workloads and runtime paths. Do not interpret ratios against them as isolated OpenVINO speedups. Thread affinity, governor, background workload and thermals were not controlled; power was not measured. No model weights were downloaded or copied.', '',
              '## Reproduce', '',
              'Activate the existing OpenVINO environment, run ../../build_llama_openvino.sh, then run ../../qwen_openvino_benchmark.py with a fresh output directory. The build records its commit and applies ../../llama-bench-context.patch to set a minimum 1024-token capacity without automatic fitting. Reuse the recorded commit for exact reproduction; cloning a new default branch may produce different backend code. ../qwen-model-inspection.json records tensor types and source blob identities; manifest digests were not recomputed over all weight bytes.', '',
              '[Prefill plot](./prefill.svg) and [decode plot](./decode.svg). See results.json, results.csv and per-case stdout.txt/stderr.txt for raw evidence.']
    lines += ['', '## Observed decode means', '']
    for model in models:
        rates=[]
        for c in data['cases']:
            if c['model']==model and c['status']=='ok':
                t=next(t for t in c['benchmarks'] if t['n_gen']>0)
                rates.append((c['device'],t['avg_ts'],t['stddev_ts']))
        if rates:
            ordered=sorted(rates,key=lambda r:r[1],reverse=True)
            lines.append(f"- {model}: highest observed decode mean on {ordered[0][0]} ({ordered[0][1]:.2f} tokens/s).")
    lines += ['', 'For 3B, CPU and iGPU means are close relative to the observed sample variation; treat their decode difference as inconclusive. At 7B the iGPU has a clear observed throughput advantage in this run. NPU throughput is lower for each model under these settings. Energy and concurrent execution could change a placement decision and remain unmeasured. NPU process RSS is lower, but this does not isolate accelerator allocations or establish the cause.', '']
    if args.generation_results:
        generation=json.loads(args.generation_results.read_text())
        cases=generation['cases']
        succeeded=sum(c['status']=='ok' for c in cases)
        link=os.path.relpath(args.generation_results.with_name('summary.md'),args.directory)
        lines += ['## Real-prompt generation check', '',
                  f'{succeeded}/{len(cases)} requests returned nonempty text with successful process exits. Temperature 0, seed 42, context 1024, maximum 32 new tokens; one fixed ChatML prompt asking for a one-sentence dividend definition. These checks are separate from the synthetic throughput measurements.', '']
        for model in models:
            subset=[c for c in cases if c['model']==model]
            agreement=len({c['text'] for c in subset})==1 and len(subset)==3
            lines.append(f'- {model}: identical displayed completion across all three devices: {agreement}.')
        lines += ['', f'[Full generation outputs and limitations]({link}). Output differences can reflect runtime arithmetic, requantization and EOS decisions; their causes were not isolated. Some completions reached the token limit. Successful execution is not an accuracy result. The 0.5B CPU/iGPU answer describes dividends as being given in exchange for ownership, an imprecise formulation that illustrates why a task-specific quality evaluation is still needed. No perplexity, logits comparison or financial-answer benchmark was performed.', '']
    if args.generation_results:
        control=args.generation_results.with_name('3b-native-cpu-control.stdout.txt')
        if control.exists():
            lines += ['## 3B prefix diagnostic', '',
                      'The OpenVINO CPU/iGPU completion began with “-stepbystep”, while the NPU completion began with “改革发展”. A separate native llama.cpp CPU control used the same 3B file, prompt, context, greedy settings and token limit, with zero offloaded layers, device none and host-operation offload disabled. It also produced an unexpected prefix (“apatent”). Therefore this symptom is not exclusive to the OpenVINO backend. The artifact, tokenizer/template and numerical paths have not been isolated as causes. The control is excluded from all throughput tables.', '',
                      'Native CPU displayed completion:', '', control.read_text().strip(), '']
    (args.directory/'comparison.md').write_text('\n'.join(lines)+'\n')
    colors={'CPU':'#2563eb','GPU':'#059669','NPU':'#d97706'}
    for phase,title in [('n_prompt','Prefill: 256 synthetic tokens'),('n_gen','Decode: 128 synthetic tokens')]:
        rows=[]
        for c in data['cases']:
            for t in c.get('benchmarks',[]):
                if c['status']=='ok' and t[phase]>0:
                    rows.append((c['model'],c['device'],t['avg_ts'],t['stddev_ts']))
        maximum=max((mean+sd for _,_,mean,sd in rows),default=1)
        svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="570" viewBox="0 0 1000 570">',
             '<rect width="1000" height="570" fill="white"/>',f'<text x="20" y="30" font-family="sans-serif" font-size="20">{title}</text>',
             '<text x="20" y="55" font-family="sans-serif" font-size="13">Mean tokens/s; error bars = sample SD (five repetitions); context capacity 1024</text>']
        for i,(model,device,mean,sd) in enumerate(rows):
            y=90+i*36
            scale=650/maximum
            end=250+mean*scale
            lo,hi=250+max(0,mean-sd)*scale,250+(mean+sd)*scale
            svg += [f'<text x="20" y="{y+14}" font-family="sans-serif" font-size="13">{escape(model.replace("qwen2.5:",""))} {device}</text>',
                    f'<rect x="250" y="{y}" width="{mean*scale:.2f}" height="20" fill="{colors[device]}"/>',
                    f'<path d="M {lo:.2f} {y+10} H {hi:.2f} M {lo:.2f} {y+5} V {y+15} M {hi:.2f} {y+5} V {y+15}" stroke="black" fill="none"/>',
                    f'<text x="{max(end,hi)+8:.2f}" y="{y+14}" font-family="sans-serif" font-size="12">{mean:.2f}</text>']
        svg += ['</svg>']
        (args.directory/('prefill.svg' if phase=='n_prompt' else 'decode.svg')).write_text('\n'.join(svg))
    print(args.directory/'comparison.md')


if __name__=='__main__':
    main()
