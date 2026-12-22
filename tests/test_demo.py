"""The demo's answer box and examples (the model itself is not loaded)."""

import json

import pytest

from app.demo import MAX_QUESTION_LENGTH, final_answer, load_examples
from src.evaluate import DATA


@pytest.mark.parametrize(
    "question, expected",
    [("৫০০ টাকা", "১,২৫,৪৫০.৫০"), ("500 টাকা", "1,25,450.50")],
)
def test_answer_uses_the_digits_of_the_question(question, expected):
    assert final_answer(question, "হিসাব\nচূড়ান্ত উত্তর: 125450.50", False) == (expected, "")


def test_warns_when_the_answer_is_uncertain():
    assert "cut off" in final_answer("5", "2 + 3 = 5", True)[1]
    assert "final answer line" in final_answer("5", "2 + 3 = 5", False)[1]
    assert final_answer("5", "জানি না", False)[0] == ""


def test_examples_are_not_test_questions():
    tests = set()
    for split in ("test", "fresh", "fresh2"):
        with open(DATA[split], encoding="utf-8") as file:
            tests |= {json.loads(line)["question_bn"] for line in file}
    examples = load_examples()
    assert len(examples) == 4 and not tests & set(examples)
    assert all(len(text) <= MAX_QUESTION_LENGTH for text in examples)
