"""Family 4: simple interest and maturity amount."""

from decimal import Decimal

from src.generator.core import Ctx, Problem, template
from src.generator.vocab import PEOPLE

RATES = [Decimal(n) for n in ("4", "5", "6", "7", "7.5", "8", "9", "10", "11", "12")]


def _principal(c: Ctx) -> Decimal:
    low, high = c.pick([(2000, 90000), (100000, 2000000), (2000000, 30000000)])
    return c.amount(low, high, step=100)


@template("simple_interest", "train", "easy")
def si_interest(c: Ctx) -> Problem:
    principal, rate, years, person = _principal(c), c.pick(RATES), c.rng.randint(1, 8), c.pick(PEOPLE)
    interest = principal * rate * years / 100
    p, r, n = c.money(principal), c.num(rate), c.num(years)
    return Problem(
        [
            f"বার্ষিক {r}% সরল সুদে {p} টাকা {n} বছরের জন্য জমা রাখলে কত টাকা সুদ পাওয়া যাবে?",
            f"{person.base} ব্যাংকে {p} টাকা রাখলেন। সরল সুদের হার বছরে {r}% হলে {n} বছরে তিনি কত টাকা সুদ পাবেন?",
            f"আসল {p} টাকা, সরল সুদের হার বার্ষিক {r}% এবং সময় {n} বছর। মোট সুদ কত টাকা?",
        ],
        [c.line("সুদ", f"{c.calc(principal)} × {r} × {n} ÷ {c.num(100)}", interest)],
        interest,
    )


@template("simple_interest", "train", "easy")
def si_maturity(c: Ctx) -> Problem:
    principal, rate, years, person = _principal(c), c.pick(RATES), c.rng.randint(1, 8), c.pick(PEOPLE)
    interest = principal * rate * years / 100
    total = principal + interest
    p, r, n = c.money(principal), c.num(rate), c.num(years)
    return Problem(
        [
            f"{p} টাকা বার্ষিক {r}% সরল সুদে {n} বছর জমা রাখলে মেয়াদ শেষে সুদে-আসলে কত টাকা হবে?",
            f"{person.base} {n} বছরের জন্য {p} টাকার একটি সঞ্চয়পত্র কিনলেন। বার্ষিক সরল সুদ {r}% হলে মেয়াদ শেষে তিনি মোট কত টাকা পাবেন?",
            f"একটি সমিতি থেকে {p} টাকা ঋণ নেওয়া হলো। সরল সুদের হার বছরে {r}%। {n} বছর পর সুদসহ মোট কত টাকা ফেরত দিতে হবে?",
        ],
        [
            c.line("সুদ", f"{c.calc(principal)} × {r} × {n} ÷ {c.num(100)}", interest),
            c.line("সুদ-আসল", f"{c.calc(principal)} + {c.calc(interest)}", total),
        ],
        total,
    )


@template("simple_interest", "train", "medium")
def si_months(c: Ctx) -> Problem:
    principal, rate, person = _principal(c), c.pick(RATES), c.pick(PEOPLE)
    months = c.pick([3, 4, 5, 6, 8, 9, 10, 15, 18])
    interest = principal * rate * months / 1200
    p, r, n = c.money(principal), c.num(rate), c.num(months)
    return Problem(
        [
            f"বার্ষিক {r}% সরল সুদে {p} টাকার {n} মাসের সুদ কত টাকা?",
            f"{person.base} {n} মাসের জন্য {p} টাকা ধার নিলেন। সরল সুদের হার বছরে {r}% হলে তাঁকে কত টাকা সুদ দিতে হবে?",
            f"{p} টাকা {n} মাসের মেয়াদি আমানতে রাখা হলো। বার্ষিক সরল সুদের হার {r}% হলে মেয়াদ শেষে সুদ কত টাকা হবে?",
        ],
        [c.line("সুদ", f"{c.calc(principal)} × {r} × {n} ÷ {c.num(12)} ÷ {c.num(100)}", interest)],
        interest,
    )


@template("simple_interest", "val", "medium")
def si_rate(c: Ctx) -> Problem:
    principal, rate, years, person = _principal(c), c.pick(RATES), c.rng.randint(2, 6), c.pick(PEOPLE)
    interest = principal * rate * years / 100
    yearly = interest / years
    p, i, n = c.money(principal), c.money(interest), c.num(years)
    return Problem(
        [
            f"{p} টাকায় {n} বছরে {i} টাকা সরল সুদ হলে বার্ষিক সুদের হার শতকরা কত?",
            f"{person.base} {p} টাকা জমা রেখে {n} বছরে মোট {i} টাকা সরল সুদ পেলেন। বার্ষিক সুদের হার শতকরা কত ছিল?",
            f"আসল {p} টাকা, সময় {n} বছর ও মোট সরল সুদ {i} টাকা। বছরে শতকরা কত হারে সুদ দেওয়া হয়েছে?",
        ],
        [
            c.line("এক বছরের সুদ", f"{c.calc(interest)} ÷ {n}", yearly),
            c.line("সুদের হার", f"{c.calc(yearly)} × {c.num(100)} ÷ {c.calc(principal)}", rate, "%"),
        ],
        rate,
        "%",
    )


@template("simple_interest", "test", "medium")
def si_time(c: Ctx) -> Problem:
    principal, rate, years, person = _principal(c), c.pick(RATES), c.rng.randint(2, 12), c.pick(PEOPLE)
    yearly = principal * rate / 100
    interest = yearly * years
    p, r, i = c.money(principal), c.num(rate), c.money(interest)
    return Problem(
        [
            f"বার্ষিক {r}% সরল সুদে {p} টাকা রাখলে কত বছরে {i} টাকা সুদ হবে?",
            f"{person.base} {p} টাকা জমা রাখলেন। সরল সুদের হার বছরে {r}%। মোট {i} টাকা সুদ পেতে তাঁকে কত বছর অপেক্ষা করতে হবে?",
            f"{p} টাকার ওপর বছরে {r}% হারে সরল সুদ জমে মোট সুদ {i} টাকা হয়েছে। কত বছর টাকা জমা ছিল?",
        ],
        [
            c.line("এক বছরের সুদ", f"{c.calc(principal)} × {r} ÷ {c.num(100)}", yearly),
            c.line("সময়", f"{c.calc(interest)} ÷ {c.calc(yearly)}", Decimal(years), "বছর"),
        ],
        Decimal(years),
        "বছর",
    )


@template("simple_interest", "test", "medium")
def si_two_deposits(c: Ctx) -> Problem:
    a, b, person = _principal(c), _principal(c), c.pick(PEOPLE)
    r1, r2 = c.rng.sample(RATES, 2)
    years = c.rng.randint(2, 6)
    i1, i2 = a * r1 * years / 100, b * r2 * years / 100
    total = i1 + i2
    pa, pb, s, t, n = c.money(a), c.money(b), c.num(r1), c.num(r2), c.num(years)
    return Problem(
        [
            f"{person.base} এক ব্যাংকে {s}% ও আরেক ব্যাংকে {t}% বার্ষিক সরল সুদে যথাক্রমে {pa} টাকা ও {pb} টাকা রাখলেন। {n} বছরে দুই ব্যাংক থেকে মোট কত টাকা সুদ পাবেন?",
            f"দুটি আমানতের একটি {pa} টাকার, বার্ষিক সরল সুদ {s}%; অন্যটি {pb} টাকার, বার্ষিক সরল সুদ {t}%। {n} বছর পর দুটি মিলিয়ে মোট সুদ কত টাকা?",
            f"{pa} টাকা বছরে {s}% এবং {pb} টাকা বছরে {t}% সরল সুদে {n} বছরের জন্য খাটানো হলো। মোট কত টাকা সুদ আসবে?",
        ],
        [
            c.line("প্রথম আমানতের সুদ", f"{c.calc(a)} × {s} × {n} ÷ {c.num(100)}", i1),
            c.line("দ্বিতীয় আমানতের সুদ", f"{c.calc(b)} × {t} × {n} ÷ {c.num(100)}", i2),
            c.line("মোট সুদ", f"{c.calc(i1)} + {c.calc(i2)}", total),
        ],
        total,
    )
