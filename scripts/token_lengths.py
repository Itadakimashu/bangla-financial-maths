"""Measure dataset lengths with the model's tokenizer: python -m scripts.token_lengths"""

import json

import numpy as np
from transformers import AutoTokenizer

from src.generator.build import PATHS

tokenizer = AutoTokenizer.from_pretrained("unsloth/Qwen3-8B-unsloth-bnb-4bit")
for split, path in PATHS.items():
    rows = [json.loads(line) for line in open(path, encoding="utf-8")]
    question = np.array([len(tokenizer.encode(r["question_bn"])) for r in rows])
    solution = np.array([len(tokenizer.encode(r["solution_bn"])) for r in rows])
    for name, size in (("question", question), ("solution", solution), ("both", question + solution)):
        print(f"{split:5} {name:8} median {np.median(size):5.0f}  p95 {np.percentile(size, 95):5.0f}  max {size.max()}")
    total = question + solution
    print(f"{split:5} over 1024: {(total > 1024).sum()}, over 1536: {(total > 1536).sum()}, over 2048: {(total > 2048).sum()}")
    for family in sorted({r["family"] for r in rows}):
        pick = np.array([r["family"] == family for r in rows])
        print(f"      {family:18} max question {question[pick].max():5} max solution {solution[pick].max():5}")
