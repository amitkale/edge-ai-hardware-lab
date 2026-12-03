# Qwen2.5: matched OpenVINO device comparison

Source commit: 52f6e0247a5a7b0aecaa8e70ac128f6942899c4c. Same source GGUF per model; runtime representations can differ.

Settings: context capacity 1024, batch and microbatch 256, 14 host threads, f16 KV cache, flash attention on, stateless execution, no persistent compilation cache requested. Prefill 256 tokens and decode 128 tokens are separate synthetic llama-bench workloads. Five timed repetitions follow built-in warmup. Decode starts with a synthetic seed token, without a 256-token prompt. Token sampling and text quality are outside this benchmark.

Entries are mean tokens/s ± sample standard deviation. Repetitions are within one process, not independent cold runs.

|Model|CPU prefill|iGPU prefill|NPU prefill|CPU decode|iGPU decode|NPU decode|
|---|---:|---:|---:|---:|---:|---:|
|0.5b|2080.96 ± 10.56|2064.26 ± 34.88|1291.75 ± 26.82|73.71 ± 0.15|51.73 ± 0.80|28.16 ± 0.63|
|1.5b|641.62 ± 2.88|692.43 ± 22.34|470.12 ± 3.15|31.37 ± 0.05|29.39 ± 0.80|12.99 ± 0.06|
|3b-instruct-q4_K_M|303.50 ± 0.62|348.07 ± 6.45|241.68 ± 1.05|17.10 ± 0.04|17.29 ± 0.27|8.75 ± 0.10|
|7b|136.44 ± 0.27|164.16 ± 1.30|107.83 ± 0.22|7.79 ± 0.01|10.04 ± 0.08|2.83 ± 0.01|

## Execution and resource evidence

|Model|Device|Status|Process wall s|Sampled peak RSS GiB|Graph partitions|
|---|---|---|---:|---:|---|
|qwen2.5:0.5b|CPU|ok|14.4|1.49|1, 1|
|qwen2.5:0.5b|GPU|ok|19.0|1.36|1, 1|
|qwen2.5:0.5b|NPU|ok|31.0|0.76|1, 1|
|qwen2.5:1.5b|CPU|ok|29.8|3.36|1, 1|
|qwen2.5:1.5b|GPU|ok|33.7|2.78|1, 1|
|qwen2.5:1.5b|NPU|ok|71.9|1.23|1, 1|
|qwen2.5:3b-instruct-q4_K_M|CPU|ok|54.1|5.82|1, 1|
|qwen2.5:3b-instruct-q4_K_M|GPU|ok|56.1|4.02|1, 1|
|qwen2.5:3b-instruct-q4_K_M|NPU|ok|111.6|2.05|1, 1|
|qwen2.5:7b|CPU|ok|114.0|11.82|1, 1|
|qwen2.5:7b|GPU|ok|96.0|6.83|1, 1|
|qwen2.5:7b|NPU|ok|316.2|4.61|1, 1|

Process wall time includes model loading, graph compilation, warmups, measured iterations and teardown. It is not compilation time or time to first token. RSS is sampled at 0.2 s intervals and can miss brief peaks; it does not measure accelerator memory separately. Context, layer-offload and supported-operation evidence are retained in raw logs and results.json.

## Interpretation limits

These are backend-reported execution results. The built-in CPU backend remains linked for orchestration; full offload and graph partition logs must support any claim about model execution placement. The pinned NPU code sets NPUW_DEVICES=NPU, rather than permitting its wrapper to choose CPU. Runtime accumulator precision is not established.

The 0.5B source has Q5_0, Q4_K, Q6_K, Q8_0 and F32 tensors; the other three files contain Q4_K, Q6_K and F32 tensors. CPU/GPU and NPU may convert or requantize these differently. This measures each backend’s supported deployment path from the same artifacts, rather than identical internal quantized arithmetic. No claim about output equivalence follows from throughput.

Historical Ollama CPU/Vulkan numbers used different workloads and runtime paths. Do not interpret ratios against them as isolated OpenVINO speedups. Thread affinity, governor, background workload and thermals were not controlled; power was not measured. No model weights were downloaded or copied.

## Reproduce

Activate the existing OpenVINO environment, run ../../build_llama_openvino.sh, then run ../../qwen_openvino_benchmark.py with a fresh output directory. The build records its commit and applies ../../llama-bench-context.patch to set a minimum 1024-token capacity without automatic fitting. Reuse the recorded commit for exact reproduction; cloning a new default branch may produce different backend code. ../qwen-model-inspection.json records tensor types and source blob identities; manifest digests were not recomputed over all weight bytes.

[Prefill plot](./prefill.svg) and [decode plot](./decode.svg). See results.json, results.csv and per-case stdout.txt/stderr.txt for raw evidence.

## Observed decode means

- qwen2.5:0.5b: highest observed decode mean on CPU (73.71 tokens/s).
- qwen2.5:1.5b: highest observed decode mean on CPU (31.37 tokens/s).
- qwen2.5:3b-instruct-q4_K_M: highest observed decode mean on GPU (17.29 tokens/s).
- qwen2.5:7b: highest observed decode mean on GPU (10.04 tokens/s).

For 3B, CPU and iGPU means are close relative to the observed sample variation; treat their decode difference as inconclusive. At 7B the iGPU has a clear observed throughput advantage in this run. NPU throughput is lower for each model under these settings. Energy and concurrent execution could change a placement decision and remain unmeasured. NPU process RSS is lower, but this does not isolate accelerator allocations or establish the cause.

## Real-prompt generation check

12/12 requests returned nonempty text with successful process exits. Temperature 0, seed 42, context 1024, maximum 32 new tokens; one fixed ChatML prompt asking for a one-sentence dividend definition. These checks are separate from the synthetic throughput measurements.

- qwen2.5:0.5b: identical displayed completion across all three devices: False.
- qwen2.5:1.5b: identical displayed completion across all three devices: False.
- qwen2.5:3b-instruct-q4_K_M: identical displayed completion across all three devices: False.
- qwen2.5:7b: identical displayed completion across all three devices: False.

[Full generation outputs and limitations](../qwen-generation/summary.md). Output differences can reflect runtime arithmetic, requantization and EOS decisions; their causes were not isolated. Some completions reached the token limit. Successful execution is not an accuracy result. The 0.5B CPU/iGPU answer describes dividends as being given in exchange for ownership, an imprecise formulation that illustrates why a task-specific quality evaluation is still needed. No perplexity, logits comparison or financial-answer benchmark was performed.

## 3B prefix diagnostic

The OpenVINO CPU/iGPU completion began with “-stepbystep”, while the NPU completion began with “改革发展”. A separate native llama.cpp CPU control used the same 3B file, prompt, context, greedy settings and token limit, with zero offloaded layers, device none and host-operation offload disabled. It also produced an unexpected prefix (“apatent”). Therefore this symptom is not exclusive to the OpenVINO backend. The artifact, tokenizer/template and numerical paths have not been isolated as causes. The control is excluded from all throughput tables.

Native CPU displayed completion:

apatent
A dividend is a portion of a company's profits that is distributed to its shareholders as a form of compensation for their investment. [end of text]


## Generation logging limits

The completion executable uses normal log verbosity, which omits the selected-device initialization line. Targets were explicitly requested through the environment; detailed selection/offload/partition verification is retained for all twelve throughput cases in their verbose logs. Greedy sampling used temperature zero, with seed 42 requested; an RNG seed is not needed for greedy token selection. The completion logs also warn that a control-looking `</s>` token was not marked as a control token in the model metadata and is overridden by the loader. Its relationship to the unexpected prefixes was not established.
