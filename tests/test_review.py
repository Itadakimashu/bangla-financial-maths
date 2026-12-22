import pytest

from scripts.review import select_verified
from src.generator import make_example

PAIRS = {
    row["pair_id"]: {"bn": row, "en": make_example("vat_reverse", index, "en", "plain")}
    for index in range(3)
    for row in [make_example("vat_reverse", index, "bn", "plain")]
}


def marked(*marks):
    return [
        {"id": pair_id, "question_bn": pair["bn"]["question_bn"], "ok": mark}
        for (pair_id, pair), mark in zip(PAIRS.items(), marks)
    ]


def test_only_approved_pairs_are_kept_in_both_scripts():
    rows, status = select_verified(PAIRS, marked("Y ", "n", ""))
    assert [row["digit_script"] for row in rows] == ["bn", "en"]
    assert status == {"approved": 1, "rejected": 1, "not reviewed": 1}


def test_bad_marks_and_changed_text_are_errors():
    with pytest.raises(ValueError):
        select_verified(PAIRS, marked("maybe"))
    changed = marked("y")
    changed[0]["question_bn"] += "?"
    with pytest.raises(ValueError):
        select_verified(PAIRS, changed)
    with pytest.raises(ValueError):
        select_verified(PAIRS, marked("y") * 2)
