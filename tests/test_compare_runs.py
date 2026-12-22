import pytest

from scripts.compare_runs import compare, sign_flip_p


def item(name, right):
    return {"id": name, "pair_id": name[:2], "template_id": name[0], "strict": right}


def test_sign_flip_matches_mcnemar():
    assert sign_flip_p([1] * 5) == 2 / 32  # 5 gained, 0 lost
    assert sign_flip_p([1, 1, 1, -1, 0]) == 10 / 16  # questions with no change don't matter


def test_sign_flip_no_difference():
    assert sign_flip_p([1, -1]) == 1
    assert sign_flip_p([0, 0]) == 1


def test_copies_of_a_question_count_once_as_a_pair():
    old = [item(n, False) for n in ("a1b", "a1e", "a2b", "a2e")]
    new = [item("a1b", True), item("a1e", True), item("a2b", True), item("a2e", False)]
    result = compare(old, new, "strict")
    assert (result["question"]["better"], result["pair"]["better"], result["template"]["better"]) == (3, 2, 1)
    assert result["pair"]["p"] == 0.5


def test_different_questions_are_refused():
    with pytest.raises(ValueError):
        compare([item("a1b", True)], [item("a2b", True)], "strict")
