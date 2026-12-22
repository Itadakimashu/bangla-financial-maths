"""Run a model on benchmark questions and save results/<run_name>.json.

Example:
    python -m src.evaluate --split val --limit 30 --conditions b1_zero_shot_bn --tag trial
"""

import argparse
import hashlib
import json
import subprocess
import time
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal

from src.extract import extract_answer
from src.generator.build import PATHS, ROOT
from src.prompts import CONDITIONS, build_messages, load_shots

BASE_MODEL = "unsloth/Qwen3-8B-unsloth-bnb-4bit"
DATA = {
    "val": PATHS["val"],
    "test": PATHS["test"].with_name("test_verified.jsonl"),
    "fresh": PATHS["test"].with_name("fresh_verified.jsonl"),
    "fresh2": PATHS["test"].with_name("fresh_verified_2.jsonl"),
}
BREAKDOWNS = ("family", "steps", "difficulty", "digit_script", "number_style")


def score(predicted: Decimal | None, gold: Decimal) -> tuple[bool, bool]:
    """(strict, tolerant): within 0.01, and within 1% of the gold answer."""
    if predicted is None:
        return False, False
    error = abs(predicted - gold)
    return error <= Decimal("0.01"), error <= abs(gold) / 100


def summarise(items: list[dict]) -> dict:
    def rate(key):
        return round(sum(bool(item[key]) for item in items) / len(items), 4)

    methods = [item["method"] for item in items]
    return {
        "count": len(items),
        "strict_accuracy": rate("strict"),
        "tolerant_accuracy": rate("tolerant"),
        "extraction_failure_rate": round(methods.count("none") / len(items), 4),
        "final_line_rate": round(methods.count("final_line") / len(items), 4),
        "truncation_rate": rate("truncated"),
    }


def compute_metrics(items: list[dict]) -> dict:
    metrics = {"overall": summarise(items)}
    for field in BREAKDOWNS:
        groups = defaultdict(list)
        for item in items:
            groups[str(item[field])].append(item)
        metrics[f"by_{field}"] = {name: summarise(group) for name, group in sorted(groups.items())}
    return metrics


def finished_replies(old: dict, sha256: str, model: str) -> dict[str, dict]:
    """Replies of an earlier run that ended by themselves, by question id.

    Greedy decoding gives the same reply under a higher token limit, so only cut-off ones need redoing.
    """
    if (old["config"]["data_sha256"], old["config"]["model"]) != (sha256, model):
        raise SystemExit(f"{old['run_name']} used another model or other questions.")
    keys = ("response", "new_tokens", "truncated")
    return {item["id"]: {key: item[key] for key in keys} for item in old["items"] if not item["truncated"]}


def generate(model, tokenizer, chats: list[list[dict]], max_new_tokens: int, batch_size: int) -> list[dict]:
    """Greedy replies in the original order, batching prompts of similar length."""
    import torch

    prompts = [
        tokenizer.apply_chat_template(chat, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        for chat in chats
    ]
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
    replies: list[dict] = [{} for _ in prompts]
    end_ids = model.generation_config.eos_token_id
    end_ids = set(end_ids if isinstance(end_ids, list) else [end_ids]) | {tokenizer.eos_token_id}
    start = time.time()
    for first in range(0, len(order), batch_size):
        batch = order[first : first + batch_size]
        inputs = tokenizer(
            [prompts[i] for i in batch], return_tensors="pt", padding=True, add_special_tokens=False
        ).to("cuda")
        with torch.inference_mode():
            output = model.generate(
                **inputs, max_new_tokens=max_new_tokens, do_sample=False, pad_token_id=tokenizer.pad_token_id
            )
        for i, tokens in zip(batch, output[:, inputs["input_ids"].shape[1] :].tolist()):
            stop = next((k for k, token in enumerate(tokens) if token in end_ids), None)
            kept = tokens if stop is None else tokens[:stop]
            replies[i] = {
                "response": tokenizer.decode(kept, skip_special_tokens=True).strip(),
                "new_tokens": len(kept),
                "truncated": stop is None,
            }
        print(f"  {min(first + batch_size, len(order))}/{len(order)} done, {time.time() - start:.0f}s", flush=True)
    return replies


def git_commit() -> str:
    command = ["git", "-c", "safe.directory=*", "-C", str(ROOT), "describe", "--always", "--dirty"]
    return subprocess.run(command, capture_output=True, text=True).stdout.strip() or "unknown"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=BASE_MODEL, help="base model or saved adapter folder")
    parser.add_argument("--split", choices=DATA, required=True)
    parser.add_argument("--conditions", nargs="+", choices=CONDITIONS, required=True)
    parser.add_argument("--tag", required=True, help="start of the results file name")
    parser.add_argument("--limit", type=int, help="use this many evenly spaced questions")
    parser.add_argument("--max-new-tokens", type=int, required=True)
    parser.add_argument("--batch-size", type=int, default=1, help="all reported runs use 1")
    parser.add_argument("--redo-truncated", metavar="TAG", help="keep the finished replies of this earlier run")
    args = parser.parse_args()

    paths = {c: ROOT / "results" / f"{args.tag}_{args.split}_{c}.json" for c in args.conditions}
    for path in paths.values():
        if path.exists():
            raise SystemExit(f"{path.name} already exists. Choose another --tag.")

    with open(DATA[args.split], encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]
    if args.limit and args.limit < len(rows):
        rows = [rows[i * len(rows) // args.limit] for i in range(args.limit)]

    sha256 = hashlib.sha256(DATA[args.split].read_bytes()).hexdigest()
    kept = {condition: {} for condition in paths}
    if args.redo_truncated:
        for condition in paths:
            old = ROOT / "results" / f"{args.redo_truncated}_{args.split}_{condition}.json"
            kept[condition] = finished_replies(json.loads(old.read_text(encoding="utf-8")), sha256, args.model)

    from unsloth import FastLanguageModel  # slow import, so only when needed
    import torch

    # Without a cap, Windows spills GPU memory into system RAM, which is very slow.
    # With one, PyTorch frees its unused cache when it reaches the limit.
    torch.cuda.set_per_process_memory_fraction(0.9)
    model, tokenizer = FastLanguageModel.from_pretrained(args.model, max_seq_length=6144, load_in_4bit=True)
    FastLanguageModel.for_inference(model)
    tokenizer.padding_side = "left"
    shots = load_shots()

    for condition, path in paths.items():
        todo = [row for row in rows if row["id"] not in kept[condition]]
        print(f"{condition}: {len(todo)} questions to answer, {len(rows) - len(todo)} kept", flush=True)
        torch.cuda.reset_peak_memory_stats()
        start = time.time()
        chats = [build_messages(row, condition, shots) for row in todo]
        new = generate(model, tokenizer, chats, args.max_new_tokens, args.batch_size)
        by_id = kept[condition] | {row["id"]: reply for row, reply in zip(todo, new)}
        replies = [by_id[row["id"]] for row in rows]
        seconds = time.time() - start

        items = []
        for row, reply in zip(rows, replies):
            value, method = extract_answer(reply["response"])
            strict, tolerant = score(value, Decimal(row["answer"]))
            items.append({
                **{key: row[key] for key in ("id", "pair_id", "template_id", *BREAKDOWNS, "question_bn", "answer")},
                "predicted": None if value is None else str(value),
                "method": method,
                "strict": strict,
                "tolerant": tolerant,
                **reply,
            })
        result = {
            "run_name": path.stem,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "config": {
                **vars(args),
                "conditions": None,
                "condition": condition,
                "decoding": "greedy",
                "thinking": False,
                "git_commit": git_commit(),
                "data_sha256": sha256,
                "regenerated": len(todo),
                "seconds": round(seconds, 1),
                "peak_vram_gb": round(torch.cuda.max_memory_reserved() / 1024**3, 2),
            },
            "metrics": compute_metrics(items),
            "items": items,
        }
        del result["config"]["conditions"]
        path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        tokens = sorted(item["new_tokens"] for item in items)
        print(json.dumps(result["metrics"]["overall"]))
        print(f"tokens: median {tokens[len(tokens) // 2]}, max {tokens[-1]}; {seconds:.0f}s, "
              f"{sum(reply['new_tokens'] for reply in new) / seconds:.0f} tokens/s, peak VRAM {result['config']['peak_vram_gb']} GB", flush=True)


if __name__ == "__main__":
    main()
