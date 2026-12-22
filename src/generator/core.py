"""Shared machinery for problem templates.

A template is a function taking a Ctx and returning a Problem. All randomness
comes from ctx.rng, so running a template twice with the same seed but a
different digit_script gives the same problem written in the other script.
"""

import random
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from src.numerals import format_number, round_money, to_bn_digits

SEED = 3407
SPLITS = ("train", "val", "test")
FRESH = "fresh"  # second test set, built after version 3 training (see fresh_test.py)
FRESH_2 = "fresh2"  # third test set, built before version 5 training (see fresh_test_2.py)
DIGIT_SCRIPTS = ("bn", "en")
NUMBER_STYLES = ("plain", "grouped", "lakh_crore_words")
SCALE_WORDS = ("হাজার", "লাখ", "কোটি")
MAX_TRIES = 20_000


class Retry(Exception):
    """Raised when the drawn numbers do not suit the template; draw again."""


@dataclass
class Problem:
    questions: list[str]  # phrasing variants of the same problem
    solution: list[str]  # one calculation per line: "label = a × b = result unit"
    answer: Decimal
    unit: str = "টাকা"
    difficulty: str | None = None  # overrides the template's default


@dataclass(frozen=True)
class Template:
    template_id: str
    family: str
    split: str
    difficulty: str
    build: Callable[["Ctx"], Problem]
    version: int = 1  # dataset version that first used it


TEMPLATES: dict[str, Template] = {}


def template(family: str, split: str, difficulty: str, version: int = 1):
    """Register a template. Its split is fixed here, which prevents leakage."""
    if split not in (*SPLITS, FRESH, FRESH_2):
        raise ValueError(f"Unknown split: {split}")

    def register(build):
        template_id = build.__name__
        if template_id in TEMPLATES:
            raise ValueError(f"Duplicate template_id: {template_id}")
        TEMPLATES[template_id] = Template(template_id, family, split, difficulty, build, version)
        return build

    return register


class Ctx:
    """Random choices plus number formatting for one example."""

    def __init__(self, rng: random.Random, digit_script: str, number_style: str):
        self.rng = rng
        self.digit_script = digit_script
        self.number_style = number_style

    def pick(self, options):
        return self.rng.choice(options)

    def amount(self, low: int, high: int, step: int = 10) -> Decimal:
        """Random amount; round thousands when the style uses scale words."""
        if self.number_style == "lakh_crore_words" and high >= 2000:
            step = max(step, 100_000 if high >= 10_000_000 else 1000)
        first, last = -(-low // step), high // step
        return Decimal(self.rng.randint(first, last) * step)

    def num(self, value: Decimal | int) -> str:
        """Counts and percentages, always written plainly."""
        text = format(Decimal(value), "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return to_bn_digits(text) if self.digit_script == "bn" else text

    def money(self, value: Decimal | int) -> str:
        """Scale words only for round amounts; other amounts are grouped."""
        value = Decimal(value)
        if value != round_money(value):
            raise ValueError(f"Amount is not exact to 2 decimal places: {value}")
        value = value.quantize(Decimal(1)) if value == value.to_integral_value() else round_money(value)
        style = self.number_style
        if style == "lakh_crore_words" and (value == 0 or value % 1000 != 0):
            style = "grouped"
        return format_number(value, self.digit_script, style)

    def calc(self, value: Decimal | int) -> str:
        """Amount inside a solution: always digits, never scale words."""
        style, self.number_style = self.number_style, "plain" if self.number_style == "plain" else "grouped"
        try:
            return self.money(value)
        finally:
            self.number_style = style

    def line(self, label: str, expression: str, value: Decimal, unit: str = "টাকা") -> str:
        """Solution line ending in an amount. '≈' marks a rounded result."""
        shown = round_money(value)
        sign = "=" if shown == value else "≈"
        gap = "" if unit == "%" else " "
        return f"{label} = {expression} {sign} {self.calc(shown)}{gap}{unit}"

    def raw_line(self, label: str, expression: str, value: Decimal) -> str:
        """Solution line for a rate or factor, shown exactly and without a unit."""
        return f"{label} = {expression} = {self.num(value)}"

    def require(self, condition: bool) -> None:
        if not condition:
            raise Retry


def _shows_style(question: str, number_style: str) -> bool:
    """True if the question really contains the number style it is labelled with."""
    if number_style == "lakh_crore_words":
        return any(word in question for word in SCALE_WORDS)
    if number_style == "grouped":
        return any(a.isdigit() and b == "," and c.isdigit() for a, b, c in zip(question, question[1:], question[2:]))
    return True


def make_example(template_id: str, index: int, digit_script: str, number_style: str, seed: int = SEED) -> dict:
    """Build one dataset row. Same arguments always give the same row."""
    item = TEMPLATES[template_id]
    pair_id = f"{template_id}-{number_style}-{index:05d}"
    rng = random.Random(f"{seed}:{pair_id}")
    for _ in range(MAX_TRIES):
        try:
            problem = item.build(Ctx(rng, digit_script, number_style))
        except Retry:
            continue
        variant = rng.randrange(len(problem.questions))
        question = problem.questions[variant]
        if _shows_style(question, number_style):
            break
    else:
        raise RuntimeError(f"{template_id} cannot produce style {number_style}")
    return {
        "id": f"{pair_id}-{digit_script}",
        "pair_id": pair_id,
        "family": item.family,
        "template_id": template_id,
        "variant": variant,
        "steps": len(problem.solution),
        "difficulty": problem.difficulty or item.difficulty,
        "digit_script": digit_script,
        "number_style": number_style,
        "question_bn": question,
        "answer": str(round_money(problem.answer)),
        "answer_unit": problem.unit,
        "solution_bn": "\n".join(problem.solution),
        "split": item.split,
    }
