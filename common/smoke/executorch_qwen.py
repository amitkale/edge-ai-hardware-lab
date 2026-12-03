"""Export Qwen2.5-0.5B-Instruct for XNNPACK CPU, then generate text.

First run: python executorch_qwen.py --export
Later runs: python executorch_qwen.py --prompt "Describe a mountain."
Requires Hugging Face optimum-executorch in addition to executorch.
"""

import argparse
import os
from pathlib import Path
import time

# Set before importing PyTorch or the exporter: this experiment uses CPU.
os.environ["CUDA_VISIBLE_DEVICES"] = ""

MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"
OUTPUT_DIR = Path(os.environ.get("EDGE_MODEL_DIR", "artifacts/models")) / "qwen2.5-0.5b-executorch"
CONTEXT_LENGTH = 256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true", help="Download and export model")
    parser.add_argument("--prompt", default="Describe a mountain in two short sentences.")
    parser.add_argument("--max-new-tokens", type=int, default=64)
    args = parser.parse_args()
    if args.max_new_tokens < 1:
        parser.error("--max-new-tokens must be positive")

    try:
        from optimum.executorch import ExecuTorchModelForCausalLM
        from optimum.exporters.executorch import main_export
        from transformers import AutoTokenizer
    except ModuleNotFoundError as exc:
        raise SystemExit(
            f"Missing dependency: {exc.name}. Install optimum-executorch and its "
            "dependencies before running this example."
        ) from exc

    if args.export:
        if any(OUTPUT_DIR.glob("*.pte")):
            raise SystemExit(f"Export already exists in {OUTPUT_DIR}; run without --export.")
        print(f"Downloading/exporting {MODEL_ID} for CPU; this may take several minutes.", flush=True)
        start = time.perf_counter()
        main_export(
            model_name_or_path=MODEL_ID,
            task="text-generation",
            recipe="xnnpack",
            output_dir=OUTPUT_DIR,
            max_seq_len=CONTEXT_LENGTH,
            device="cpu",
            dtype="float32",
            use_custom_sdpa=True,
            use_custom_kv_cache=True,
        )
        AutoTokenizer.from_pretrained(MODEL_ID).save_pretrained(OUTPUT_DIR)
        print(f"Export completed in {time.perf_counter() - start:.1f}s", flush=True)

    if not any(OUTPUT_DIR.glob("*.pte")):
        raise SystemExit("No exported model found. Run with --export first.")

    tokenizer = AutoTokenizer.from_pretrained(OUTPUT_DIR, local_files_only=True)
    prompt = tokenizer.apply_chat_template(
        [{"role": "user", "content": args.prompt}],
        tokenize=False,
        add_generation_prompt=True,
    )
    prompt_tokens = len(tokenizer.encode(prompt))
    if prompt_tokens + args.max_new_tokens > CONTEXT_LENGTH:
        parser.error(
            f"Prompt ({prompt_tokens} tokens) plus requested output exceeds "
            f"the {CONTEXT_LENGTH}-token exported context. Shorten either."
        )

    start = time.perf_counter()
    model = ExecuTorchModelForCausalLM.from_pretrained(str(OUTPUT_DIR))
    print(f"Model load: {time.perf_counter() - start:.2f}s", flush=True)
    start = time.perf_counter()
    answer = model.text_generation(
        tokenizer=tokenizer,
        prompt=prompt,
        echo=False,
        max_seq_len=prompt_tokens + args.max_new_tokens,
    )
    print(f"\nAnswer:\n{answer}")
    print(f"Generation wall time: {time.perf_counter() - start:.2f}s")


if __name__ == "__main__":
    main()
