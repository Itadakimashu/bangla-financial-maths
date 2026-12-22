from scripts.audit_arithmetic import steps


def test_right_and_wrong_steps():
    assert steps("মাসে টাকা = ৪৪৮৮ × ২৮.২৫ = ১২৬৭৮৬ টাকা") == [True]
    assert steps("5. টাকা = 4488 × 28.25 = 126438 টাকা") == [False]
    assert steps(r"$ \frac{1,38,000 \times 9 \times 2}{100} = 24,840 $ টাকা") == [True]
    assert steps("790 × 111.45 = 88, 045.5 টাকা") == [True]


def test_rounding_to_the_decimals_shown_is_fine():
    assert steps("100 ÷ 3 ≈ 33.33") == [True]
    assert steps("100 ÷ 3 ≈ 33.40") == [False]


def test_text_and_symbols_are_skipped():
    assert steps("P × 1.2 = 500\nসুদের হার = 9%\nমোট = 500 টাকা") == []


def test_result_on_a_later_line():
    worked = "সুদ = ১৬৬.৫ × ১,৫৫০\n   ১৬৬.৫ × ১,০০০ = ১,৬৬,৫০০\n   ১৬৬.৫ × ৫০০ = ৮৩,২৫০, মোট ২,৪৯,৭৫০\n   = "
    assert steps(worked + "২,৪৯,৭৫০ টাকা") == [True, True, False]  # the × ৫০ part is missing
    assert steps(worked + "২,৫৮,০৭৫ টাকা") == [True, True, True]
    assert steps("মোট = 500\n= 600 টাকা") == []


def test_powers_and_brackets_without_a_times_sign():
    assert steps("$ A = 87000(1 + 0.12)^2 = 87000(1.2324) = 107,118.80 $") == [False]
    assert steps(r"$ 100(1 + 0.1)^{2} = 121 $") == [True]


def test_garbled_commas_are_skipped():
    assert steps("১,৮০০ × ১৪৭.৩ = ২,৬,৫,১৪০ টাকা") == []
