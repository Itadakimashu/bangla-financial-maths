import re
from collections import Counter, defaultdict
from decimal import Decimal

import pytest

from src.generator import TEMPLATES, make_example
from src.generator.build import build_all, check_leakage
from src.generator.core import DIGIT_SCRIPTS, FRESH, FRESH_2, NUMBER_STYLES, SPLITS
from src.numerals import find_numbers, parse_number, round_money

CONSTANTS = {Decimal(n) for n in (1, 2, 12, 100)}
OPERATORS = re.compile(r" ([×÷+−]) ")


def rows(template_id, count=40):
    for style in NUMBER_STYLES:
        for script in DIGIT_SCRIPTS:
            for index in range(count):
                yield make_example(template_id, index, script, style)


def evaluate(expression):
    """Work out 'a × b ÷ c' from left to right, without using template code."""
    parts = OPERATORS.split(expression)
    # Mixing the two kinds would make left-to-right evaluation wrong.
    assert set(parts[1::2]) <= {"×", "÷"} or set(parts[1::2]) <= {"+", "−"}
    total = parse_number(parts[0])
    for operator, text in zip(parts[1::2], parts[2::2]):
        value = parse_number(text)
        total = {
            "×": lambda: total * value,
            "÷": lambda: total / value,
            "+": lambda: total + value,
            "−": lambda: total - value,
        }[operator]()
    return total, parts[0::2]


@pytest.mark.parametrize("template_id", TEMPLATES)
def test_solution_arithmetic_is_correct(template_id):
    for row in rows(template_id):
        known = CONSTANTS | set(find_numbers(row["question_bn"]))
        for line in row["solution_bn"].split("\n"):
            _, rest = line.split(" = ", 1)
            expression, sign, result = re.split(" ([=≈]) ", rest)
            value, operands = evaluate(expression)
            result = find_numbers(result)[0]
            if sign == "=":
                assert value == result, line
            else:
                assert value != result and round_money(value) == result, line
            # Every number used must come from the question or an earlier step.
            for operand in operands:
                assert parse_number(operand) in known, (operand, row)
            known.add(result)
        assert result == Decimal(row["answer"])
        assert result > 0


@pytest.mark.parametrize("template_id", TEMPLATES)
def test_scripts_are_paired_and_never_mixed(template_id):
    for style in NUMBER_STYLES:
        for index in range(40):
            bn = make_example(template_id, index, "bn", style)
            en = make_example(template_id, index, "en", style)
            assert bn["pair_id"] == en["pair_id"] and bn["id"] != en["id"]
            assert bn["answer"] == en["answer"] and bn["variant"] == en["variant"]
            assert not re.search("[0-9]", bn["question_bn"] + bn["solution_bn"])
            assert not re.search("[০-৯]", en["question_bn"] + en["solution_bn"])


@pytest.mark.parametrize("template_id", TEMPLATES)
def test_reproducible_with_enough_phrasings(template_id):
    assert list(rows(template_id, 5)) == list(rows(template_id, 5))
    assert len({row["variant"] for row in rows(template_id)}) >= 3


def test_each_family_has_templates_in_every_split():
    splits = defaultdict(set)
    for item in TEMPLATES.values():
        splits[item.family].add(item.split)
    assert all(found == {*SPLITS, FRESH, FRESH_2} for found in splits.values())


def test_solutions_use_digits_not_scale_words():
    for template_id in TEMPLATES:
        for row in rows(template_id, 5):
            assert not re.search("হাজার|লাখ|কোটি", row["solution_bn"])


def test_full_build_is_reproducible_paired_and_leak_free():
    splits = build_all()  # raises if anything leaks between splits
    assert splits == build_all()
    assert {name: len(found) for name, found in splits.items()} == {"train": 5000, "val": 500, "test": 400}
    pairs = defaultdict(set)
    for row in splits["test"]:
        pairs[row["pair_id"]].add(row["digit_script"])
    assert all(scripts == {"bn", "en"} for scripts in pairs.values())
    for found in splits.values():
        assert len({row["id"] for row in found}) == len(found)


def test_splits_are_balanced():
    for found in build_all().values():
        for field in ("digit_script", "number_style"):
            counts = Counter(row[field] for row in found).values()
            assert max(counts) - min(counts) <= len(found) * 0.04, (field, counts)


def test_leakage_check_catches_a_shared_template():
    row = make_example("vat_amount", 0, "bn", "plain")
    with pytest.raises(ValueError):
        check_leakage({"train": [row], "test": [row]})
