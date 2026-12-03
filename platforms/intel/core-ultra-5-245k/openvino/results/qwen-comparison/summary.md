# Qwen2.5 OpenVINO comparison

One pinned llama.cpp build; explicit OpenVINO target per process. Same GGUF per model. Context capacity fixed at 1024 by the accompanying source patch. Batch/microbatch 256, 14 host threads, f16 KV cache, flash attention on, stateless, NPU compilation threads capped at four, built-in warmup enabled, profiling disabled. No persistent compilation cache requested.

Prefill and decode are separate synthetic llama-bench tests; decode starts from its seed token, not a 256-token real prompt. Sampling is not part of this synthetic benchmark. Startup/compilation and warmup are excluded from reported timed samples but included in process wall time. The five samples are within one process, not five independent cold runs.

|Model|Requested device|Status|Test|Mean tok/s|Median tok/s|Sample SD|
|---|---|---|---|---:|---:|---:|
|qwen2.5:0.5b|CPU|ok|pp256|2080.962798|2085.79|10.560696|
|qwen2.5:0.5b|CPU|ok|tg128|73.70613|73.7677|0.149567|
|qwen2.5:0.5b|GPU|ok|pp256|2064.26046|2080.99|34.87618|
|qwen2.5:0.5b|GPU|ok|tg128|51.732239|51.9487|0.799402|
|qwen2.5:0.5b|NPU|ok|pp256|1291.753521|1281.41|26.822726|
|qwen2.5:0.5b|NPU|ok|tg128|28.157004|27.8563|0.625344|
|qwen2.5:1.5b|CPU|ok|pp256|641.616135|640.18|2.875053|
|qwen2.5:1.5b|CPU|ok|tg128|31.367782|31.3634|0.054825|
|qwen2.5:1.5b|GPU|ok|pp256|692.434304|683.779|22.339183|
|qwen2.5:1.5b|GPU|ok|tg128|29.38665|29.7571|0.801738|
|qwen2.5:1.5b|NPU|ok|pp256|470.124941|470.86|3.147236|
|qwen2.5:1.5b|NPU|ok|tg128|12.993083|12.982|0.062567|
|qwen2.5:3b-instruct-q4_K_M|CPU|ok|pp256|303.503511|303.713|0.618777|
|qwen2.5:3b-instruct-q4_K_M|CPU|ok|tg128|17.10105|17.1203|0.039123|
|qwen2.5:3b-instruct-q4_K_M|GPU|ok|pp256|348.066784|345.785|6.445954|
|qwen2.5:3b-instruct-q4_K_M|GPU|ok|tg128|17.29227|17.2184|0.272397|
|qwen2.5:3b-instruct-q4_K_M|NPU|ok|pp256|241.676128|240.95|1.049692|
|qwen2.5:3b-instruct-q4_K_M|NPU|ok|tg128|8.746983|8.71783|0.095767|
|qwen2.5:7b|CPU|ok|pp256|136.44393|136.396|0.26562|
|qwen2.5:7b|CPU|ok|tg128|7.786783|7.78675|0.011728|
|qwen2.5:7b|GPU|ok|pp256|164.158999|164.868|1.302381|
|qwen2.5:7b|GPU|ok|tg128|10.037036|10.0537|0.078927|
|qwen2.5:7b|NPU|ok|pp256|107.8325|107.93|0.217621|
|qwen2.5:7b|NPU|ok|tg128|2.832622|2.82908|0.009551|

Device selection logs and placement must be checked before interpreting a row as accelerator execution. Unsupported operations and CPU graph partitions are findings. NPU may requantize weights internally; matched files do not imply matched internal arithmetic. Memory is sampled process RSS, not accelerator allocation. No energy measurements. Historical Ollama measurements use another framework/backend and are not controlled speedup baselines.
