"""Expand solutions so that long multiplications and divisions are worked in small steps.

The templates write short solutions such as
    মাসিক কিস্তি = 57,610 × 1.8167 ÷ 0.8167 ≈ 1,28,149.98 টাকা
A language model cannot do that in one jump. Here it becomes one line per digit:
multiplication adds partial products, division subtracts multiples of the divisor.
"""

import re
from decimal import Decimal

from src.numerals import find_numbers, format_number, parse_number

_LINE = re.compile(r"^(?P<label>.+?) = (?P<expression>.+) (?P<sign>[=≈]) (?P<result>.+)$")
_OPERATOR = re.compile(r" ([×÷+−]) ")
_SMALLEST_PLACE = -3  # rounded answers need the third decimal digit


def _digits(value: Decimal) -> str:
    """Significant digits: 0.0125 -> '125', 57000 -> '57'."""
    return format(value, "f").replace(".", "").strip("0")


def _is_power_of_ten(value: Decimal) -> bool:
    return _digits(value) == "1"


def _easy_product(a: Decimal, b: Decimal) -> bool:
    x, y = len(_digits(a)), len(_digits(b))
    return min(x, y) <= 1 or x + y <= 5


def _easy_division(a: Decimal, b: Decimal) -> bool:
    x, y = len(_digits(a)), len(_digits(b))
    if _is_power_of_ten(b):
        return True
    return (y == 1 or x + y <= 5) and (a / b * b == a) and len(_digits(a / b)) <= (8 if y == 1 else 4)


def _places(value: Decimal) -> list[Decimal]:
    """1.8167 -> [1, 0.8, 0.01, 0.006, 0.0007]."""
    _, digits, exponent = value.normalize().as_tuple()
    return [Decimal(d).scaleb(len(digits) - 1 - k + exponent) for k, d in enumerate(digits) if d]


class _Writer:
    def __init__(self, digit_script: str, number_style: str, smallest_place: int = _SMALLEST_PLACE):
        self.smallest_place = smallest_place
        self.script = digit_script
        self.style = "plain" if number_style == "plain" else "grouped"

    def num(self, value: Decimal) -> str:
        text = format(value, "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return format_number(text, self.script, self.style)

    def multiply(self, a: Decimal, b: Decimal) -> tuple[Decimal, list[str]]:
        n = self.num
        if _easy_product(a, b):
            return a * b, [f"{n(a)} × {n(b)} = {n(a * b)}"]
        if len(_places(a)) < len(_places(b)):  # split the factor with fewer digits
            a, b = b, a
        lines, total = [], Decimal(0)
        for place in _places(b):
            total += a * place
            running = f", মোট {n(total)}" if lines else ""
            lines.append(f"{n(a)} × {n(place)} = {n(a * place)}{running}")
        return total, lines

    def divide(self, a: Decimal, b: Decimal, rounded: bool) -> tuple[Decimal, list[str]]:
        """Long division. A rounded result is cut after the smallest place."""
        n = self.num
        if _easy_division(a, b):
            return a / b, [f"{n(a)} ÷ {n(b)} = {n(a / b)}"]
        lines, rest, quotient = [], a, Decimal(0)
        place = (a / b).adjusted()
        while rest and not (rounded and place < self.smallest_place):
            digit = int(rest / b.scaleb(place))
            if digit:
                part = Decimal(digit).scaleb(place)
                rest -= b * part
                quotient += part
                lines.append(f"{n(b)} × {n(part)} = {n(b * part)}, বাকি {n(rest)}")
            place -= 1
            if place < -12:
                raise ValueError(f"{a} ÷ {b} does not end")
        lines.append(f"ভাগফল {'≈' if rest else '='} {n(quotient)}")
        return quotient, lines

    def expand(self, line: str) -> list[str]:
        match = _LINE.match(line)
        parts = _OPERATOR.split(match["expression"])
        operators, values = parts[1::2], [parse_number(text) for text in parts[0::2]]
        if set(operators) <= {"+", "−"}:
            return [line]
        # Divisions by 10, 100, ... are exact, so do them before other divisions.
        steps = sorted(zip(operators, values[1:]), key=lambda s: (s[0] == "÷") + (s[0] == "÷" and not _is_power_of_ten(s[1])))
        value, work, easy = values[0], [], True
        for k, (operator, other) in enumerate(steps):
            rounded = match["sign"] == "≈" and k == len(steps) - 1
            if operator == "×":
                easy &= _easy_product(value, other)
                value, lines = self.multiply(value, other)
            else:
                easy &= not rounded and _easy_division(value, other)
                value, lines = self.divide(value, other, rounded)
            work += lines
        if easy:
            return [line]
        return [f"{match['label']} = {match['expression']}", *work, f"{match['label']} {match['sign']} {match['result']}"]


def worked_solution(row: dict) -> str:
    """The row's solution with scale words read out and long arithmetic worked."""
    writer = _Writer(row["digit_script"], row["number_style"])
    lines = []
    if row["number_style"] == "lakh_crore_words":
        for value in dict.fromkeys(find_numbers(row["question_bn"])):
            words = format_number(value, row["digit_script"], "lakh_crore_words")
            if not words.replace(" ", "").isdigit() and " " in words and words in row["question_bn"]:
                lines.append(f"{words} = {writer.num(value)}")
    for line in row["solution_bn"].split("\n"):
        lines += writer.expand(line)
    return "\n".join(lines)
