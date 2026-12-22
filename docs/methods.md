# How this project was done

This describes everything done so far, including what failed. Every score comes from a saved file in
`results/`; the main tables are in `results/tables.md`.
The code, question templates and analysis were written with an AI coding assistant (Claude),
directed by a student who is a native Bangla speaker.

## 1. Goal

- Fine-tune an open 8B model with QLoRA on one 16 GB graphics card, so that it answers Bangla
  financial word problems with the exact number.
- Measure the change on a benchmark built in this project. X is the untrained model's score and Y is
  the fine-tuned model's score.
- The untrained baselines also serve a research course: Bangla or English instruction, Bangla or
  Western digits, few or many steps.

## 2. Setup

| Item | Value |
|---|---|
| Model | Qwen3-8B, instruct, 4-bit (`unsloth/Qwen3-8B-unsloth-bnb-4bit`), thinking mode off |
| Hardware | RTX 5060 Ti 16 GB, 32 GB RAM, Windows 11 with WSL2 Ubuntu |
| Main libraries | torch 2.11.0+cu128, unsloth 2026.12.13, transformers 5.18.0, trl 1.20.0, peft 0.22.0 |
| Seed | 3407 |

## 3. The questions

All questions come from hand-written templates (`src/generator/`). A template draws random numbers
and names, writes the question in Bangla, and works out the answer with Python `Decimal`.
Final answers are rounded half-up to 2 decimals.

- **10 topics:** VAT, discount, profit and loss, percent change, simple interest, compound interest,
  currency, monthly savings (DPS), loan instalments (EMI) and multi-step problems.
- **Variation:** Bangla or Western digits; plain numbers, numbers with commas, or lakh/crore words;
  at least 3 phrasings per template.
- **All rates are stated in the question.** DPS and EMI questions also state the formula and the value
  of (1 + i)^n to 4 decimals, and the correct answer uses that value.
- **Test sets are paired:** every question appears once in Bangla digits and once in Western digits,
  with the same wording and numbers. So 240 questions are 120 different problems.
- **Tests recalculate every solution line** without using the template's own code, and check that each
  number used comes from the question, an earlier line, or the constants 1, 2, 12 and 100.

### Data files

| File | Rows | Templates | Used for |
|---|---|---|---|
| `train.jsonl` | 5,000 | 30 | Version 1 |
| `train_v2.jsonl` | 5,000 | 90 | Version 2 |
| `train_v3.jsonl` | 5,000 | 110 | Version 3 |
| `train_v4.jsonl` | 2,000 | 104 | Version 4 |
| `train_v5.jsonl` | 1,726 | 104 | Version 5 |
| `val.jsonl` | 500 | 10 | Practice questions; 100 evenly spaced ones are used for scoring |
| `test_verified.jsonl` | 400 | 20 | Old test set |
| `fresh_verified.jsonl` | 240 | 20 | Fresh set 1 |
| `fresh_verified_2.jsonl` | 240 | 20 | Fresh set 2, the final test |

### Keeping test questions out of training

- Each template belongs to one split only. `check_leakage` stops the build, and the training run, if a
  template, pair or question (ignoring digit script) is shared between splits.
- When writing new training templates we followed one more rule by hand: a training template must not
  ask for the same unknown from the same facts as a test template. Four templates of fresh set 2 turned
  out to break it (section 9).

### How the test sets were checked

- **Old test set:** approved in bulk by the student. This was not a careful row-by-row check.
- **Fresh sets 1 and 2:** ChatGPT and Gemini each checked all 120 problems. The student then checked
  the flagged problems and a sample of the rest. On set 2, ChatGPT flagged 1 problem and Gemini 13,
  all about wording or realism. We reworded 15 problems. Numbers and answers did not change.
- The rewording on set 2 happened while version 5 was training, before any model had answered the set.

## 4. How a model is scored

- **Prompt:** an instruction, then the question. The model must end with `চূড়ান্ত উত্তর: <number>`.
- **Decoding:** greedy, one question at a time, at most 3,072 new tokens. A few early runs used 1,024;
  the reported untrained old-test runs that had cut-off replies were redone at 3,072.
- **Reading the answer** (`src/extract.py`): the final-answer line, else a looser "answer:" line, else
  the last number in the reply.
- **Exactly right (main score):** within 0.01 of the correct answer.
- **Within 1%:** relative error of at most 1%.
- **Four untrained baselines:** B1 has a Bangla instruction, B2 an English instruction (the question
  stays in Bangla), and B3 a Bangla instruction plus 3 solved training examples. B4 is B3 with the long
  sums in the examples written in small steps; it was added after the outside review (section 9).
  Fine-tuned models always use the B1 prompt.

## 5. Training

All versions use QLoRA: rank 16, alpha 16, dropout 0, all linear projection layers, batch 2 × 8
accumulation steps, linear schedule with 5% warmup, 8-bit AdamW. Only the reply is learned; the prompt
is masked. Every version starts again from the untrained model.

| Version | Training solutions | Learning rate | Passes | Steps |
|---|---|---|---|---|
| 1 | Short solutions written by 30 templates | 0.0002 | 2 | 626 |
| 2 | 90 templates; long multiplications and divisions split into small steps | 0.0002 | 1 | 313 |
| 3 | Version 2 plus 20 templates that work backwards (110 in all) | 0.0002 | 1 | 313 |
| 4 | The untrained model's own correct solutions | 0.0001 | 2 | 250 |
| 5 | Version 4's solutions with small calculation steps inserted by a program | 0.0002 | 2 | 216 |

The saved copy to test is chosen by its exactly-right score on the 100 practice questions.

### What each version taught us

1. **Version 1 did not improve.** It forced new questions into the few patterns it had seen, and our
   solutions jumped straight to the results of long calculations.
2. **Version 2 was mixed.** It got better at long formulas but used forward recipes on questions that
   work backwards. Its templates were designed after seeing version 1's practice mistakes.
3. **Version 3 looked good on familiar questions and bad on new ones.** Its backwards templates were
   designed after seeing version 2's mistakes on the old test set, so its old-test score is flattered.
   We therefore built fresh set 1. On it, version 3 scored below the untrained model.
4. **Version 4 did no harm and gave no gain.** Its data was made in two rounds (`src/distill.py`): the
   untrained model answered 2,000 training questions and 934 exactly right replies were kept. For
   the rest, it saw our solution and wrote its own, which gave 973 more. The last 93 use our solution.
   The training prompt never shows the hint.
5. **Version 5 is the first to beat the untrained model on new question types.** `src/show_work.py`
   recalculates every readable step in version 4's solutions and inserts small steps before each hard result.
   It drops a solution if a step is wrong (126), commas are garbled (44), a hard step can't be read (5),
   there is markup in the way (4), or it is too long (2). It also drops the 93 that use our own
   solution. 1,726 of 2,000 remain, and 906 of them have inserted steps.

## 6. Order of events for the final test

1. Fresh set 1 results guided the design of versions 4 and 5, so set 1 stopped being independent.
2. Fresh set 2 (20 new templates) was written before version 5 was trained.
3. Before any result was in, we fixed the rule: version 5 must beat the best untrained prompt with
   p < 0.05 in a paired test on exactly-right answers.
4. Version 5's copy was chosen on the practice questions (step 216, 72%, against 71% for step 108).
5. Version 5 and the three baselines each answered fresh set 2. The B3 run was stopped part way when
   the computer had to be shut down, and was run again from the start.

## 7. Main result (fresh set 2, 240 questions)

| Model | Exactly right | Within 1% |
|---|---|---|
| Untrained, B1 (best untrained, X) | 57.9% | 76.3% |
| Untrained, B2 | 55.4% | 76.3% |
| Untrained, B3 | 57.5% | 72.5% |
| Untrained, B4 (added later) | 54.2% | 72.1% |
| Version 5 (Y) | 65.4% | 72.1% |

Version 5 against B1, exactly right. The method is in `scripts/compare_runs.py`.

| How answers are counted | Better / worse | p |
|---|---|---|
| Each question separately (the rule fixed beforehand) | 36 / 18 | 0.020 |
| Bangla and Western copies as one | 25 / 13 | 0.056 |
| All questions from one template as one | 9 / 4 | 0.124 |

Within 1%, version 5 gained 24 and lost 34 (p = 0.24).

**Our reading:** version 5 passes the rule we fixed, but that rule treats the two copies of a question as
independent, which they are not. A real improvement is likely but not proven.

## 8. Why answers are still wrong

- **Automatic check** (`scripts/audit_arithmetic.py`): 60 of the untrained model's 240 replies contain
  a wrong calculation step, against 41 of version 5's.
- **Reading by hand:** the AI assistant read 30 of version 5's 83 wrong answers, spread over all the
  templates it got wrong. 15 have only a calculation mistake, 12 only a wrong method and 3 both.
  A second AI review of the 8 answers that depend most on the Bangla wording agreed that the model is at
  fault in all 8. It found the wording of 2 of those questions slightly loose (`dps_bigger_deposit` and
  `ms_rent_with_advance`), but the model's answers are wrong under any reading. The questions stay as they are.
- **The automatic check misses mistakes:** in those 30 replies it found 13 of the 18 with a calculation
  mistake. An earlier version of the check missed more and led us to a wrong conclusion, since corrected.

## 9. Outside review

After the final test, Gemini reviewed the methods, code and results as an outside reviewer. We checked each
point against the code and the saved results.

**Accepted:**

- **Look-alike patterns.** Gemini found three patterns in fresh set 2 that use the same formula as a
  training pattern, in another story. `scripts/formula_overlap.py` confirmed them and found a fourth.
  They did not create the gain. This split was made after seeing the results, so it is only a check.

  | Exactly right | Untrained (B1) | Version 5 |
  |---|---|---|
  | 4 patterns with a training formula (48 questions) | 33 | 33 |
  | 16 other patterns (192 questions) | 106 (55.2%) | 124 (64.6%) |

- **An unfair baseline.** The examples in B3 don't show long sums step by step, which is what version 5 was
  trained to do. So we added a fourth untrained baseline, B4, that shows them. The rule was fixed before
  running it: X is the best of the four untrained prompts. B4 scored 54.2%, below B1, so X stays 57.9%.
  Version 5 beats B4 with 47 gained and 20 lost (p = 0.001; p = 0.006 with the Bangla and Western
  copies as one). None of B4's 240 replies
  split a long sum into parts as the examples do, against 98 of version 5's. We did not test a prompt that
  asks for this directly.
- **A small bug in the version 5 data.** 15 of the 1,726 solutions got commas in the inserted steps that the
  rest of the solution doesn't use. The code is unchanged, so that the training file can be rebuilt exactly.

**Not accepted:**

- **Replacing the look-alike patterns and testing again.** Changing a test after seeing its results would make
  it less trustworthy.
- **Reported bugs in rebuilding the test set and in rounding.** Both were checked and are not bugs.
- **A risk of misreading final answers that contain several numbers.** It is possible, but it happens in none
  of the saved replies. The scoring code stays as it was for the final test.

## 10. Known weaknesses

1. The improvement is borderline, as section 7 shows.
2. The learning rate and the data both changed between versions 4 and 5, so we can't say which helped.
3. The same people and AI assistant wrote the training and test templates, on the same 10 topics. New
   templates are not the same as real questions from real users.
4. The same 100 practice questions, from only 10 templates, were used to choose copies in all 5 versions.
5. Each version was trained once, with one seed.
6. The fresh sets were checked mainly by AI reviewers, not fully by people.
7. X is for the 4-bit model with thinking off. The full-precision model, or thinking mode, may score higher.
8. DPS and EMI questions supply the formula, so they test calculation more than knowledge.
9. Version 5 did worse on numbers with commas (46 → 42 of 80). We don't know why.
10. Four patterns of the final test share a formula with a training pattern (section 9).
11. Results files record "dirty" git versions in some cases, because results were committed after the runs.
