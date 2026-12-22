"""Version 4 training data: the untrained model's own correct solutions (rejection sampling).

Versions 1-3 trained on solutions written by our templates. The model learnt their fixed step
patterns and forced them onto new kinds of question (fresh test set). Here the untrained model
answers the training questions itself (B1 prompt, thinking off). A reply is kept only if it ends
with the final-answer line and that answer is exactly right, so training sharpens the model's own
way of reasoning instead of replacing it.

Rounds, each only for questions not yet solved:
  0 greedy:  the plain B1 prompt, as in evaluation.
  1 sample:  the same prompt with sampling, for a second chance (off by default: it solved few).
  2 hint:    the prompt also shows our worked solution, and the model writes its own (STaR-style
             "rationalisation"). Training never sees the hint: its prompt is the plain B1 prompt.
Questions still unsolved keep our worked solution. Every reply is appended to the raw file, so an
interrupted run continues where it stopped.

    python -m src.distill --count 96 --raw <scratch file>   # speed trial
    python -m src.distill                                    # all rounds
    python -m src.distill --build                            # write train_v4.jsonl from the replies
"""

import argparse
import json
import time
import unicodedata
from decimal import Decimal
from pathlib import Path

from src.evaluate import score
from src.extract import extract_answer
from src.generator.build import ROOT
from src.prompts import INSTRUCTION_BN, assistant_message, user_message

SOURCE = ROOT / "data/generated/train_v3.jsonl"
RAW = ROOT / "data/generated/distill_v4_raw.jsonl"
TRAIN_V4 = ROOT / "data/generated/train_v4.jsonl"
MODEL = "unsloth/Qwen3-8B-unsloth-bnb-4bit"
ROUNDS = ("greedy", "sample", "hint")
FINAL = unicodedata.normalize("NFC", "চূড়ান্ত উত্তর:")
SAMPLING = {"do_sample": True, "temperature": 0.7, "top_p": 0.8, "top_k": 20}  # Qwen3's advice, thinking off
# Correct replies in the trial were at most 480 tokens; a hinted reply may be a little longer.
MAX_NEW_TOKENS = {"greedy": 640, "sample": 640, "hint": 1024}
HINT = (
    "\n\nসাহায্যের জন্য নিচে এই সমস্যার একটি সঠিক সমাধান দেওয়া হলো। এটি থেকে পদ্ধতিটি বুঝে নাও, "
    "তারপর নিজের ভাষায় নিজের মতো করে সমাধান লেখো, যেন তুমি নিজেই সমাধান করছ। "
    "উত্তরে এই সাহায্যের সমাধানের কথা উল্লেখ করবে না।\n\nসঠিক সমাধান:\n"
)
# A hinted reply that talks about the hint would teach the model to refer to text it never sees.
HINT_WORDS = ("সাহায্য", "প্রদত্ত সমাধান", "দেওয়া সমাধান", "সঠিক সমাধান", "hint")


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def pick_rows(count: int) -> list[dict]:
    """Evenly spaced training rows: the same share of every template and family."""
    rows = load_jsonl(SOURCE)
    return rows if count >= len(rows) else [rows[i * len(rows) // count] for i in range(count)]


def check(row: dict, response: str, truncated: bool, hinted: bool = False) -> bool:
    """Keep a reply only if it ended by itself, its last line is the exact final line, and it is exactly right."""
    if hinted and any(word in response for word in HINT_WORDS):
        return False
    lines = [line.strip() for line in unicodedata.normalize("NFC", response).splitlines() if line.strip()]
    if not lines or not lines[-1].startswith(FINAL):  # e.g. a typo such as "চূড়ান্ত উত্তার" is not learnt
        return False
    value, method = extract_answer(response)
    return not truncated and method == "final_line" and score(value, Decimal(row["answer"]))[0]


def prompt_for(row: dict, kind: str) -> list[dict]:
    if kind != "hint":
        return [user_message(row["question_bn"])]
    reference = assistant_message(row, worked=True)["content"]
    return [user_message(row["question_bn"] + HINT + reference, INSTRUCTION_BN)]


def generate(model, tokenizer, rows: list[dict], kind: str, args) -> None:
    import torch

    prompts = [
        tokenizer.apply_chat_template(prompt_for(row, kind), tokenize=False, add_generation_prompt=True,
                                      enable_thinking=False)
        for row in rows
    ]
    order = sorted(range(len(rows)), key=lambda i: len(prompts[i]))
    end_ids = model.generation_config.eos_token_id
    end_ids = set(end_ids if isinstance(end_ids, list) else [end_ids]) | {tokenizer.eos_token_id}
    options = SAMPLING if kind == "sample" else {"do_sample": False}
    start, tokens_out = time.time(), 0
    size = args.batch_size // 2 if kind == "hint" else args.batch_size  # hinted prompts are long
    for first in range(0, len(order), size):
        batch = order[first : first + size]
        inputs = tokenizer([prompts[i] for i in batch], return_tensors="pt", padding=True,
                           add_special_tokens=False).to("cuda")
        torch.manual_seed(args.seed + ROUNDS.index(kind) * 100_000 + first)
        with torch.inference_mode():
            output = model.generate(**inputs, max_new_tokens=MAX_NEW_TOKENS[kind],
                                    pad_token_id=tokenizer.pad_token_id, **options)
        with open(args.raw, "a", encoding="utf-8", newline="\n") as file:
            for i, tokens in zip(batch, output[:, inputs["input_ids"].shape[1] :].tolist()):
                stop = next((k for k, token in enumerate(tokens) if token in end_ids), None)
                kept = tokens if stop is None else tokens[:stop]
                response = tokenizer.decode(kept, skip_special_tokens=True).strip()
                tokens_out += len(kept)
                record = {"id": rows[i]["id"], "round": kind, "response": response, "new_tokens": len(kept),
                          "truncated": stop is None}
                record["correct"] = check(rows[i], response, record["truncated"], kind == "hint")
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
        done, seconds = min(first + size, len(order)), time.time() - start
        print(f"  {kind}: {done}/{len(order)} done, {seconds:.0f}s, {tokens_out / seconds:.0f} tokens/s", flush=True)


def run(args) -> None:
    rows = pick_rows(args.count)
    from unsloth import FastLanguageModel  # slow import, so only when needed
    import torch

    torch.cuda.set_per_process_memory_fraction(0.9)
    model, tokenizer = FastLanguageModel.from_pretrained(MODEL, max_seq_length=4096, load_in_4bit=True)
    FastLanguageModel.for_inference(model)
    tokenizer.padding_side = "left"

    for kind in args.rounds:
        records = load_jsonl(args.raw)
        solved = {r["id"] for r in records if r["correct"]}
        tried = {r["id"] for r in records if r["round"] == kind}
        todo = [row for row in rows if row["id"] not in solved | tried]
        print(f"{kind}: {len(solved)} of {len(rows)} solved so far, {len(todo)} to try", flush=True)
        if todo:
            generate(model, tokenizer, todo, kind, args)
    solved = {r["id"] for r in load_jsonl(args.raw) if r["correct"]}
    print(f"solved {len(solved)} of {len(rows)}")


def build(args) -> None:
    """train_v4.jsonl: the chosen rows with the model's own correct reply, or our worked solution if none."""
    replies = {}
    for record in load_jsonl(args.raw):  # earliest correct reply wins: greedy, then sample, then hint
        if record["correct"]:
            replies.setdefault(record["id"], record)
    out = []
    for row in pick_rows(args.count):
        record = replies.get(row["id"])
        reply = record["response"] if record else assistant_message(row, worked=True)["content"]
        out.append({**row, "reply": reply, "reply_source": record["round"] if record else "reference"})
    with open(TRAIN_V4, "w", encoding="utf-8", newline="\n") as file:
        for row in out:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
    sources = {}
    for row in out:
        sources[row["reply_source"]] = sources.get(row["reply_source"], 0) + 1
    print(f"wrote {len(out)} rows to {TRAIN_V4.relative_to(ROOT)}: {sources}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=2000, help="training questions to use")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument("--seed", type=int, default=3407)
    # The trial's sampled round solved only 3 of 26, so by default unsolved questions go straight to the hint.
    parser.add_argument("--rounds", nargs="+", choices=ROUNDS, default=["greedy", "hint"])
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    build(args) if args.build else run(args)


if __name__ == "__main__":
    main()
