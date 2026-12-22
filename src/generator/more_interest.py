"""Extra training templates (dataset version 2): simple and compound interest, DPS, EMI.

None may ask for the same unknown from the same facts as a val or test template.
"""

from decimal import Decimal

from src.generator import compound_interest as ci
from src.generator import dps, emi
from src.generator import simple_interest as si
from src.generator.core import Ctx, Problem, template
from src.generator.steps import add, divide, percent_of, subtract, times
from src.generator.vocab import LARGE_ITEMS, MID_ITEMS, PEOPLE
from src.numerals import round_money


def _simple(c: Ctx, label: str, principal: Decimal, rate: Decimal, years: int):
    interest = principal * rate * years / 100
    c.require(interest == round_money(interest))
    return interest, c.line(label, f"{c.calc(principal)} × {c.num(rate)} × {c.num(years)} ÷ {c.num(100)}", interest)


# --- Simple interest ---------------------------------------------------------


@template("simple_interest", "train", "medium", version=2)
def si_principal(c: Ctx) -> Problem:
    principal, rate, years, person = si._principal(c), c.pick(si.RATES), c.rng.randint(2, 8), c.pick(PEOPLE)
    interest, _ = _simple(c, "", principal, rate, years)
    i, r, n = c.money(interest), c.num(rate), c.num(years)
    return Problem(
        [
            f"বার্ষিক {r}% সরল সুদে {n} বছরে {i} টাকা সুদ পাওয়া গেল। আসল কত টাকা ছিল?",
            f"{person.base} {n} বছরে মোট {i} টাকা সরল সুদ পেতে চান। সুদের হার বছরে {r}% হলে এখন কত টাকা জমা রাখতে হবে?",
            f"সরল সুদের হার বার্ষিক {r}%, সময় {n} বছর এবং মোট সুদ {i} টাকা। কত টাকা খাটানো হয়েছিল?",
        ],
        [
            c.raw_line("পুরো সময়ের শতকরা সুদ", f"{r} × {n}", rate * years),
            c.line("আসল", f"{c.calc(interest)} × {c.num(100)} ÷ {c.num(rate * years)}", principal),
        ],
        principal,
    )


@template("simple_interest", "train", "hard", version=2)
def si_days(c: Ctx) -> Problem:
    principal, rate, person = si._principal(c), c.pick(si.RATES), c.pick(PEOPLE)
    days = c.pick([30, 45, 60, 73, 90, 120, 146, 180, 200])
    yearly, l1 = percent_of(c, "এক বছরের সুদ", principal, rate)
    interest = yearly * days / 365
    p, r, n, y = c.money(principal), c.num(rate), c.num(days), c.num(365)
    return Problem(
        [
            f"{p} টাকার ওপর বার্ষিক {r}% সরল সুদে {n} দিনের সুদ কত টাকা? {y} দিনে বছর ধরুন।",
            f"{person.base} {n} দিনের জন্য {p} টাকা ধার নিলেন। সরল সুদ বছরে {r}% এবং বছর {y} দিনের হলে কত টাকা সুদ দিতে হবে?",
            f"{n} দিনের স্বল্পমেয়াদি আমানতে {p} টাকা রাখা হলো, বার্ষিক সরল সুদ {r}%। {y} দিনের বছর হিসাবে সুদ কত টাকা হবে?",
        ],
        [l1, c.line("সুদ", f"{c.calc(yearly)} × {n} ÷ {y}", interest)],
        interest,
    )


@template("simple_interest", "train", "medium", version=2)
def si_monthly_income(c: Ctx) -> Problem:
    principal, rate, person = si._principal(c), c.pick(si.RATES), c.pick(PEOPLE)
    yearly, l1 = percent_of(c, "এক বছরের মুনাফা", principal, rate)
    monthly, l2 = divide(c, "মাসিক মুনাফা", yearly, 12)
    p, r = c.money(principal), c.num(rate)
    return Problem(
        [
            f"{person.base} মাসিক মুনাফাভিত্তিক আমানতে {p} টাকা রাখলেন। বার্ষিক মুনাফার হার {r}% হলে প্রতি মাসে কত টাকা পাবেন?",
            f"{p} টাকার একটি আমানত বছরে {r}% সরল সুদ দেয়, যা সমান ভাগে প্রতি মাসে তোলা যায়। মাসে কত টাকা তোলা যাবে?",
            f"বার্ষিক {r}% হারে {p} টাকার সরল সুদ মাসে মাসে পরিশোধ করা হয়। এক মাসের সুদ কত টাকা?",
        ],
        [l1, l2],
        monthly,
    )


@template("simple_interest", "train", "medium", version=2)
def si_loan_with_fee(c: Ctx) -> Problem:
    principal, rate, years, person = si._principal(c), c.pick(si.RATES), c.rng.randint(2, 6), c.pick(PEOPLE)
    fee = c.amount(200, 5000, step=50)
    interest, l1 = _simple(c, "সুদ", principal, rate, years)
    total, l2 = add(c, "ঋণের মোট খরচ", interest, fee)
    p, r, n, f = c.money(principal), c.num(rate), c.num(years), c.money(fee)
    return Problem(
        [
            f"{person.base} {n} বছরের জন্য {p} টাকা ঋণ নিলেন। সরল সুদ বছরে {r}% এবং শুরুতে {f} টাকা প্রসেসিং ফি। সুদ ও ফি মিলিয়ে কত টাকা খরচ হবে?",
            f"{p} টাকার ঋণে বার্ষিক সরল সুদ {r}%, মেয়াদ {n} বছর ও আবেদন ফি {f} টাকা। আসল বাদে মোট কত টাকা গুনতে হবে?",
            f"একটি সমিতি {p} টাকা ঋণে বছরে {r}% সরল সুদ এবং এককালীন {f} টাকা ফি নেয়। {n} বছরে আসলের বাইরে কত টাকা দিতে হবে?",
        ],
        [l1, l2],
        total,
    )


@template("simple_interest", "train", "medium", version=2)
def si_rate_changes(c: Ctx) -> Problem:
    principal, person, (r1, r2) = si._principal(c), c.pick(PEOPLE), c.rng.sample(si.RATES, 2)
    n1, n2 = c.rng.randint(2, 4), c.rng.randint(2, 4)
    i1, l1 = _simple(c, "প্রথম ধাপের সুদ", principal, r1, n1)
    i2, l2 = _simple(c, "দ্বিতীয় ধাপের সুদ", principal, r2, n2)
    total, l3 = add(c, "মোট সুদ", i1, i2)
    p, x, y, m, n = c.money(principal), c.num(r1), c.num(r2), c.num(n1), c.num(n2)
    return Problem(
        [
            f"{person.base} {p} টাকা জমা রাখলেন। প্রথম {m} বছর সরল সুদ বছরে {x}%, পরের {n} বছর {y}%। মোট কত টাকা সুদ পাবেন?",
            f"{p} টাকার আমানতে সরল সুদের হার প্রথম {m} বছর {x}% ছিল, তারপর {n} বছর {y}% হলো। পুরো সময়ে সুদ কত টাকা?",
            f"একই {p} টাকা শুরুতে {x}% হারে {m} বছর এবং পরে {y}% হারে {n} বছর সরল সুদে থাকল। দুই ধাপ মিলিয়ে কত টাকা সুদ হলো?",
        ],
        [l1, l2, l3],
        total,
    )


@template("simple_interest", "train", "medium", version=2)
def si_after_tax(c: Ctx) -> Problem:
    principal, rate, years, person = si._principal(c), c.pick(si.RATES), c.rng.randint(2, 5), c.pick(PEOPLE)
    tax_rate = Decimal(c.pick([5, 10, 15]))
    interest, l1 = _simple(c, "সুদ", principal, rate, years)
    tax, l2 = percent_of(c, "উৎসে কর", interest, tax_rate)
    net, l3 = subtract(c, "কর বাদে সুদ", interest, tax)
    p, r, n, t = c.money(principal), c.num(rate), c.num(years), c.num(tax_rate)
    return Problem(
        [
            f"{p} টাকা বছরে {r}% সরল সুদে {n} বছর রাখা হলো। সুদের ওপর {t}% উৎসে কর কাটলে কত টাকা সুদ হাতে আসবে?",
            f"{person.base} {n} বছরে {p} টাকার ওপর বার্ষিক {r}% সরল সুদ পেলেন। ব্যাংক সুদ থেকে {t}% কর কেটে রাখল। তিনি নিট কত টাকা সুদ পেলেন?",
            f"আসল {p} টাকা, সরল সুদ বছরে {r}%, সময় {n} বছর ও সুদের ওপর কর {t}%। কর দেওয়ার পর সুদ কত টাকা থাকে?",
        ],
        [l1, l2, l3],
        net,
    )


# --- Compound interest -------------------------------------------------------


def _chain(c: Ctx, start: Decimal, factors: list, labels: list):
    """Apply percentage factors one after another, rounding safely."""
    balance, exact, lines = start, start, []
    for factor, label in zip(factors, labels):
        value = balance * factor / 100
        lines.append(c.line(label, f"{c.calc(balance)} × {c.num(factor)} ÷ {c.num(100)}", value))
        balance, exact = round_money(value), exact * factor / 100
    c.require(balance == round_money(exact))
    return balance, lines


@template("compound_interest", "train", "medium", version=2)
def ci_quarterly(c: Ctx) -> Problem:
    principal, rate, periods, person = ci._principal(c), Decimal(c.pick([6, 8, 10, 12])), c.rng.randint(2, 4), c.pick(PEOPLE)
    part, four = rate / 4, c.num(4)
    total, lines = ci._grow(c, principal, part, periods, 3, "মাস")
    p, r, n = c.money(principal), c.num(rate), c.num(periods * 3)
    return Problem(
        [
            f"বার্ষিক {r}% সুদে {p} টাকা রাখা হলো। সুদ বছরে {four} বার, অর্থাৎ প্রতি তিন মাসে চক্রবৃদ্ধি হয়। {n} মাস পর মোট কত টাকা হবে?",
            f"{person.base} {p} টাকা জমা দিলেন। বছরে {r}% সুদ ত্রৈমাসিক ভিত্তিতে, বছরে {four} বার আসলে যোগ হয়। {n} মাস শেষে হিসাবে কত টাকা থাকবে?",
            f"আসল {p} টাকা, বার্ষিক সুদ {r}%, বছরে {four} বার ত্রৈমাসিক চক্রবৃদ্ধি। {n} মাসে সুদ-আসল কত টাকা?",
        ],
        [c.raw_line("তিন মাসের সুদের হার", f"{r} ÷ {four}", part), ci._factor_line(c, part), *lines],
        total,
        difficulty=ci._level(periods),
    )


@template("compound_interest", "train", "medium", version=2)
def ci_changing_rates(c: Ctx) -> Problem:
    principal, (r1, r2), person = ci._principal(c), c.rng.sample(ci.RATES, 2), c.pick(PEOPLE)
    total, lines = _chain(c, principal, [100 + r1, 100 + r2], ["প্রথম বছর শেষে", "দ্বিতীয় বছর শেষে"])
    p, x, y, h = c.money(principal), c.num(r1), c.num(r2), c.num(100)
    return Problem(
        [
            f"{p} টাকা চক্রবৃদ্ধি সুদে রাখা হলো। প্রথম বছর সুদ {x}%, দ্বিতীয় বছর {y}%। প্রতি বছর শেষে সুদ আসলে যোগ হলে দুই বছর পর কত টাকা হবে?",
            f"{person.base} {p} টাকা বিনিয়োগ করলেন। প্রথম বছর {x}% এবং পরের বছর সুদসহ টাকার ওপর {y}% মুনাফা হলো। শেষে মোট কত টাকা হলো?",
            f"একটি আমানতের সুদের হার প্রথম বছর {x}% ও দ্বিতীয় বছর {y}%, বার্ষিক চক্রবৃদ্ধি। শুরুতে {p} টাকা থাকলে দুই বছর শেষে কত টাকা হবে?",
        ],
        [
            c.raw_line("প্রথম বছরের শতকরা হার", f"{h} + {x}", 100 + r1),
            c.raw_line("দ্বিতীয় বছরের শতকরা হার", f"{h} + {y}", 100 + r2),
            *lines,
        ],
        total,
    )


@template("compound_interest", "train", "medium", version=2)
def ci_depreciation(c: Ctx) -> Problem:
    item, rate = c.pick(MID_ITEMS[2:] + LARGE_ITEMS[:3]), Decimal(c.pick([5, 8, 10, 12, 15, 20]))
    years, person = c.rng.randint(2, 4), c.pick(PEOPLE)
    price, factor = c.amount(item.low, item.high, step=500), 100 - rate
    value, lines = _chain(c, price, [factor] * years, [f"{c.num(k)} বছর শেষে" for k in range(1, years + 1)])
    p, r, n = c.money(price), c.num(rate), c.num(years)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা। প্রতি বছর আগের বছরের মূল্যের {r}% কমে গেলে {n} বছর পর এর মূল্য কত টাকা হবে?",
            f"{person.base} {p} টাকায় একটি {item.base} কিনলেন। বছরে {r}% হারে ক্রমহ্রাসমান অবচয় ধরলে {n} বছর শেষে মূল্য কত টাকা?",
            f"{p} টাকার একটি {item.genitive} বার্ষিক অবচয় চলতি মূল্যের {r}%। {n} বছর পর কত টাকা মূল্য থাকবে?",
        ],
        [c.raw_line("অবশিষ্ট শতকরা হার", f"{c.num(100)} − {r}", factor), *lines],
        value,
        difficulty=ci._level(years),
    )


@template("compound_interest", "train", "medium", version=2)
def ci_after_duty(c: Ctx) -> Problem:
    principal, rate, years, person = ci._principal(c), c.pick(ci.RATES), c.rng.randint(2, 3), c.pick(PEOPLE)
    duty = Decimal(c.pick([150, 500, 800, 1500, 3000]))
    total, lines = ci._grow(c, principal, rate, years, 1, "বছর")
    final, last = subtract(c, "হাতে পাওয়া টাকা", total, duty)
    p, r, n, d = c.money(principal), c.num(rate), c.num(years), c.money(duty)
    return Problem(
        [
            f"{p} টাকা বার্ষিক {r}% চক্রবৃদ্ধি সুদে {n} বছর রাখা হলো। মেয়াদ শেষে ব্যাংক {d} টাকা আবগারি শুল্ক কাটলে কত টাকা পাওয়া যাবে? সুদ বছরে একবার যোগ হয়।",
            f"{person.base} {n} বছরের এফডিআরে {p} টাকা রাখলেন, বার্ষিক চক্রবৃদ্ধি সুদ {r}%। মেয়াদ শেষে {d} টাকা চার্জ বাদে তিনি কত টাকা তুলতে পারবেন?",
            f"বছরে {r}% হারে বার্ষিক চক্রবৃদ্ধিতে {p} টাকা {n} বছর বাড়ল, তারপর {d} টাকা মাশুল কাটা হলো। শেষে কত টাকা রইল?",
        ],
        [ci._factor_line(c, rate), *lines, last],
        final,
    )


@template("compound_interest", "train", "hard", version=2)
def ci_present_value(c: Ctx) -> Problem:
    principal, rate, person = ci._principal(c), c.pick(ci.RATES), c.pick(PEOPLE)
    factor = 100 + rate
    middle = principal * factor / 100
    total = middle * factor / 100
    c.require(total == round_money(total) and middle == round_money(middle))
    t, r, h, f = c.money(total), c.num(rate), c.num(100), c.num(factor)
    return Problem(
        [
            f"বার্ষিক {r}% চক্রবৃদ্ধি সুদে দুই বছর পর {t} টাকা পেতে হলে এখন কত টাকা জমা রাখতে হবে? সুদ বছরে একবার যোগ হয়।",
            f"{person.base} দুই বছর শেষে সুদে-আসলে {t} টাকা পেলেন। সুদ ছিল বছরে {r}%, বার্ষিক চক্রবৃদ্ধি। তিনি শুরুতে কত টাকা রেখেছিলেন?",
            f"কোনো আসল বছরে {r}% বার্ষিক চক্রবৃদ্ধি সুদে দুই বছরে {t} টাকা হয়। আসল কত টাকা?",
        ],
        [
            ci._factor_line(c, rate),
            c.line("প্রথম বছর শেষের টাকা", f"{c.calc(total)} × {h} ÷ {f}", middle),
            c.line("আসল", f"{c.calc(middle)} × {h} ÷ {f}", principal),
        ],
        principal,
    )


@template("compound_interest", "train", "medium", version=2)
def ci_last_year_interest(c: Ctx) -> Problem:
    principal, rate, years, person = ci._principal(c), c.pick(ci.RATES), c.rng.randint(2, 3), c.pick(PEOPLE)
    before, lines = ci._grow(c, principal, rate, years - 1, 1, "বছর")
    interest = before * rate / 100
    c.require(round_money(interest) == round_money(principal * (1 + rate / 100) ** (years - 1) * rate / 100))
    p, r, word = c.money(principal), c.num(rate), {2: "দ্বিতীয়", 3: "তৃতীয়"}[years]
    return Problem(
        [
            f"{p} টাকা বছরে {r}% চক্রবৃদ্ধি সুদে রাখা হলো, সুদ বছরে একবার যোগ হয়। শুধু {word} বছরে কত টাকা সুদ হবে?",
            f"{person.base} {p} টাকা বার্ষিক {r}% চক্রবৃদ্ধি হারে জমা রাখলেন। কেবল {word} বছরের সুদ কত টাকা?",
            f"বার্ষিক চক্রবৃদ্ধি সুদের হার {r}% ও আসল {p} টাকা হলে শুধু {word} বছরের জন্য কত টাকা সুদ যোগ হবে?",
        ],
        [
            ci._factor_line(c, rate),
            *lines,
            c.line(f"{word} বছরের সুদ", f"{c.calc(before)} × {r} ÷ {c.num(100)}", interest),
        ],
        interest,
    )


# --- DPS ---------------------------------------------------------------------


@template("dps", "train", "hard", version=2)
def dps_with_bonus(c: Ctx) -> Problem:
    x, person, rate = dps._plan(c), c.pick(PEOPLE), Decimal(c.pick([1, 2, 5]))
    bonus, l1 = percent_of(c, "বোনাস", x.total, rate)
    final, l2 = add(c, "বোনাসসহ মোট", x.total, bonus)
    d, r, n, b = c.money(x.deposit), c.num(x.rate), c.num(x.months), c.num(rate)
    return Problem(
        [
            f"{person.base} {n} মাস ধরে প্রতি মাসের শুরুতে {d} টাকা ডিপিএসে জমা দিলেন। সুদ বছরে {r}%, মাসিক চক্রবৃদ্ধি। মেয়াদপূর্তির টাকার ওপর আরও {b}% বোনাস পেলে মোট কত টাকা পাবেন? {x.note}",
            f"মাসিক {d} টাকার ডিপিএস, মেয়াদ {n} মাস, বার্ষিক সুদ {r}% (মাসিক চক্রবৃদ্ধি, মাসের শুরুতে জমা)। সব কিস্তি সময়মতো দিলে মেয়াদ শেষের টাকায় {b}% বোনাস যোগ হয়। মোট প্রাপ্তি কত টাকা? {x.note}",
            f"প্রতি মাসের শুরুতে {d} টাকা করে {n} মাসের ডিপিএসে সুদ বছরে {r}%, মাসিক চক্রবৃদ্ধি। মেয়াদ শেষের টাকার সঙ্গে {b}% উৎসব বোনাস দিলে কত টাকা হবে? {x.note}",
        ],
        [*x.lines, l1, l2],
        final,
    )


@template("dps", "train", "medium", version=2)
def dps_two_savers(c: Ctx) -> Problem:
    (one, two), x = c.rng.sample(PEOPLE, 2), dps._plan(c)
    c.require(x.deposit >= 3000)
    first = c.amount(500, int(x.deposit) - 500, step=500)
    second = x.deposit - first
    c.require(second > 0)
    _, l0 = add(c, "মাসে মোট জমা", first, second)
    r, n, a, b = c.num(x.rate), c.num(x.months), c.money(first), c.money(second)
    return Problem(
        [
            f"{one.base} ও {two.base} প্রতি মাসের শুরুতে যথাক্রমে {a} টাকা ও {b} টাকা একই ডিপিএসে জমা দেন। বার্ষিক সুদ {r}%, মাসিক চক্রবৃদ্ধি, মেয়াদ {n} মাস। মেয়াদ শেষে মোট কত টাকা হবে? {x.note}",
            f"একটি যৌথ ডিপিএসে মাসের শুরুতে একজন {a} টাকা ও অন্যজন {b} টাকা দেন। {n} মাস পর বছরে {r}% সুদে (মাসিক চক্রবৃদ্ধি) হিসাবে কত টাকা জমবে? {x.note}",
            f"মাসের শুরুতে দুজনের জমা {a} টাকা ও {b} টাকা, এক হিসাবে। সুদের হার বছরে {r}%, মাসিক চক্রবৃদ্ধি। {n} মাসের ডিপিএস শেষে দুজনে মিলে কত টাকা পাবেন? {x.note}",
        ],
        [l0, *x.lines],
        x.total,
    )


@template("dps", "train", "hard", version=2)
def dps_loan_limit(c: Ctx) -> Problem:
    x, person, rate = dps._plan(c), c.pick(PEOPLE), Decimal(c.pick([50, 60, 70, 75, 80, 90]))
    limit = x.total * rate / 100
    c.require(round_money(limit) == round_money(x.exact * rate / 100))
    d, r, n, t = c.money(x.deposit), c.num(x.rate), c.num(x.months), c.num(rate)
    return Problem(
        [
            f"{person.base} প্রতি মাসের শুরুতে {d} টাকা করে {n} মাস ডিপিএস চালালেন, সুদ বছরে {r}% (মাসিক চক্রবৃদ্ধি)। মেয়াদ শেষের টাকার {t}% পর্যন্ত ঋণ পাওয়া যায়। সর্বোচ্চ কত টাকা ঋণ পাবেন? {x.note}",
            f"একটি ডিপিএসে মাসের শুরুতে {d} টাকা করে {n} মাস জমা হলো। বার্ষিক সুদ {r}%, মাসিক চক্রবৃদ্ধি। মেয়াদ শেষে মোট টাকার {t}% তুলে নিলে কত টাকা তোলা হবে? {x.note}",
            f"{n} মাসের ডিপিএস, মাসিক জমা {d} টাকা (মাসের শুরুতে), সুদ বছরে {r}%, মাসিক চক্রবৃদ্ধি। মেয়াদ শেষের টাকার {t}% জমি কিনতে খরচ হলে সেই খরচ কত টাকা? {x.note}",
        ],
        [*x.lines, c.line("নির্ধারিত অংশ", f"{c.calc(x.total)} × {t} ÷ {c.num(100)}", limit)],
        limit,
    )


@template("dps", "train", "medium", version=2)
def dps_simple_formula(c: Ctx) -> Problem:
    deposit, rate, months = c.amount(500, 50000, step=500), c.pick(dps.RATES), c.pick([6, 12, 18, 24, 36])
    person, units = c.pick(PEOPLE), Decimal(months * (months + 1) // 2)
    base, l1 = times(c, "জমা × মাস-একক", deposit, units)
    interest = base * rate / 1200
    c.require(interest == round_money(interest))
    d, r, n, after = c.money(deposit), c.num(rate), c.num(months), c.num(months + 1)
    one, two, twelve, hundred = c.num(1), c.num(2), c.num(12), c.num(100)
    note = f"(সূত্র: সুদ = মাসিক জমা × [n × (n + {one}) ÷ {two}] × বার্ষিক হার ÷ {twelve} ÷ {hundred}, যেখানে n = মাসের সংখ্যা।)"
    return Problem(
        [
            f"{person.base} প্রতি মাসের শুরুতে {d} টাকা করে {n} মাস জমা দিলেন। সুদ বছরে {r}%, সরল সুদে। মোট কত টাকা সুদ পাবেন? {note}",
            f"একটি সমিতিতে মাসে {d} টাকা করে {n} মাস রাখলে সরল সুদে বছরে {r}% হারে কত টাকা সুদ হবে? জমা মাসের শুরুতে। {note}",
            f"মাসের শুরুতে {d} টাকার {n}টি কিস্তিতে সরল সুদ বার্ষিক {r}%। মেয়াদ শেষে সুদের পরিমাণ কত টাকা? {note}",
        ],
        [
            c.raw_line("n-এর সঙ্গে এক যোগ", f"{n} + {one}", Decimal(months + 1)),
            c.raw_line("মাস-একক", f"{n} × {after} ÷ {two}", units),
            l1,
            c.line("সুদ", f"{c.calc(base)} × {r} ÷ {twelve} ÷ {hundred}", interest),
        ],
        interest,
    )


@template("dps", "train", "easy", version=2)
def dps_paid_in(c: Ctx) -> Problem:
    deposit, years, person = c.amount(500, 50000, step=500), c.rng.randint(2, 10), c.pick(PEOPLE)
    gain = c.amount(1000, 60000, step=500)
    yearly, l1 = times(c, "বছরে জমা", deposit, 12)
    paid, l2 = times(c, "মোট জমা", yearly, years)
    total, l3 = add(c, "মুনাফাসহ মোট", paid, gain)
    d, n, g, k = c.money(deposit), c.num(years), c.money(gain), c.num(12)
    return Problem(
        [
            f"{person.base} মাসে {d} টাকা করে {n} বছর জমা দিলেন (বছরে {k} মাস)। মেয়াদ শেষে ব্যাংক মোট {g} টাকা মুনাফা দিল। তিনি সব মিলিয়ে কত টাকা পেলেন?",
            f"{n} বছর মেয়াদি একটি ডিপিএসের মাসিক কিস্তি {d} টাকা, বছরে {k}টি কিস্তি। মোট মুনাফা {g} টাকা হলে মেয়াদ শেষে কত টাকা পাওয়া যাবে?",
            f"মাসিক {d} টাকার কিস্তি বছরে {k}টি, মেয়াদ {n} বছর। মোট জমার সঙ্গে {g} টাকা মুনাফা যোগ হলে কত টাকা হয়?",
        ],
        [l1, l2, l3],
        total,
    )


@template("dps", "train", "medium", version=2)
def dps_stopped_early(c: Ctx) -> Problem:
    deposit, person = c.amount(500, 50000, step=500), c.pick(PEOPLE)
    months, rate, fee = c.rng.randint(5, 30), Decimal(c.pick([2, 3, 4, 5])), Decimal(c.pick([100, 200, 300, 500]))
    paid, l1 = times(c, "মোট জমা", deposit, months)
    gain, l2 = percent_of(c, "মুনাফা", paid, rate)
    total, l3 = add(c, "মুনাফাসহ টাকা", paid, gain)
    final, l4 = subtract(c, "হাতে পাওয়া টাকা", total, fee)
    d, n, r, f = c.money(deposit), c.num(months), c.num(rate), c.money(fee)
    return Problem(
        [
            f"{person.base} মাসে {d} টাকা করে {n} মাস দিয়ে ডিপিএস বন্ধ করলেন। ব্যাংক মোট জমার ওপর এককালীন {r}% মুনাফা দিল এবং {f} টাকা ফি কাটল। তিনি কত টাকা পেলেন?",
            f"মেয়াদের আগে ভাঙানো ডিপিএসে {n}টি কিস্তি জমা হয়েছিল, প্রতিটি {d} টাকা। মোট জমার {r}% মুনাফা যোগ ও {f} টাকা বন্ধ ফি বাদ দিলে কত টাকা মিলবে?",
            f"মাসিক {d} টাকার ডিপিএস {n} মাস চলার পর ভাঙানো হলো। মুনাফা মোট জমার {r}% এবং চার্জ {f} টাকা হলে হাতে কত টাকা আসবে?",
        ],
        [l1, l2, l3, l4],
        final,
    )


# --- EMI ---------------------------------------------------------------------


def _given_emi(c: Ctx):
    """A loan whose instalment is stated in the question, rounded to whole taka."""
    principal, rate, months = emi._principal(c), c.pick(emi.RATES), c.pick(emi.TERMS)
    monthly = rate / 1200
    growth = emi.power(monthly, months)
    each = (principal * monthly * growth / (growth - 1)).to_integral_value()
    interest = principal * rate / 1200
    c.require(interest == round_money(interest) and each > interest)
    line = c.line("প্রথম মাসের সুদ", f"{c.calc(principal)} × {c.num(rate)} ÷ {c.num(12)} ÷ {c.num(100)}", interest)
    return principal, rate, each, interest, line


@template("emi", "train", "medium", version=2)
def emi_flat_rate(c: Ctx) -> Problem:
    principal, person = emi._principal(c), c.pick(PEOPLE)
    rate, years = Decimal(c.pick([6, 8, 9, 10, 12, 15])), c.rng.randint(2, 5)
    interest, l1 = _simple(c, "মোট সুদ", principal, rate, years)
    total, l2 = add(c, "মোট পরিশোধ", principal, interest)
    each, l4 = divide(c, "মাসিক কিস্তি", total, years * 12)
    p, r, n, k = c.money(principal), c.num(rate), c.num(years), c.num(12)
    return Problem(
        [
            f"{p} টাকা ঋণে ফ্ল্যাট (সরল) সুদ বছরে {r}%, মেয়াদ {n} বছর। আসল ও মোট সুদ সমান মাসিক কিস্তিতে দিতে হলে প্রতি কিস্তি কত টাকা? বছরে {k}টি কিস্তি।",
            f"{person.base} {n} বছরের জন্য {p} টাকা ঋণ নিলেন। পুরো আসলের ওপর বছরে {r}% সরল সুদ ধরা হয়। সুদ-আসল সমান মাসিক কিস্তিতে শোধ করলে মাসে কত টাকা দিতে হবে?",
            f"একটি সমিতি ফ্ল্যাট রেটে, অর্থাৎ পুরো আসলের ওপর সরল সুদে, বছরে {r}% হারে {n} বছর মেয়াদে {p} টাকা ঋণ দেয়। মাসিক কিস্তি সমান হলে প্রতিটি কত টাকা?",
        ],
        [l1, l2, c.raw_line("কিস্তির সংখ্যা", f"{n} × {k}", Decimal(years * 12)), l4],
        each,
    )


@template("emi", "train", "medium", version=2)
def emi_first_principal(c: Ctx) -> Problem:
    (principal, rate, each, interest, l1), person = _given_emi(c), c.pick(PEOPLE)
    part, l2 = subtract(c, "আসল বাবদ শোধ", each, interest)
    p, r, e = c.money(principal), c.num(rate), c.money(each)
    return Problem(
        [
            f"{p} টাকার ঋণে সুদ বছরে {r}% (ক্রমহ্রাসমান স্থিতি) এবং মাসিক কিস্তি {e} টাকা। প্রথম কিস্তির কত টাকা আসল শোধে যাবে?",
            f"{person.base} {p} টাকা ঋণ নিয়ে মাসে {e} টাকা কিস্তি দেন। বার্ষিক সুদ {r}%, প্রতি মাসের সুদ বাকি আসলের ওপর। প্রথম মাসে আসল কত টাকা কমবে?",
            f"ঋণ {p} টাকা, বার্ষিক সুদের হার {r}% (ক্রমহ্রাসমান স্থিতি) ও ইএমআই {e} টাকা। প্রথম মাসের সুদ বাদ দিলে কিস্তির কত টাকা আসলে জমা হয়?",
        ],
        [l1, l2],
        part,
    )


@template("emi", "train", "medium", version=2)
def emi_balance_after_one(c: Ctx) -> Problem:
    (principal, rate, each, interest, l1), person = _given_emi(c), c.pick(PEOPLE)
    total, l2 = add(c, "সুদসহ দেনা", principal, interest)
    rest, l3 = subtract(c, "বাকি ঋণ", total, each)
    p, r, e = c.money(principal), c.num(rate), c.money(each)
    return Problem(
        [
            f"{person.base} {p} টাকা ঋণ নিলেন, সুদ বছরে {r}% (ক্রমহ্রাসমান স্থিতি)। প্রথম মাস শেষে {e} টাকা কিস্তি দেওয়ার পর কত টাকা ঋণ বাকি থাকবে?",
            f"{p} টাকার ঋণের মাসিক কিস্তি {e} টাকা ও বার্ষিক সুদ {r}%, যা বাকি আসলের ওপর ধরা হয়। একটি কিস্তি দেওয়ার পর ঋণের স্থিতি কত টাকা?",
            f"ঋণের আসল {p} টাকা। এক মাস পর বছরে {r}% হারে এক মাসের সুদ যোগ হলো এবং {e} টাকা শোধ করা হলো। এখন দেনা কত টাকা?",
        ],
        [l1, l2, l3],
        rest,
    )


@template("emi", "train", "hard", version=2)
def emi_plus_old_loan(c: Ctx) -> Problem:
    (principal, x), person = emi._draw(c), c.pick(PEOPLE)
    old = c.amount(1000, 30000, step=100)
    total, last = add(c, "মাসে মোট কিস্তি", x.emi, old)
    p, r, n, o, note = c.money(principal), c.num(x.rate), c.num(x.months), c.money(old), emi._note(c, x)
    return Problem(
        [
            f"{person.base} আগে থেকেই মাসে {o} টাকা কিস্তি দেন। এবার {p} টাকা নতুন ঋণ নিলেন, মেয়াদ {n} মাস, সুদ বছরে {r}% (ক্রমহ্রাসমান স্থিতি)। এখন মাসে মোট কত টাকা কিস্তি দিতে হবে? {note}",
            f"{p} টাকার ঋণ {n}টি সমান মাসিক কিস্তিতে শোধ হবে, বার্ষিক সুদ {r}% (ক্রমহ্রাসমান স্থিতি)। সঙ্গে আরেকটি ঋণের মাসিক কিস্তি {o} টাকা। দুই ঋণ মিলিয়ে মাসে কত টাকা লাগবে? {note}",
            f"একটি ঋণের কিস্তি মাসে {o} টাকা। আরেকটি ঋণ {p} টাকার, সুদ বছরে {r}%, ক্রমহ্রাসমান স্থিতিতে, মেয়াদ {n} মাস। দুটির মাসিক কিস্তির যোগফল কত টাকা? {note}",
        ],
        [*x.lines, last],
        total,
    )


@template("emi", "train", "hard", version=2)
def emi_first_month_fee(c: Ctx) -> Problem:
    (principal, x), person, rate = emi._draw(c), c.pick(PEOPLE), Decimal(c.pick(["0.5", "1", "1.5", "2"]))
    fee, l1 = percent_of(c, "প্রসেসিং ফি", principal, rate)
    total, last = add(c, "প্রথম মাসে মোট", x.emi, fee)
    p, r, n, f, note = c.money(principal), c.num(x.rate), c.num(x.months), c.num(rate), emi._note(c, x)
    return Problem(
        [
            f"{person.base} {p} টাকা ঋণ নিলেন, মেয়াদ {n} মাস, বার্ষিক সুদ {r}% (ক্রমহ্রাসমান স্থিতি)। প্রথম কিস্তির সঙ্গে ঋণের {f}% প্রসেসিং ফি দিতে হয়। প্রথম মাসে মোট কত টাকা দিতে হবে? {note}",
            f"{p} টাকার ঋণে সুদ বছরে {r}%, ক্রমহ্রাসমান স্থিতিতে, কিস্তি {n}টি। ব্যাংক প্রথম মাসে কিস্তির সঙ্গে ঋণের পরিমাণের {f}% ফি নেয়। প্রথম মাসের খরচ কত টাকা? {note}",
            f"ঋণ {p} টাকা, মেয়াদ {n} মাস, বার্ষিক সুদ {r}% (ক্রমহ্রাসমান স্থিতি), ফি ঋণের {f}%। প্রথম মাসে ফি ও কিস্তি মিলিয়ে কত টাকা লাগবে? {note}",
        ],
        [*x.lines, l1, last],
        total,
    )


@template("emi", "train", "easy", version=2)
def emi_late_fee(c: Ctx) -> Problem:
    each, rate, person = c.amount(2000, 90000, step=50), Decimal(c.pick([1, 2, 3, 5])), c.pick(PEOPLE)
    missed = c.rng.randint(2, 6)
    due, l1 = times(c, "বকেয়া কিস্তি", each, missed)
    fine, l2 = percent_of(c, "বিলম্ব ফি", due, rate)
    total, l3 = add(c, "মোট দেয়", due, fine)
    e, r, n = c.money(each), c.num(rate), c.num(missed)
    return Problem(
        [
            f"{person.genitive} ঋণের মাসিক কিস্তি {e} টাকা। {n}টি কিস্তি বাকি পড়েছে এবং বকেয়ার ওপর {r}% বিলম্ব ফি ধরা হয়েছে। এখন মোট কত টাকা দিতে হবে?",
            f"মাসে {e} টাকার কিস্তি পরপর {n} মাস দেওয়া হয়নি। বকেয়া টাকার সঙ্গে {r}% জরিমানা যোগ হলে মোট দেনা কত টাকা?",
            f"ইএমআই {e} টাকা, বকেয়া কিস্তি {n}টি ও বিলম্ব ফি বকেয়ার {r}%। সব শোধ করতে কত টাকা লাগবে?",
        ],
        [l1, l2, l3],
        total,
    )
