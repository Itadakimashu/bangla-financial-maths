"""Family 2: discounts and final price."""

from decimal import Decimal

from src.generator.core import Ctx, Problem, template
from src.generator.vocab import ALL_ITEMS, MID_ITEMS, PEOPLE, SHOPS_IN, SMALL_ITEMS

RATES = [Decimal(n) for n in (5, 8, 10, 12, 15, 18, 20, 25, 30, 35, 40)]


@template("discount", "train", "easy")
def discount_amount(c: Ctx) -> Problem:
    item, rate = c.pick(ALL_ITEMS), c.pick(RATES)
    price = c.amount(item.low, item.high)
    saved = price * rate / 100
    p, r = c.money(price), c.num(rate)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা। {r}% ছাড় দেওয়া হলে কত টাকা ছাড় পাওয়া যাবে?",
            f"{p} টাকা দামের একটি {item.base} {r}% ছাড়ে কিনলে কত টাকা সাশ্রয় হবে?",
            f"{c.pick(SHOPS_IN)} {p} টাকার একটি {item.genitive} ওপর {r}% ছাড় চলছে। ছাড়ের পরিমাণ কত টাকা?",
        ],
        [f"ছাড় = {c.calc(price)} × {r} ÷ {c.num(100)} = {c.calc(saved)} টাকা"],
        saved,
    )


@template("discount", "train", "easy")
def discount_final(c: Ctx) -> Problem:
    item, rate, person = c.pick(ALL_ITEMS), c.pick(RATES), c.pick(PEOPLE)
    price = c.amount(item.low, item.high)
    saved = price * rate / 100
    final = price - saved
    p, r = c.money(price), c.num(rate)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা। {r}% ছাড়ের পর এর দাম কত টাকা হবে?",
            f"{person.base} {r}% ছাড়ে একটি {item.base} কিনলেন। {item.base}টির আগের দাম {p} টাকা হলে তিনি কত টাকা দিলেন?",
            f"{c.pick(SHOPS_IN)} একটি {item.genitive} নির্ধারিত মূল্য {p} টাকা। মেলা উপলক্ষে {r}% ছাড় দেওয়া হলে বিক্রয়মূল্য কত টাকা?",
        ],
        [
            f"ছাড় = {c.calc(price)} × {r} ÷ {c.num(100)} = {c.calc(saved)} টাকা",
            f"ছাড়ের পর দাম = {c.calc(price)} − {c.calc(saved)} = {c.calc(final)} টাকা",
        ],
        final,
    )


@template("discount", "train", "medium")
def discount_quantity(c: Ctx) -> Problem:
    item, rate, person = c.pick(SMALL_ITEMS + MID_ITEMS), c.pick(RATES), c.pick(PEOPLE)
    price, count = c.amount(item.low, item.high), c.rng.randint(2, 20)
    subtotal = price * count
    saved = subtotal * rate / 100
    final = subtotal - saved
    p, n, r = c.money(price), c.num(count), c.num(rate)
    return Problem(
        [
            f"প্রতিটি {item.genitive} দাম {p} টাকা। {n}টি {item.base} একসঙ্গে কিনলে মোট দামের ওপর {r}% ছাড় পাওয়া যায়। মোট কত টাকা দিতে হবে?",
            f"{person.base} {p} টাকা দরে {n}টি {item.base} কিনলেন এবং মোট দামের ওপর {r}% ছাড় পেলেন। তিনি মোট কত টাকা দিলেন?",
            f"{n}টি {item.base} কেনা হলো, প্রতিটির দাম {p} টাকা। বিক্রেতা মোট দামে {r}% ছাড় দিলে ক্রেতাঁকে কত টাকা পরিশোধ করতে হবে?",
        ],
        [
            f"মোট দাম = {c.calc(price)} × {n} = {c.calc(subtotal)} টাকা",
            f"ছাড় = {c.calc(subtotal)} × {r} ÷ {c.num(100)} = {c.calc(saved)} টাকা",
            f"পরিশোধযোগ্য টাকা = {c.calc(subtotal)} − {c.calc(saved)} = {c.calc(final)} টাকা",
        ],
        final,
    )


@template("discount", "val", "medium")
def discount_coupon(c: Ctx) -> Problem:
    item, rate, person = c.pick(MID_ITEMS), c.pick(RATES), c.pick(PEOPLE)
    price = c.amount(item.low, item.high)
    coupon = Decimal(c.pick([50, 100, 150, 200, 300, 500]))
    saved = price * rate / 100
    reduced = price - saved
    final = reduced - coupon
    p, r, k = c.money(price), c.num(rate), c.money(coupon)
    return Problem(
        [
            f"একটি অনলাইন শপে {p} টাকার একটি {item.genitive} ওপর {r}% ছাড় চলছে। ছাড়ের পর আরও {k} টাকার কুপন ব্যবহার করলে কত টাকা দিতে হবে?",
            f"{person.base} {p} টাকা দামের একটি {item.base} অর্ডার করলেন। প্রথমে {r}% ছাড়, তারপর কুপনে আরও {k} টাকা কমানো হলো। তাঁকে কত টাকা দিতে হবে?",
            f"একটি {item.genitive} দাম {p} টাকা। {r}% ছাড় দেওয়ার পর কুপনের জন্য আরও {k} টাকা বাদ গেলে চূড়ান্ত দাম কত টাকা?",
        ],
        [
            f"ছাড় = {c.calc(price)} × {r} ÷ {c.num(100)} = {c.calc(saved)} টাকা",
            f"ছাড়ের পর দাম = {c.calc(price)} − {c.calc(saved)} = {c.calc(reduced)} টাকা",
            f"কুপনের পর দাম = {c.calc(reduced)} − {c.calc(coupon)} = {c.calc(final)} টাকা",
        ],
        final,
    )


@template("discount", "test", "medium")
def discount_successive(c: Ctx) -> Problem:
    item, person = c.pick(MID_ITEMS), c.pick(PEOPLE)
    first, second = c.pick(RATES[4:]), c.pick(RATES[:4])
    # Multiples of 100 keep both discounts exact to 2 decimal places.
    price = c.amount(item.low, item.high, step=100)
    saved1 = price * first / 100
    middle = price - saved1
    saved2 = middle * second / 100
    final = middle - saved2
    p, r1, r2 = c.money(price), c.num(first), c.num(second)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা। প্রথমে {r1}% ছাড় দেওয়া হলো, এরপর কমে যাওয়া দামের ওপর আরও {r2}% ছাড় দেওয়া হলো। শেষ পর্যন্ত দাম কত টাকা হলো?",
            f"ঈদ উপলক্ষে {p} টাকার একটি {item.genitive} ওপর {r1}% ছাড় চলছে। কার্ডে দাম দিলে ছাড়ের পরের দামের ওপর অতিরিক্ত {r2}% ছাড় মেলে। কার্ডে কিনলে কত টাকা লাগবে?",
            f"{person.base} {p} টাকা দামের একটি {item.base} কিনতে গিয়ে {r1}% ছাড় পেলেন। সদস্য কার্ড থাকায় বাকি দামের ওপর আরও {r2}% ছাড় পেলেন। তিনি কত টাকা দিলেন?",
        ],
        [
            f"প্রথম ছাড় = {c.calc(price)} × {r1} ÷ {c.num(100)} = {c.calc(saved1)} টাকা",
            f"প্রথম ছাড়ের পর দাম = {c.calc(price)} − {c.calc(saved1)} = {c.calc(middle)} টাকা",
            f"দ্বিতীয় ছাড় = {c.calc(middle)} × {r2} ÷ {c.num(100)} = {c.calc(saved2)} টাকা",
            f"চূড়ান্ত দাম = {c.calc(middle)} − {c.calc(saved2)} = {c.calc(final)} টাকা",
        ],
        final,
    )


@template("discount", "test", "medium")
def discount_one_of_two(c: Ctx) -> Problem:
    first, second = c.rng.sample(MID_ITEMS, 2)
    rate, person = c.pick(RATES), c.pick(PEOPLE)
    a, b = c.amount(first.low, first.high), c.amount(second.low, second.high)
    saved = a * rate / 100
    reduced = a - saved
    total = reduced + b
    pa, pb, r = c.money(a), c.money(b), c.num(rate)
    return Problem(
        [
            f"{person.base} একটি {first.base} ও একটি {second.base} কিনলেন। {first.genitive} দাম {pa} টাকা, তাতে {r}% ছাড় আছে। {second.genitive} দাম {pb} টাকা, তাতে কোনো ছাড় নেই। মোট কত টাকা লাগল?",
            f"শুধু {first.genitive} ওপর {r}% ছাড় চলছে। একটি {first.genitive} দাম {pa} টাকা এবং একটি {second.genitive} দাম {pb} টাকা হলে দুটি কিনতে মোট কত টাকা লাগবে?",
            f"{pa} টাকার একটি {first.base} {r}% ছাড়ে এবং {pb} টাকার একটি {second.base} পুরো দামে কেনা হলো। মোট কত টাকা খরচ হলো?",
        ],
        [
            f"ছাড় = {c.calc(a)} × {r} ÷ {c.num(100)} = {c.calc(saved)} টাকা",
            f"ছাড়ের পর প্রথম পণ্যের দাম = {c.calc(a)} − {c.calc(saved)} = {c.calc(reduced)} টাকা",
            f"মোট খরচ = {c.calc(reduced)} + {c.calc(b)} = {c.calc(total)} টাকা",
        ],
        total,
    )
