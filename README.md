# Bangla financial maths with a fine-tuned 8B model

Qwen3-8B, fine-tuned with QLoRA on one 16 GB graphics card to answer Bangla financial word problems with
the exact number.

**Exactly right answers went from 57.9% to 65.4%** on 240 test questions built from patterns the model was
not trained on. The gain is likely but not proven, and answers within 1% did not improve
([how sure are we?](#how-sure-are-we)).

![Exactly right and within 1%, for four untrained prompts and the fine-tuned model](results/chart_overall.png)

The [trained model](https://huggingface.co/Itadakimashu/qwen3-8b-bangla-financial-maths-lora) and the
[questions](https://huggingface.co/datasets/Itadakimashu/bangla-financial-maths) are on Hugging Face.

## The problem

Language models often choose the right method for a money question and then get a long multiplication
wrong. Bangla adds more variety: Bangla or Western digits, South Asian commas (১২,৩৪,৫৬৭), and amounts in words
(১২ লাখ ৫০ হাজার).

An example from the test set:

> ১৫৭.৮ টাকা হারে ৭১০০ পাউন্ড কেনা হলো এবং পরে ১৫৭ টাকা হারে ২৬৫০ পাউন্ড বেচে দেওয়া হলো। কেনার খরচ থেকে বিক্রির
> টাকা বাদ দিলে কত টাকা থাকে?
>
> *7,100 pounds are bought at 157.8 taka each, and 2,650 are later sold at 157 taka each. How much is left
> when the sale money is taken from the cost?*

| | Working for the sale (১৫৭ × ২৬৫০) | Final answer |
|---|---|---|
| Untrained | ৪১৭,০৫০ in one jump | ৭০৩,৩৩০ (wrong) |
| Fine-tuned | ৩১৪০০০ + ৯৪২০০ + ৭৮৫০ = ৪১৬০৫০, one part at a time | ৭০৪৩৩০ (right) |

## How it works

1. **Questions from templates.** Code writes the questions and works out exact answers with `Decimal`, over 10
   topics: VAT, discount, profit and loss, percent change, simple and compound interest, currency, monthly
   savings (DPS), loan instalments (EMI) and multi-step problems. Every rate is stated in the question.
2. **The model writes its own training solutions.** The untrained model answers 2,000 training questions.
   Exactly right replies are kept. For the rest, it sees a correct solution and writes its own version.
3. **A program shows the long sums.** It checks the calculations in each solution, drops solutions with
   mistakes, and adds small steps before each hard result. 1,726 solutions remain.
4. **QLoRA training.** 4-bit base model, rank 16, learning rate 0.0002, two passes, 62 minutes, 13 GB of GPU
   memory at peak.
5. **A test on new patterns.** The 240 questions come from 20 patterns kept out of training. The saved copy
   was chosen on separate practice questions, and the pass mark was fixed before the test.

This is the fifth version. Versions 3 and 4 were also tested on question types they had not seen, and
neither did reliably better than the untrained model: see [What we learned](#what-we-learned).

## Results

Thinking mode was off for every run. "Exactly right" means within 0.01 of the correct answer.

| Model | Exactly right | Within 1% |
|---|---|---|
| Untrained, Bangla prompt | 57.9% | 76.3% |
| Untrained, English prompt | 55.4% | 76.3% |
| Untrained, 3 solved examples | 57.5% | 72.5% |
| Untrained, 3 examples with long sums shown step by step | 54.2% | 72.1% |
| **Fine-tuned (version 5)** | **65.4%** | 72.1% |

![Exactly right by topic](results/chart_by_topic.png)

![Exactly right by digits, number style and number of steps](results/chart_by_question_type.png)

### How sure are we?

Against the best untrained prompt, the fine-tuned model got 36 questions right that the untrained model
missed, and missed 18 that it got right. Each problem appears twice, in Bangla and in Western digits, so the
two copies are not independent.

| How answers are counted | Better / worse | p |
|---|---|---|
| Each question separately (the test fixed beforehand) | 36 / 18 | 0.020 |
| Bangla and Western copies as one | 25 / 13 | 0.056 |
| All questions from one pattern as one | 9 / 4 | 0.124 |

"Within 1%" fell from 76.3% to 72.1%, which could be chance (p = 0.24).

### What still goes wrong

We sorted 30 of the 83 wrong answers by hand: 15 have only a calculation mistake, 12 only a wrong method,
and 3 both. The most common method mistake is answering a different question, such as giving the new total
instead of the increase. None of the 30 misread a number.

![Types of mistake in 30 wrong answers](results/chart_mistakes.png)

## What we learned

- **Solutions written by templates taught patterns, not reasoning.** Version 3 scored 67.3% on our
  first test, against 50.8% untrained, but we had written some of its templates after seeing mistakes on that
  test. On new question types it scored 52.9%, below the untrained model's 58.3%.
- **The model's own solutions did no harm, but alone gave no gain** (version 4: 58.8% against 58.3%).
- **Adding the worked sums to those solutions gave the best result** (version 5). The learning rate changed too,
  so we can't say how much each change helped.
- **Three examples in the prompt did not have the same effect.** The untrained model never copied the
  step-by-step sums. The fine-tuned model used them in 98 of 240 replies.
- **Bangla or Western digits made almost no difference to the untrained model:** 69 and 70 right out of 120.

The scores of versions 3 and 4 come from earlier test sets, so they can't be compared directly with 65.4%.

## Limits

- **Not for real financial decisions.** About 1 in 3 answers is wrong. Loan EMI (4 of 24) and DPS (3 of 24) are
  very weak.
- The test questions come from our own templates, not from real users.
- The test questions were checked by two AI reviewers, and a native speaker checked a sample and the
  disagreements. They were not all checked by a person.
- Four of the 20 test patterns use the same formula as a training pattern, in another story. The gain does not
  come from them: both models got 33 of those 48 questions right.
- Each version was trained once, with one random seed.
- All scores are for the 4-bit model with thinking off.

The full story, including the outside AI review and which points we accepted, is in
[docs/methods.md](docs/methods.md).

## Run it yourself

You need Linux or WSL2, and an NVIDIA card with 16 GB of memory for training. The exact package versions are in
`requirements.txt`.

```bash
bash scripts/setup_env.sh
source ~/envs/banglafin/bin/activate
python scripts/check_gpu.py
pytest
```

Rebuild the data and the analysis (no GPU needed). This gives exactly the files in this repository:

```bash
python -m src.generator.build        # questions for training, practice and testing
python -m src.distill --build        # version 4 solutions, from the saved model replies
python -m src.show_work              # version 5 solutions, with the long sums added
python -m scripts.compare_runs       # significance tests
python -m scripts.audit_arithmetic   # wrong calculation steps in the replies
python -m scripts.formula_overlap    # test patterns that share a formula with training
python -m src.report                 # charts and tables
```

Train and test (about 1 hour, then about 45 minutes):

```bash
python -m src.train --run my_run --config configs/train_qlora_v5.yaml
python -m src.evaluate --model outputs/my_run/checkpoint-216 --tag my_run \
    --split fresh2 --conditions b1_zero_shot_bn --max-new-tokens 3072
```

A new training run may give a slightly different score.

Try your own questions with our trained model, on a page that runs on your computer at http://localhost:7860:

```bash
python -m app.demo --model Itadakimashu/qwen3-8b-bangla-financial-maths-lora
```

## What is where

| Folder | Contents |
|---|---|
| `src/` | Question templates, prompts, training, testing and charts |
| `app/` | Demo page |
| `scripts/` | Setup, reviewing questions and analysis |
| `configs/` | Training settings for all five versions |
| `data/` | Training, practice and test questions |
| `results/` | Every model reply and score, tables and charts |
| `docs/` | How it was done, and progress reports |
| `tests/` | Automatic tests |

The code was written with an AI coding assistant (Claude).

## Licence

The code is under the [MIT licence](LICENSE). The questions and solutions in `data/` are under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): you can reuse them if you give credit. The base model,
Qwen3-8B, is under Apache 2.0.
