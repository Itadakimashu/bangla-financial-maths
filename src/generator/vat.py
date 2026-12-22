"""Family 1: VAT. The rate is always stated in the question."""

from decimal import Decimal

from src.generator.core import Ctx, Problem, template
from src.generator.vocab import ALL_ITEMS, MID_ITEMS, PEOPLE, SHOPS_IN, SMALL_ITEMS

RATES = [Decimal("5"), Decimal("7.5"), Decimal("10"), Decimal("15")]


@template("vat", "train", "easy")
def vat_amount(c: Ctx) -> Problem:
    item, rate = c.pick(ALL_ITEMS), c.pick(RATES)
    price = c.amount(item.low, item.high)
    vat = price * rate / 100
    p, r = c.money(price), c.num(rate)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা। এর ওপর {r}% ভ্যাট দিতে হলে ভ্যাটের পরিমাণ কত টাকা?",
            f"ভ্যাট ছাড়া একটি {item.genitive} মূল্য {p} টাকা। ভ্যাটের হার {r}% হলে কত টাকা ভ্যাট দিতে হবে?",
            f"{p} টাকা দামের একটি {item.base} কিনলে {r}% হারে কত টাকা ভ্যাট আসবে?",
        ],
        [f"ভ্যাট = {c.calc(price)} × {r} ÷ {c.num(100)} = {c.calc(vat)} টাকা"],
        vat,
    )


@template("vat", "train", "easy")
def vat_total(c: Ctx) -> Problem:
    item, rate, person = c.pick(ALL_ITEMS), c.pick(RATES), c.pick(PEOPLE)
    price = c.amount(item.low, item.high)
    vat = price * rate / 100
    total = price + vat
    p, r = c.money(price), c.num(rate)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা এবং ভ্যাট {r}%। ভ্যাটসহ মোট দাম কত টাকা?",
            f"{person.base} {p} টাকা দামের একটি {item.base} কিনলেন। দামের ওপর {r}% ভ্যাট যোগ হলে তাঁকে মোট কত টাকা দিতে হবে?",
            f"ভ্যাট ছাড়া একটি {item.genitive} মূল্য {p} টাকা। {r}% ভ্যাট যোগ করার পর {item.base}টির মূল্য কত টাকা হবে?",
        ],
        [
            f"ভ্যাট = {c.calc(price)} × {r} ÷ {c.num(100)} = {c.calc(vat)} টাকা",
            f"ভ্যাটসহ মোট দাম = {c.calc(price)} + {c.calc(vat)} = {c.calc(total)} টাকা",
        ],
        total,
    )


@template("vat", "train", "medium")
def vat_two_items(c: Ctx) -> Problem:
    first, second = c.rng.sample(MID_ITEMS, 2)
    rate, person = c.pick(RATES), c.pick(PEOPLE)
    a, b = c.amount(first.low, first.high), c.amount(second.low, second.high)
    subtotal = a + b
    vat = subtotal * rate / 100
    total = subtotal + vat
    pa, pb, r = c.money(a), c.money(b), c.num(rate)
    return Problem(
        [
            f"{person.base} {pa} টাকায় একটি {first.base} ও {pb} টাকায় একটি {second.base} কিনলেন। মোট দামের ওপর {r}% ভ্যাট দিতে হলে তাঁর মোট খরচ কত টাকা?",
            f"একটি {first.genitive} দাম {pa} টাকা এবং একটি {second.genitive} দাম {pb} টাকা। দুটি একসঙ্গে কিনলে {r}% ভ্যাটসহ মোট কত টাকা দিতে হবে?",
            f"{c.pick(SHOPS_IN)} একটি {first.base} {pa} টাকা ও একটি {second.base} {pb} টাকায় বিক্রি হয়। ভ্যাটের হার {r}% হলে দুটি পণ্যের ভ্যাটসহ মোট দাম কত টাকা?",
        ],
        [
            f"দুটি পণ্যের দাম = {c.calc(a)} + {c.calc(b)} = {c.calc(subtotal)} টাকা",
            f"ভ্যাট = {c.calc(subtotal)} × {r} ÷ {c.num(100)} = {c.calc(vat)} টাকা",
            f"মোট খরচ = {c.calc(subtotal)} + {c.calc(vat)} = {c.calc(total)} টাকা",
        ],
        total,
    )


@template("vat", "val", "medium")
def vat_quantity(c: Ctx) -> Problem:
    item, rate = c.pick(SMALL_ITEMS + MID_ITEMS), c.pick(RATES)
    price, count = c.amount(item.low, item.high), c.rng.randint(2, 25)
    subtotal = price * count
    vat = subtotal * rate / 100
    total = subtotal + vat
    p, n, r = c.money(price), c.num(count), c.num(rate)
    return Problem(
        [
            f"প্রতিটি {item.genitive} দাম {p} টাকা। একটি অফিস {n}টি {item.base} কিনল। {r}% ভ্যাটসহ মোট কত টাকা পরিশোধ করতে হবে?",
            f"একটি প্রতিষ্ঠান {n}টি {item.base} কিনবে, প্রতিটির মূল্য {p} টাকা। ভ্যাটের হার {r}% হলে ভ্যাটসহ মোট বিল কত টাকা হবে?",
            f"{n}টি {item.genitive} অর্ডার দেওয়া হলো। প্রতিটির দাম {p} টাকা এবং মোট দামের ওপর ভ্যাট {r}%। মোট কত টাকা লাগবে?",
        ],
        [
            f"মোট দাম = {c.calc(price)} × {n} = {c.calc(subtotal)} টাকা",
            f"ভ্যাট = {c.calc(subtotal)} × {r} ÷ {c.num(100)} = {c.calc(vat)} টাকা",
            f"ভ্যাটসহ মোট বিল = {c.calc(subtotal)} + {c.calc(vat)} = {c.calc(total)} টাকা",
        ],
        total,
    )


@template("vat", "test", "medium")
def vat_change_back(c: Ctx) -> Problem:
    item, rate, person = c.pick(SMALL_ITEMS + MID_ITEMS), c.pick(RATES), c.pick(PEOPLE)
    price = c.amount(item.low, item.high)
    vat = price * rate / 100
    total = price + vat
    note = Decimal(500 if total < 5000 else 1000)
    paid = (total // note + 1) * note
    change = paid - total
    p, r, g = c.money(price), c.num(rate), c.money(paid)
    return Problem(
        [
            f"{person.base} একটি {item.base} পছন্দ করলেন, যার দাম ভ্যাট ছাড়া {p} টাকা। ভ্যাট {r}%। তিনি ক্যাশ কাউন্টারে {g} টাকা দিলে কত টাকা ফেরত পাবেন?",
            f"দোকানের বিলে একটি {item.genitive} দাম {p} টাকা লেখা, সঙ্গে {r}% ভ্যাট যোগ হবে। ক্রেতা {g} টাকা দিলে দোকানদার কত টাকা ফেরত দেবেন?",
            f"{person.genitive} কাছে {g} টাকা আছে। {p} টাকার একটি {item.base} {r}% ভ্যাট দিয়ে কেনার পর তাঁর কাছে কত টাকা থাকবে?",
        ],
        [
            f"ভ্যাট = {c.calc(price)} × {r} ÷ {c.num(100)} = {c.calc(vat)} টাকা",
            f"ভ্যাটসহ দাম = {c.calc(price)} + {c.calc(vat)} = {c.calc(total)} টাকা",
            f"অবশিষ্ট টাকা = {c.calc(paid)} − {c.calc(total)} = {c.calc(change)} টাকা",
        ],
        change,
    )


@template("vat", "test", "medium")
def vat_reverse(c: Ctx) -> Problem:
    item, rate = c.pick(ALL_ITEMS), c.pick(RATES)
    price = c.amount(item.low, item.high)
    total = price * (100 + rate) / 100
    t, r = c.money(total), c.num(rate)
    return Problem(
        [
            f"{r}% ভ্যাটসহ একটি {item.genitive} দাম {t} টাকা। ভ্যাট ছাড়া {item.base}টির দাম কত টাকা?",
            f"একটি {item.base} কিনতে {r}% ভ্যাটসহ মোট {t} টাকা লেগেছে। ভ্যাট যোগ করার আগে এর মূল্য কত টাকা ছিল?",
            f"রসিদে দেখা গেল, একটি {item.genitive} জন্য মোট {t} টাকা নেওয়া হয়েছে, যার মধ্যে মূল দামের ওপর {r}% ভ্যাট ধরা আছে। মূল দাম কত টাকা?",
        ],
        [
            f"ভ্যাটসহ শতকরা হার = {c.num(100)} + {r} = {c.num(100 + rate)}",
            f"ভ্যাট ছাড়া দাম = {c.calc(total)} × {c.num(100)} ÷ {c.num(100 + rate)} = {c.calc(price)} টাকা",
        ],
        price,
    )
