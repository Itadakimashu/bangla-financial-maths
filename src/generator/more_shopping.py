"""Extra training templates (dataset version 2): VAT, discount, profit and loss.

None may ask for the same unknown from the same facts as a val or test template.
"""

from decimal import Decimal

from src.generator import discount, profit_loss, vat
from src.generator.core import Ctx, Problem, template
from src.generator.steps import add, as_percent, before_percent, divide, percent_of, subtract, times
from src.generator.vocab import ALL_ITEMS, LARGE_ITEMS, MID_ITEMS, PEOPLE, SMALL_ITEMS


def _priced(c: Ctx, items, step: int = 10):
    item = c.pick(items)
    return item, c.amount(item.low, item.high, step=step)


# --- VAT ---------------------------------------------------------------------


@template("vat", "train", "medium", version=2)
def vat_find_rate(c: Ctx) -> Problem:
    (item, price), person = _priced(c, ALL_ITEMS), c.pick(PEOPLE)
    tax, _ = percent_of(c, "", price, c.pick(vat.RATES))
    rate, line = as_percent(c, "ভ্যাটের হার", tax, price)
    p, v = c.money(price), c.money(tax)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা এবং এর ওপর {v} টাকা ভ্যাট নেওয়া হয়েছে। ভ্যাটের হার শতকরা কত?",
            f"{person.base} {p} টাকা দামের একটি {item.base} কিনে {v} টাকা ভ্যাট দিলেন। ভ্যাট দামের শতকরা কত ভাগ?",
            f"রসিদে {item.genitive} মূল্য {p} টাকা ও ভ্যাট {v} টাকা লেখা আছে। শতকরা কত হারে ভ্যাট ধরা হয়েছে?",
        ],
        [line],
        rate,
        "%",
    )


@template("vat", "train", "medium", version=2)
def vat_then_delivery(c: Ctx) -> Problem:
    (item, price), person, rate = _priced(c, SMALL_ITEMS + MID_ITEMS), c.pick(PEOPLE), c.pick(vat.RATES)
    fee = Decimal(c.pick([60, 80, 120, 150, 250, 400, 600]))
    tax, l1 = percent_of(c, "ভ্যাট", price, rate)
    total, l2 = add(c, "ভ্যাটসহ দাম", price, tax)
    final, l3 = add(c, "ডেলিভারিসহ মোট", total, fee)
    p, r, f = c.money(price), c.num(rate), c.money(fee)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা, ভ্যাট {r}% এবং ডেলিভারি খরচ {f} টাকা। ডেলিভারি খরচের ওপর ভ্যাট নেই। মোট কত টাকা দিতে হবে?",
            f"{person.base} {p} টাকার একটি {item.base} অর্ডার করলেন। দামের ওপর {r}% ভ্যাট এবং আলাদা {f} টাকা ডেলিভারি চার্জ যোগ হলে মোট বিল কত টাকা?",
            f"{p} টাকার একটি {item.base} আনতে {f} টাকা ভাড়া লাগে। {item.genitive} দামের ওপর {r}% ভ্যাট দিতে হলে সব মিলিয়ে কত টাকা খরচ হবে?",
        ],
        [l1, l2, l3],
        final,
    )


@template("vat", "train", "medium", version=2)
def vat_two_rates(c: Ctx) -> Problem:
    first, second = c.rng.sample(MID_ITEMS + SMALL_ITEMS[2:], 2)
    r1, r2 = c.rng.sample(vat.RATES, 2)
    a, b, person = c.amount(first.low, first.high), c.amount(second.low, second.high), c.pick(PEOPLE)
    v1, l1 = percent_of(c, "প্রথম পণ্যের ভ্যাট", a, r1)
    v2, l2 = percent_of(c, "দ্বিতীয় পণ্যের ভ্যাট", b, r2)
    total, l3 = add(c, "মোট ভ্যাট", v1, v2)
    pa, pb, x, y = c.money(a), c.money(b), c.num(r1), c.num(r2)
    return Problem(
        [
            f"একটি {first.genitive} দাম {pa} টাকা, ভ্যাট {x}%। একটি {second.genitive} দাম {pb} টাকা, ভ্যাট {y}%। দুটি কিনলে মোট কত টাকা ভ্যাট দিতে হবে?",
            f"{person.base} {pa} টাকার একটি {first.base} ও {pb} টাকার একটি {second.base} কিনলেন। প্রথমটিতে {x}% ও দ্বিতীয়টিতে {y}% ভ্যাট হলে মোট ভ্যাট কত টাকা?",
            f"দুই পণ্যে ভ্যাটের হার আলাদা: {first.base} {x}% আর {second.base} {y}%। দাম যথাক্রমে {pa} টাকা ও {pb} টাকা হলে দুটির ভ্যাট মিলিয়ে কত টাকা?",
        ],
        [l1, l2, l3],
        total,
    )


@template("vat", "train", "medium", version=2)
def vat_compare_shops(c: Ctx) -> Problem:
    (item, price), rate, person = _priced(c, MID_ITEMS + LARGE_ITEMS), c.pick(vat.RATES), c.pick(PEOPLE)
    tax, l1 = percent_of(c, "ভ্যাট", price, rate)
    total, l2 = add(c, "ভ্যাট যোগ করার পর দাম", price, tax)
    other = total // 1000 * 1000 + c.amount(1000, max(2000, int(price) // 10), step=100)
    gap, l3 = subtract(c, "পার্থক্য", other, total)
    p, q, r = c.money(price), c.money(other), c.num(rate)
    return Problem(
        [
            f"এক দোকানে একটি {item.genitive} দাম {p} টাকা, সঙ্গে {r}% ভ্যাট। অন্য দোকানে একই {item.genitive} দাম ভ্যাটসহ {q} টাকা। প্রথম দোকান থেকে কিনলে কত টাকা বাঁচবে?",
            f"{person.base} দেখলেন, একটি {item.base} এক জায়গায় ভ্যাটসহ {q} টাকা, আরেক জায়গায় {p} টাকা ও তার ওপর {r}% ভ্যাট। দ্বিতীয় জায়গায় কিনলে কত টাকা কম লাগবে?",
            f"ভ্যাটসহ {q} টাকার একটি {item.base} অন্য শোরুমে {p} টাকায় মেলে, তবে সেখানে {r}% ভ্যাট আলাদা দিতে হয়। দুই জায়গার খরচের পার্থক্য কত টাকা?",
        ],
        [l1, l2, l3],
        gap,
    )


@template("vat", "train", "medium", version=2)
def vat_payable(c: Ctx) -> Problem:
    rate, person = c.pick(vat.RATES), c.pick(PEOPLE)
    bought = c.amount(*c.pick([(20000, 400000), (500000, 9000000)]), step=100)
    sold = bought + c.amount(int(bought) // 10, int(bought) // 2, step=100)
    collected, l1 = percent_of(c, "বিক্রির ওপর ভ্যাট", sold, rate)
    paid, l2 = percent_of(c, "কেনার ওপর ভ্যাট", bought, rate)
    due, l3 = subtract(c, "জমা দিতে হবে", collected, paid)
    s, b, r = c.money(sold), c.money(bought), c.num(rate)
    return Problem(
        [
            f"একজন ব্যবসায়ী {b} টাকার পণ্য কিনে {s} টাকায় বিক্রি করলেন। কেনা ও বিক্রি দুটিতেই ভ্যাট {r}%। বিক্রির ভ্যাট থেকে কেনার ভ্যাট বাদ দিয়ে সরকারকে কত টাকা দিতে হবে?",
            f"{person.genitive} দোকানে এ মাসে বিক্রি {s} টাকা ও ক্রয় {b} টাকা, ভ্যাট ছাড়া। ভ্যাটের হার {r}%। ক্রয়ে দেওয়া ভ্যাট সমন্বয় করলে কত টাকা ভ্যাট জমা দিতে হবে?",
            f"ভ্যাট ছাড়া কেনা {b} টাকা এবং বেচা {s} টাকা। উভয় ক্ষেত্রে {r}% ভ্যাট ধরে আদায় করা ভ্যাট ও পরিশোধ করা ভ্যাটের পার্থক্য কত টাকা?",
        ],
        [l1, l2, l3],
        due,
    )


@template("vat", "train", "medium", version=2)
def vat_rate_rise(c: Ctx) -> Problem:
    (item, price), person = _priced(c, ALL_ITEMS), c.pick(PEOPLE)
    low, high = sorted(c.rng.sample(vat.RATES, 2))
    v1, l1 = percent_of(c, "আগের ভ্যাট", price, low)
    v2, l2 = percent_of(c, "নতুন ভ্যাট", price, high)
    gap, l3 = subtract(c, "বাড়তি ভ্যাট", v2, v1)
    p, x, y = c.money(price), c.num(low), c.num(high)
    return Problem(
        [
            f"একটি {item.genitive} দাম ভ্যাট ছাড়া {p} টাকা। ভ্যাট {x}% থেকে বেড়ে {y}% হলে ক্রেতার কত টাকা বেশি লাগবে?",
            f"{person.base} {p} টাকার একটি {item.base} কিনতে দেরি করলেন। এর মধ্যে ভ্যাটের হার {x}% থেকে {y}% হয়ে গেল। তাঁকে কত টাকা বাড়তি ভ্যাট দিতে হবে?",
            f"{p} টাকা দামের একটি {item.genitive} ওপর আগে {x}% ভ্যাট ছিল, এখন {y}%। ভ্যাটের পরিমাণ কত টাকা বাড়ল?",
        ],
        [l1, l2, l3],
        gap,
    )


# --- Discount ----------------------------------------------------------------


@template("discount", "train", "medium", version=2)
def discount_find_rate(c: Ctx) -> Problem:
    (item, price), person = _priced(c, ALL_ITEMS), c.pick(PEOPLE)
    sale = price - price * c.pick(discount.RATES) / 100
    c.require(sale % 1 == 0)
    saved, l1 = subtract(c, "ছাড়", price, sale)
    rate, l2 = as_percent(c, "ছাড়ের হার", saved, price)
    p, s = c.money(price), c.money(sale)
    return Problem(
        [
            f"একটি {item.genitive} আগের দাম {p} টাকা, এখন বিক্রি হচ্ছে {s} টাকায়। শতকরা কত ছাড় দেওয়া হয়েছে?",
            f"{person.base} {p} টাকার একটি {item.base} {s} টাকায় কিনলেন। তিনি শতকরা কত ছাড় পেলেন?",
            f"একটি {item.genitive} গায়ের দাম {p} টাকা, কিন্তু ক্রেতা দিলেন {s} টাকা। ছাড়ের হার শতকরা কত?",
        ],
        [l1, l2],
        rate,
        "%",
    )


@template("discount", "train", "medium", version=2)
def discount_list_price(c: Ctx) -> Problem:
    (item, price), person, rate = _priced(c, ALL_ITEMS), c.pick(PEOPLE), c.pick(discount.RATES)
    sale, factor = price - price * rate / 100, 100 - rate
    c.require(sale % 1 == 0)
    _, last = before_percent(c, "ছাড়ের আগের দাম", sale, factor)
    s, r = c.money(sale), c.num(rate)
    return Problem(
        [
            f"{r}% ছাড়ের পর একটি {item.genitive} দাম {s} টাকা। ছাড়ের আগে দাম কত টাকা ছিল?",
            f"{person.base} {r}% ছাড়ে একটি {item.base} কিনতে {s} টাকা দিলেন। {item.base}টির নির্ধারিত মূল্য কত টাকা?",
            f"নির্ধারিত দামের ওপর {r}% ছাড় দেওয়ায় একটি {item.base} {s} টাকায় বিক্রি হলো। নির্ধারিত দাম কত টাকা?",
        ],
        [c.raw_line("ছাড়ের পর শতকরা হার", f"{c.num(100)} − {r}", factor), last],
        price,
    )


@template("discount", "train", "medium", version=2)
def discount_then_delivery(c: Ctx) -> Problem:
    (item, price), person, rate = _priced(c, SMALL_ITEMS + MID_ITEMS), c.pick(PEOPLE), c.pick(discount.RATES)
    fee = Decimal(c.pick([60, 70, 100, 130, 200, 350, 500]))
    saved, l1 = percent_of(c, "ছাড়", price, rate)
    reduced, l2 = subtract(c, "ছাড়ের পর দাম", price, saved)
    final, l3 = add(c, "ডেলিভারিসহ মোট", reduced, fee)
    p, r, f = c.money(price), c.num(rate), c.money(fee)
    return Problem(
        [
            f"{p} টাকার একটি {item.genitive} ওপর {r}% ছাড় আছে, তবে ডেলিভারির জন্য {f} টাকা যোগ হবে। মোট কত টাকা লাগবে?",
            f"{person.base} {r}% ছাড়ে {p} টাকার একটি {item.base} অর্ডার করলেন এবং {f} টাকা ডেলিভারি চার্জ দিলেন। তাঁর মোট কত টাকা খরচ হলো?",
            f"একটি {item.genitive} দাম {p} টাকা। দোকান {r}% ছাড় দেয়, কিন্তু পৌঁছে দিতে {f} টাকা নেয়। সব মিলিয়ে কত টাকা দিতে হবে?",
        ],
        [l1, l2, l3],
        final,
    )


@template("discount", "train", "medium", version=2)
def discount_percent_or_flat(c: Ctx) -> Problem:
    (item, price), person, rate = _priced(c, MID_ITEMS + LARGE_ITEMS), c.pick(PEOPLE), c.pick(discount.RATES)
    saved, l1 = percent_of(c, "শতকরা ছাড়ের পরিমাণ", price, rate)
    flat = c.amount(100, max(200, int(saved)), step=50) if saved < 2000 else c.amount(1000, int(saved), step=50)
    gap, l2 = subtract(c, "পার্থক্য", saved, flat)
    p, r, k = c.money(price), c.num(rate), c.money(flat)
    return Problem(
        [
            f"{p} টাকার একটি {item.base} কিনলে হয় {r}% ছাড়, নয়তো সরাসরি {k} টাকা ছাড় নেওয়া যায়। শতকরা ছাড়টি নিলে কত টাকা বেশি বাঁচবে?",
            f"{person.genitive} সামনে দুটি অফার: {p} টাকার একটি {item.genitive} ওপর {r}% ছাড় অথবা নগদ {k} টাকা কম। প্রথম অফারে কত টাকা বেশি সাশ্রয় হবে?",
            f"একটি {item.genitive} দাম {p} টাকা। এক দোকান {r}% ছাড় দেয়, আরেক দোকান {k} টাকা ছাড় দেয়। দুই ছাড়ের পার্থক্য কত টাকা?",
        ],
        [l1, l2],
        gap,
    )


@template("discount", "train", "medium", version=2)
def discount_free_items(c: Ctx) -> Problem:
    (item, price), person = _priced(c, SMALL_ITEMS + MID_ITEMS[:2]), c.pick(PEOPLE)
    paid, free = c.pick([(2, 1), (3, 1), (4, 1), (5, 1), (5, 2), (6, 2), (10, 3)])
    total, l1 = times(c, "মোট দাম", price, paid)
    each, l3 = divide(c, "প্রতিটির গড় দাম", total, paid + free)
    p, n, m = c.money(price), c.num(paid), c.num(free)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা। {n}টি কিনলে {m}টি বিনা মূল্যে পাওয়া যায়। এই অফারে প্রতিটির দাম গড়ে কত টাকা পড়ে?",
            f"{person.base} {p} টাকা দরে {n}টি {item.base} কিনে আরও {m}টি ফ্রি পেলেন। সব মিলিয়ে প্রতিটি {item.genitive} গড় দাম কত টাকা?",
            f"অফার: {n}টির দাম দিলে {m}টি ফ্রি। প্রতিটি {item.genitive} দাম {p} টাকা হলে সব মিলিয়ে গড়ে একটির জন্য কত টাকা লাগল?",
        ],
        [l1, c.raw_line("মোট সংখ্যা", f"{n} + {m}", Decimal(paid + free)), l3],
        each,
    )


@template("discount", "train", "medium", version=2)
def discount_above_limit(c: Ctx) -> Problem:
    person, rate = c.pick(PEOPLE), c.pick(discount.RATES)
    limit = Decimal(c.pick([2000, 3000, 5000, 10000, 20000, 50000]))
    bill = limit + c.amount(500, int(limit) * 2)
    over, l1 = subtract(c, "সীমার বেশি অংশ", bill, limit)
    saved, l2 = percent_of(c, "ছাড়", over, rate)
    final, l3 = subtract(c, "পরিশোধযোগ্য টাকা", bill, saved)
    b, k, r = c.money(bill), c.money(limit), c.num(rate)
    return Problem(
        [
            f"একটি সুপারশপে বিলের {k} টাকার বেশি অংশে {r}% ছাড় দেওয়া হয়। মোট বিল {b} টাকা হলে কত টাকা দিতে হবে?",
            f"{person.base} {b} টাকার বাজার করলেন। প্রথম {k} টাকায় কোনো ছাড় নেই, বাকি টাকার ওপর {r}% ছাড়। তাঁকে কত টাকা দিতে হবে?",
            f"বিল {b} টাকা। ছাড়ের নিয়ম: {k} টাকা পর্যন্ত ছাড় নেই, এর ওপরের অংশে {r}% ছাড়। ক্রেতা শেষে কত টাকা দেবেন?",
        ],
        [l1, l2, l3],
        final,
    )


# --- Profit and loss ---------------------------------------------------------


@template("profit_loss", "train", "medium", version=2)
def profit_with_one_loss(c: Ctx) -> Problem:
    (first, second), person = c.rng.sample(MID_ITEMS + LARGE_ITEMS[:1], 2), c.pick(PEOPLE)
    a, b = c.amount(first.low, first.high), c.amount(second.low, second.high)
    up, down = c.pick(profit_loss.RATES), c.pick(profit_loss.RATES)
    gain, l1 = percent_of(c, "প্রথম পণ্যে লাভ", a, up)
    loss, l2 = percent_of(c, "দ্বিতীয় পণ্যে ক্ষতি", b, down)
    net, l3 = subtract(c, "মোট লাভ", gain, loss)
    pa, pb, x, y = c.money(a), c.money(b), c.num(up), c.num(down)
    return Problem(
        [
            f"{person.base} {pa} টাকায় একটি {first.base} ও {pb} টাকায় একটি {second.base} কিনলেন। প্রথমটি বেচে {x}% লাভ এবং দ্বিতীয়টিতে {y}% ক্ষতি হলো। সব মিলিয়ে কত টাকা লাভ হলো?",
            f"একজন বিক্রেতা {pa} টাকায় কেনা একটি {first.base} {x}% লাভে ও {pb} টাকায় কেনা একটি {second.base} {y}% ক্ষতিতে বিক্রি করলেন। তাঁর নিট লাভ কত টাকা?",
            f"একটি {first.genitive} ক্রয়মূল্য {pa} টাকা, লাভ {x}%; একটি {second.genitive} ক্রয়মূল্য {pb} টাকা, ক্ষতি {y}%। ক্ষতি বাদ দিলে মোট লাভ কত টাকা থাকে?",
        ],
        [l1, l2, l3],
        net,
    )


@template("profit_loss", "train", "medium", version=2)
def profit_after_repair(c: Ctx) -> Problem:
    (item, price), person = _priced(c, MID_ITEMS[2:] + LARGE_ITEMS[:3], step=100), c.pick(PEOPLE)
    repair = c.amount(1000, max(2000, int(price) // 6), step=100)
    cost, l1 = add(c, "মোট খরচ", price, repair)
    sale = cost + c.amount(1000, max(2000, int(cost) // 4), step=100)
    profit, l2 = subtract(c, "লাভ", sale, cost)
    rate, l3 = as_percent(c, "শতকরা লাভ", profit, cost)
    a, k, s = c.money(price), c.money(repair), c.money(sale)
    return Problem(
        [
            f"{person.base} {a} টাকায় একটি পুরোনো {item.base} কিনে মেরামতে {k} টাকা খরচ করলেন, তারপর {s} টাকায় বিক্রি করলেন। মোট খরচের ওপর শতকরা কত লাভ হলো?",
            f"একটি ব্যবহৃত {item.genitive} দাম {a} টাকা এবং সারাতে লাগল {k} টাকা। {s} টাকায় বিক্রি হলে মোট খরচের তুলনায় লাভের হার শতকরা কত?",
            f"{a} টাকায় কেনা একটি {item.genitive} পেছনে আরও {k} টাকা খরচ হলো। বিক্রয়মূল্য {s} টাকা হলে মোট খরচের শতকরা কত লাভ থাকল?",
        ],
        [l1, l2, l3],
        rate,
        "%",
    )


@template("profit_loss", "train", "medium", version=2)
def profit_margin_on_sale(c: Ctx) -> Problem:
    (item, sale), person = _priced(c, MID_ITEMS + LARGE_ITEMS), c.pick(PEOPLE)
    cost = sale - c.amount(int(sale) * 5 // 100, int(sale) * 35 // 100)
    profit, l1 = subtract(c, "লাভ", sale, cost)
    rate, l2 = as_percent(c, "বিক্রয়মূল্যের ওপর লাভের হার", profit, sale)
    a, s = c.money(cost), c.money(sale)
    return Problem(
        [
            f"একটি {item.genitive} ক্রয়মূল্য {a} টাকা ও বিক্রয়মূল্য {s} টাকা। লাভ বিক্রয়মূল্যের শতকরা কত?",
            f"{person.base} {a} টাকার একটি {item.base} {s} টাকায় বেচলেন। বিক্রয়মূল্যের ওপর হিসাব করলে লাভের হার শতকরা কত?",
            f"{s} টাকায় বিক্রি হওয়া একটি {item.genitive} কেনা দাম ছিল {a} টাকা। বিক্রির টাকার শতকরা কত অংশ লাভ?",
        ],
        [l1, l2],
        rate,
        "%",
    )


@template("profit_loss", "train", "hard", version=2)
def profit_partners(c: Ctx) -> Problem:
    one, two = c.rng.sample(PEOPLE, 2)
    a = c.amount(*c.pick([(20000, 300000), (300000, 4000000)]), step=5000)
    b = c.amount(int(a) // 2, int(a) * 2, step=5000)
    profit = c.amount(int(a + b) // 20, int(a + b) // 4, step=1000)
    total, l1 = add(c, "মোট বিনিয়োগ", a, b)
    share = profit * a / total
    last = c.line(f"{one.genitive} ভাগ", f"{c.calc(profit)} × {c.calc(a)} ÷ {c.calc(total)}", share)
    pa, pb, t = c.money(a), c.money(b), c.money(profit)
    return Problem(
        [
            f"{one.base} {pa} টাকা ও {two.base} {pb} টাকা দিয়ে যৌথ ব্যবসা শুরু করলেন। লাভ হলো {t} টাকা। বিনিয়োগের অনুপাতে {one.base} কত টাকা পাবেন?",
            f"যৌথ ব্যবসায় {one.genitive} বিনিয়োগ {pa} টাকা এবং {two.genitive} {pb} টাকা। মোট {t} টাকা লাভ মূলধনের অনুপাতে ভাগ হলে {one.genitive} অংশ কত টাকা?",
            f"{t} টাকা লাভ দুই অংশীদারের মধ্যে মূলধন অনুযায়ী ভাগ হবে। {one.base} দিয়েছিলেন {pa} টাকা আর {two.base} {pb} টাকা। {one.base} কত টাকা লাভ পাবেন?",
        ],
        [l1, last],
        share,
    )


@template("profit_loss", "train", "medium", version=2)
def profit_target_price(c: Ctx) -> Problem:
    item, person, count = c.pick(SMALL_ITEMS), c.pick(PEOPLE), c.rng.randint(8, 150)
    cost = c.amount(item.low * count, item.high * count, step=100)
    profit = c.amount(1000, max(2000, int(cost) // 3), step=100)
    total, l1 = add(c, "মোট বিক্রি দরকার", cost, profit)
    each, l2 = divide(c, "প্রতিটির বিক্রয়মূল্য", total, count)
    n, a, t = c.num(count), c.money(cost), c.money(profit)
    return Problem(
        [
            f"{person.base} মোট {a} টাকায় {n}টি {item.base} কিনলেন। সব বিক্রি করে {t} টাকা লাভ করতে হলে প্রতিটি কত টাকায় বেচতে হবে?",
            f"{n}টি {item.genitive} মোট ক্রয়মূল্য {a} টাকা। মোট {t} টাকা লাভ রাখতে চাইলে একটির বিক্রয়মূল্য কত টাকা হবে?",
            f"একজন দোকানদার {a} টাকায় {n}টি {item.base} আনলেন। লক্ষ্য {t} টাকা লাভ। প্রতিটি {item.genitive} দাম কত টাকা রাখবেন?",
        ],
        [l1, l2],
        each,
    )


@template("profit_loss", "train", "medium", version=2)
def profit_some_spoiled(c: Ctx) -> Problem:
    person, goods = c.pick(PEOPLE), c.pick(["ডিম", "আনারস", "ডাব", "কাচের গ্লাস", "ফুলের টব"])
    count = c.rng.randint(40, 400)
    bad = c.rng.randint(2, count // 8)
    cost = c.amount(count * 10, count * 120, step=50)
    sell = Decimal(int(cost / count * c.rng.randint(120, 180) / 100) + 1)
    revenue, l2 = times(c, "মোট বিক্রয়মূল্য", sell, count - bad)
    profit, l3 = subtract(c, "লাভ", revenue, cost)
    n, k, a, b = c.num(count), c.num(bad), c.money(cost), c.money(sell)
    return Problem(
        [
            f"{person.base} মোট {a} টাকায় {n}টি {goods} কিনলেন। {k}টি নষ্ট হলো, বাকিগুলো প্রতিটি {b} টাকায় বিক্রি করলেন। তাঁর কত টাকা লাভ হলো?",
            f"{n}টি {goods} আনতে মোট {a} টাকা লাগল। {k}টি বিক্রির আগেই নষ্ট হলো এবং অন্যগুলো {b} টাকা দরে বিক্রি হলো। লাভ কত টাকা?",
            f"মোট {a} টাকায় কেনা {n}টি {goods} থেকে {k}টি ফেলে দিতে হলো। বাকি সব প্রতিটি {b} টাকায় বেচলে লাভ কত টাকা?",
        ],
        [c.raw_line("বিক্রি হওয়া সংখ্যা", f"{n} − {k}", Decimal(count - bad)), l2, l3],
        profit,
    )
