# Cleanup and migration inventory — before deletion

The effective root is the copied edge-ai-hardware-lab directory, not ai-harness. A grouped regular-file size inventory is in original-tree.json (paths only, no private source content). Initial apparent regular-file bytes: 57,431,107,034; disk usage approximately 55 GiB. No regular file has multiple hard links. Symlinks are virtual-environment Python/lib aliases and nested dependency library/firmware aliases; removal will not follow them. No root Git repository is readable: .git is an empty, protected directory. No root worktree/alternates/config exists in the exposed filesystem. Nested dependencies are ordinary self-contained Git checkouts with public upstreams. No external writes are needed.

The original private project and shared model cache are not exposed in this session. Their existence/content cannot be independently verified here. No operation targets either; deleting a copied file with link count one cannot delete an external original. The user states the original remains available. Private data are intentionally not archived into this public copy.

| Content inspected | Classification | Action |
|---|---|---|
| Root Exp*.py, exp*.py, test_pipeline.py | Financial product/query/RAG/tool orchestration; contents include private domain queries and datasets | Remove copy; no product source extracted |
| customized_system_prompt, shared_assets, financial CSV, training DOCX | Proprietary instructions, domain data and internal documentation | Remove copy |
| experiments/repeat_embedding_rag.py, summarize_embedding_rag.py, results | Domain benchmark repeats loading original private scripts/data, responses and prompts | Remove; do not relabel historical measurements |
| experiments/lora-single-query | Domain-specific training, adapters, merged weights, GGUFs, generated builds | Remove entire copied experiment |
| experiments/openvino source, patches, results | Hardware benchmarking, inference frameworks, successful/failed diagnostics | Migrate to Intel platform; retain all results with documented identity-only redactions |
| OpenVINO vendor/llama.cpp | MIT third-party source; one modified benchmark file and untracked compiled baseline | Preserve full diff, existing patches, license, exact commit; remove source/build tree |
| OpenVINO vendor/linux-npu-driver | Third-party driver/firmware, one untracked compiled intel-npu-smi | Preserve commit, licenses, binary hash; remove vendored source/binaries |
| executorch_test.py | Generic small-network XNNPACK smoke | Move common/smoke; output to ignored artifacts |
| executorch_qwen.py | Generic export example with financial default prompt | Move common/smoke; neutral prompt is a new workload, no historical timing claim |
| models | Generated ExecuTorch model and tokenizer exports | Record hashes/provenance; remove binaries/exports |
| .venv, .venv-lora, .venv-qwen, bytecode | Installed dependencies and generated caches | Remove copied environments; never touch external installations |
| .aws, .agents, .codex | Empty protected session-projected directories | Exclude from release; leave host-owned directories alone |

No commit, remote creation, push, cloud access or large model download is authorized by this cleanup.
