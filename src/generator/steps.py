"""Short helpers for templates: each returns (value, solution line).

They draw new numbers (Retry) when a result is not exact to 2 decimal places,
except where a final answer may be rounded.
"""

from decimal import Decimal

from src.generator.core import Ctx
from src.numerals import round_money


def _line(c: Ctx, label: str, expression: str, value: Decimal, unit: str = "টাকা", rounded: bool = False):
    c.require(rounded or value == round_money(value))
    return value, c.line(label, expression, value, unit)


def percent_of(c: Ctx, label: str, base: Decimal, rate: Decimal):
    return _line(c, label, f"{c.calc(base)} × {c.num(rate)} ÷ {c.num(100)}", base * rate / 100)


def add(c: Ctx, label: str, *values: Decimal):
    return _line(c, label, " + ".join(c.calc(v) for v in values), sum(values))


def subtract(c: Ctx, label: str, first: Decimal, second: Decimal):
    c.require(first > second)
    return _line(c, label, f"{c.calc(first)} − {c.calc(second)}", first - second)


def times(c: Ctx, label: str, value: Decimal, count, unit: str = "টাকা"):
    return _line(c, label, f"{c.calc(value)} × {c.num(count)}", value * count, unit)


def divide(c: Ctx, label: str, value: Decimal, count):
    return _line(c, label, f"{c.calc(value)} ÷ {c.num(count)}", value / count, rounded=True)


def as_percent(c: Ctx, label: str, part: Decimal, whole: Decimal):
    """part as a percentage of whole."""
    return _line(c, label, f"{c.calc(part)} × {c.num(100)} ÷ {c.calc(whole)}", part * 100 / whole, "%", rounded=True)


def before_percent(c: Ctx, label: str, value: Decimal, factor: Decimal):
    """The amount that became `value` at `factor` percent."""
    return _line(c, label, f"{c.calc(value)} × {c.num(100)} ÷ {c.num(factor)}", value * 100 / factor)
