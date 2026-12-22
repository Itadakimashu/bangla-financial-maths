import json
from decimal import Decimal

from src.evaluate import score
from src.extract import extract_answer
from src.generator.build import PATHS, TRAIN_V2, build_all, build_train_v2, check_leakage
from src.prompts import assistant_message


def load(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def test_version_2_file_is_current_balanced_and_leak_free():
    rows = load(TRAIN_V2)
    assert rows == build_train_v2(build_all())
    assert len(rows) == 5000 and len({r["template_id"] for r in rows}) == 90
    assert len({r["question_bn"] for r in rows}) == 5000
    assert sum(r["digit_script"] == "bn" for r in rows) == 2500
    check_leakage({"train": rows, "val": load(PATHS["val"]), "test": load(PATHS["test"])})


def test_worked_targets_score_as_correct():
    for path in (TRAIN_V2, *PATHS.values()):
        for row in load(path):
            value, method = extract_answer(assistant_message(row, worked=True)["content"])
            assert method == "final_line" and score(value, Decimal(row["answer"]))[0], row["id"]
