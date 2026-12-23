---
base_model: unsloth/Qwen3-8B-unsloth-bnb-4bit
library_name: peft
license: apache-2.0
pipeline_tag: text-generation
language:
- bn
datasets:
- Itadakimashu/bangla-financial-maths
tags:
- lora
- qlora
- unsloth
- math
- finance
- bangla
---

# Qwen3-8B for Bangla financial maths (LoRA adapter)

This adapter makes Qwen3-8B better at Bangla financial word problems that need an exact number: VAT, discount,
profit and loss, percent change, simple and compound interest, currency, monthly savings (DPS), loan
instalments (EMI) and multi-step problems.

The code and every saved reply are on [GitHub](https://github.com/Itadakimashu/bangla-financial-maths), and the questions are in
[this dataset](https://huggingface.co/datasets/Itadakimashu/bangla-financial-maths).

**Do not use it for real financial decisions.** About 1 in 3 answers was wrong in our test.

## Results

The test has 240 questions from 20 question patterns that were kept out of training. "Exactly right" means
within 0.01 of the correct answer.

| Model | Exactly right | Within 1% |
|---|---|---|
| Untrained, Bangla prompt | 57.9% | 76.3% |
| Untrained, English prompt | 55.4% | 76.3% |
| Untrained, 3 solved examples | 57.5% | 72.5% |
| Untrained, 3 examples with long sums shown step by step | 54.2% | 72.1% |
| **This adapter, Bangla prompt** | **65.4%** | 72.1% |

![Exactly right and within 1%, for four untrained prompts and this adapter](https://huggingface.co/Itadakimashu/qwen3-8b-bangla-financial-maths-lora/resolve/main/charts/chart_overall.png)

The gain is likely but not proven. Against the best untrained prompt, p = 0.020 when each question is counted
separately. The questions are 120 problems, each in Bangla and in Western digits. Counting the two copies as
one gives p = 0.056. Answers within 1% did not improve.

The biggest gains are in compound interest, currency and simple interest. Percent change and profit and loss got
worse. Each topic has only 24 questions, so small differences may be chance.

![Exactly right by topic, untrained model and this adapter](https://huggingface.co/Itadakimashu/qwen3-8b-bangla-financial-maths-lora/resolve/main/charts/chart_by_topic.png)

## How to use it

The adapter needs an NVIDIA GPU. It was trained and tested with this exact instruction, with thinking mode off
and without sampling.

```python
import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = "unsloth/Qwen3-8B-unsloth-bnb-4bit"
ADAPTER = "Itadakimashu/qwen3-8b-bangla-financial-maths-lora"

tokenizer = AutoTokenizer.from_pretrained(ADAPTER)
model = AutoModelForCausalLM.from_pretrained(BASE, device_map="cuda")
model = PeftModel.from_pretrained(model, ADAPTER)

instruction = (
    "নিচের আর্থিক সমস্যাটি সমাধান করো। সংক্ষেপে ধাপে ধাপে হিসাব দেখাও। "
    "প্রয়োজন হলে উত্তর দুই দশমিক স্থান পর্যন্ত আসন্ন মানে লেখো। "
    "একদম শেষ লাইনে শুধু এই আকারে উত্তর লেখো:\nচূড়ান্ত উত্তর: <সংখ্যা>"
)
question = "একটি প্রতিষ্ঠান ২৫টি খাতা কিনবে, প্রতিটির মূল্য ২০০ টাকা। ভ্যাটের হার ৫% হলে ভ্যাটসহ মোট বিল কত টাকা হবে?"

prompt = tokenizer.apply_chat_template(
    [{"role": "user", "content": f"{instruction}\n\nসমস্যা: {question}"}],
    tokenize=False, add_generation_prompt=True, enable_thinking=False,
)
inputs = tokenizer(prompt, return_tensors="pt", add_special_tokens=False).to("cuda")
with torch.inference_mode():
    output = model.generate(**inputs, max_new_tokens=3072, do_sample=False)
print(tokenizer.decode(output[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

The reply shows the working and ends with `চূড়ান্ত উত্তর: <number>`. Write every rate and period in the question.

## Training

- **Data:** 1,726 questions written by templates. The untrained model wrote the solutions itself: 851 without
  help and 875 after seeing a correct solution. A program checked the calculations and added small steps for
  long sums to 906 of them.
- **Method:** QLoRA on the 4-bit model, rank 16, alpha 16, no dropout, all linear projection layers.
- **Settings:** learning rate 0.0002, two passes (216 steps), 16 questions per step, seed 3407. Only the reply
  was learned, not the prompt.
- **Hardware:** one RTX 5060 Ti 16 GB, 62 minutes, 13 GB of GPU memory at peak.

## Limits

- **Very weak topics:** loan instalments (4 of 24 right) and DPS (3 of 24).
- **Worse than the untrained model** on three of the ten topics: percent change (14 of 24 against 17), profit
  and loss (20 against 23) and discount (13 against 14).
- The test questions come from templates, not from real users.
- Four of the 20 test patterns use the same formula as a training pattern, in another story. The gain does not
  come from them: both models got 33 of those 48 questions right.
- The model was trained once, with one random seed, and tested only in 4-bit with thinking mode off.
- Other tasks were not tested.
