# Real-prompt generation checks

Greedy generation, seed 42, maximum 32 new tokens, context 1024, batch/microbatch 256, flash attention on. A single request per model/device; process wall time includes compilation. Output agreement is a smoke check, not a quality benchmark. Model quantization may be transformed differently across devices.

## qwen2.5:0.5b / CPU (ok)

A dividend is a financial benefit that a company gives to its shareholders in exchange for its shares of ownership. [end of text]

## qwen2.5:0.5b / GPU (ok)

A dividend is a financial benefit that a company gives to its shareholders in exchange for its shares of ownership. When a company pays a dividend, it retains the

## qwen2.5:0.5b / NPU (ok)

A dividend is a financial distribution where a company pays out part or all of its profits to its shareholders in the form of cash or securities. [end of text]

## qwen2.5:1.5b / CPU (ok)

A dividend is a payment made by a company to its shareholders, typically in the form of cash, representing a portion of the company's profits distributed to investors.

## qwen2.5:1.5b / GPU (ok)

A dividend is a portion of a company's profits paid to shareholders as a return for their investment. [end of text]

## qwen2.5:1.5b / NPU (ok)

A dividend is a payment made by a corporation to its shareholders based on the company's profits. [end of text]

## qwen2.5:3b-instruct-q4_K_M / CPU (ok)

-stepbystep
A dividend is a portion of a company's profits distributed to its shareholders as a form of compensation for invested capital. [end of text]

## qwen2.5:3b-instruct-q4_K_M / GPU (ok)

-stepbystep
A dividend is a portion of a company's profits distributed to its shareholders as a form of compensation for invested capital. [end of text]

## qwen2.5:3b-instruct-q4_K_M / NPU (ok)

改革发展
A dividend is a payment made by a corporation to its shareholders, usually in the form of cash or additional shares, representing a portion of the profits.

## qwen2.5:7b / CPU (ok)

A dividend is a distribution of a portion of a company's profits to its shareholders. [end of text]

## qwen2.5:7b / GPU (ok)

A dividend is a distribution of a portion of a company's profits to its shareholders. [end of text]

## qwen2.5:7b / NPU (ok)

A dividend is a payment made by a corporation to its shareholders, typically out of the company's profits. [end of text]

## Separate 3B native CPU diagnostic

With the same file and prompt, zero offloaded layers, device none and host-operation offload disabled, native llama.cpp CPU also produced an unexpected prefix:

apatent
A dividend is a portion of a company's profits that is distributed to its shareholders as a form of compensation for their investment. [end of text]

This shows the prefix symptom is not exclusive to OpenVINO. Its cause remains unresolved; this control is not part of the throughput comparison.
