"""Family 7: loan EMI (reducing balance). Formula and (1 + i)^n are given, as in dps.py."""

from decimal import Decimal
from typing import NamedTuple

from src.generator.core import Ctx, Problem, template
from src.generator.dps import power
from src.generator.vocab import LARGE_ITEMS, MID_ITEMS, PEOPLE
from src.numerals import round_money

RATES = [Decimal(n) for n in ("9", "10.5", "12", "13.5", "15", "18")]
TERMS = [12, 24, 36, 48, 60]


class Loan(NamedTuple):
    rate: Decimal
    months: int
    power: Decimal
    exact: Decimal
    emi: Decimal  # rounded to 2 decimal places
    lines: list


def _loan(c: Ctx, principal: Decimal, rate: Decimal, months: int, label: str = "মাসিক কিস্তি") -> Loan:
    monthly = rate / 1200
    pw = power(monthly, months)
    interest = principal * monthly
    exact = interest * pw / (pw - 1)
    lines = [
        c.raw_line("i", f"{c.num(rate)} ÷ {c.num(12)} ÷ {c.num(100)}", monthly),
        c.line("ঋণ × i", f"{c.calc(principal)} × {c.num(monthly)}", interest),
        c.raw_line("ঘাতের মান থেকে এক বিয়োগ", f"{c.num(pw)} − {c.num(1)}", pw - 1),
        c.line(label, f"{c.calc(interest)} × {c.num(pw)} ÷ {c.num(pw - 1)}", exact),
    ]
    return Loan(rate, months, pw, exact, round_money(exact), lines)


def _note(c: Ctx, *loans: Loan) -> str:
    one = c.num(1)
    values = " ও ".join(f"({one} + i)^{c.num(x.months)} = {c.num(x.power)}" for x in loans)
    return (
        f"(সূত্র: মাসিক কিস্তি = ঋণ × i × ({one} + i)^n ÷ [({one} + i)^n − {one}], "
        f"যেখানে i = মাসিক সুদের হার ও n = কিস্তির সংখ্যা; {values} ধরুন।)"
    )


def _principal(c: Ctx) -> Decimal:
    low, high = c.pick([(20000, 300000), (300000, 5000000)])
    return c.amount(low, high, step=1000)


def _draw(c: Ctx):
    principal = _principal(c)
    return principal, _loan(c, principal, c.pick(RATES), c.pick(TERMS))


@template("emi", "train", "hard")
def emi_basic(c: Ctx) -> Problem:
    (principal, x), person = _draw(c), c.pick(PEOPLE)
    p, r, n, note = c.money(principal), c.num(x.rate), c.num(x.months), _note(c, x)
    return Problem(
        [
            f"{person.base} ব্যাংক থেকে {p} টাকা ঋণ নিলেন। বার্ষিক সুদের হার {r}% (ক্রমহ্রাসমান স্থিতি) এবং মেয়াদ {n} মাস। মাসিক কিস্তি কত টাকা? {note}",
            f"{p} টাকার ঋণ {n}টি সমান মাসিক কিস্তিতে শোধ করতে হবে। সুদের হার বছরে {r}%, ক্রমহ্রাসমান পদ্ধতিতে। প্রতি কিস্তি কত টাকা? {note}",
            f"ঋণের পরিমাণ {p} টাকা, বার্ষিক সুদ {r}% ও মেয়াদ {n} মাস হলে ক্রমহ্রাসমান স্থিতি পদ্ধতিতে ইএমআই কত টাকা? {note}",
        ],
        x.lines,
        x.emi,
    )


@template("emi", "train", "hard")
def emi_total_payment(c: Ctx) -> Problem:
    (principal, x), person = _draw(c), c.pick(PEOPLE)
    total = x.emi * x.months
    c.require(total == round_money(x.exact * x.months))
    p, r, n, note = c.money(principal), c.num(x.rate), c.num(x.months), _note(c, x)
    return Problem(
        [
            f"{person.base} {p} টাকা ঋণ নিয়ে {n}টি মাসিক কিস্তিতে শোধ করবেন। সুদ বছরে {r}%, ক্রমহ্রাসমান স্থিতিতে। তিনি মোট কত টাকা পরিশোধ করবেন? {note}",
            f"বার্ষিক {r}% সুদে (ক্রমহ্রাসমান স্থিতি) {p} টাকার {n} মাসের ঋণে সব কিস্তি মিলিয়ে কত টাকা দিতে হবে? {note}",
            f"{p} টাকার একটি ঋণের মেয়াদ {n} মাস, সুদের হার বছরে {r}% (ক্রমহ্রাসমান স্থিতি)। মেয়াদ শেষে মোট পরিশোধ কত টাকা দাঁড়াবে? {note}",
        ],
        [*x.lines, c.line("মোট পরিশোধ", f"{c.calc(x.emi)} × {n}", total)],
        total,
    )


@template("emi", "train", "hard")
def emi_total_interest(c: Ctx) -> Problem:
    (principal, x), person = _draw(c), c.pick(PEOPLE)
    total = x.emi * x.months
    c.require(total == round_money(x.exact * x.months))
    interest = total - principal
    p, r, n, note = c.money(principal), c.num(x.rate), c.num(x.months), _note(c, x)
    return Problem(
        [
            f"{person.base} {p} টাকা ঋণ নিলেন, মেয়াদ {n} মাস, বার্ষিক সুদ {r}% (ক্রমহ্রাসমান স্থিতি)। সব কিস্তি দেওয়ার পর মোট কত টাকা সুদ দেওয়া হবে? {note}",
            f"{p} টাকার ঋণ {n}টি সমান মাসিক কিস্তিতে শোধ করলে আসলের চেয়ে কত টাকা বেশি দিতে হবে? সুদ বছরে {r}%, ক্রমহ্রাসমান স্থিতিতে। {note}",
            f"বছরে {r}% সুদে (ক্রমহ্রাসমান স্থিতি) {n} মাসের জন্য {p} টাকা ঋণ নিলে মোট সুদ কত টাকা? {note}",
        ],
        [
            *x.lines,
            c.line("মোট পরিশোধ", f"{c.calc(x.emi)} × {n}", total),
            c.line("মোট সুদ", f"{c.calc(total)} − {c.calc(principal)}", interest),
        ],
        interest,
    )


@template("emi", "val", "hard")
def emi_down_payment(c: Ctx) -> Problem:
    item, person = c.pick(MID_ITEMS[3:] + LARGE_ITEMS), c.pick(PEOPLE)
    price = c.amount(item.low, item.high, step=1000)
    down = price * c.pick([10, 20, 25, 30, 40, 50]) / 100
    c.require(down % 1000 == 0)
    principal = price - down
    x = _loan(c, principal, c.pick(RATES), c.pick(TERMS))
    p, d, r, n, note = c.money(price), c.money(down), c.num(x.rate), c.num(x.months), _note(c, x)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা। {person.base} {d} টাকা ডাউন পেমেন্ট দিয়ে বাকি টাকা ঋণ নিলেন। সুদ বছরে {r}% (ক্রমহ্রাসমান স্থিতি), মেয়াদ {n} মাস। মাসিক কিস্তি কত টাকা? {note}",
            f"{p} টাকার একটি {item.base} কিনতে শুরুতে {d} টাকা দেওয়া হলো। বাকিটা বার্ষিক {r}% সুদে (ক্রমহ্রাসমান স্থিতি) {n}টি সমান মাসিক কিস্তিতে শোধ করলে প্রতি কিস্তি কত টাকা? {note}",
            f"{person.base} {p} টাকার একটি {item.base} কিনলেন, নগদ দিলেন {d} টাকা। অবশিষ্ট টাকার ওপর {n} মাসের ঋণ, সুদের হার বছরে {r}%, ক্রমহ্রাসমান স্থিতিতে। ইএমআই কত টাকা? {note}",
        ],
        [c.line("ঋণের পরিমাণ", f"{c.calc(price)} − {c.calc(down)}", principal), *x.lines],
        x.emi,
    )


@template("emi", "test", "hard")
def emi_income_left(c: Ctx) -> Problem:
    (principal, x), person = _draw(c), c.pick(PEOPLE)
    salary = c.amount(25000, 300000, step=1000)
    c.require(x.emi < salary * 6 / 10)
    left = salary - x.emi
    p, s, r, n, note = c.money(principal), c.money(salary), c.num(x.rate), c.num(x.months), _note(c, x)
    return Problem(
        [
            f"{person.genitive} মাসিক বেতন {s} টাকা। তিনি {p} টাকা ঋণ নিয়েছেন, মেয়াদ {n} মাস, বার্ষিক সুদ {r}% (ক্রমহ্রাসমান স্থিতি)। কিস্তি দেওয়ার পর মাসে তাঁর হাতে কত টাকা থাকবে? {note}",
            f"মাসে {s} টাকা আয় করা একটি পরিবার {p} টাকার ঋণ নিল, যা {n}টি সমান মাসিক কিস্তিতে শোধ হবে। সুদ বছরে {r}%, ক্রমহ্রাসমান স্থিতিতে। কিস্তি বাদে মাসিক আয়ের কত টাকা বাকি থাকে? {note}",
            f"{person.base} মাসে {s} টাকা বেতন পান এবং সেখান থেকে একটি ঋণের কিস্তি দেন। ঋণ {p} টাকা, সুদের হার বছরে {r}% (ক্রমহ্রাসমান স্থিতি), মেয়াদ {n} মাস। কিস্তির পর বেতনের কত টাকা অবশিষ্ট থাকে? {note}",
        ],
        [*x.lines, c.line("অবশিষ্ট টাকা", f"{c.calc(salary)} − {c.calc(x.emi)}", left)],
        left,
    )


@template("emi", "test", "hard")
def emi_two_terms(c: Ctx) -> Problem:
    principal, rate, person = _principal(c), c.pick(RATES), c.pick(PEOPLE)
    short, long = sorted(c.rng.sample(TERMS, 2))
    n, m = c.num(short), c.num(long)
    x = _loan(c, principal, rate, short, f"{n} মাসে শোধ করলে কিস্তি")
    y = _loan(c, principal, rate, long, f"{m} মাসে শোধ করলে কিস্তি")
    gap = x.emi - y.emi
    c.require(gap == round_money(x.exact - y.exact))
    p, r, note = c.money(principal), c.num(rate), _note(c, x, y)
    return Problem(
        [
            f"{person.base} {p} টাকা ঋণ নেবেন, সুদ বছরে {r}% (ক্রমহ্রাসমান স্থিতি)। {n} মাসের বদলে {m} মাসে শোধ করলে মাসিক কিস্তি কত টাকা কমবে? {note}",
            f"{p} টাকার ঋণে বার্ষিক সুদ {r}%, ক্রমহ্রাসমান স্থিতিতে। মেয়াদ {n} মাস ও {m} মাস হলে দুই ক্ষেত্রে মাসিক কিস্তির পার্থক্য কত টাকা? {note}",
            f"বছরে {r}% সুদে (ক্রমহ্রাসমান স্থিতি) {p} টাকা ঋণের জন্য ব্যাংক দুটি মেয়াদ দিচ্ছে: {n} মাস ও {m} মাস। ছোট মেয়াদে প্রতি মাসে কত টাকা বেশি দিতে হবে? {note}",
        ],
        # The first two lines of the second loan repeat i and loan × i.
        [*x.lines, *y.lines[2:], c.line("পার্থক্য", f"{c.calc(x.emi)} − {c.calc(y.emi)}", gap)],
        gap,
    )
