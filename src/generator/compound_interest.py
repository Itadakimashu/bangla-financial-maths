"""Family 5: compound interest over short terms, worked out period by period.

Only numbers where rounding each period and rounding once at the end give the
same answer are kept, so the gold answer does not depend on that choice.
"""

from decimal import Decimal

from src.generator.core import Ctx, Problem, template
from src.generator.vocab import PEOPLE
from src.numerals import round_money

RATES = [Decimal(n) for n in (5, 6, 7, 8, 9, 10, 11, 12)]


def _principal(c: Ctx) -> Decimal:
    low, high = c.pick([(5000, 90000), (100000, 1000000), (1000000, 10000000)])
    return c.amount(low, high, step=500)


def _grow(c: Ctx, start: Decimal, rate: Decimal, periods: int, every: int, word: str, offset: int = 0):
    """Balance after each period, plus the solution lines."""
    factor = 100 + rate
    lines, balance = [], start
    for k in range(1, periods + 1):
        value = balance * factor / 100
        label = f"{c.num((offset + k) * every)} {word} শেষে"
        lines.append(c.line(label, f"{c.calc(balance)} × {c.num(factor)} ÷ {c.num(100)}", value))
        balance = round_money(value)
    c.require(balance == round_money(start * (factor / 100) ** periods))
    return balance, lines


def _factor_line(c: Ctx, rate: Decimal) -> str:
    return c.raw_line("সুদসহ শতকরা হার", f"{c.num(100)} + {c.num(rate)}", 100 + rate)


def _level(periods: int) -> str:
    return "hard" if periods >= 4 else "medium"


@template("compound_interest", "train", "medium")
def ci_annual(c: Ctx) -> Problem:
    principal, rate, years, person = _principal(c), c.pick(RATES), c.rng.randint(2, 4), c.pick(PEOPLE)
    total, lines = _grow(c, principal, rate, years, 1, "বছর")
    p, r, n = c.money(principal), c.num(rate), c.num(years)
    return Problem(
        [
            f"বার্ষিক {r}% চক্রবৃদ্ধি সুদে {p} টাকা {n} বছর জমা রাখলে সুদে-আসলে কত টাকা হবে? সুদ বছরে একবার যোগ হয়।",
            f"{person.base} {p} টাকার একটি এফডিআর করলেন। সুদের হার বছরে {r}% এবং প্রতি বছর শেষে সুদ আসলের সঙ্গে যোগ হয়। {n} বছর পর মোট কত টাকা হবে?",
            f"আসল {p} টাকা, বার্ষিক চক্রবৃদ্ধি সুদের হার {r}%, সময় {n} বছর। চক্রবৃদ্ধি মূল কত টাকা?",
        ],
        [_factor_line(c, rate), *lines],
        total,
        difficulty=_level(years),
    )


@template("compound_interest", "train", "medium")
def ci_half_yearly(c: Ctx) -> Problem:
    principal, rate, periods, person = _principal(c), c.pick([6, 7, 8, 9, 10, 12]), c.rng.randint(2, 4), c.pick(PEOPLE)
    half = Decimal(rate) / 2
    total, lines = _grow(c, principal, half, periods, 6, "মাস")
    p, r, n = c.money(principal), c.num(rate), c.num(periods * 6)
    return Problem(
        [
            f"{p} টাকা বার্ষিক {r}% হারে {n} মাসের জন্য জমা রাখা হলো। সুদ প্রতি ছয় মাসে চক্রবৃদ্ধি হয়। মেয়াদ শেষে মোট কত টাকা হবে?",
            f"{person.base} ব্যাংকে {p} টাকা রাখলেন। বার্ষিক সুদের হার {r}%, যা ষাণ্মাসিক ভিত্তিতে চক্রবৃদ্ধি হয়। {n} মাস পর তিনি মোট কত টাকা পাবেন?",
            f"বছরে {r}% সুদে {p} টাকা বিনিয়োগ করা হলো এবং বছরে দুইবার সুদ আসলে যোগ হয়। {n} মাস শেষে সুদ-আসল কত টাকা?",
        ],
        [c.raw_line("ছয় মাসের সুদের হার", f"{r} ÷ {c.num(2)}", half), _factor_line(c, half), *lines],
        total,
        difficulty=_level(periods),
    )


@template("compound_interest", "train", "medium")
def ci_monthly(c: Ctx) -> Problem:
    principal, rate, months, person = _principal(c), c.pick([6, 9, 12, 15, 18]), c.rng.randint(2, 5), c.pick(PEOPLE)
    monthly = Decimal(rate) / 12
    total, lines = _grow(c, principal, monthly, months, 1, "মাস")
    p, r, n = c.money(principal), c.num(rate), c.num(months)
    return Problem(
        [
            f"বার্ষিক {r}% সুদে {p} টাকা জমা রাখা হলো। সুদ প্রতি মাসে চক্রবৃদ্ধি হয়। {n} মাস পর মোট কত টাকা হবে?",
            f"{person.base} {p} টাকা ঋণ নিলেন। বার্ষিক সুদের হার {r}% এবং সুদ মাসিক ভিত্তিতে চক্রবৃদ্ধি হয়। {n} মাস কিছু শোধ না করলে মোট দেনা কত টাকা হবে?",
            f"{p} টাকার ওপর বছরে {r}% হারে মাসিক চক্রবৃদ্ধি সুদ ধরা হলে {n} মাস শেষে সুদ-আসল কত টাকা?",
        ],
        [c.raw_line("মাসিক সুদের হার", f"{r} ÷ {c.num(12)}", monthly), _factor_line(c, monthly), *lines],
        total,
        difficulty=_level(months),
    )


@template("compound_interest", "val", "medium")
def ci_interest_only(c: Ctx) -> Problem:
    principal, rate, years, person = _principal(c), c.pick(RATES), c.rng.randint(2, 4), c.pick(PEOPLE)
    total, lines = _grow(c, principal, rate, years, 1, "বছর")
    interest = total - principal
    p, r, n = c.money(principal), c.num(rate), c.num(years)
    return Problem(
        [
            f"বার্ষিক {r}% চক্রবৃদ্ধি হারে {p} টাকার {n} বছরের চক্রবৃদ্ধি সুদ কত টাকা? সুদ বছরে একবার যোগ হয়।",
            f"{person.base} {p} টাকা {n} বছরের জন্য রাখলেন। প্রতি বছর শেষে {r}% সুদ আসলে যোগ হয়। মেয়াদ শেষে তিনি শুধু সুদ বাবদ কত টাকা পাবেন?",
            f"{p} টাকা বছরে {r}% চক্রবৃদ্ধি সুদে {n} বছর খাটালে আসলের চেয়ে কত টাকা বেশি পাওয়া যাবে? সুদ বছরে একবার যোগ হয়।",
        ],
        [_factor_line(c, rate), *lines, c.line("চক্রবৃদ্ধি সুদ", f"{c.calc(total)} − {c.calc(principal)}", interest)],
        interest,
        difficulty=_level(years),
    )


@template("compound_interest", "test", "medium")
def ci_vs_simple(c: Ctx) -> Problem:
    principal, rate, years, person = _principal(c), c.pick(RATES), c.rng.randint(2, 4), c.pick(PEOPLE)
    total, lines = _grow(c, principal, rate, years, 1, "বছর")
    compound = total - principal
    simple = principal * rate * years / 100
    gap = compound - simple
    p, r, n = c.money(principal), c.num(rate), c.num(years)
    return Problem(
        [
            f"{p} টাকা বার্ষিক {r}% হারে {n} বছর রাখলে চক্রবৃদ্ধি সুদ ও সরল সুদের পার্থক্য কত টাকা হবে? চক্রবৃদ্ধি বছরে একবার।",
            f"{person.base} {p} টাকা {n} বছরের জন্য রাখবেন। বছরে {r}% হারে সরল সুদের বদলে বার্ষিক চক্রবৃদ্ধি সুদ নিলে তিনি কত টাকা বেশি পাবেন?",
            f"একই হারে (বার্ষিক {r}%) {p} টাকার {n} বছরের বার্ষিক চক্রবৃদ্ধি সুদ সরল সুদের চেয়ে কত টাকা বেশি?",
        ],
        [
            _factor_line(c, rate),
            *lines,
            c.line("চক্রবৃদ্ধি সুদ", f"{c.calc(total)} − {c.calc(principal)}", compound),
            c.line("সরল সুদ", f"{c.calc(principal)} × {r} × {n} ÷ {c.num(100)}", simple),
            c.line("পার্থক্য", f"{c.calc(compound)} − {c.calc(simple)}", gap),
        ],
        gap,
        difficulty=_level(years),
    )


@template("compound_interest", "test", "medium")
def ci_top_up(c: Ctx) -> Problem:
    """A second deposit after the first stretch; half-yearly or monthly compounding."""
    principal, person = _principal(c), c.pick(PEOPLE)
    extra = c.amount(2000, 100000, step=500)
    every, per_year, rates, how = c.pick([
        (6, 2, [6, 8, 10, 12], "প্রতি ছয় মাসে একবার"),
        (1, 12, [6, 9, 12], "প্রতি মাসে একবার"),
    ])
    rate = Decimal(c.pick(rates))
    part = rate / per_year
    first, second = c.rng.randint(1, 2), c.rng.randint(1, 2)
    middle, lines1 = _grow(c, principal, part, first, every, "মাস")
    joined = middle + extra
    total, lines2 = _grow(c, joined, part, second, every, "মাস", offset=first)
    factor = (100 + part) / 100
    c.require(total == round_money((principal * factor**first + extra) * factor**second))
    p, e, r = c.money(principal), c.money(extra), c.num(rate)
    m1, m2 = c.num(first * every), c.num((first + second) * every)
    return Problem(
        [
            f"{person.base} {p} টাকা জমা রাখলেন। বার্ষিক সুদের হার {r}%, সুদ {how} চক্রবৃদ্ধি হয়। {m1} মাস শেষে তিনি আরও {e} টাকা জমা দিলেন। শুরু থেকে {m2} মাস পর মোট কত টাকা হবে?",
            f"একটি হিসাবে শুরুতে {p} টাকা ছিল, {m1} মাস শেষে আরও {e} টাকা যোগ করা হলো। বছরে {r}% সুদ {how} আসলে যোগ হলে শুরু থেকে {m2} মাস শেষে হিসাবে কত টাকা থাকবে?",
            f"বার্ষিক {r}% সুদ, {how} চক্রবৃদ্ধি। প্রথমে {p} টাকা এবং {m1} মাস পূর্ণ হলে আরও {e} টাকা রাখা হলো। প্রথম জমার {m2} মাস পর সুদ-আসল মোট কত টাকা?",
        ],
        [
            c.raw_line("প্রতি পর্বের সুদের হার", f"{r} ÷ {c.num(per_year)}", part),
            _factor_line(c, part),
            *lines1,
            c.line("নতুন জমার পর", f"{c.calc(middle)} + {c.calc(extra)}", joined),
            *lines2,
        ],
        total,
        difficulty=_level(first + second),
    )
