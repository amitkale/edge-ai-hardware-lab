#!/usr/bin/env bash
# Build only; never installs packages, drivers, or model artifacts.
set -euo pipefail
source "${OPENVINO_VENV:?Set OPENVINO_VENV}/bin/activate"
experiment_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source_dir="${experiment_dir}/vendor/llama.cpp"
source_revision="52f6e0247a5a7b0aecaa8e70ac128f6942899c4c"
for tool in git cmake ninja g++; do
    command -v "$tool" >/dev/null || { echo "Missing prerequisite: $tool" >&2; exit 2; }
done
openvino_cmake_dir="$(python -c 'from pathlib import Path; import openvino; print(Path(openvino.__file__).parent / "cmake")')"
openvino_lib_dir="$(python -c 'from pathlib import Path; import openvino; print(Path(openvino.__file__).parent / "libs")')"
mkdir -p "${experiment_dir}/vendor" "${experiment_dir}/artifacts/build-evidence"
if [[ ! -d "${source_dir}/.git" ]]; then
    git clone --depth 1 https://github.com/ggml-org/llama.cpp.git "$source_dir"
    git -C "$source_dir" fetch --depth 1 origin "$source_revision"
    git -C "$source_dir" checkout --detach "$source_revision"
fi
if [[ "$(git -C "$source_dir" rev-parse HEAD)" != "$source_revision" ]]; then
    echo "Existing checkout differs from the pinned experiment revision; leaving it unchanged." >&2
    exit 2
fi
if ! grep -q 'ai-harness: matched context capacity' "${source_dir}/tools/llama-bench/llama-bench.cpp"; then
    git -C "$source_dir" apply --check "${experiment_dir}/llama-bench-context.patch"
    git -C "$source_dir" apply "${experiment_dir}/llama-bench-context.patch"
fi
# Record the exact checkout; never pull/update an existing checkout implicitly.
git -C "$source_dir" rev-parse HEAD > "${experiment_dir}/artifacts/build-evidence/llama-source-commit.txt"
cmake -S "$source_dir" -B "${source_dir}/build-openvino" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DGGML_OPENVINO=ON \
    -DOpenVINO_DIR="$openvino_cmake_dir" \
    -DCMAKE_BUILD_RPATH="$openvino_lib_dir" \
    -DLLAMA_BUILD_TESTS=OFF
cmake --build "${source_dir}/build-openvino" --target llama-bench llama-cli llama-completion --parallel 4
"${source_dir}/build-openvino/bin/llama-bench" --help > "${experiment_dir}/artifacts/build-evidence/llama-bench-help.txt" 2>&1
"${source_dir}/build-openvino/bin/llama-cli" --list-devices > "${experiment_dir}/artifacts/build-evidence/llama-devices.txt" 2>&1
