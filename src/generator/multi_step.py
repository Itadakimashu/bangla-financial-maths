"""Family 10: problems that chain several of the basic calculations."""

from decimal import Decimal

from src.generator.core import Ctx, Problem, template
from src.generator.vocab import LARGE_ITEMS, MID_ITEMS, PEOPLE

DISCOUNTS = [Decimal(n) for n in (5, 8, 10, 12, 15, 20, 25, 30)]
VATS = [Decimal(n) for n in ("5", "7.5", "10", "15")]
ITEMS = MID_ITEMS + LARGE_ITEMS[:3]


def _price(c: Ctx, item) -> Decimal:
    # Multiples of 200 keep a discount followed by VAT exact to 2 decimal places.
    return c.amount(item.low, item.high, step=200)


def _budget(c: Ctx):
    """Monthly income and three expenses that leave some savings."""
    income = c.amount(25000, 300000, step=500)
    rent = c.amount(5000, 80000, step=500)
    food = c.amount(5000, 50000, step=500)
    other = c.amount(2000, 40000, step=500)
    spent = rent + food + other
    c.require(spent < income * 9 / 10)
    return income, rent, food, other, spent


@template("multi_step", "train", "medium")
def ms_discount_vat(c: Ctx) -> Problem:
    item, person, rate, vat_rate = c.pick(ITEMS), c.pick(PEOPLE), c.pick(DISCOUNTS), c.pick(VATS)
    price = _price(c, item)
    saved = price * rate / 100
    reduced = price - saved
    vat = reduced * vat_rate / 100
    total = reduced + vat
    p, r, v = c.money(price), c.num(rate), c.num(vat_rate)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা। {r}% ছাড়ের পর যে দাম হয়, তার ওপর {v}% ভ্যাট দিতে হয়। মোট কত টাকা লাগবে?",
            f"{person.base} {p} টাকার একটি {item.base} {r}% ছাড়ে কিনলেন এবং ছাড়ের পরের দামের ওপর {v}% ভ্যাট দিলেন। তাঁর মোট খরচ কত টাকা?",
            f"{p} টাকা মূল্যের একটি {item.genitive} ওপর আগে {r}% ছাড়, তারপর কমানো দামে {v}% ভ্যাট হিসাব করা হলো। চূড়ান্ত বিল কত টাকা?",
        ],
        [
            c.line("ছাড়", f"{c.calc(price)} × {r} ÷ {c.num(100)}", saved),
            c.line("ছাড়ের পর দাম", f"{c.calc(price)} − {c.calc(saved)}", reduced),
            c.line("ভ্যাট", f"{c.calc(reduced)} × {v} ÷ {c.num(100)}", vat),
            c.line("মোট", f"{c.calc(reduced)} + {c.calc(vat)}", total),
        ],
        total,
    )


@template("multi_step", "train", "medium")
def ms_savings(c: Ctx) -> Problem:
    (income, rent, food, other, spent), person = _budget(c), c.pick(PEOPLE)
    months = c.rng.randint(3, 36)
    saving = income - spent
    total = saving * months
    i, a, b, o, n = c.money(income), c.money(rent), c.money(food), c.money(other), c.num(months)
    return Problem(
        [
            f"{person.genitive} মাসিক আয় {i} টাকা। বাসাভাড়া {a} টাকা, খাবার খরচ {b} টাকা ও অন্যান্য খরচ {o} টাকা। {n} মাসে তিনি মোট কত টাকা সঞ্চয় করতে পারবেন?",
            f"একটি পরিবার মাসে {i} টাকা আয় করে। প্রতি মাসে ভাড়া {a} টাকা, বাজার {b} টাকা এবং অন্য খাতে {o} টাকা খরচ হয়। বাকি টাকা জমালে {n} মাসে কত টাকা জমবে?",
            f"{person.base} মাসে {i} টাকা বেতন পান। ভাড়া, খাবার ও অন্যান্য বাবদ মাসে যথাক্রমে {a}, {b} ও {o} টাকা খরচ হলে {n} মাস পর তাঁর সঞ্চয় কত টাকা হবে?",
        ],
        [
            c.line("মাসিক খরচ", f"{c.calc(rent)} + {c.calc(food)} + {c.calc(other)}", spent),
            c.line("মাসিক সঞ্চয়", f"{c.calc(income)} − {c.calc(spent)}", saving),
            c.line("মোট সঞ্চয়", f"{c.calc(saving)} × {n}", total),
        ],
        total,
    )


@template("multi_step", "train", "medium")
def ms_discount_installments(c: Ctx) -> Problem:
    item, person, rate = c.pick(ITEMS), c.pick(PEOPLE), c.pick(DISCOUNTS)
    price, count = _price(c, item), c.pick([3, 4, 5, 6, 8, 9, 10, 12])
    saved = price * rate / 100
    reduced = price - saved
    each = reduced / count
    p, r, n = c.money(price), c.num(rate), c.num(count)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা, তাতে {r}% ছাড় আছে। ছাড়ের পরের দাম {n}টি সমান কিস্তিতে দিলে প্রতি কিস্তি কত টাকা? কোনো সুদ নেই।",
            f"{person.base} {r}% ছাড়ে {p} টাকার একটি {item.base} কিনে সুদ ছাড়া {n}টি সমান কিস্তিতে টাকা দেবেন। প্রতি কিস্তিতে কত টাকা দিতে হবে?",
            f"{p} টাকার একটি {item.base} {r}% ছাড়ের পর {n} কিস্তিতে, বিনা সুদে কেনা যায়। সমান কিস্তি হলে প্রতিটির পরিমাণ কত টাকা?",
        ],
        [
            c.line("ছাড়", f"{c.calc(price)} × {r} ÷ {c.num(100)}", saved),
            c.line("ছাড়ের পর দাম", f"{c.calc(price)} − {c.calc(saved)}", reduced),
            c.line("প্রতি কিস্তি", f"{c.calc(reduced)} ÷ {n}", each),
        ],
        each,
    )


@template("multi_step", "val", "medium")
def ms_vat_down_installments(c: Ctx) -> Problem:
    item, person, vat_rate = c.pick(ITEMS), c.pick(PEOPLE), c.pick(VATS)
    price, count = _price(c, item), c.pick([3, 4, 6, 8, 10, 12])
    vat = price * vat_rate / 100
    total = price + vat
    down = c.amount(int(price) * 10 // 100, int(price) * 50 // 100, step=500)
    rest = total - down
    each = rest / count
    p, v, d, n = c.money(price), c.num(vat_rate), c.money(down), c.num(count)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা, সঙ্গে {v}% ভ্যাট। {person.base} শুরুতে {d} টাকা দিয়ে বাকি টাকা সুদ ছাড়া {n}টি সমান কিস্তিতে দেবেন। প্রতি কিস্তি কত টাকা?",
            f"{p} টাকার একটি {item.genitive} ওপর {v}% ভ্যাট যোগ হলো। {d} টাকা ডাউন পেমেন্টের পর অবশিষ্ট টাকা {n}টি সমান কিস্তিতে, বিনা সুদে দিতে হলে কিস্তি কত টাকা?",
            f"{person.base} {v}% ভ্যাটসহ একটি {item.base} কিনলেন, যার ভ্যাট ছাড়া দাম {p} টাকা। নগদ {d} টাকা দিলেন, বাকিটা {n} মাসে সমানভাবে ও সুদ ছাড়া শোধ করবেন। মাসে কত টাকা দিতে হবে?",
        ],
        [
            c.line("ভ্যাট", f"{c.calc(price)} × {v} ÷ {c.num(100)}", vat),
            c.line("ভ্যাটসহ দাম", f"{c.calc(price)} + {c.calc(vat)}", total),
            c.line("বাকি টাকা", f"{c.calc(total)} − {c.calc(down)}", rest),
            c.line("প্রতি কিস্তি", f"{c.calc(rest)} ÷ {n}", each),
        ],
        each,
    )


@template("multi_step", "test", "hard")
def ms_discount_vat_installments(c: Ctx) -> Problem:
    item, person, rate, vat_rate = c.pick(ITEMS), c.pick(PEOPLE), c.pick(DISCOUNTS), c.pick(VATS)
    price, count = _price(c, item), c.pick([3, 4, 6, 8, 10, 12])
    saved = price * rate / 100
    reduced = price - saved
    vat = reduced * vat_rate / 100
    total = reduced + vat
    each = total / count
    p, r, v, n = c.money(price), c.num(rate), c.num(vat_rate), c.num(count)
    return Problem(
        [
            f"{person.base} {p} টাকার একটি {item.base} কিনছেন। {r}% ছাড়ের পরের দামের ওপর {v}% ভ্যাট যোগ হবে। মোট টাকা {n}টি সমান কিস্তিতে, সুদ ছাড়া দিলে প্রতি কিস্তি কত টাকা?",
            f"শোরুমে একটি {item.genitive} মূল্য {p} টাকা। ছাড় {r}%, ছাড়ের পরের মূল্যে ভ্যাট {v}%। সব মিলিয়ে যা হয়, তা বিনা সুদে {n} মাসে সমান ভাগে শোধ করলে মাসে কত টাকা লাগবে?",
            f"একটি {item.genitive} গায়ের দাম {p} টাকা। ক্রেতা {r}% ছাড় পেলেন, এরপর কমে যাওয়া দামে {v}% ভ্যাট ধরা হলো এবং বিলটি {n}টি সমান সুদমুক্ত কিস্তিতে ভাগ করা হলো। একটি কিস্তি কত টাকার?",
        ],
        [
            c.line("ছাড়", f"{c.calc(price)} × {r} ÷ {c.num(100)}", saved),
            c.line("ছাড়ের পর দাম", f"{c.calc(price)} − {c.calc(saved)}", reduced),
            c.line("ভ্যাট", f"{c.calc(reduced)} × {v} ÷ {c.num(100)}", vat),
            c.line("ভ্যাটসহ দাম", f"{c.calc(reduced)} + {c.calc(vat)}", total),
            c.line("প্রতি কিস্তি", f"{c.calc(total)} ÷ {n}", each),
        ],
        each,
    )


@template("multi_step", "test", "medium")
def ms_savings_goal(c: Ctx) -> Problem:
    (income, rent, food, other, spent), person, item = _budget(c), c.pick(PEOPLE), c.pick(MID_ITEMS + LARGE_ITEMS)
    saving = income - spent
    months = Decimal(c.rng.randint(2, 36))
    goal = saving * months
    c.require(item.low <= goal <= item.high)
    i, a, b, o, g = c.money(income), c.money(rent), c.money(food), c.money(other), c.money(goal)
    return Problem(
        [
            f"{person.base} {g} টাকার একটি {item.base} কিনতে চান। তাঁর মাসিক আয় {i} টাকা; ভাড়ায় {a} টাকা, খাবারে {b} টাকা ও অন্যান্য খাতে {o} টাকা যায়। বাকি টাকা জমালে কত মাসে {item.genitive} দাম জমবে?",
            f"মাসে আয় {i} টাকা এবং খরচ তিন খাতে: {a} টাকা, {b} টাকা ও {o} টাকা। প্রতি মাসের উদ্বৃত্ত জমিয়ে {g} টাকা দামের একটি {item.base} কিনতে কত মাস লাগবে?",
            f"{person.genitive} বেতন {i} টাকা। প্রতি মাসে বাসাভাড়া {a}, খাওয়া {b} ও অন্যান্য {o} টাকা খরচের পর যা থাকে, সবই তিনি জমান। {g} টাকা জমাতে তাঁর কত মাস লাগবে?",
        ],
        [
            c.line("মাসিক খরচ", f"{c.calc(rent)} + {c.calc(food)} + {c.calc(other)}", spent),
            c.line("মাসিক সঞ্চয়", f"{c.calc(income)} − {c.calc(spent)}", saving),
            c.line("সময়", f"{c.calc(goal)} ÷ {c.calc(saving)}", months, "মাস"),
        ],
        months,
        "মাস",
    )
