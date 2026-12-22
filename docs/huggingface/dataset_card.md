---
pretty_name: Bangla Financial Maths
license: cc-by-4.0
language:
- bn
task_categories:
- question-answering
- text-generation
tags:
- math
- finance
- bangla
- synthetic
size_categories:
- 1K<n<10K
configs:
- config_name: benchmark
  default: true
  data_files:
  - split: validation
    path: validation.jsonl
  - split: test
    path: test.jsonl
- config_name: training
  data_files:
  - split: train
    path: train.jsonl
---

# Bangla financial maths

Bangla financial word problems with exact answers and worked solutions. We used them to fine-tune Qwen3-8B and
to test it.

The code that makes and checks the questions is on [GitHub](https://github.com/Itadakimashu/bangla-financial-maths). The fine-tuned model is
[here](https://huggingface.co/Itadakimashu/qwen3-8b-bangla-financial-maths-lora).

| Part | Questions | Patterns | Use |
|---|---|---|---|
| `benchmark` / `validation` | 500 | 10 | Choosing between saved models |
| `benchmark` / `test` | 240 | 20 | Final test |
| `training` / `train` | 1,726 | 104 | Fine-tuning |

No pattern appears in more than one part. **Please do not train on the test part.**

```python
from datasets import load_dataset

benchmark = load_dataset("Itadakimashu/bangla-financial-maths", "benchmark")
training = load_dataset("Itadakimashu/bangla-financial-maths", "training")
```

## What is in it

- **10 topics:** VAT, discount, profit and loss, percent change, simple interest, compound interest, currency,
  monthly savings (DPS), loan instalments (EMI) and multi-step problems.
- **Two digit scripts:** Bangla (১২৩) and Western (123). In the test part, each problem appears once in
  each script, so the 240 test questions are 120 different problems. The other parts have no such pairs.
- **Three ways to write amounts:** plain (১২৫০০০০), with commas (১২,৫০,০০০) and in words (১২ লাখ ৫০ হাজার).

| Field | Meaning |
|---|---|
| `id` | Name of the question |
| `pair_id` | Same for the Bangla-digit and Western-digit copies of a problem (test part only) |
| `family`, `template_id`, `variant` | Topic, question pattern and wording |
| `steps`, `difficulty` | Number of steps in the solution; easy, medium or hard |
| `digit_script` | `bn` or `en` |
| `number_style` | `plain`, `grouped` (commas) or `lakh_crore_words` |
| `question_bn` | The question |
| `answer`, `answer_unit` | Correct answer in Western digits, as text; its unit |
| `solution_bn` | Short solution written by the template |
| `split` | Name of the part in our code (`train`, `val` or `fresh2`) |
| `reply` | Training part only: the solution the model was trained on |
| `reply_source` | Training part only: `greedy` if the model solved it without help, `hint` if it first saw a correct solution |
| `work_added` | Training part only: whether a program added small steps for long sums |

## How it was made

1. **Questions.** Hand-written templates fill in random numbers and made-up names, and calculate the answer
   exactly. Answers are rounded to 2 decimals, with halves rounded up.
2. **Every rate is in the question,** so no answer depends on real tax or bank rules. DPS and EMI questions also
   give the formula and the value of (1 + i)^n to 4 decimals. The correct answer uses that rounded value.
3. **Training replies.** Untrained Qwen3-8B wrote them. A program checked the calculations, dropped solutions
   with mistakes and added small steps for long sums.

## How it was checked

- Automatic tests recalculate every line of the template solutions.
- ChatGPT and Gemini each read all 120 test problems. A native Bangla speaker then checked the problems they
  flagged and a sample of the rest. We reworded 15 problems. No numbers or answers changed.
- The training and validation questions had only the automatic tests, not this review.

## Scoring

An answer is exactly right if it is within 0.01 of `answer`. On the test part, untrained Qwen3-8B (4-bit, thinking
mode off) scored 57.9%, and our fine-tuned model scored 65.4%.

## Limits

- The questions come from templates, so their wording varies less than real people's.
- The prices, rates and exchange rates are made up.
- Four of the 20 test patterns use the same formula as a training pattern, in another story: `vat_exempt_goods`,
  `vat_advance_share`, `pc_two_costs_rise` and `dps_then_fixed_deposit`.
- In 15 training replies, the added steps write numbers with commas although the rest of the reply does not.
