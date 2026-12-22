"""Version 5 training data: the model's own solutions with their hard arithmetic written out.

Version 4 kept the model's way of reasoning but not its accuracy problem: its replies jump from
"2,075 × 141.4" straight to a result, and on the fresh test set such jumps are often wrong
(results/arithmetic_audit.json). Here every reply keeps its own words. Where it states the result
of a hard multiplication or division, the small steps of version 2 and 3 (src/worked.py) go in
just before the result:

    3. দাম = 2,075 × 141.4
       141.4 × 2,000 = 2,82,800
       141.4 × 70 = 9,898, মোট 2,92,698
       141.4 × 5 = 707, মোট 2,93,405
       = 2,93,405 টাকা

A reply is dropped if any step it states is wrong or wrongly rounded, if a hard step can't be
read, or if a number has misplaced commas.

    python -m src.show_work    # reads train_v4.jsonl, writes train_v5.jsonl
"""

import ast
import json
import re
import unicodedata
from collections import Counter
from decimal import Decimal
from fractions import Fraction

from src.generator.build import MAX_WORKED_CHARS, ROOT
from src.worked import _easy_division, _easy_product, _is_power_of_ten, _Writer

SOURCE = ROOT / "data/generated/train_v4.jsonl"
TRAIN_V5 = ROOT / "data/generated/train_v5.jsonl"
INDENT = "   "
MAX_POWER = 4  # (1.06)^2 is worked out; (1.01)^36 is given in the question
_SEPARATOR = re.compile(r"\\approx|[=≈]")
_TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯−–", "0123456789--")
_NUMBER = r"\d+(?:\.\d+)?"
_GARBLED = re.compile(r"(?<![\d,.])\d+(?:,\d+)*,(?:\d|\d{4,})(?![\d])[\d,]*")  # 1,6,5,9,15 or 1,11,0400


class Unreadable(ValueError):
    """The text is not a calculation made only of numbers."""


class BadStep(ValueError):
    """A stated result is wrong, or a hard step can't be read."""


def to_ascii(text: str) -> str:
    """Bangla digits, LaTeX and markdown to a plain expression such as (3320)/(1.075)."""
    text = unicodedata.normalize("NFC", text).translate(_TO_ASCII)
    text = re.sub(r"\\text\{[^}]*\}|টাকা|\$|\*\*|৳|\\left|\\right|\\[,;! ]", "", text)
    text = text.replace("\\%", "%").replace("{,}", ",")
    text = re.sub(r"(?<=\d),\s?(?=\d)", "", text)
    for _ in range(3):  # nested fractions
        text = re.sub(r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", text)
    text = re.sub(r"\\times|\\cdot|×", "*", text)
    text = re.sub(r"\\div|÷", "/", text)
    text = re.sub(rf"({_NUMBER})\s*%", r"(\1/100)", text)
    text = re.sub(r"\^\{?(\d+)\}?", r"**\1", text)
    return text.replace("[", "(").replace("]", ")")


def expression_in(left: str) -> str:
    """The calculation at the end of the text before an equals sign."""
    line = to_ascii([part for part in left.split("\n") if part.strip(" $*")][-1]) if left.strip(" $*\n") else ""
    line = re.sub(r"^\s*(?:\d+\.\s+|-\s+|\*\s+)", "", line)  # list markers
    return re.split(r"[:⇒→]", line)[-1].strip()


class _Work:
    """Works out an expression, collecting one line per small step."""

    def __init__(self, writer: _Writer):
        self.writer, self.lines, self.hard, self.operations = writer, [], False, 0

    def run(self, node, final: bool = True) -> Decimal:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return Decimal(ast.get_source_segment(self.source, node))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -self.run(node.operand, False)
        if not isinstance(node, ast.BinOp):
            raise Unreadable
        if isinstance(node.op, (ast.Add, ast.Sub)):
            a, b = self.run(node.left, False), self.run(node.right, False)
            self.operations += 1
            value = a + b if isinstance(node.op, ast.Add) else a - b
            if not final:
                sign = "+" if isinstance(node.op, ast.Add) else "−"
                self.lines.append(f"{self.writer.num(a)} {sign} {self.writer.num(b)} = {self.writer.num(value)}")
            return value
        tops, bottoms = [], []
        self.factors(node, tops, bottoms)
        value = tops[0]
        for other in tops[1:]:
            self.hard |= not _easy_product(value, other)
            value, lines = self.writer.multiply(value, other)
            self.lines += lines
        rest = [b for b in bottoms if not _is_power_of_ten(b)]
        for other in (b for b in bottoms if _is_power_of_ten(b)):
            if value and other != 1:
                self.lines += self.writer.divide(value, other, False)[1]
            value /= other
        if len(rest) > 1:  # one division instead of several inexact ones
            for other in rest[1:]:
                self.hard |= not _easy_product(rest[0], other)
                rest[0], lines = self.writer.multiply(rest[0], other)
                self.lines += lines
        if rest:
            if value <= 0 or rest[0] <= 0:
                raise Unreadable
            self.hard |= not _easy_division(value, rest[0])
            rounded = Fraction(value) / Fraction(rest[0]) * 10**8 % 1 != 0
            if rounded and not final:
                raise Unreadable
            value, lines = self.writer.divide(value, rest[0], rounded)
            self.lines += lines
        return value

    def factors(self, node, tops: list, bottoms: list) -> None:
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Div)):
            self.operations += 1
            self.factors(node.left, tops, bottoms)
            self.factors(node.right, *((tops, bottoms) if isinstance(node.op, ast.Mult) else (bottoms, tops)))
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            power = node.right.value if isinstance(node.right, ast.Constant) else 0
            if not isinstance(power, int) or not 2 <= power <= MAX_POWER:
                raise Unreadable
            self.operations += 1
            tops += [self.run(node.left, False)] * power
        else:
            tops.append(self.run(node, False))


def true_value(expression: str) -> Fraction:
    """Exact value of a plain expression, or Unreadable."""
    if not re.fullmatch(r"[\d.\s()+\-*/]+", expression) or not re.search(r"[*/+\-]", expression.strip(" -(")):
        raise Unreadable
    if any(int(power) > MAX_POWER for power in re.findall(r"\*\*(\d+)", expression)):
        raise Unreadable
    exact = re.sub(rf"(?<!\*\*)\b{_NUMBER}", lambda m: f"Fraction('{m[0]}')", expression)
    try:
        value = eval(exact, {"Fraction": Fraction})
    except (SyntaxError, TypeError, ZeroDivisionError):
        raise Unreadable from None
    return Fraction(value)


def stated_result(right: str) -> tuple[Fraction, int, bool] | None:
    """(value, decimals shown, is a percentage) of the number right after an equals sign."""
    text = unicodedata.normalize("NFC", right).translate(_TO_ASCII).replace("{,}", ",")
    match = re.match(r"[\s$*]*(-?\d[\d,]*(?:\.\d+)?)\s*(\\?%)?", text)
    if not match:
        return None
    after = text[match.end() :].lstrip(" *$")
    if re.match(r"[×÷+/^(\-]|\\times|\\div|\\cdot|\\frac|\*", after) or re.match(r"[ $]*\*(?!\*)", text[match.end() :]):
        return None  # another expression, not a result
    number = match[1].rstrip(",").replace(",", "")
    return Fraction(number), len(number.partition(".")[2]), bool(match[2])


def is_right(true: Fraction, shown: Fraction, decimals: int) -> bool:
    return abs(true - shown) <= Fraction(1, 2 * 10**decimals)


def work_lines(expression: str, decimals: int, script: str, style: str) -> tuple[list[str], int]:
    """Small steps for a hard expression, or no lines for an easy one."""
    work = _Work(_Writer(script, style, min(-3, -decimals - 1)))
    work.source = expression.strip()
    try:
        work.run(ast.parse(work.source, mode="eval").body)
    except (SyntaxError, TypeError, AttributeError):
        raise Unreadable from None
    return (work.lines if work.hard else []), work.operations


def has_hard_product(text: str) -> bool:
    """True if a × b or a ÷ b inside unreadable text needs working."""
    for a, sign, b in re.findall(rf"({_NUMBER})\)?\s*([*/])\s*\(?({_NUMBER})", text.replace("**", "^")):
        x, y = Decimal(a), Decimal(b)
        if x and y and not (_easy_product(x, y) if sign == "*" else _easy_division(x, y)):
            return True
    return False


def show_work(reply: str) -> str:
    """The reply with the small steps of every hard calculation put in before its result."""
    if garbled := _GARBLED.search(reply.translate(_TO_ASCII)):
        raise BadStep(f"garbled commas: {garbled[0]}")
    marks = list(_SEPARATOR.finditer(reply))
    out, done, worked = [], 0, set()
    for k, mark in enumerate(marks):
        left = reply[marks[k - 1].end() if k else 0 : mark.start()]
        right = reply[mark.end() : marks[k + 1].start() if k + 1 < len(marks) else len(reply)]
        shown = stated_result(right)
        # The calculation must end on this line, or on the one before when this line starts with "=".
        if shown is None:
            continue
        expression = expression_in(left)
        value, decimals, percent = shown
        try:
            true = true_value(expression)
        except Unreadable:
            if has_hard_product(expression):
                raise BadStep(f"unreadable: {expression[:80]}") from None
            continue
        if percent and not is_right(true, value, decimals):
            true *= 100  # 0.18 ÷ 12 = 1.5%
        if not is_right(true, value, decimals):
            raise BadStep(f"wrong: {expression[:80]} = {float(value)}")
        script = "bn" if re.search("[০-৯]", left.split("\n")[-1] or left) else "en"
        # Also true for LaTeX "\,", so 15 of the 1,726 replies got commas they don't use elsewhere.
        # Left as it is, so that this still writes exactly the file version 5 was trained on.
        style = "grouped" if "," in left + right else "plain"
        try:
            lines, _ = work_lines(expression, decimals, script, style)
        except (Unreadable, ValueError):
            if has_hard_product(expression):
                raise BadStep(f"can't work out: {expression[:80]}") from None
            continue
        key = re.sub(r"[\s()]", "", expression)
        if not lines or key in worked:
            continue
        worked.add(key)
        before = reply[done : mark.start()]
        out += [before.rstrip(" "), *_insert(reply[: mark.start()], lines)]  # keeps the model's own text
        done = mark.start()
    return "".join(out) + reply[done:]


def _insert(prefix: str, lines: list[str]) -> list[str]:
    """The lines, with open $, $$ or ** closed before them and opened again after."""
    in_display = prefix.count("$$") % 2 == 1
    in_inline = prefix.replace("$$", "").count("$") % 2 == 1
    current = prefix.rsplit("\n", 1)[-1]
    in_bold = current.count("**") % 2 == 1
    if not current.strip(" $*"):  # the line starts with "=": put the steps above it
        if current.strip():
            raise BadStep("markup before a result on its own line")
        body = [f"{INDENT}{line}\n" for line in lines]
        return [f"{INDENT}$$\n", *body, f"{INDENT}$$\n", INDENT] if in_display else [*body, INDENT]
    close = ("**" if in_bold else "") + (f"\n{INDENT}$$" if in_display else " $" if in_inline else "")
    reopen = (f"$$\n{INDENT}" if in_display else "$ " if in_inline else "") + ("**" if in_bold else "")
    return [close, "\n", *(f"{INDENT}{line}\n" for line in lines), INDENT, reopen]


def main() -> None:
    with open(SOURCE, encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]
    kept, dropped = [], Counter()
    for row in rows:
        if row["reply_source"] == "reference":
            dropped["not the model's own words"] += 1
            continue
        try:
            reply = show_work(row["reply"])
        except BadStep as error:
            dropped[str(error).split(":")[0]] += 1
            continue
        if len(reply) > MAX_WORKED_CHARS:  # every row must fit the training length limit
            dropped["too long"] += 1
            continue
        kept.append({**row, "reply": reply, "work_added": reply != row["reply"]})
    with open(TRAIN_V5, "w", encoding="utf-8", newline="\n") as file:
        for row in kept:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"kept {len(kept)} of {len(rows)}, {sum(r['work_added'] for r in kept)} with added working; dropped: {dict(dropped)}")
    print("per family:", dict(sorted(Counter(r["family"] for r in kept).items())))


if __name__ == "__main__":
    main()
