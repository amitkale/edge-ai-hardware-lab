# Qwen2.5 OpenVINO comparison

One pinned llama.cpp build; explicit OpenVINO target per process. Same GGUF per model. Context capacity fixed at 1024 by the accompanying source patch. Batch/microbatch 256, 14 host threads, f16 KV cache, stateless, built-in warmup enabled, profiling disabled. No persistent compilation cache requested.

Prefill and decode are separate synthetic llama-bench tests; decode starts from its seed token, not a 256-token real prompt. Sampling is not part of this synthetic benchmark. Startup/compilation and warmup are excluded from reported timed samples but included in process wall time. The five samples are within one process, not five independent cold runs.

|Model|Requested device|Status|Test|Mean tok/s|Median tok/s|Sample SD|
|---|---|---|---|---:|---:|---:|
|qwen2.5:0.5b|CPU|ok|pp32|1202.551137|1202.55|0.0|
|qwen2.5:0.5b|CPU|ok|tg8|76.097548|76.0975|0.0|
|qwen2.5:0.5b|GPU|ok|pp32|716.377922|716.378|0.0|
|qwen2.5:0.5b|GPU|ok|tg8|32.104515|32.1045|0.0|
|qwen2.5:0.5b|NPU|failed|None|None|None|None|

Device selection logs and placement must be checked before interpreting a row as accelerator execution. Unsupported operations and CPU graph partitions are findings. NPU may requantize weights internally; matched files do not imply matched internal arithmetic. Memory is sampled process RSS, not accelerator allocation. No energy measurements. Historical Ollama measurements use another framework/backend and are not controlled speedup baselines.
