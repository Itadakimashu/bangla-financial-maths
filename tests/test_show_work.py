import json

import pytest

from src.distill import check
from src.generator.build import ROOT
from src.show_work import TRAIN_V5, BadStep, show_work


def test_hard_step_gets_working_before_its_result():
    text = "3. দাম = 2,075 × 141.4 = 293,405 টাকা\nশেষ"
    lines = show_work(text).split("\n")
    assert lines[0] == "3. দাম = 2,075 × 141.4"
    assert lines[-2:] == ["   = 293,405 টাকা", "শেষ"]
    assert "মোট 2,93,405" in lines[-3]


def test_easy_steps_and_symbols_are_left_alone():
    for text in ("সুদ = 98,000 × 0.09 × 3 = 26,460 টাকা", "A = P × (1 + r)^n = 500", "মোট = 100 + 250.5 = 350.5"):
        assert show_work(text) == text


def test_markup_is_closed_and_opened_again():
    text = r"কিস্তি = $ \frac{29,955 \times 1.1956}{0.1956} \approx 1,83,099.17 $ টাকা"
    shown = show_work(text)
    assert shown.count("$") == 4 and "ভাগফল ≈ 1,83,099.171" in shown
    assert shown.endswith(r"$ \approx 1,83,099.17 $ টাকা")
    assert show_work("**দাম = ৭৫৭০০ × ৩২.৫৫ = ২৪৬৪০৩৫**").count("**") == 4


def test_long_decimals_are_worked_far_enough():
    assert "0.00833" in show_work("i = 0.1234 ÷ 14.8 = 0.00834").replace("0.008337", "0.00833")


def test_wrong_steps_and_garbled_numbers_are_refused():
    for text in ("4488 × 28.25 = 126573", "18 × 12 = 215", "165915 × 0.1 = 1,6,5,9,1.5", "8,000 × 138.8 = 1,11,0400"):
        with pytest.raises(BadStep):
            show_work(text)


def test_training_file_keeps_the_right_final_answers():
    rows = [json.loads(line) for line in open(TRAIN_V5, encoding="utf-8")]
    old = {r["id"]: r for r in map(json.loads, open(ROOT / "data/generated/train_v4.jsonl", encoding="utf-8"))}
    assert len(rows) > 1500 and all(check(row, row["reply"], truncated=False) for row in rows)
    assert all(row["reply"] == show_work(old[row["id"]]["reply"]) for row in rows)
