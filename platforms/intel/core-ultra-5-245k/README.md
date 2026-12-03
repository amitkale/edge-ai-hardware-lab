# Intel Core Ultra 5 245K

[OpenVINO experiments](openvino/README.md) retain original names, results, unsupported configurations, smoke failures, precision checks and context diagnostics. The primary result is [Qwen2.5 7B decode versus allocated context capacity](openvino/results/qwen-context-comparison/summary.md).

From the repository root, create your own OpenVINO environment and install the historical versions if available:

```bash
python3 -m venv artifacts/openvino-venv
source artifacts/openvino-venv/bin/activate
python -m pip install openvino==2026.4.1 numpy==2.5.5
export OPENVINO_VENV="$VIRTUAL_ENV"
bash platforms/intel/core-ultra-5-245k/openvino/build_context_diagnostic.sh
```

Prerequisites: Git, CMake, Ninja, a C++ compiler, supported Intel GPU/NPU drivers and a suitable Python version. Exact driver/device evidence is retained in historical results. No system packages/drivers are installed automatically. Patches apply in context-then-capacity order. Build discovery writes under ignored artifacts, never over historical logs. A context-only baseline build is available through build_llama_openvino.sh.

Locate the existing Ollama GGUF blob using the public manifest digest and verify its actual SHA-256. The historical inspection did not recompute the payload digest. Override the single-model diagnostic path without modifying published evidence:

```bash
export EDGE_MODEL_PATH=/your/model/storage/qwen2.5-7b.gguf
python platforms/intel/core-ultra-5-245k/openvino/qwen_context_diagnostic.py --device CPU --output artifacts/intel-new-cpu
```

For multi-model runners set EDGE_MODEL_DIR to a directory containing the digest-named model files recorded in qwen-model-inspection.json. Standard system Ollama storage remains the documented historical default; no model acquisition is implicit.

For the new matched Q4_0 series, acquire both pinned shards using scripts/acquire_model.py. Edit a local copy of openvino/matched-q4_0-config.json: set model path/hash, validate capacity patch, select a measured host-thread policy and increase the case budget only deliberately. Run it with the shared prepared capacity runner:

```bash
python3 platforms/qualcomm/snapdragon-x-elite/llamacpp/benchmark.py --config artifacts/intel-q4_0.local.json --output artifacts/intel-q4_0
# Inspect dry-run; add --execute only after model/hash/build validation.
```

No new Intel inference was run during repository migration. Re-rendering summary tables does not create new measurements.

## December revalidation

[Revalidation outcome and historical comparison](openvino/results/qwen-context-revalidation-2026-12-03/revalidation.md) · [Measured grid and plots](openvino/results/qwen-context-revalidation-2026-12-03/summary.md).

Use the repository-local environment for the historical Q4_K_M comparison:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r platforms/intel/core-ultra-5-245k/openvino/requirements.txt
export OPENVINO_VENV="$PWD/.venv"
bash platforms/intel/core-ultra-5-245k/openvino/build_context_diagnostic.sh
export EDGE_MODEL_PATH="$PWD/artifacts/qwen2.5-7b-instruct-q4_k_m.gguf"
for device in CPU GPU NPU; do
  .venv/bin/python platforms/intel/core-ultra-5-245k/openvino/qwen_context_diagnostic.py \
    --device "$device" --output "artifacts/intel-revalidation-2026-12-03/$device" || break
done
.venv/bin/python platforms/intel/core-ultra-5-245k/openvino/publish_context_revalidation.py \
  --input artifacts/intel-revalidation-2026-12-03 \
  --output platforms/intel/core-ultra-5-245k/openvino/results/qwen-context-revalidation-2026-12-03
```

Choose a new output directory for subsequent runs. Run inference on the host with GPU/NPU device access: a restricted agent sandbox may enumerate only CPU even when all three devices work on the host. Ollama's iGPU setting does not control this direct OpenVINO benchmark. The publisher checks all 12 cases before copying identity-redacted evidence; local original logs remain under ignored artifacts. Model payload SHA-256 is now recomputed and checked against the historical manifest digest before each device sweep.
