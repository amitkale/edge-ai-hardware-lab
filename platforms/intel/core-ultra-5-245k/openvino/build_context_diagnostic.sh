#!/usr/bin/env bash
set -euo pipefail
experiment_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "${experiment_dir}/build_llama_openvino.sh"
source_dir="${experiment_dir}/vendor/llama.cpp"
if ! grep -q 'AI_HARNESS_CONTEXT_CAPACITY' "${source_dir}/tools/llama-bench/llama-bench.cpp"; then
    if [[ ! -d "${source_dir}/baseline-bin-1024" ]]; then
        cp -a "${source_dir}/build-openvino/bin" "${source_dir}/baseline-bin-1024"
    fi
    git -C "$source_dir" apply --check "${experiment_dir}/llama-bench-capacity.patch"
    git -C "$source_dir" apply "${experiment_dir}/llama-bench-capacity.patch"
fi
cmake --build "${source_dir}/build-openvino" --target llama-bench --parallel 4
