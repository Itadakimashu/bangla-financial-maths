"""Family 6: DPS-style monthly deposits (start of month, monthly compounding).

The question states the formula and the value of (1 + i)^n to 4 decimal places,
so the answer is well defined without working out long powers.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

from src.generator.core import Ctx, Problem, template
from src.generator.vocab import PEOPLE
from src.numerals import round_money

RATES = [Decimal(n) for n in ("6", "7.5", "9", "12")]
TERMS = [12, 24, 36, 60, 120]


def power(monthly: Decimal, months: int) -> Decimal:
    return ((1 + monthly) ** months).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


class Plan(NamedTuple):
    deposit: Decimal
    rate: Decimal
    months: int
    monthly: Decimal
    power: Decimal
    total: Decimal  # maturity, rounded to 2 decimal places
    exact: Decimal
    note: str
    factor_lines: list
    lines: list


def _plan(c: Ctx) -> Plan:
    deposit = c.amount(500, 50000, step=500)
    rate, months = c.pick(RATES), c.pick(TERMS)
    monthly = rate / 1200
    pw = power(monthly, months)
    part = deposit * (pw - 1)
    exact = part * (1 + monthly) / monthly
    one, n = c.num(1), c.num(months)
    note = (
        f"(সূত্র: মেয়াদ শেষে টাকা = মাসিক জমা × [({one} + i)^n − {one}] × ({one} + i) ÷ i, "
        f"যেখানে i = মাসিক সুদের হার ও n = মাসের সংখ্যা; ({one} + i)^{n} = {c.num(pw)} ধরুন।)"
    )
    factor_lines = [
        c.raw_line("i", f"{c.num(rate)} ÷ {c.num(12)} ÷ {c.num(100)}", monthly),
        c.raw_line("i-এর সঙ্গে এক যোগ", f"{one} + {c.num(monthly)}", 1 + monthly),
        c.raw_line("ঘাতের মান থেকে এক বিয়োগ", f"{c.num(pw)} − {one}", pw - 1),
    ]
    lines = factor_lines + [
        c.line("জমা × বৃদ্ধি", f"{c.calc(deposit)} × {c.num(pw - 1)}", part),
        c.line("মেয়াদ শেষে টাকা", f"{c.calc(part)} × {c.num(1 + monthly)} ÷ {c.num(monthly)}", exact),
    ]
    return Plan(deposit, rate, months, monthly, pw, round_money(exact), exact, note, factor_lines, lines)


@template("dps", "train", "medium")
def dps_maturity(c: Ctx) -> Problem:
    x, person = _plan(c), c.pick(PEOPLE)
    d, r, n = c.money(x.deposit), c.num(x.rate), c.num(x.months)
    return Problem(
        [
            f"{person.base} একটি ডিপিএসে প্রতি মাসের শুরুতে {d} টাকা জমা দেন। বার্ষিক সুদের হার {r}%, মাসিক চক্রবৃদ্ধি। {n} মাস শেষে তিনি কত টাকা পাবেন? {x.note}",
            f"প্রতি মাসের শুরুতে {d} টাকা করে {n} মাস ডিপিএস চালালে মেয়াদ শেষে কত টাকা পাওয়া যাবে? সুদ বছরে {r}%, মাসিক চক্রবৃদ্ধি। {x.note}",
            f"একটি ডিপিএসের মাসিক কিস্তি {d} টাকা, মেয়াদ {n} মাস ও বার্ষিক সুদের হার {r}% (মাসিক চক্রবৃদ্ধি)। কিস্তি মাসের শুরুতে দেওয়া হয়। মেয়াদপূর্তিতে মোট টাকা কত? {x.note}",
        ],
        x.lines,
        x.total,
    )


@template("dps", "train", "medium")
def dps_interest(c: Ctx) -> Problem:
    x, person = _plan(c), c.pick(PEOPLE)
    paid = x.deposit * x.months
    interest = x.total - paid
    d, r, n = c.money(x.deposit), c.num(x.rate), c.num(x.months)
    return Problem(
        [
            f"{person.base} প্রতি মাসের শুরুতে {d} টাকা করে {n} মাস ডিপিএসে জমা দিলেন। বার্ষিক সুদ {r}%, মাসিক চক্রবৃদ্ধি। মেয়াদ শেষে তিনি মোট কত টাকা সুদ পাবেন? {x.note}",
            f"মাসিক {d} টাকার একটি ডিপিএসের মেয়াদ {n} মাস, বার্ষিক সুদের হার {r}% (মাসিক চক্রবৃদ্ধি, মাসের শুরুতে জমা)। মোট জমার চেয়ে কত টাকা বেশি পাওয়া যাবে? {x.note}",
            f"প্রতি মাসের শুরুতে {d} টাকা জমা দিলে {n} মাসে ডিপিএস থেকে মুনাফা কত টাকা হবে? সুদের হার বছরে {r}%, মাসিক চক্রবৃদ্ধি। {x.note}",
        ],
        [
            *x.lines,
            c.line("মোট জমা", f"{c.calc(x.deposit)} × {n}", paid),
            c.line("সুদ", f"{c.calc(x.total)} − {c.calc(paid)}", interest),
        ],
        interest,
    )


@template("dps", "train", "medium")
def dps_short(c: Ctx) -> Problem:
    """Two or three months, worked out month by month without the formula."""
    deposit, rate, months, person = c.amount(500, 50000, step=500), c.pick(RATES), c.rng.randint(2, 3), c.pick(PEOPLE)
    monthly = rate / 12
    factor = 100 + monthly
    balance, exact = Decimal(0), Decimal(0)
    lines = [
        c.raw_line("মাসিক সুদের হার", f"{c.num(rate)} ÷ {c.num(12)}", monthly),
        c.raw_line("সুদসহ শতকরা হার", f"{c.num(100)} + {c.num(monthly)}", factor),
    ]
    for k in range(1, months + 1):
        opening = balance + deposit
        if k > 1:
            lines.append(c.line(f"{c.num(k)} নম্বর জমার পর", f"{c.calc(balance)} + {c.calc(deposit)}", opening))
        value = opening * factor / 100
        lines.append(c.line(f"{c.num(k)} মাস শেষে", f"{c.calc(opening)} × {c.num(factor)} ÷ {c.num(100)}", value))
        balance, exact = round_money(value), (exact + deposit) * factor / 100
    c.require(balance == round_money(exact))
    d, r, n = c.money(deposit), c.num(rate), c.num(months)
    return Problem(
        [
            f"প্রতি মাসের শুরুতে {d} টাকা জমা রাখা হয়। বার্ষিক সুদ {r}%, মাসিক চক্রবৃদ্ধি। {n} মাস শেষে মোট কত টাকা হবে?",
            f"{person.base} পরপর {n} মাস, প্রতি মাসের শুরুতে {d} টাকা করে জমা দিলেন। বার্ষিক {r}% হারে সুদ প্রতি মাস শেষে যোগ হলে {n} মাস শেষে হিসাবে কত টাকা থাকবে?",
            f"মাসিক জমা {d} টাকা (মাসের শুরুতে), বার্ষিক সুদের হার {r}% এবং সুদ মাসিক চক্রবৃদ্ধি। {n} মাস পর সুদসহ মোট টাকা কত?",
        ],
        lines,
        balance,
    )


@template("dps", "val", "hard")
def dps_after_tax(c: Ctx) -> Problem:
    x, person, tax_rate = _plan(c), c.pick(PEOPLE), Decimal(c.pick([5, 10, 15]))
    paid = x.deposit * x.months
    interest = x.total - paid
    tax = round_money(interest * tax_rate / 100)
    final = x.total - tax
    c.require(final == round_money(x.exact - (x.exact - paid) * tax_rate / 100))
    d, r, n, t = c.money(x.deposit), c.num(x.rate), c.num(x.months), c.num(tax_rate)
    return Problem(
        [
            f"{person.base} প্রতি মাসের শুরুতে {d} টাকা করে {n} মাস ডিপিএসে জমা দিলেন। বার্ষিক সুদ {r}%, মাসিক চক্রবৃদ্ধি। সুদের ওপর {t}% কর কাটা হলে তিনি হাতে কত টাকা পাবেন? {x.note}",
            f"মাসিক {d} টাকার ডিপিএস, মেয়াদ {n} মাস, বার্ষিক সুদ {r}% (মাসিক চক্রবৃদ্ধি, মাসের শুরুতে জমা)। অর্জিত সুদ থেকে {t}% কর বাদ দিলে মেয়াদ শেষে কত টাকা মিলবে? {x.note}",
            f"একটি ডিপিএসে {n} মাস ধরে প্রতি মাসের শুরুতে {d} টাকা দেওয়া হলো; সুদ বছরে {r}%, মাসিক চক্রবৃদ্ধি। ব্যাংক শুধু সুদের ওপর {t}% কর কাটে। কর কাটার পর মোট প্রাপ্তি কত টাকা? {x.note}",
        ],
        [
            *x.lines,
            c.line("মোট জমা", f"{c.calc(x.deposit)} × {n}", paid),
            c.line("সুদ", f"{c.calc(x.total)} − {c.calc(paid)}", interest),
            c.line("কর", f"{c.calc(interest)} × {t} ÷ {c.num(100)}", interest * tax_rate / 100),
            c.line("হাতে পাওয়া টাকা", f"{c.calc(x.total)} − {c.calc(tax)}", final),
        ],
        final,
    )


@template("dps", "test", "hard")
def dps_shortfall(c: Ctx) -> Problem:
    x, person = _plan(c), c.pick(PEOPLE)
    step = Decimal(10000 if x.total < 1000000 else 100000)
    goal = (x.total // step + c.rng.randint(1, 5)) * step
    gap = goal - x.total
    d, r, n, g = c.money(x.deposit), c.num(x.rate), c.num(x.months), c.money(goal)
    return Problem(
        [
            f"{person.genitive} লক্ষ্য {g} টাকা জমানো। তিনি {n} মাস ধরে প্রতি মাসের শুরুতে {d} টাকা ডিপিএসে দেন; সুদ বছরে {r}%, মাসিক চক্রবৃদ্ধি। মেয়াদ শেষে লক্ষ্যের চেয়ে কত টাকা কম পড়বে? {x.note}",
            f"একটি ব্যবসা শুরু করতে {g} টাকা দরকার। মাসের শুরুতে {d} টাকা কিস্তির {n} মাসের ডিপিএস আছে, বার্ষিক সুদ {r}% (মাসিক চক্রবৃদ্ধি)। ডিপিএসের টাকা পাওয়ার পর আরও কত টাকা লাগবে? {x.note}",
            f"{n} মাস পর {g} টাকা লাগবে ভেবে {person.base} প্রতি মাসের শুরুতে {d} টাকা করে ডিপিএস করছেন। সুদের হার বছরে {r}%, মাসিক চক্রবৃদ্ধি। মেয়াদ শেষে তাঁর আর কত টাকা জোগাড় করতে হবে? {x.note}",
        ],
        [*x.lines, c.line("ঘাটতি", f"{c.calc(goal)} − {c.calc(x.total)}", gap)],
        gap,
    )


@template("dps", "test", "hard")
def dps_required_deposit(c: Ctx) -> Problem:
    x, person = _plan(c), c.pick(PEOPLE)
    goal = c.amount(50000, 5000000, step=10000)
    top = goal * x.monthly
    bottom = (x.power - 1) * (1 + x.monthly)
    deposit = top / bottom
    c.require(Decimal(300) <= deposit <= 100000)
    g, r, n = c.money(goal), c.num(x.rate), c.num(x.months)
    return Problem(
        [
            f"{person.base} {n} মাস পর {g} টাকা পেতে চান। ডিপিএসে বার্ষিক সুদ {r}%, মাসিক চক্রবৃদ্ধি এবং জমা মাসের শুরুতে। প্রতি মাসে কত টাকা জমা দিতে হবে? {x.note}",
            f"বছরে {r}% সুদের (মাসিক চক্রবৃদ্ধি) একটি ডিপিএস থেকে {n} মাস শেষে {g} টাকা তুলতে হলে প্রতি মাসের শুরুতে কত টাকার কিস্তি দরকার? {x.note}",
            f"মেয়াদ শেষে {g} টাকা পাওয়ার জন্য {n} মাসের ডিপিএসের মাসিক কিস্তি কত টাকা হওয়া উচিত? কিস্তি মাসের শুরুতে, সুদ বছরে {r}%, মাসিক চক্রবৃদ্ধি। {x.note}",
        ],
        [
            *x.factor_lines,
            c.raw_line("ভাজক", f"{c.num(x.power - 1)} × {c.num(1 + x.monthly)}", bottom),
            c.line("লক্ষ্য × i", f"{c.calc(goal)} × {c.num(x.monthly)}", top),
            c.line("মাসিক জমা", f"{c.calc(top)} ÷ {c.num(bottom)}", deposit),
        ],
        deposit,
    )
