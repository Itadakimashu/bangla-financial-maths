"""Training templates that work backwards (dataset version 3).

Version 2 taught mostly forward recipes, and the trained model then used them on
backward questions too (taking 15% off a price that already included 15% VAT).
These templates give a result and ask for something it was built from.

None may ask for the same unknown from the same facts as a val or test template.
"""

from decimal import Decimal

from src.generator import compound_interest as ci
from src.generator import currency, discount, percent_change, profit_loss, simple_interest, vat
from src.generator.core import Ctx, Problem, template
from src.generator.dps import power
from src.generator.emi import RATES as LOAN_RATES
from src.generator.emi import TERMS as LOAN_TERMS
from src.generator.more_shopping import _priced
from src.generator.steps import add, before_percent, divide, subtract
from src.generator.vocab import ALL_ITEMS, LARGE_ITEMS, MID_ITEMS, PEOPLE, SMALL_ITEMS
from src.numerals import round_money


def _share(c: Ctx, label: str, whole: Decimal, rate: Decimal, factor: Decimal):
    """The part of `whole` that is `rate` out of `factor` (e.g. the VAT inside a total)."""
    value = whole * rate / factor
    c.require(value == round_money(value))
    return value, c.line(label, f"{c.calc(whole)} × {c.num(rate)} ÷ {c.num(factor)}", value)


def _factor(c: Ctx, label: str, rate: Decimal, sign: str = "+"):
    value = 100 + rate if sign == "+" else 100 - rate
    return value, c.raw_line(label, f"{c.num(100)} {sign} {c.num(rate)}", value)


# --- VAT ---------------------------------------------------------------------


@template("vat", "train", "medium", version=3)
def vat_tax_inside_total(c: Ctx) -> Problem:
    (item, price), rate, person = _priced(c, ALL_ITEMS), c.pick(vat.RATES), c.pick(PEOPLE)
    total = price * (100 + rate) / 100
    c.require(total == round_money(total))
    factor, l1 = _factor(c, "ভ্যাটসহ শতকরা হার", rate)
    tax, l2 = _share(c, "ভ্যাটের পরিমাণ", total, rate, factor)
    t, r = c.money(total), c.num(rate)
    return Problem(
        [
            f"{person.base} {r}% ভ্যাটসহ একটি {item.base} কিনতে মোট {t} টাকা দিলেন। এর মধ্যে ভ্যাট কত টাকা?",
            f"একটি {item.genitive} বিলে ভ্যাটসহ মোট {t} টাকা লেখা আছে। ভ্যাটের হার {r}% হলে সরকার ভ্যাট হিসেবে কত টাকা পাবে?",
            f"দোকানের রসিদে মোট {t} টাকা, যার ভেতরে দামের ওপর {r}% ভ্যাট ধরা আছে। রসিদের কত টাকা ভ্যাট?",
        ],
        [l1, l2],
        tax,
    )


@template("vat", "train", "medium", version=3)
def vat_unit_price_from_bill(c: Ctx) -> Problem:
    (item, price), rate = _priced(c, SMALL_ITEMS + MID_ITEMS[:3]), c.pick(vat.RATES)
    count, buyer = c.rng.randint(2, 30), c.pick(["একটি অফিস", "একটি স্কুল", "একটি দোকান", "একটি হাসপাতাল"])
    before = price * count
    total = before * (100 + rate) / 100
    c.require(total == round_money(total))
    factor, l1 = _factor(c, "ভ্যাটসহ শতকরা হার", rate)
    _, l2 = before_percent(c, "ভ্যাট ছাড়া মোট দাম", total, factor)
    _, l3 = divide(c, f"প্রতিটি {item.genitive} দাম", before, count)
    t, r, n = c.money(total), c.num(rate), c.num(count)
    return Problem(
        [
            f"{buyer} {n}টি {item.base} কিনে {r}% ভ্যাটসহ মোট {t} টাকা দিল। ভ্যাট ছাড়া প্রতিটি {item.genitive} দাম কত টাকা?",
            f"{n}টি একই রকম {item.genitive} বিল {r}% ভ্যাট যোগ করে {t} টাকা হয়েছে। ভ্যাট বাদে একটির দাম কত?",
            f"{r}% ভ্যাট ধরে {n}টি {item.genitive} জন্য {buyer} মোট {t} টাকা পরিশোধ করেছে। ভ্যাটের আগে প্রতিটির দাম কত টাকা ছিল?",
        ],
        [l1, l2, l3],
        price,
    )


@template("vat", "train", "medium", version=3)
def vat_price_from_tax(c: Ctx) -> Problem:
    (item, price), rate, person = _priced(c, ALL_ITEMS), c.pick(vat.RATES), c.pick(PEOPLE)
    tax = price * rate / 100
    c.require(tax == round_money(tax))
    _, line = before_percent(c, "ভ্যাট ছাড়া দাম", tax, rate)
    v, r = c.money(tax), c.num(rate)
    return Problem(
        [
            f"একটি {item.genitive} ওপর {r}% হারে {v} টাকা ভ্যাট দিতে হলো। ভ্যাট ছাড়া {item.base}টির দাম কত টাকা?",
            f"{person.base} একটি {item.base} কিনে {v} টাকা ভ্যাট দিলেন। ভ্যাটের হার {r}% হলে {item.genitive} মূল দাম কত?",
            f"রসিদে শুধু ভ্যাটের ঘরে {v} টাকা লেখা, হার {r}%। ভ্যাট যোগ করার আগে পণ্যের দাম কত টাকা ছিল?",
        ],
        [line],
        price,
    )


# --- Discount ----------------------------------------------------------------


@template("discount", "train", "medium", version=3)
def discount_saved_from_paid(c: Ctx) -> Problem:
    (item, price), rate, person = _priced(c, ALL_ITEMS), c.pick(discount.RATES), c.pick(PEOPLE)
    paid = price * (100 - rate) / 100
    c.require(paid == round_money(paid))
    factor, l1 = _factor(c, "ছাড়ের পর শতকরা হার", rate, "−")
    saved, l2 = _share(c, "ছাড়ের পরিমাণ", paid, rate, factor)
    p, r = c.money(paid), c.num(rate)
    return Problem(
        [
            f"{person.base} {r}% ছাড়ে একটি {item.base} কিনে {p} টাকা দিলেন। ছাড়ের ফলে তাঁর কত টাকা বাঁচল?",
            f"{r}% ছাড়ের পর একটি {item.genitive} জন্য {p} টাকা দিতে হলো। ছাড় বাবদ কত টাকা কম দিতে হয়েছে?",
            f"একটি {item.base} নির্ধারিত দামের ওপর {r}% ছাড়ে {p} টাকায় বিক্রি হলো। ক্রেতা কত টাকা ছাড় পেলেন?",
        ],
        [l1, l2],
        saved,
    )


@template("discount", "train", "hard", version=3)
def discount_list_price_after_two(c: Ctx) -> Problem:
    (item, price), person = _priced(c, MID_ITEMS + LARGE_ITEMS[:1], step=100), c.pick(PEOPLE)
    first, second = sorted(c.rng.sample(discount.RATES[:8], 2), reverse=True)
    middle = price * (100 - first) / 100
    paid = middle * (100 - second) / 100
    c.require(middle == round_money(middle) and paid == round_money(paid))
    f1, l1 = _factor(c, "দ্বিতীয় ছাড়ের পর শতকরা হার", second, "−")
    _, l2 = before_percent(c, "প্রথম ছাড়ের পরের দাম", paid, f1)
    f2, l3 = _factor(c, "প্রথম ছাড়ের পর শতকরা হার", first, "−")
    _, l4 = before_percent(c, "নির্ধারিত দাম", middle, f2)
    p, a, b = c.money(paid), c.num(first), c.num(second)
    return Problem(
        [
            f"একটি {item.genitive} ওপর প্রথমে {a}% ছাড়, তারপর কমে যাওয়া দামের ওপর আরও {b}% ছাড় দেওয়া হলো। শেষে দাম দাঁড়াল {p} টাকা। নির্ধারিত দাম কত টাকা ছিল?",
            f"{person.base} একটি {item.base} কিনলেন {p} টাকায়। দোকান প্রথমে {a}% এবং পরে বাকি দামের ওপর {b}% ছাড় দিয়েছিল। ছাড়ের আগে {item.genitive} দাম কত টাকা ছিল?",
            f"পরপর {a}% ও {b}% ছাড়ের পর একটি {item.genitive} দাম {p} টাকা। কোনো ছাড় না থাকলে দাম কত টাকা হতো?",
        ],
        [l1, l2, l3, l4],
        price,
    )


# --- Profit and loss ---------------------------------------------------------


@template("profit_loss", "train", "medium", version=3)
def loss_cost_price(c: Ctx) -> Problem:
    item, rate, person = c.pick(MID_ITEMS + LARGE_ITEMS), c.pick(profit_loss.RATES), c.pick(PEOPLE)
    cost = c.amount(item.low, item.high)
    sale = cost * (100 - rate) / 100
    c.require(sale == round_money(sale))
    factor, l1 = _factor(c, "বিক্রয়মূল্যের শতকরা হার", rate, "−")
    _, l2 = before_percent(c, "ক্রয়মূল্য", sale, factor)
    s, r = c.money(sale), c.num(rate)
    return Problem(
        [
            f"একটি {item.base} {s} টাকায় বিক্রি করায় {r}% ক্ষতি হলো। {item.base}টির ক্রয়মূল্য কত টাকা ছিল?",
            f"{person.base} পুরনো একটি {item.base} {s} টাকায় বেচে দিলেন, এতে ক্রয়মূল্যের ওপর {r}% লোকসান হলো। তিনি সেটি কত টাকায় কিনেছিলেন?",
            f"ক্রয়মূল্যের চেয়ে {r}% কম দামে, অর্থাৎ {s} টাকায় একটি {item.base} বিক্রি হয়েছে। ক্রয়মূল্য কত টাকা?",
        ],
        [l1, l2],
        cost,
    )


@template("profit_loss", "train", "medium", version=3)
def profit_inside_sale(c: Ctx) -> Problem:
    item, rate, person = c.pick(ALL_ITEMS), c.pick(profit_loss.RATES), c.pick(PEOPLE)
    cost = c.amount(item.low, item.high)
    sale = cost * (100 + rate) / 100
    c.require(sale == round_money(sale))
    factor, l1 = _factor(c, "বিক্রয়মূল্যের শতকরা হার", rate)
    profit, l2 = _share(c, "লাভ", sale, rate, factor)
    s, r = c.money(sale), c.num(rate)
    return Problem(
        [
            f"{person.base} একটি {item.base} {s} টাকায় বিক্রি করে ক্রয়মূল্যের ওপর {r}% লাভ করলেন। লাভ কত টাকা?",
            f"ক্রয়মূল্যের ওপর {r}% লাভে একটি {item.genitive} বিক্রয়মূল্য {s} টাকা। এই বিক্রিতে কত টাকা লাভ হয়েছে?",
            f"একজন দোকানি {r}% লাভ রেখে একটি {item.base} {s} টাকায় বেচলেন। তাঁর লাভের পরিমাণ কত টাকা?",
        ],
        [l1, l2],
        profit,
    )


@template("profit_loss", "train", "hard", version=3)
def profit_price_for_new_rate(c: Ctx) -> Problem:
    item, person = c.pick(ALL_ITEMS), c.pick(PEOPLE)
    old, new = c.rng.sample(profit_loss.RATES, 2)
    cost = c.amount(item.low, item.high)
    sale = cost * (100 + old) / 100
    target = cost * (100 + new) / 100
    c.require(sale == round_money(sale) and target == round_money(target))
    f1, l1 = _factor(c, "বর্তমান বিক্রয়মূল্যের শতকরা হার", old)
    _, l2 = before_percent(c, "ক্রয়মূল্য", sale, f1)
    f2, l3 = _factor(c, "নতুন বিক্রয়মূল্যের শতকরা হার", new)
    l4 = c.line("নতুন বিক্রয়মূল্য", f"{c.calc(cost)} × {c.num(f2)} ÷ {c.num(100)}", target)
    s, a, b = c.money(sale), c.num(old), c.num(new)
    return Problem(
        [
            f"একটি {item.base} {s} টাকায় বিক্রি করলে {a}% লাভ হয়। {b}% লাভ করতে হলে কত টাকায় বিক্রি করতে হবে?",
            f"{person.base} {s} টাকায় একটি {item.base} বেচে {a}% লাভ পান। একই জিনিসে {b}% লাভ চাইলে দাম কত রাখতে হবে?",
            f"{a}% লাভে একটি {item.genitive} দাম {s} টাকা ধরা আছে। লাভের হার {b}% করলে নতুন বিক্রয়মূল্য কত টাকা?",
        ],
        [l1, l2, l3, l4],
        target,
    )


# --- Percentage change -------------------------------------------------------


@template("percent_change", "train", "medium", version=3)
def pc_old_after_fall(c: Ctx) -> Problem:
    thing, rate = c.pick(percent_change.THINGS), c.pick(percent_change.RATES)
    old = c.amount(thing.low, thing.high)
    new = old * (100 - rate) / 100
    c.require(new == round_money(new))
    factor, l1 = _factor(c, "বর্তমান শতকরা হার", rate, "−")
    _, l2 = before_percent(c, "আগের পরিমাণ", new, factor)
    b, r = c.money(new), c.num(rate)
    return Problem(
        [
            f"{r}% কমার পর {thing.subject} হয়েছে {b} টাকা। কমার আগে তা কত টাকা ছিল?",
            f"{thing.subject} এখন {b} টাকা, যা আগের চেয়ে {r}% কম। আগে কত টাকা ছিল?",
            f"{thing.subject} {r}% হ্রাস পেয়ে {b} টাকায় নেমেছে। আগের পরিমাণ কত টাকা?",
        ],
        [l1, l2],
        old,
    )


@template("percent_change", "train", "medium", version=3)
def pc_rise_inside_new(c: Ctx) -> Problem:
    thing, rate, person = c.pick(percent_change.THINGS), c.pick(percent_change.RATES), c.pick(PEOPLE)
    old = c.amount(thing.low, thing.high)
    new = old * (100 + rate) / 100
    c.require(new == round_money(new))
    factor, l1 = _factor(c, "বর্তমান শতকরা হার", rate)
    rise, l2 = _share(c, "বৃদ্ধি", new, rate, factor)
    b, r = c.money(new), c.num(rate)
    return Problem(
        [
            f"{r}% বাড়ার পর {thing.subject} এখন {b} টাকা। ঠিক কত টাকা বেড়েছে?",
            f"{person.base} দেখলেন, {thing.subject} {r}% বেড়ে {b} টাকা হয়েছে। টাকার অঙ্কে বৃদ্ধি কত?",
            f"{thing.subject} আগের চেয়ে {r}% বেশি হয়ে {b} টাকায় দাঁড়িয়েছে। আগের তুলনায় কত টাকা বেশি?",
        ],
        [l1, l2],
        rise,
    )


@template("percent_change", "train", "hard", version=3)
def pc_salary_before_two_raises(c: Ctx) -> Problem:
    person = c.pick(PEOPLE)
    first, second = c.rng.sample(percent_change.RATES[:7], 2)
    old = c.amount(12000, 200000, step=100)
    middle = old * (100 + first) / 100
    new = middle * (100 + second) / 100
    c.require(middle == round_money(middle) and new == round_money(new))
    f1, l1 = _factor(c, "দ্বিতীয় বৃদ্ধির পর শতকরা হার", second)
    _, l2 = before_percent(c, "প্রথম বৃদ্ধির পরের বেতন", new, f1)
    f2, l3 = _factor(c, "প্রথম বৃদ্ধির পর শতকরা হার", first)
    _, l4 = before_percent(c, "শুরুর বেতন", middle, f2)
    b, a, d = c.money(new), c.num(first), c.num(second)
    return Problem(
        [
            f"{person.genitive} বেতন প্রথম বছর {a}% এবং পরের বছর {d}% বেড়ে এখন {b} টাকা। শুরুতে তাঁর বেতন কত টাকা ছিল?",
            f"পরপর দুই বছরে {a}% ও {d}% ইনক্রিমেন্টের পর {person.base} মাসে {b} টাকা বেতন পান। ইনক্রিমেন্টের আগে বেতন কত ছিল?",
            f"একজন কর্মীর বেতন প্রথমে {a}% বাড়ল, তারপর নতুন বেতনের ওপর আরও {d}% বাড়ল। এখন বেতন {b} টাকা হলে আগে কত টাকা ছিল?",
        ],
        [l1, l2, l3, l4],
        old,
    )


# --- Simple interest ---------------------------------------------------------


@template("simple_interest", "train", "medium", version=3)
def si_principal_from_maturity(c: Ctx) -> Problem:
    principal, rate, years = simple_interest._principal(c), c.pick(simple_interest.RATES), c.rng.randint(1, 8)
    person = c.pick(PEOPLE)
    total_rate = rate * years
    maturity = principal * (100 + total_rate) / 100
    c.require(maturity == round_money(maturity))
    l1 = c.raw_line("পুরো সময়ের শতকরা সুদ", f"{c.num(rate)} × {c.num(years)}", total_rate)
    factor, l2 = _factor(c, "সুদ-আসলের শতকরা হার", total_rate)
    _, l3 = before_percent(c, "আসল", maturity, factor)
    m, r, n = c.money(maturity), c.num(rate), c.num(years)
    return Problem(
        [
            f"বার্ষিক {r}% সরল সুদে {n} বছর পর সুদে-আসলে {m} টাকা পাওয়া গেল। আসল কত টাকা ছিল?",
            f"{person.base} একটি সঞ্চয়পত্রে টাকা রাখলেন। বছরে {r}% সরল সুদে {n} বছর পর তিনি মোট {m} টাকা পেলেন। কত টাকা রেখেছিলেন?",
            f"{n} বছর মেয়াদে বার্ষিক {r}% সরল সুদে মেয়াদ শেষে {m} টাকা পেতে হলে শুরুতে কত টাকা জমা রাখতে হবে?",
        ],
        [l1, l2, l3],
        principal,
    )


@template("simple_interest", "train", "medium", version=3)
def si_deposit_for_monthly_income(c: Ctx) -> Problem:
    rate, person = c.pick(simple_interest.RATES), c.pick(PEOPLE)
    monthly = c.amount(500, 200000, step=50)
    yearly = monthly * 12
    l1 = c.line("বছরে মোট মুনাফা", f"{c.calc(monthly)} × {c.num(12)}", yearly)
    deposit, l2 = before_percent(c, "জমা", yearly, rate)
    m, r = c.money(monthly), c.num(rate)
    return Problem(
        [
            f"{person.base} মাসিক মুনাফাভিত্তিক একটি আমানত থেকে প্রতি মাসে {m} টাকা পেতে চান। বার্ষিক মুনাফার হার {r}% (সরল) হলে কত টাকা জমা রাখতে হবে?",
            f"বছরে {r}% সরল মুনাফায় প্রতি মাসে {m} টাকা আয় হলে আমানতের পরিমাণ কত টাকা?",
            f"একটি মাসিক মুনাফা স্কিমে সুদ বছরে {r}%। মাসে {m} টাকা মুনাফার জন্য কত টাকা রাখা দরকার?",
        ],
        [l1, l2],
        deposit,
    )


# --- Compound interest -------------------------------------------------------


@template("compound_interest", "train", "medium", version=3)
def ci_principal_half_yearly(c: Ctx) -> Problem:
    principal, person = ci._principal(c), c.pick(PEOPLE)
    rate = c.pick([r for r in ci.RATES if r % 2 == 0])
    half = rate / 2
    factor = 100 + half
    middle = principal * factor / 100
    total = middle * factor / 100
    c.require(middle == round_money(middle) and total == round_money(total))
    l1 = c.raw_line("ছয় মাসের সুদের হার", f"{c.num(rate)} ÷ {c.num(2)}", half)
    l2 = ci._factor_line(c, half)
    _, l3 = before_percent(c, "প্রথম ছয় মাস শেষের টাকা", total, factor)
    _, l4 = before_percent(c, "আসল", middle, factor)
    t, r = c.money(total), c.num(rate)
    return Problem(
        [
            f"বছরে {r}% সুদ প্রতি ছয় মাসে আসলে যোগ হয়। এক বছর পর সুদে-আসলে {t} টাকা হলে শুরুতে কত টাকা রাখা হয়েছিল?",
            f"{person.base} ষাণ্মাসিক চক্রবৃদ্ধিতে বার্ষিক {r}% সুদে টাকা রেখে এক বছর শেষে {t} টাকা পেলেন। তিনি কত টাকা রেখেছিলেন?",
            f"এক বছর পর {t} টাকা পেতে হলে বার্ষিক {r}% হারে ছয় মাস পরপর চক্রবৃদ্ধি সুদের হিসাবে এখন কত টাকা জমা রাখতে হবে?",
        ],
        [l1, l2, l3, l4],
        principal,
    )


# --- Currency ----------------------------------------------------------------


@template("currency", "train", "medium", version=3)
def cur_foreign_from_taka_received(c: Ctx) -> Problem:
    cur, person, amount = c.pick(currency.CURRENCIES), c.pick(PEOPLE), currency._foreign(c)
    rate, fee = currency._rate(c, cur), c.pick([Decimal(n) for n in (100, 150, 200, 250, 300, 500)])
    gross = amount * rate
    received = gross - fee
    c.require(received > 0)
    _, l1 = add(c, "চার্জের আগে টাকা", received, fee)
    l2 = c.line(f"{cur.name}", f"{c.calc(gross)} ÷ {c.num(rate)}", amount, cur.name)
    g, f, r, unit = c.money(received), c.money(fee), c.num(rate), c.num(1)
    return Problem(
        [
            f"{person.base} কিছু {cur.name} ভাঙিয়ে {f} টাকা চার্জ কাটার পর {g} টাকা পেলেন। হার {unit} {cur.name} = {r} টাকা হলে তিনি কত {cur.name} ভাঙিয়েছিলেন?",
            f"বিনিময় হার {unit} {cur.name} = {r} টাকা। ব্যাংক {f} টাকা মাশুল রেখে হাতে দিল {g} টাকা। কত {cur.name} বদলানো হয়েছিল?",
            f"প্রবাসী এক ভাই কিছু {cur.name} পাঠালেন। প্রতি {cur.name} {r} টাকা দরে বদলে {f} টাকা ফি বাদে পরিবার পেল {g} টাকা। কত {cur.name} পাঠানো হয়েছিল?",
        ],
        [l1, l2],
        amount,
        cur.name,
    )


@template("currency", "train", "medium", version=3)
def cur_foreign_for_taka_after_charge(c: Ctx) -> Problem:
    cur, person = c.pick(currency.CURRENCIES), c.pick(PEOPLE)
    rate, charge = currency._rate(c, cur), c.pick([Decimal(n) for n in (1, 2, 2.5, 3)])
    need = c.amount(*c.pick([(5000, 90000), (100000, 2000000)]), step=100)
    gross = need * 100 / (100 - charge)
    c.require(gross == round_money(gross))
    r = c.num(rate)
    factor, l1 = _factor(c, "চার্জের পর শতকরা হার", charge, "−")
    _, l2 = before_percent(c, "চার্জের আগে টাকা", need, factor)
    amount = gross / rate
    l3 = c.line(f"দরকারি {cur.name}", f"{c.calc(gross)} ÷ {r}", amount, cur.name)
    n, h, unit = c.money(need), c.num(charge), c.num(1)
    return Problem(
        [
            f"{person.base} হাতে {n} টাকা পেতে চান। এক্সচেঞ্জ হাউস {unit} {cur.name} = {r} টাকা দরে বদলায় এবং মোট টাকার {h}% চার্জ কাটে। তাঁকে কত {cur.name} বদলাতে হবে?",
            f"{h}% সার্ভিস চার্জ কাটার পর {n} টাকা হাতে পেতে কত {cur.name} ভাঙাতে হবে? হার {unit} {cur.name} = {r} টাকা।",
            f"বিনিময় হার {unit} {cur.name} = {r} টাকা, চার্জ টাকার অঙ্কের {h}%। চার্জ বাদে ঠিক {n} টাকা পেতে কত {cur.name} লাগবে?",
        ],
        [l1, l2, l3],
        amount,
        cur.name,
    )


# --- EMI ---------------------------------------------------------------------


def _loan_from_emi(c: Ctx):
    rate, months = c.pick(LOAN_RATES), c.pick(LOAN_TERMS)
    monthly = rate / 1200
    pw = power(monthly, months)
    emi = c.amount(*c.pick([(1500, 30000), (30000, 300000)]), step=100)
    top = emi * (pw - 1)
    bottom = monthly * pw
    loan = top / bottom
    one = c.num(1)
    note = (
        f"(সূত্র: মাসিক কিস্তি = ঋণ × i × ({one} + i)^n ÷ [({one} + i)^n − {one}], "
        f"যেখানে i = মাসিক সুদের হার ও n = কিস্তির সংখ্যা; ({one} + i)^{c.num(months)} = {c.num(pw)} ধরুন।)"
    )
    lines = [
        c.raw_line("i", f"{c.num(rate)} ÷ {c.num(12)} ÷ {c.num(100)}", monthly),
        c.raw_line("ঘাতের মান থেকে এক বিয়োগ", f"{c.num(pw)} − {one}", pw - 1),
        c.raw_line("i × ঘাতের মান", f"{c.num(monthly)} × {c.num(pw)}", bottom),
        c.line("কিস্তি × বিয়োগফল", f"{c.calc(emi)} × {c.num(pw - 1)}", top),
        c.line("ঋণ", f"{c.calc(top)} ÷ {c.num(bottom)}", loan),
    ]
    c.require(len(format(bottom.normalize(), "f")) <= 10)
    return rate, months, emi, loan, note, lines


@template("emi", "train", "hard", version=3)
def emi_loan_from_installment(c: Ctx) -> Problem:
    person = c.pick(PEOPLE)
    rate, months, emi, loan, note, lines = _loan_from_emi(c)
    e, r, n = c.money(emi), c.num(rate), c.num(months)
    return Problem(
        [
            f"{person.base} মাসে সর্বোচ্চ {e} টাকা কিস্তি দিতে পারেন। বার্ষিক সুদ {r}%, ক্রমহ্রাসমান স্থিতিতে, মেয়াদ {n} মাস। তিনি সর্বোচ্চ কত টাকা ঋণ নিতে পারবেন? {note}",
            f"একটি ঋণের মাসিক কিস্তি {e} টাকা, {n}টি কিস্তিতে শোধ হবে, সুদ বছরে {r}% (ক্রমহ্রাসমান)। ঋণের পরিমাণ কত টাকা ছিল? {note}",
            f"বছরে {r}% সুদে {n} মাসে শোধযোগ্য কোন ঋণের কিস্তি {e} টাকা হয়? ঋণের অঙ্ক বের করুন। {note}",
        ],
        lines,
        loan,
    )


@template("emi", "train", "hard", version=3)
def emi_affordable_price(c: Ctx) -> Problem:
    item, person = c.pick(LARGE_ITEMS[:2] + MID_ITEMS[3:]), c.pick(PEOPLE)
    rate, months, emi, loan, note, lines = _loan_from_emi(c)
    down = c.amount(*c.pick([(10000, 90000), (100000, 900000)]), step=1000)
    total = round_money(loan) + down
    c.require(item.low <= total <= item.high and down < total / 2)
    lines = lines + [c.line("সর্বোচ্চ দাম", f"{c.calc(round_money(loan))} + {c.calc(down)}", total)]
    e, r, n, d = c.money(emi), c.num(rate), c.num(months), c.money(down)
    return Problem(
        [
            f"{person.base} {d} টাকা ডাউন পেমেন্ট দিয়ে বাকিটা ঋণে একটি {item.base} কিনতে চান। মাসে {e} টাকার বেশি কিস্তি দিতে পারবেন না। বার্ষিক সুদ {r}%, মেয়াদ {n} মাস। সর্বোচ্চ কত টাকা দামের {item.base} কেনা সম্ভব? {note}",
            f"নগদ {d} টাকা ও {n} মাসের ঋণ, যার কিস্তি {e} টাকা এবং সুদ বছরে {r}% (ক্রমহ্রাসমান)। এভাবে সর্বোচ্চ কত টাকার {item.base} কেনা যায়? {note}",
            f"একটি {item.base} কিনতে {person.genitive} হাতে নগদ {d} টাকা আছে, বাকিটা {n} মাসের ঋণে শোধ করবেন। বার্ষিক সুদ {r}% (ক্রমহ্রাসমান) এবং মাসিক কিস্তি {e} টাকার মধ্যে রাখতে হবে। {item.genitive} দাম সর্বোচ্চ কত টাকা হতে পারে? {note}",
        ],
        lines,
        total,
    )


# --- Multi-step --------------------------------------------------------------


@template("multi_step", "train", "hard", version=3)
def ms_list_price_from_final(c: Ctx) -> Problem:
    (item, price), person = _priced(c, MID_ITEMS + LARGE_ITEMS[:1], step=100), c.pick(PEOPLE)
    off, tax = c.pick(discount.RATES[:8]), c.pick(vat.RATES)
    sale = price * (100 - off) / 100
    total = sale * (100 + tax) / 100
    c.require(sale == round_money(sale) and total == round_money(total))
    f1, l1 = _factor(c, "ভ্যাটসহ শতকরা হার", tax)
    _, l2 = before_percent(c, "ছাড়ের পরের দাম", total, f1)
    f2, l3 = _factor(c, "ছাড়ের পর শতকরা হার", off, "−")
    _, l4 = before_percent(c, "নির্ধারিত দাম", sale, f2)
    t, a, b = c.money(total), c.num(off), c.num(tax)
    return Problem(
        [
            f"{person.base} একটি {item.base} কিনলেন। নির্ধারিত দামে {a}% ছাড়, তারপর ছাড়ের পরের দামে {b}% ভ্যাট যোগ হয়ে মোট {t} টাকা লাগল। নির্ধারিত দাম কত টাকা ছিল?",
            f"{a}% ছাড়ের পর দামের ওপর {b}% ভ্যাট দিয়ে একটি {item.genitive} জন্য {t} টাকা পরিশোধ করা হলো। ছাড়ের আগে {item.genitive} দাম কত?",
            f"একটি {item.genitive} বিলে মোট {t} টাকা। হিসাব ছিল: আগে {a}% ছাড়, পরে {b}% ভ্যাট। ট্যাগে লেখা দাম কত টাকা?",
        ],
        [l1, l2, l3, l4],
        price,
    )


@template("multi_step", "train", "medium", version=3)
def ms_salary_from_savings(c: Ctx) -> Problem:
    person, rate, months = c.pick(PEOPLE), c.pick([Decimal(n) for n in (5, 8, 10, 12, 15, 20, 25, 30)]), c.rng.randint(3, 24)
    salary = c.amount(15000, 250000, step=100)
    saving = salary * rate / 100
    total = saving * months
    c.require(saving == round_money(saving))
    _, l1 = divide(c, "মাসিক সঞ্চয়", total, months)
    _, l2 = before_percent(c, "মাসিক বেতন", saving, rate)
    t, r, n = c.money(total), c.num(rate), c.num(months)
    return Problem(
        [
            f"{person.base} প্রতি মাসে বেতনের {r}% জমান। {n} মাসে তাঁর মোট {t} টাকা জমেছে। তাঁর মাসিক বেতন কত টাকা?",
            f"বেতনের {r}% করে সঞ্চয় করে একজন কর্মী {n} মাসে {t} টাকা জমালেন। বেতন প্রতি মাসে একই থাকলে তা কত টাকা?",
            f"{n} মাস ধরে প্রতি মাসে বেতনের {r}% সরিয়ে রেখে {person.genitive} সঞ্চয় হলো {t} টাকা। মাসিক বেতন কত?",
        ],
        [l1, l2],
        salary,
    )
