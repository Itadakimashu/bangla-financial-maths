import json

import pytest

from src.generator.build import PATHS, TRAIN_V2
from src.prompts import assistant_message, build_messages
from src.train import IGNORE, encode, encode_all, load_data, pick_trial_rows


@pytest.fixture(scope="module")
def tokenizer():
    transformers = pytest.importorskip("transformers")
    try:
        return transformers.AutoTokenizer.from_pretrained("unsloth/Qwen3-8B-unsloth-bnb-4bit", local_files_only=True)
    except OSError:
        pytest.skip("model tokenizer is not downloaded")


def test_training_prompt_matches_evaluation_and_only_the_reply_is_learned(tokenizer):
    with open(PATHS["train"], encoding="utf-8") as file:
        rows = [json.loads(line) for line in file][::250]
    for row in rows:
        item = encode(row, tokenizer)
        start = next(i for i, label in enumerate(item["labels"]) if label != IGNORE)
        evaluation_prompt = tokenizer.apply_chat_template(
            build_messages(row, "b1_zero_shot_bn", {row["digit_script"]: []}),
            tokenize=False, add_generation_prompt=True, enable_thinking=False,
        )
        assert item["input_ids"][:start] == tokenizer(evaluation_prompt, add_special_tokens=False)["input_ids"]
        assert item["labels"][start:] == item["input_ids"][start:]
        assert tokenizer.decode(item["labels"][start:]) == assistant_message(row)["content"] + "<|im_end|>\n"
        assert len(item["input_ids"]) == len(item["labels"]) == len(item["attention_mask"])


def test_stop_token_matches_the_model(tokenizer):
    assert tokenizer("<|im_end|>", add_special_tokens=False)["input_ids"] == [tokenizer.eos_token_id]


def test_training_data_passes_the_leakage_check():
    train, val = load_data()
    assert {r["split"] for r in train} == {"train"} and {r["split"] for r in val} == {"val"}


def test_version_2_rows_fit_the_length_limit(tokenizer):
    train, val = load_data(TRAIN_V2)
    encode_all(train + val, tokenizer, 2560, worked=True)  # exits if a row is too long


def test_trial_includes_the_longest_rows():
    encoded = [{"input_ids": [0] * n} for n in range(1, 101)]
    picked = pick_trial_rows(encoded, 48, 1)
    assert len(picked) == 48 and max(len(p["input_ids"]) for p in picked) == 100
