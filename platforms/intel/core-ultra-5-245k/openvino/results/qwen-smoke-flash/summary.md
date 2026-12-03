# Qwen2.5 OpenVINO comparison

One pinned llama.cpp build; explicit OpenVINO target per process. Same GGUF per model. Context capacity fixed at 1024 by the accompanying source patch. Batch/microbatch 256, 14 host threads, f16 KV cache, flash attention on, stateless, NPU compilation threads capped at four, built-in warmup enabled, profiling disabled. No persistent compilation cache requested.

Prefill and decode are separate synthetic llama-bench tests; decode starts from its seed token, not a 256-token real prompt. Sampling is not part of this synthetic benchmark. Startup/compilation and warmup are excluded from reported timed samples but included in process wall time. The five samples are within one process, not five independent cold runs.

|Model|Requested device|Status|Test|Mean tok/s|Median tok/s|Sample SD|
|---|---|---|---|---:|---:|---:|
|qwen2.5:0.5b|CPU|ok|pp32|1236.210554|1236.21|0.0|
|qwen2.5:0.5b|CPU|ok|tg8|73.3119|73.3119|0.0|
|qwen2.5:0.5b|GPU|ok|pp32|680.827684|680.828|0.0|
|qwen2.5:0.5b|GPU|ok|tg8|34.32712|34.3271|0.0|
|qwen2.5:0.5b|NPU|ok|pp32|165.382556|165.383|0.0|
|qwen2.5:0.5b|NPU|ok|tg8|26.698776|26.6988|0.0|

Device selection logs and placement must be checked before interpreting a row as accelerator execution. Unsupported operations and CPU graph partitions are findings. NPU may requantize weights internally; matched files do not imply matched internal arithmetic. Memory is sampled process RSS, not accelerator allocation. No energy measurements. Historical Ollama measurements use another framework/backend and are not controlled speedup baselines.
