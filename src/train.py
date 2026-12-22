"""Fine-tune the model with QLoRA.

Short trial that measures speed and memory:
    python -m src.train --run trial --trial-steps 20
Full run, saved in outputs/<run>:
    python -m src.train --run qlora_v1
With other settings:
    python -m src.train --run qlora_v2 --config configs/train_qlora_v2.yaml
Continue an interrupted run from its last checkpoint:
    python -m src.train --run qlora_v1 --resume
"""

import argparse
import csv
import hashlib
import json
import math
import os
import random
import time
from datetime import datetime, timezone

# Unsloth may otherwise swap the 4-bit base model for an 8-bit one while training.
# Must be set before unsloth is imported.
os.environ["UNSLOTH_LORA_BASE_INT8_FROM_4BIT"] = "0"

import yaml

from src.evaluate import DATA, git_commit
from src.generator.build import FRESH_TEST_2, PATHS, ROOT, check_leakage
from src.prompts import assistant_message, user_message

CONFIG = ROOT / "configs/train_qlora.yaml"
IGNORE = -100  # label value that the loss skips


def load_rows(path) -> list[dict]:
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def load_data(train_path=PATHS["train"]) -> tuple[list[dict], list[dict]]:
    """Train and val rows, after checking that no test data is among them."""
    splits = {"train": load_rows(train_path), "val": load_rows(PATHS["val"])}
    test = load_rows(PATHS["test"]) + load_rows(DATA["test"])
    check_leakage({**splits, "test": test, "fresh": load_rows(DATA["fresh"]), "fresh2": load_rows(FRESH_TEST_2)})
    return splits["train"], splits["val"]


def encode(row: dict, tokenizer, worked: bool = False) -> dict:
    """Token ids for one example. Only the reply gets labels, so only it is learned.

    The prompt is built the same way as in evaluate.py (B1 prompt, thinking off).
    A row with a "reply" (version 4: the model's own correct solution) is trained on that reply.
    """
    prompt = tokenizer.apply_chat_template(
        [user_message(row["question_bn"])], tokenize=False, add_generation_prompt=True, enable_thinking=False
    )
    reply = (row.get("reply") or assistant_message(row, worked)["content"]) + "<|im_end|>\n"
    prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    reply_ids = tokenizer(reply, add_special_tokens=False)["input_ids"]
    return {
        "input_ids": prompt_ids + reply_ids,
        "attention_mask": [1] * (len(prompt_ids) + len(reply_ids)),
        "labels": [IGNORE] * len(prompt_ids) + reply_ids,
    }


def encode_all(rows: list[dict], tokenizer, max_length: int, worked: bool = False) -> list[dict]:
    encoded = [encode(row, tokenizer, worked) for row in rows]
    too_long = [row["id"] for row, item in zip(rows, encoded) if len(item["input_ids"]) > max_length]
    if too_long:
        raise SystemExit(f"{len(too_long)} rows are over {max_length} tokens, e.g. {too_long[:3]}")
    return encoded


def pick_trial_rows(encoded: list[dict], count: int, seed: int) -> list[dict]:
    """A random sample plus the 32 longest rows, so the trial also shows peak memory."""
    by_length = sorted(encoded, key=lambda item: len(item["input_ids"]), reverse=True)
    longest, rest = by_length[:32], by_length[32:]
    return longest + random.Random(seed).sample(rest, max(0, count - len(longest)))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True, help="name of the folder in outputs/")
    parser.add_argument("--config", default=str(CONFIG.relative_to(ROOT)))
    parser.add_argument("--trial-steps", type=int, help="stop after this many steps and estimate the full run")
    parser.add_argument("--resume", action="store_true", help="continue from the last checkpoint")
    args = parser.parse_args()

    config = yaml.safe_load((ROOT / args.config).read_text(encoding="utf-8"))
    train_path = ROOT / config["train_file"] if "train_file" in config else PATHS["train"]
    worked = config.get("worked_steps", False)
    folder = ROOT / "outputs" / args.run
    summary_path = folder / "summary.json" if args.trial_steps else ROOT / "results" / f"train_{args.run}.json"
    if summary_path.exists() or (folder.exists() and not args.resume):
        raise SystemExit(f"Run {args.run} already exists. Choose another --run, or use --resume if it was interrupted.")

    train_rows, val_rows = load_data(train_path)
    print(f"Leakage check passed: {len(train_rows)} train and {len(val_rows)} val rows share nothing with the test set.")

    from unsloth import FastLanguageModel  # must be imported before trl and transformers
    import torch
    from datasets import Dataset
    from transformers import DataCollatorForSeq2Seq, TrainerCallback
    from trl import SFTConfig, SFTTrainer

    # Stop with an error instead of spilling into slow system RAM.
    torch.cuda.set_per_process_memory_fraction(0.9)
    model, tokenizer = FastLanguageModel.from_pretrained(
        config["model"], max_seq_length=config["max_seq_length"], load_in_4bit=True
    )
    tokenizer.padding_side = "right"
    model = FastLanguageModel.get_peft_model(
        model,
        r=config["lora_r"],
        lora_alpha=config["lora_alpha"],
        lora_dropout=config["lora_dropout"],
        target_modules=config["target_modules"],
        use_gradient_checkpointing="unsloth",
        random_state=config["seed"],
        max_seq_length=config["max_seq_length"],
    )

    train_data = encode_all(train_rows, tokenizer, config["max_seq_length"], worked)
    val_data = encode_all(val_rows, tokenizer, config["max_seq_length"], worked)
    print(f"Longest example: {max(len(item['input_ids']) for item in train_data + val_data)} tokens")

    per_step = config["batch_size"] * config["grad_accumulation"]
    full_steps = math.ceil(len(train_data) / per_step) * config["epochs"]
    steps = args.trial_steps or full_steps
    if args.trial_steps:
        train_data = pick_trial_rows(train_data, steps * per_step, config["seed"])
        val_data = val_data[:: max(1, len(val_data) // 40)]
    eval_every, save_every = (steps, steps) if args.trial_steps else (config["eval_every"], config["save_every"])

    class Progress(TrainerCallback):
        """Write every log line to a CSV and time the update steps."""

        step_times: list[float] = []
        eval_seconds: list[float] = []

        def on_step_begin(self, *_, **__):
            self.start = time.time()

        def on_step_end(self, *_, **__):
            self.step_times.append(time.time() - self.start)

        def on_log(self, training_args, state, control, logs=None, **__):
            logs = logs or {}
            if "eval_runtime" in logs:
                self.eval_seconds.append(logs["eval_runtime"])
            if "loss" not in logs and "eval_loss" not in logs:
                return
            path = folder / "log.csv"
            is_new = not path.exists()
            with open(path, "a", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                if is_new:
                    writer.writerow(["step", "epoch", "train_loss", "val_loss", "learning_rate"])
                writer.writerow([state.global_step, round(state.epoch or 0, 3),
                                 logs.get("loss"), logs.get("eval_loss"), logs.get("learning_rate")])

    folder.mkdir(parents=True, exist_ok=True)
    progress = Progress()
    trainer = SFTTrainer(
        model=model,
        processing_class=tokenizer,
        train_dataset=Dataset.from_list(train_data),
        eval_dataset=Dataset.from_list(val_data),
        data_collator=DataCollatorForSeq2Seq(tokenizer, padding=True, label_pad_token_id=IGNORE),
        callbacks=[progress],
        args=SFTConfig(
            output_dir=str(folder),
            max_length=config["max_seq_length"],
            dataset_kwargs={"skip_prepare_dataset": True},  # rows are already tokenized
            remove_unused_columns=False,
            per_device_train_batch_size=config["batch_size"],
            per_device_eval_batch_size=config["batch_size"],
            gradient_accumulation_steps=config["grad_accumulation"],
            max_steps=steps,
            learning_rate=config["learning_rate"],
            lr_scheduler_type=config["lr_schedule"],
            warmup_steps=math.ceil(steps * config["warmup_fraction"]),
            weight_decay=config["weight_decay"],
            optim="adamw_8bit",
            bf16=True,
            logging_steps=1 if args.trial_steps else config["log_every"],
            eval_strategy="steps",
            eval_steps=eval_every,
            prediction_loss_only=True,
            save_strategy="steps",
            save_steps=save_every,
            seed=config["seed"],
            report_to="none",
        ),
    )

    # Show what the model is really trained on.
    batch = next(iter(trainer.get_train_dataloader()))
    learned = [token for token in batch["labels"][0].tolist() if token != IGNORE]
    print(f"--- Learned part of one example ---\n{tokenizer.decode(learned)}-----------------------------------")

    torch.cuda.reset_peak_memory_stats()
    start = time.time()
    trainer.train(resume_from_checkpoint=True if args.resume else None)
    seconds = time.time() - start
    adapter = folder / "adapter"
    model.save_pretrained(str(adapter))
    tokenizer.save_pretrained(str(adapter))

    step_times = progress.step_times[2:] or progress.step_times  # the first steps include warm-up work
    seconds_per_step = sum(step_times) / len(step_times)
    summary = {
        "run_name": args.run,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "config": config,
        "git_commit": git_commit(),
        "train_sha256": hashlib.sha256(train_path.read_bytes()).hexdigest(),
        "steps": steps,
        "resumed": args.resume,
        "seconds_this_session": round(seconds, 1),
        "seconds_per_step": round(seconds_per_step, 2),
        "minutes_per_epoch": round(seconds_per_step * full_steps / config["epochs"] / 60, 1),
        "peak_vram_gb": round(torch.cuda.max_memory_reserved() / 1024**3, 2),
        "log": trainer.state.log_history,
    }
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"Adapter saved in {adapter.relative_to(ROOT)}")
    print(f"{seconds / 60:.1f} min, {seconds_per_step:.1f} s per step, peak VRAM {summary['peak_vram_gb']} GB")

    if args.trial_steps:
        eval_time = len(val_rows) / len(val_data) * sum(progress.eval_seconds) / max(1, len(progress.eval_seconds))
        total = full_steps * seconds_per_step + (full_steps // config["eval_every"]) * eval_time
        print(f"Estimated full run: {full_steps} steps, about {total / 3600:.1f} hours including validation loss")


if __name__ == "__main__":
    main()
