"""Family 9: currency conversion. Rates are invented within a plausible range and stated."""

from decimal import Decimal
from typing import NamedTuple

from src.generator.core import Ctx, Problem, template
from src.generator.vocab import PEOPLE


class Currency(NamedTuple):
    name: str
    low: int  # taka per unit, in paisa
    high: int


CURRENCIES = [
    Currency("মার্কিন ডলার", 10800, 12800),
    Currency("ইউরো", 12000, 14800),
    Currency("পাউন্ড", 14000, 16800),
    Currency("সৌদি রিয়াল", 2900, 3400),
    Currency("মালয়েশীয় রিঙ্গিত", 2500, 3100),
]


def _rate(c: Ctx, currency: Currency) -> Decimal:
    return Decimal(c.rng.randint(currency.low // 5, currency.high // 5) * 5) / 100


def _foreign(c: Ctx) -> Decimal:
    return c.amount(*c.pick([(50, 900), (1000, 9000), (10000, 200000)]))


@template("currency", "train", "easy")
def cur_to_taka(c: Ctx) -> Problem:
    cur, person, amount = c.pick(CURRENCIES), c.pick(PEOPLE), _foreign(c)
    rate = _rate(c, cur)
    taka = amount * rate
    f, r, one = c.money(amount), c.num(rate), c.num(1)
    return Problem(
        [
            f"{one} {cur.name} = {r} টাকা হলে {f} {cur.name} সমান কত টাকা?",
            f"{person.base} {f} {cur.name} ভাঙালেন। প্রতি {cur.name}ের বিনিময় হার {r} টাকা হলে তিনি কত টাকা পেলেন?".replace("ইউরোের", "ইউরোর"),
            f"বিনিময় হার: {one} {cur.name} = {r} টাকা। {f} {cur.name} টাকায় রূপান্তর করলে কত টাকা হয়?",
        ],
        [c.line("টাকার পরিমাণ", f"{c.calc(amount)} × {r}", taka)],
        taka,
    )


@template("currency", "train", "medium")
def cur_from_taka(c: Ctx) -> Problem:
    cur, person = c.pick(CURRENCIES), c.pick(PEOPLE)
    taka, rate = c.amount(*c.pick([(5000, 90000), (100000, 5000000)]), step=100), _rate(c, cur)
    foreign = taka / rate
    t, r, one = c.money(taka), c.num(rate), c.num(1)
    return Problem(
        [
            f"{one} {cur.name} = {r} টাকা হলে {t} টাকায় কত {cur.name} পাওয়া যাবে?",
            f"{person.base} বিদেশে যাওয়ার আগে {t} টাকা দিয়ে {cur.name} কিনলেন। বিনিময় হার {one} {cur.name} = {r} টাকা। তিনি কত {cur.name} পেলেন?",
            f"{t} টাকা সমান কত {cur.name}, যদি প্রতি {one} {cur.name} কিনতে {r} টাকা লাগে?",
        ],
        [c.line("বৈদেশিক মুদ্রা", f"{c.calc(taka)} ÷ {r}", foreign, cur.name)],
        foreign,
        cur.name,
    )


@template("currency", "train", "medium")
def cur_remittance_bonus(c: Ctx) -> Problem:
    cur, person, amount = c.pick(CURRENCIES), c.pick(PEOPLE), _foreign(c)
    rate, bonus_rate = _rate(c, cur), Decimal(c.pick(["1", "2", "2.5", "3", "4"]))
    taka = amount * rate
    bonus = taka * bonus_rate / 100
    c.require(bonus == round(bonus, 2))
    total = taka + bonus
    f, r, b, one = c.money(amount), c.num(rate), c.num(bonus_rate), c.num(1)
    return Problem(
        [
            f"{person.genitive} ভাই বিদেশ থেকে {f} {cur.name} পাঠালেন। {one} {cur.name} = {r} টাকা এবং রেমিট্যান্সে {b}% প্রণোদনা যোগ হলে মোট কত টাকা পাওয়া যাবে?",
            f"{f} {cur.name} রেমিট্যান্স এসেছে। বিনিময় হার {one} {cur.name} = {r} টাকা। টাকার অঙ্কের ওপর {b}% প্রণোদনাসহ মোট কত টাকা?",
            f"প্রবাসী আয় {f} {cur.name}, বিনিময় হার প্রতি {cur.name} {r} টাকা। সঙ্গে {b}% প্রণোদনা দেওয়া হলে প্রাপক মোট কত টাকা পাবেন?",
        ],
        [
            c.line("টাকার পরিমাণ", f"{c.calc(amount)} × {r}", taka),
            c.line("প্রণোদনা", f"{c.calc(taka)} × {b} ÷ {c.num(100)}", bonus),
            c.line("মোট টাকা", f"{c.calc(taka)} + {c.calc(bonus)}", total),
        ],
        total,
    )


@template("currency", "val", "medium")
def cur_bank_fee(c: Ctx) -> Problem:
    cur, person, amount = c.pick(CURRENCIES), c.pick(PEOPLE), _foreign(c)
    rate, fee = _rate(c, cur), Decimal(c.pick([100, 150, 200, 250, 300, 500]))
    taka = amount * rate
    final = taka - fee
    f, r, k, one = c.money(amount), c.num(rate), c.money(fee), c.num(1)
    return Problem(
        [
            f"{person.base} {f} {cur.name} ভাঙাতে গেলেন। {one} {cur.name} = {r} টাকা এবং ব্যাংক {k} টাকা ফি কেটে রাখে। তিনি হাতে কত টাকা পাবেন?",
            f"{f} {cur.name} টাকায় বদলানো হলো, হার {one} {cur.name} = {r} টাকা। {k} টাকা সেবা মাশুল বাদ দিলে কত টাকা থাকে?",
            f"বিনিময় হার {one} {cur.name} = {r} টাকা। {f} {cur.name} বদলে {k} টাকা চার্জ দেওয়ার পর কত টাকা পাওয়া যাবে?",
        ],
        [
            c.line("টাকার পরিমাণ", f"{c.calc(amount)} × {r}", taka),
            c.line("হাতে পাওয়া টাকা", f"{c.calc(taka)} − {c.calc(fee)}", final),
        ],
        final,
    )


@template("currency", "test", "medium")
def cur_cross(c: Ctx) -> Problem:
    (a, b), person, amount = c.rng.sample(CURRENCIES, 2), c.pick(PEOPLE), _foreign(c)
    ra, rb = _rate(c, a), _rate(c, b)
    taka = amount * ra
    result = taka / rb
    f, x, y, one = c.money(amount), c.num(ra), c.num(rb), c.num(1)
    return Problem(
        [
            f"{one} {a.name} = {x} টাকা এবং {one} {b.name} = {y} টাকা। {f} {a.name} দিয়ে কত {b.name} পাওয়া যাবে?",
            f"{person.base} {f} {a.name} ভাঙিয়ে টাকা নিলেন, তারপর সেই টাকায় {b.name} কিনলেন। হার: {one} {a.name} = {x} টাকা, {one} {b.name} = {y} টাকা। তিনি কত {b.name} পেলেন?",
            f"টাকার হিসাবে {a.name} {x} টাকা ও {b.name} {y} টাকা। এই হারে {f} {a.name} সমান কত {b.name}?",
        ],
        [
            c.line("টাকার পরিমাণ", f"{c.calc(amount)} × {x}", taka),
            c.line("নতুন মুদ্রা", f"{c.calc(taka)} ÷ {y}", result, b.name),
        ],
        result,
        b.name,
    )


@template("currency", "test", "medium")
def cur_rate_gain(c: Ctx) -> Problem:
    cur, person, amount = c.pick(CURRENCIES), c.pick(PEOPLE), _foreign(c)
    buy = _rate(c, cur)
    sell = buy + Decimal(c.rng.randint(5, 100) * 5) / 100
    cost, revenue = amount * buy, amount * sell
    gain = revenue - cost
    f, x, y = c.money(amount), c.num(buy), c.num(sell)
    return Problem(
        [
            f"{person.base} প্রতি {cur.name} {x} টাকা দরে {f} {cur.name} কিনেছিলেন। পরে দর বেড়ে {y} টাকা হলে সব বিক্রি করলেন। তাঁর কত টাকা লাভ হলো?",
            f"{f} {cur.name} কেনা হলো {x} টাকা হারে এবং বিক্রি হলো {y} টাকা হারে। মোট লাভ কত টাকা?",
            f"একটি মানি এক্সচেঞ্জ {x} টাকা দরে {f} {cur.name} কিনে {y} টাকা দরে বেচল। এই লেনদেনে লাভ কত টাকা?",
        ],
        [
            c.line("ক্রয়মূল্য", f"{c.calc(amount)} × {x}", cost),
            c.line("বিক্রয়মূল্য", f"{c.calc(amount)} × {y}", revenue),
            c.line("লাভ", f"{c.calc(revenue)} − {c.calc(cost)}", gain),
        ],
        gain,
    )
