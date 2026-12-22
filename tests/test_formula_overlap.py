from scripts.formula_overlap import signatures


def test_same_formula_in_another_story_is_found():
    assert signatures("vat_exempt_goods") & signatures("vat_then_delivery")
    assert signatures("dps_then_fixed_deposit") & signatures("dps_loan_limit")


def test_different_formulas_do_not_match():
    assert not signatures("vat_exempt_goods") & signatures("vat_amount")
    assert not signatures("ci_after_tax") & signatures("ci_annual")
