"""M1 check: GPU details, then load Qwen3-8B in 4-bit and answer one Bangla question."""

import time

from unsloth import FastLanguageModel  # must be imported before transformers
import torch

MODEL = "unsloth/Qwen3-8B-unsloth-bnb-4bit"
QUESTION = (
    "একটি দোকানে একটি শার্টের দাম ১২০০ টাকা। দোকানদার ১০% ছাড় দিলে "
    "শার্টটির বিক্রয়মূল্য কত টাকা হবে? সংক্ষেপে ধাপগুলো দেখাও।"
)
GB = 1024**3


def main() -> None:
    print("torch:", torch.__version__, "| CUDA build:", torch.version.cuda)
    print("CUDA available:", torch.cuda.is_available())
    if not torch.cuda.is_available():
        raise SystemExit("No GPU visible to PyTorch.")
    free, total = torch.cuda.mem_get_info()
    print("GPU:", torch.cuda.get_device_name(0))
    print(f"Free VRAM: {free / GB:.2f} of {total / GB:.2f} GB")

    start = time.time()
    model, tokenizer = FastLanguageModel.from_pretrained(
        MODEL, max_seq_length=1024, load_in_4bit=True
    )
    FastLanguageModel.for_inference(model)
    print(f"Model loaded in {time.time() - start:.0f}s")

    # Thinking is off so this matches how every evaluation will be run.
    prompt = tokenizer.apply_chat_template(
        [{"role": "user", "content": QUESTION}],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    inputs = tokenizer(prompt, return_tensors="pt", add_special_tokens=False).to("cuda")
    start = time.time()
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=512, do_sample=False)
    new_tokens = output[0][inputs["input_ids"].shape[1] :]

    print("\nQuestion:", QUESTION)
    print("\nAnswer:", tokenizer.decode(new_tokens, skip_special_tokens=True))
    print(f"\nGenerated {len(new_tokens)} tokens in {time.time() - start:.1f}s")
    print(f"Peak VRAM allocated: {torch.cuda.max_memory_allocated() / GB:.2f} GB")
    print(f"Peak VRAM reserved: {torch.cuda.max_memory_reserved() / GB:.2f} GB")


if __name__ == "__main__":
    main()
