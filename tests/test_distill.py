"""Which of the model's own replies become version 4 training data."""

from src.distill import check

ROW = {"answer": "1250.50"}


def test_exactly_right_reply_is_kept():
    assert check(ROW, "১০০০ + ২৫০.৫০ = ১২৫০.৫০\nচূড়ান্ত উত্তর: ১,২৫০.৫০", truncated=False)
    assert check(ROW, "1000 + 250.50 = 1250.50\nচূড়ান্ত উত্তর: 1250.50 টাকা", truncated=False)


def test_wrong_or_rounded_answer_is_dropped():
    assert not check(ROW, "চূড়ান্ত উত্তর: ১২৫১", truncated=False)
    assert not check(ROW, "চূড়ান্ত উত্তর: 1250.48", truncated=False)


def test_reply_without_final_line_is_dropped():
    # The answer is right, but the model did not use the required format.
    assert not check(ROW, "সুতরাং মোট ১২৫০.৫০ টাকা।", truncated=False)


def test_cut_off_reply_is_dropped():
    assert not check(ROW, "চূড়ান্ত উত্তর: ১২৫০.৫০", truncated=True)


def test_hinted_reply_that_mentions_the_hint_is_dropped():
    reply = "সাহায্যের সমাধান অনুযায়ী ১০০০ + ২৫০.৫০\nচূড়ান্ত উত্তর: ১২৫০.৫০"
    assert check(ROW, reply, truncated=False)  # fine as a normal reply
    assert not check(ROW, reply, truncated=False, hinted=True)


def test_misspelt_or_misplaced_final_line_is_dropped():
    assert not check(ROW, "১০০০ + ২৫০.৫০\nচূড়ান্ত উত্তার: ১২৫০.৫০", truncated=False)
    assert not check(ROW, "চূড়ান্ত উত্তর: ১২৫০.৫০\nআশা করি বুঝেছ।", truncated=False)
