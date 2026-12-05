# Third-party dependencies and distribution

| Dependency | Upstream / exact reference | License / retained changes | Reproduction |
|---|---|---|---|
| llama.cpp Intel | https://github.com/ggml-org/llama.cpp — 52f6e0247a5a7b0aecaa8e70ac128f6942899c4c | MIT; context then capacity patches; complete working diff and notice in dependency-provenance | Intel build_llama_openvino.sh then build_context_diagnostic.sh |
| llama.cpp AMD Vulkan | Same 52f6e0247a5a7b0aecaa8e70ac128f6942899c4c revision and patches as Intel | MIT; no upstream code changes beyond retained context patches | Separate Release build with GGML_VULKAN=ON and GGML_OPENVINO=OFF; [reproduction](../platforms/amd/radeon-rx-7900-xt/README.md) |
| Mesa RADV / Vulkan loader / shader tools | Active Mesa 26.2.4; package versions and driver hash in AMD results | Upstream licenses apply; no drivers or shader-tool binaries redistributed | Use system Vulkan loader, RADV, glslc and SPIR-V headers |
| Intel Linux NPU driver | https://github.com/intel/linux-npu-driver — ad10c532ab076ecd89473366a8e488a2944d524b (1.39.1) | MIT source notice retained; firmware has separate terms; no firmware redistributed | Obtain signed supported distribution through upstream releases; no driver installation automated |
| OpenVINO | https://github.com/openvinotoolkit/openvino — historical Python 2026.4.1 | Apache-2.0 upstream; not vendored | Install separately in a chosen venv; expose OpenVINO CMake package |
| NumPy | https://github.com/numpy/numpy — historical 2.5.5 | BSD-3-Clause; not vendored | Intel precision dependency; package versions preserved in results |
| GenieX | https://github.com/qualcomm/GenieX — v0.12.0 | BSD-3-Clause source notice retained; SDK bundled components may carry additional terms | Hash-pinned official Windows ARM64 benchmark ZIP in bootstrap config |
| llama.cpp Snapdragon | https://github.com/ggml-org/llama.cpp — 93cf736a8d1d46aa922e27eb64aa712bcd5ebc30 | MIT; separate context-capacity.patch against GenieX submodule | prepare_source.py; Windows build integration requires native toolchain validation |
| geniex-qairt-plugin | https://github.com/qualcomm/geniex-qairt-plugin — 7af06c45ad99c261d791844bcd67fb08655789b9 | Review plugin and proprietary runtime notices; no binaries redistributed | GenieX v0.12.0 release notes identify QAIRT 2.51; exact runtime confirmed on device |
| ExecuTorch / optimum-executorch / PyTorch | https://github.com/pytorch/executorch ; https://github.com/huggingface/optimum-executorch ; https://github.com/pytorch/pytorch | Upstream BSD/Apache notices apply; no upstream source bundled | Optional common/smoke examples; original environment version lock was not recorded, so not a pinned historical reproduction |
| Qwen2.5 0.5B/7B Instruct GGUF | Official Qwen Hugging Face repos, exact revisions/hashes in models.json | Apache-2.0 model terms; no weights redistributed | acquire_model.py prints plan; --download is explicit |

The untracked linux-npu-driver/intel-npu-smi was an ELF binary, not missing source; its hash is retained. The untracked llama baseline directory contained compiled libraries/executables. All tracked source modifications are reproduced exactly by the two Intel patches; no additional custom extension was lost.

Keep upstream notices when redistributing substantial patched source. No source tree, SDK installer, firmware, model weight or compiled runtime is committed here. A source license does not automatically authorize redistribution of every SDK component or compiled model. Users obtain Qualcomm packages from the official provider and review the applicable download/bundle terms. The root license decision does not relicense third-party material.
