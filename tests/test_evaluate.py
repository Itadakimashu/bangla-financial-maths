import json
from decimal import Decimal

import pytest

from src.evaluate import compute_metrics, finished_replies, score
from src.extract import extract_answer
from src.generator.build import PATHS
from src.prompts import CONDITIONS, SHOT_TEMPLATES, assistant_message, build_messages, load_shots


@pytest.mark.parametrize(
    "predicted, gold, expected",
    [
        ("100.00", "100", (True, True)),
        ("100.01", "100", (True, True)),
        ("100.02", "100", (False, True)),
        ("101", "100", (False, True)),
        ("101.01", "100", (False, False)),
        ("-100", "100", (False, False)),
    ],
)
def test_score(predicted, gold, expected):
    assert score(Decimal(predicted), Decimal(gold)) == expected


def test_no_answer_scores_zero():
    assert score(None, Decimal(5)) == (False, False)


def test_metrics_and_breakdowns():
    common = {"family": "vat", "steps": 2, "difficulty": "easy", "number_style": "plain", "truncated": False}
    items = [
        {**common, "digit_script": "bn", "strict": True, "tolerant": True, "method": "final_line"},
        {**common, "digit_script": "en", "strict": False, "tolerant": False, "method": "none"},
    ]
    metrics = compute_metrics(items)
    assert metrics["overall"]["strict_accuracy"] == 0.5
    assert metrics["overall"]["extraction_failure_rate"] == 0.5
    assert metrics["by_digit_script"]["bn"]["strict_accuracy"] == 1


def test_every_training_target_scores_as_correct():
    for path in PATHS.values():
        for line in open(path, encoding="utf-8"):
            row = json.loads(line)
            value, method = extract_answer(assistant_message(row)["content"])
            assert method == "final_line" and score(value, Decimal(row["answer"]))[0], row["id"]


def test_shots_come_from_train_and_match_the_digit_script():
    shots = load_shots()
    for script, rows in shots.items():
        assert [r["template_id"] for r in rows] == list(SHOT_TEMPLATES)
        assert all(r["split"] == "train" and r["digit_script"] == script for r in rows)
    question = {"question_bn": "প্রশ্ন", "digit_script": "en"}
    assert [len(build_messages(question, c, shots)) for c in CONDITIONS] == [1, 1, 7, 7]
    plain, steps = (build_messages(question, c, shots) for c in ("b3_three_shot_bn", "b4_three_shot_steps_bn"))
    assert len(steps[3]["content"]) > len(plain[3]["content"])  # B4 shows how the long sums are done
    assert steps[-1] == plain[-1]


def test_only_finished_replies_are_kept():
    reply = {"response": "x", "new_tokens": 1, "strict": True}
    items = [{**reply, "id": "a", "truncated": False}, {**reply, "id": "b", "truncated": True}]
    old = {"run_name": "r", "config": {"data_sha256": "s", "model": "m"}, "items": items}
    assert finished_replies(old, "s", "m") == {"a": {"response": "x", "new_tokens": 1, "truncated": False}}
    for sha256, model in (("other", "m"), ("s", "other")):
        with pytest.raises(SystemExit):
            finished_replies(old, sha256, model)
