import json
import re
from decimal import Decimal

import pytest

from src.generator import TEMPLATES, make_example
from src.generator.core import DIGIT_SCRIPTS, NUMBER_STYLES
from src.numerals import parse_number, round_money
from src.worked import worked_solution



def number(text):
    value = parse_number(text)
    assert value is not None, text
    return value


def check(row):
    """Recompute every worked line independently of the code that wrote it."""
    original = row["solution_bn"].split("\n")
    worked = worked_solution(row).split("\n")
    for line in original:  # every step of the short solution is still there
        label, result = line.split(" = ", 1)[0], re.split(" [=≈] ", line)[-1]
        assert any(x.startswith(label) and x.endswith(result) for x in worked), line
    running, previous = None, None
    for line in worked:
        if match := re.match(r"^([\d.,]+) × ([\d.,]+) = ([\d.,]+?)(?:, (মোট|বাকি) ([\d.,]+))?$", line):
            a, b, product, kind, after = match.groups()
            assert number(a) * number(b) == number(product), line
            if kind == "মোট":
                assert number(after) == running + number(product), line
                running = number(after)
            elif kind == "বাকি":
                if previous is not None:
                    assert number(after) == previous - number(product), line
                assert number(after) < number(a) * Decimal(1).scaleb(number(b).adjusted()), line
                previous = number(after)
            else:
                running, previous = number(product), None
        elif match := re.match(r"^([\d.,]+) ÷ ([\d.,]+) = ([\d.,]+)$", line):
            a, b, result = map(number, match.groups())
            assert a / b == result, line
            previous = None
        else:
            previous = None


@pytest.mark.parametrize("template_id", TEMPLATES)
def test_worked_lines_are_correct(template_id):
    for style in NUMBER_STYLES:
        for script in DIGIT_SCRIPTS:
            for index in range(25):
                check(make_example(template_id, index, script, style))


def row(solution, style="grouped"):
    return {"digit_script": "en", "number_style": style, "question_bn": "", "solution_bn": solution}


def test_long_division_and_multiplication():
    text = worked_solution(row("মাসিক কিস্তি = 57,610 × 1.8167 ÷ 0.8167 ≈ 1,28,149.98 টাকা"))
    assert "1.8167 × 7,000 = 12,716.9, মোট 1,03,551.9" in text
    assert "0.8167 × 1,00,000 = 81,670, বাকি 22,990.087" in text
    assert text.endswith("মাসিক কিস্তি ≈ 1,28,149.98 টাকা")


def test_easy_lines_are_unchanged():
    for line in ("ছাড় = 4,500 × 20 ÷ 100 = 900 টাকা", "মোট = 4,567 + 1,234 = 5,801 টাকা"):
        assert worked_solution(row(line)) == line


def test_scale_words_are_read_out_first():
    item = row("ভ্যাট = 7,76,000 × 5 ÷ 100 = 38,800 টাকা", "lakh_crore_words")
    item["question_bn"] = "দাম 7 লাখ 76 হাজার টাকা, ভ্যাট 5%।"
    assert worked_solution(item).startswith("7 লাখ 76 হাজার = 7,76,000\n")
