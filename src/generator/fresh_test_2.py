"""A second fresh test set (dataset version 5): templates written before version 5 was trained.

The first fresh set was read closely after versions 3 and 4 and shaped the plan for version 5,
so its score is no longer independent. None of these templates asks for the same unknown from
the same facts as any earlier template, in any split. Two templates per family.
"""

from decimal import Decimal

from src.generator import currency, dps, emi, vat
from src.generator.core import FRESH_2, Ctx, Problem, template
from src.generator.fresh_test import CI_RATES, _dps_note, _exact, _grow, _maturity, _over_years
from src.generator.steps import add, percent_of, subtract, times
from src.generator.vocab import LARGE_ITEMS, MID_ITEMS, PEOPLE, SMALL_ITEMS
from src.numerals import round_money

V = 5
SI_RATES = [Decimal(n) for n in ("5", "6", "7.5", "8", "9", "10", "12")]


def _stable_percent(c: Ctx, label: str, shown: Decimal, exact: Decimal, rate: Decimal):
    """rate% of a rounded amount, redrawn unless the unrounded amount gives the same answer."""
    value = shown * rate / 100
    c.require(round_money(value) == round_money(exact * rate / 100))
    return round_money(value), c.line(label, f"{c.calc(shown)} × {c.num(rate)} ÷ {c.num(100)}", value)


# --- VAT ---------------------------------------------------------------------


@template("vat", FRESH_2, "medium", version=V)
def vat_exempt_goods(c: Ctx) -> Problem:
    free, taxed, rate, person = c.amount(500, 20000), c.amount(500, 40000), c.pick(vat.RATES), c.pick(PEOPLE)
    tax, l1 = percent_of(c, "ভ্যাট", taxed, rate)
    total, l2 = add(c, "মোট বিল", free, taxed, tax)
    a, b, r = c.money(free), c.money(taxed), c.num(rate)
    return Problem(
        [
            f"{person.base} বিয়ের বাজারে {a} টাকার চাল-ডাল ও {b} টাকার প্রসাধনী কিনলেন। চাল-ডালে ভ্যাট নেই, প্রসাধনীতে {r}% ভ্যাট যোগ হয়। তাঁকে মোট কত টাকা দিতে হবে?",
            f"একটি বিলে ভ্যাটমুক্ত পণ্য {a} টাকার এবং ভ্যাটযোগ্য পণ্য {b} টাকার। শুধু ভ্যাটযোগ্য পণ্যের দামের ওপর {r}% ভ্যাট বসে। বিলের মোট টাকা কত?",
            f"বাজারে {a} টাকার শাকসবজি (ভ্যাট নেই) এবং {b} টাকার গৃহস্থালি পণ্য (ভ্যাট {r}%, দামের সঙ্গে যোগ হবে) কেনা হলো। সব মিলিয়ে খরচ কত টাকা?",
        ],
        [l1, l2],
        total,
    )


@template("vat", FRESH_2, "medium", version=V)
def vat_advance_share(c: Ctx) -> Problem:
    item, rate, share, person = c.pick(MID_ITEMS + LARGE_ITEMS[:3]), c.pick(vat.RATES), Decimal(c.pick([10, 20, 25, 30, 40])), c.pick(PEOPLE)
    price = c.amount(item.low, item.high)
    tax, l1 = percent_of(c, "ভ্যাট", price, rate)
    total, l2 = add(c, "ভ্যাটসহ দাম", price, tax)
    advance, l3 = percent_of(c, "অগ্রিম", total, share)
    left, l4 = subtract(c, "বাকি টাকা", total, advance)
    p, r, s = c.money(price), c.num(rate), c.num(share)
    return Problem(
        [
            f"একটি {item.genitive} দাম {p} টাকা, এর ওপর {r}% ভ্যাট যোগ হয়। {person.base} ভ্যাটসহ মোট দামের {s}% অগ্রিম দিলেন। তাঁর আর কত টাকা দেওয়া বাকি?",
            f"{p} টাকার একটি {item.base} কিনতে {r}% ভ্যাট দিতে হয়। ফরমাশ দেওয়ার সময় ভ্যাটসহ মোট টাকার {s}% জমা দিতে হয়, বাকিটা পণ্য পাওয়ার সময়। পণ্য পাওয়ার সময় কত টাকা দিতে হবে?",
            f"ভ্যাট ছাড়া একটি {item.genitive} দাম {p} টাকা, ভ্যাটের হার {r}%। ভ্যাটসহ দামের {s}% আগাম পরিশোধ করা হলে অবশিষ্ট কত টাকা থাকে?",
        ],
        [l1, l2, l3, l4],
        left,
    )


# --- Discount ----------------------------------------------------------------


@template("discount", FRESH_2, "medium", version=V)
def discount_compare_shops(c: Ctx) -> Problem:
    item, person = c.pick(MID_ITEMS), c.pick(PEOPLE)
    first, second = c.amount(item.low, item.high), c.amount(item.low, item.high)
    a, b = (Decimal(n) for n in c.rng.sample([5, 8, 10, 12, 15, 20, 25], 2))
    c.require(first != second and Decimal("0.8") < first / second < Decimal("1.25"))
    cut1, l1 = percent_of(c, "প্রথম দোকানে ছাড়", first, a)
    pay1, l2 = subtract(c, "প্রথম দোকানে দাম", first, cut1)
    cut2, l3 = percent_of(c, "দ্বিতীয় দোকানে ছাড়", second, b)
    pay2, l4 = subtract(c, "দ্বিতীয় দোকানে দাম", second, cut2)
    c.require(pay1 > pay2)
    gap, l5 = subtract(c, "পার্থক্য", pay1, pay2)
    p, q, x, y = c.money(first), c.money(second), c.num(a), c.num(b)
    return Problem(
        [
            f"একই {item.base} প্রথম দোকানে {p} টাকা, ছাড় {x}%। দ্বিতীয় দোকানে দাম {q} টাকা, ছাড় {y}%। ছাড়ের পর দ্বিতীয় দোকান থেকে কিনলে কত টাকা কম লাগবে?",
            f"{person.base} একটি {item.base} কিনতে দুটি দোকানে খোঁজ নিলেন। প্রথম দোকানে দাম {p} টাকা ও ছাড় {x}%, দ্বিতীয় দোকানে দাম {q} টাকা ও ছাড় {y}%। দ্বিতীয় দোকানে কিনলে তাঁর কত টাকা বাঁচবে?",
            f"এক দোকানে {p} টাকার {item.base} {x}% ছাড়ে এবং আরেক দোকানে একই {item.base} {q} টাকা দামে {y}% ছাড়ে পাওয়া যায়। ছাড় বাদ দেওয়ার পর দুই দোকানের দামের পার্থক্য কত টাকা?",
        ],
        [l1, l2, l3, l4, l5],
        gap,
    )


@template("discount", FRESH_2, "medium", version=V)
def discount_membership(c: Ctx) -> Problem:
    spend, rate, months, person = c.amount(3000, 60000), Decimal(c.pick([3, 5, 8, 10])), c.pick([6, 12]), c.pick(PEOPLE)
    fee = Decimal(c.pick([300, 500, 800, 1000, 1500, 2000]))
    bought, l1 = times(c, "মোট কেনাকাটা", spend, months)
    cut, l2 = percent_of(c, "মোট ছাড়", bought, rate)
    saved, l3 = subtract(c, "নিট সাশ্রয়", cut, fee)
    s, r, n, f = c.money(spend), c.num(rate), c.num(months), c.money(fee)
    return Problem(
        [
            f"একটি সুপারশপের সদস্য কার্ডের ফি এককালীন {f} টাকা, কার্ড থাকলে সব কেনাকাটায় {r}% ছাড়। {person.base} প্রতি মাসে {s} টাকার বাজার করেন। {n} মাসে কার্ডের ফি বাদ দিয়ে তাঁর কত টাকা সাশ্রয় হবে?",
            f"{f} টাকা দিয়ে একটি ছাড়ের কার্ড কেনা হলো, যাতে প্রতিটি কেনাকাটায় {r}% ছাড় মেলে। মাসে {s} টাকার কেনাকাটা করলে {n} মাসে কার্ডের দাম উঠে আসার পর কত টাকা লাভ থাকে?",
            f"মাসে {s} টাকার পণ্য কেনেন এমন একজন ক্রেতা {f} টাকায় সদস্য হলেন। সদস্যরা দামের ওপর {r}% ছাড় পান। {n} মাসের মোট ছাড় থেকে সদস্য ফি বাদ দিলে কত টাকা থাকে?",
        ],
        [l1, l2, l3],
        saved,
    )


# --- Profit and loss -----------------------------------------------------------

BY_DOZEN = [("ডিম", 110, 170), ("কলা", 60, 150), ("কমলা", 200, 400), ("কলম", 60, 240)]


@template("profit_loss", FRESH_2, "medium", version=V)
def profit_dozen_to_piece(c: Ctx) -> Problem:
    (good, low, high), person = c.pick(BY_DOZEN), c.pick(PEOPLE)
    dozens, per_dozen = c.rng.randint(4, 60) * 5, c.rng.randint(low // 5, high // 5) * 5
    cost = Decimal(dozens * per_dozen)
    each = Decimal(per_dozen // 12 + c.rng.randint(1, 6))
    pieces = Decimal(dozens * 12)
    l1 = c.line(f"মোট {good}", f"{c.num(dozens)} × {c.num(12)}", pieces, "টি")
    sale = pieces * each
    l2 = c.line("মোট বিক্রয়", f"{c.calc(pieces)} × {c.calc(each)}", sale)
    profit, l3 = subtract(c, "লাভ", sale, cost)
    n, k, s = c.num(dozens), c.money(cost), c.money(each)
    return Problem(
        [
            f"{person.base} মোট {k} টাকায় {n} ডজন {good} কিনে প্রতিটি {s} টাকায় বিক্রি করলেন। সব বিক্রি হলে তাঁর কত টাকা লাভ হবে?",
            f"একজন খুচরা বিক্রেতা {n} ডজন {good} কিনতে {k} টাকা খরচ করলেন। তিনি প্রতিটি {good} {s} টাকা দরে বেচলেন। মোট লাভ কত টাকা?",
            f"{n} ডজন {good} আড়ত থেকে {k} টাকায় আনা হলো এবং একটি একটি করে প্রতিটি {s} টাকায় সব বিক্রি হলো। এতে কত টাকা লাভ হলো?",
        ],
        [l1, l2, l3],
        profit,
    )


@template("profit_loss", FRESH_2, "hard", version=V)
def profit_markup_then_discount(c: Ctx) -> Problem:
    item, person = c.pick(SMALL_ITEMS[3:] + MID_ITEMS), c.pick(PEOPLE)
    cost, up, down = c.amount(item.low, item.high), Decimal(c.pick([20, 25, 30, 40, 50])), Decimal(c.pick([5, 8, 10, 12, 15]))
    extra, l1 = percent_of(c, "বাড়ানো টাকা", cost, up)
    tag, l2 = add(c, "ধার্য মূল্য", cost, extra)
    cut, l3 = percent_of(c, "ছাড়", tag, down)
    sale, l4 = subtract(c, "বিক্রয়মূল্য", tag, cut)
    profit, l5 = subtract(c, "লাভ", sale, cost)
    k, u, d = c.money(cost), c.num(up), c.num(down)
    return Problem(
        [
            f"একজন দোকানদার {k} টাকায় কেনা একটি {item.genitive} দাম ক্রয়মূল্যের চেয়ে {u}% বাড়িয়ে লিখে রাখলেন। পরে লেখা দামের ওপর {d}% ছাড় দিয়ে বিক্রি করলেন। তাঁর কত টাকা লাভ হলো?",
            f"একটি {item.genitive} ক্রয়মূল্য {k} টাকা। ক্রয়মূল্যের সঙ্গে {u}% যোগ করে ধার্য মূল্য ঠিক করা হয়, তারপর ধার্য মূল্যে {d}% ছাড় দেওয়া হয়। বিক্রেতার লাভ কত টাকা?",
            f"{person.base} {k} টাকায় একটি {item.base} কিনে তার গায়ে {u}% বেশি দাম লিখলেন। ক্রেতাকে লেখা দাম থেকে {d}% ছাড় দেওয়ার পর তাঁর হাতে কত টাকা লাভ থাকল?",
        ],
        [l1, l2, l3, l4, l5],
        profit,
    )


# --- Percentage change ----------------------------------------------------------


@template("percent_change", FRESH_2, "hard", version=V)
def pc_rise_to_recover(c: Ctx) -> Problem:
    rate, value, person = Decimal(c.pick([5, 10, 12, 15, 20, 25, 30, 40])), c.amount(5000, 2000000), c.pick(PEOPLE)
    left = c.raw_line("কমার পর শতকরা হার", f"{c.num(100)} − {c.num(rate)}", 100 - rate)
    needed = rate * 100 / (100 - rate)
    line = c.line("বাড়তে হবে", f"{c.num(rate)} × {c.num(100)} ÷ {c.num(100 - rate)}", needed, "%")
    v, r = c.money(value), c.num(rate)
    return Problem(
        [
            f"{person.genitive} শেয়ারের মূল্য ছিল {v} টাকা, তা {r}% কমে গেল। আগের মূল্যে ফিরতে হলে এখনকার মূল্য থেকে শতকরা কত বাড়তে হবে?",
            f"একটি দোকানের মাসিক বিক্রি {v} টাকা থেকে {r}% কমেছে। বিক্রি আবার আগের জায়গায় নিতে হলে কমে যাওয়া বিক্রি শতকরা কত বাড়াতে হবে?",
            f"{v} টাকার একটি বিনিয়োগের মূল্য {r}% পড়ে গেল। পুরো ক্ষতি পুষিয়ে আগের মূল্যে পৌঁছাতে বর্তমান মূল্যের ওপর শতকরা কত বৃদ্ধি দরকার?",
        ],
        [left, line],
        needed,
        "%",
    )


@template("percent_change", FRESH_2, "medium", version=V)
def pc_two_costs_rise(c: Ctx) -> Problem:
    rent, food, person = c.amount(6000, 60000), c.amount(5000, 50000), c.pick(PEOPLE)
    a, b = (Decimal(n) for n in c.rng.sample([4, 5, 6, 8, 10, 12, 15, 20], 2))
    x, l1 = percent_of(c, "ভাড়া বৃদ্ধি", rent, a)
    y, l2 = percent_of(c, "বাজার খরচ বৃদ্ধি", food, b)
    extra, l3 = add(c, "বাড়তি খরচ", x, y)
    h, f, p, q = c.money(rent), c.money(food), c.num(a), c.num(b)
    return Problem(
        [
            f"{person.genitive} বাসাভাড়া মাসে {h} টাকা এবং বাজার খরচ {f} টাকা। ভাড়া {p}% ও বাজার খরচ {q}% বেড়ে গেলে প্রতি মাসে তাঁর মোট কত টাকা বেশি লাগবে?",
            f"একটি পরিবার মাসে ভাড়ায় {h} টাকা ও বাজারে {f} টাকা খরচ করত। এ বছর ভাড়া {p}% এবং বাজার খরচ {q}% বেড়েছে। পরিবারের মাসিক খরচ মোট কত টাকা বাড়ল?",
            f"মাসিক ভাড়া {h} টাকা, বৃদ্ধি {p}%; মাসিক বাজার খরচ {f} টাকা, বৃদ্ধি {q}%। দুই খাত মিলিয়ে মাসে বাড়তি খরচ কত টাকা?",
        ],
        [l1, l2, l3],
        extra,
    )


# --- Simple interest --------------------------------------------------------------


@template("simple_interest", FRESH_2, "medium", version=V)
def si_left_after_payment(c: Ctx) -> Problem:
    principal, rate, years, person = c.amount(10000, 3000000, step=1000), c.pick(SI_RATES), c.rng.randint(2, 5), c.pick(PEOPLE)
    paid = c.amount(int(principal) // 5, int(principal), step=1000)
    interest, l1 = _over_years(c, "মোট সুদ", principal, rate, years)
    due, l2 = add(c, "সুদসহ মোট দেনা", principal, interest)
    left, l3 = subtract(c, "বাকি দেনা", due, paid)
    p, r, t, x = c.money(principal), c.num(rate), c.num(years), c.money(paid)
    return Problem(
        [
            f"{person.base} বার্ষিক {r}% সরল সুদে {t} বছরের জন্য {p} টাকা ধার নিলেন। মেয়াদ শেষে তিনি {x} টাকা পরিশোধ করলেন। সুদ-আসল মিলিয়ে তাঁর আর কত টাকা দেনা রইল?",
            f"{p} টাকার একটি ঋণে সরল সুদ বছরে {r}%। {t} বছর পর ঋণগ্রহীতা একসঙ্গে {x} টাকা শোধ দিলেন। সুদসহ মোট পাওনার কত টাকা তখনও বাকি থাকে?",
            f"বছরে {r}% সরল সুদে {p} টাকা ঋণ, মেয়াদ {t} বছর। মেয়াদ শেষে সুদে-আসলে যা হয়, তার মধ্যে {x} টাকা দেওয়া হলো। অবশিষ্ট দেনা কত টাকা?",
        ],
        [l1, l2, l3],
        left,
    )


@template("simple_interest", FRESH_2, "medium", version=V)
def si_split_sum(c: Ctx) -> Problem:
    total, years, person = c.amount(50000, 5000000, step=1000), c.rng.randint(1, 5), c.pick(PEOPLE)
    first = c.amount(int(total) // 5, int(total) * 4 // 5, step=1000)
    a, b = c.rng.sample(SI_RATES, 2)
    c.require(first * 2 != total)
    rest, l1 = subtract(c, "বাকি টাকা", total, first)
    i1, l2 = _over_years(c, "প্রথম অংশের সুদ", first, a, years)
    i2, l3 = _over_years(c, "বাকি অংশের সুদ", rest, b, years)
    interest, l4 = add(c, "মোট সুদ", i1, i2)
    k, f, x, y, t = c.money(total), c.money(first), c.num(a), c.num(b), c.num(years)
    return Problem(
        [
            f"{person.genitive} কাছে {k} টাকা ছিল। তিনি এর {f} টাকা বার্ষিক {x}% সরল সুদে ব্যাংকে এবং বাকি টাকা বার্ষিক {y}% সরল সুদে সঞ্চয়পত্রে রাখলেন। {t} বছরে মোট কত টাকা সুদ পাবেন?",
            f"মোট {k} টাকার মধ্যে {f} টাকা বছরে {x}% সরল সুদে এবং অবশিষ্ট টাকা বছরে {y}% সরল সুদে খাটানো হলো। {t} বছর পর দুই অংশ থেকে সব মিলিয়ে কত টাকা সুদ আসবে?",
            f"একটি সমিতি তার {k} টাকার তহবিল দুই ভাগ করল: {f} টাকা {x}% হারে, বাকিটা {y}% হারে (দুটিই বার্ষিক সরল সুদ)। {t} বছরে তহবিলের মোট সুদ কত টাকা?",
        ],
        [l1, l2, l3, l4],
        interest,
    )


# --- Compound interest --------------------------------------------------------------


@template("compound_interest", FRESH_2, "hard", version=V)
def ci_after_tax(c: Ctx) -> Problem:
    principal, rate, tax_rate, person = c.amount(20000, 5000000, step=1000), c.pick(CI_RATES), Decimal(c.pick([5, 10, 15])), c.pick(PEOPLE)
    l0 = c.raw_line("সুদসহ শতকরা হার", f"{c.num(100)} + {c.num(rate)}", 100 + rate)
    year1, l1 = _grow(c, "প্রথম বছর শেষে", principal, 100 + rate)
    year2, l2 = _grow(c, "দ্বিতীয় বছর শেষে", year1, 100 + rate)
    interest, l3 = subtract(c, "মোট সুদ", year2, principal)
    tax, l4 = percent_of(c, "কর", interest, tax_rate)
    final, l5 = subtract(c, "হাতে পাওয়া টাকা", year2, tax)
    p, r, x, two = c.money(principal), c.num(rate), c.num(tax_rate), c.num(2)
    return Problem(
        [
            f"{person.base} বার্ষিক {r}% চক্রবৃদ্ধি সুদে (বছরে একবার) {p} টাকা {two} বছরের জন্য রাখলেন। মেয়াদ শেষে ব্যাংক শুধু সুদের ওপর {x}% কর কেটে রাখে। তিনি সুদ-আসল মিলিয়ে হাতে কত টাকা পাবেন?",
            f"{p} টাকা {two} বছর জমা থাকল, সুদ বছরে {r}%, বার্ষিক চক্রবৃদ্ধি। মেয়াদ শেষে মোট সুদের {x}% একবারে উৎসে কর হিসেবে কাটা হলে সব মিলিয়ে কত টাকা পাওয়া যাবে?",
            f"একটি স্থায়ী আমানতে {p} টাকা, মেয়াদ {two} বছর, বছরে একবার {r}% হারে চক্রবৃদ্ধি সুদ। মেয়াদ শেষে একবার মোট সুদের ওপর {x}% কর কাটা হয়, আসলের ওপর নয়। কর কাটার পর গ্রাহক মোট কত টাকা তুলতে পারবেন?",
        ],
        [l0, l1, l2, l3, l4, l5],
        final,
    )


@template("compound_interest", FRESH_2, "hard", version=V)
def ci_price_outgrows_savings(c: Ctx) -> Problem:
    item, person = c.pick(LARGE_ITEMS[:3]), c.pick(PEOPLE)
    price = c.amount(item.low, item.high, step=1000)
    saved = c.amount(int(price) // 2, int(price), step=1000)
    up, rate = Decimal(c.pick([4, 5, 6, 8, 10])), c.pick(CI_RATES)
    c.require(up != rate)
    p0 = c.raw_line("দামের শতকরা হার", f"{c.num(100)} + {c.num(up)}", 100 + up)
    p1, l1 = _grow(c, "এক বছর পর দাম", price, 100 + up)
    p2, l2 = _grow(c, "দুই বছর পর দাম", p1, 100 + up)
    s0 = c.raw_line("জমার শতকরা হার", f"{c.num(100)} + {c.num(rate)}", 100 + rate)
    s1, l3 = _grow(c, "এক বছর পর জমা", saved, 100 + rate)
    s2, l4 = _grow(c, "দুই বছর পর জমা", s1, 100 + rate)
    gap, l5 = subtract(c, "আরও দরকার", p2, s2)
    p, s, u, r, two = c.money(price), c.money(saved), c.num(up), c.num(rate), c.num(2)
    return Problem(
        [
            f"একটি {item.genitive} দাম এখন {p} টাকা, প্রতি বছর আগের বছরের দামের ওপর {u}% করে বাড়ে। {person.base} {s} টাকা বার্ষিক {r}% চক্রবৃদ্ধি সুদে (বছরে একবার) রাখলেন। {two} বছর পর {item.base}টি কিনতে তাঁর আরও কত টাকা লাগবে?",
            f"{person.genitive} ব্যাংকে {s} টাকা আছে, সুদ বছরে {r}%, বার্ষিক চক্রবৃদ্ধি। তিনি যে {item.base} কিনতে চান তার বর্তমান দাম {p} টাকা এবং দাম প্রতি বছর আগের বছরের তুলনায় {u}% বাড়ে। {two} বছর পর জমা টাকা দামের চেয়ে কত টাকা কম হবে?",
            f"{item.genitive} বর্তমান দাম {p} টাকা ও বার্ষিক মূল্যবৃদ্ধি {u}% (আগের বছরের দামের ওপর)। হাতে থাকা {s} টাকা বছরে একবার {r}% হারে চক্রবৃদ্ধি সুদে রাখা হলো। {two} বছর শেষে কেনার জন্য কত টাকা ঘাটতি থাকবে?",
        ],
        [p0, l1, l2, s0, l3, l4, l5],
        gap,
    )


# --- Currency ------------------------------------------------------------------------


@template("currency", FRESH_2, "medium", version=V)
def cur_return_leftover(c: Ctx) -> Problem:
    cur, person = c.pick(currency.CURRENCIES), c.pick(PEOPLE)
    amount = c.amount(500, 9000, step=50)
    left = Decimal(c.rng.randint(1, int(amount) // 100) * 50)
    sell = currency._rate(c, cur)
    buy = sell - Decimal(c.rng.randint(2, 30) * 5) / 100
    paid, l1 = times(c, "কেনার খরচ", amount, sell)
    back, l2 = times(c, "ফেরত পাওয়া টাকা", left, buy)
    net, l3 = subtract(c, "নিট খরচ", paid, back)
    f, x, s, b = c.money(amount), c.money(left), c.num(sell), c.num(buy)
    return Problem(
        [
            f"{person.base} বিদেশ সফরের আগে প্রতি {cur.name} {s} টাকা দরে {f} {cur.name} কিনলেন। ফিরে এসে বেঁচে যাওয়া {x} {cur.name} প্রতি {cur.name} {b} টাকা দরে বিক্রি করলেন। সব মিলিয়ে তাঁর কত টাকা খরচ হলো?",
            f"একজন যাত্রী {f} {cur.name} কিনলেন, দর {s} টাকা। এর মধ্যে {x} {cur.name} খরচ না হওয়ায় {b} টাকা দরে ফেরত দিলেন। তাঁর নিট খরচ কত টাকা?",
            f"{s} টাকা হারে {f} {cur.name} কেনা হলো এবং পরে {b} টাকা হারে {x} {cur.name} বেচে দেওয়া হলো। কেনার খরচ থেকে বিক্রির টাকা বাদ দিলে কত টাকা থাকে?",
        ],
        [l1, l2, l3],
        net,
    )


@template("currency", FRESH_2, "medium", version=V)
def cur_subscription_with_charge(c: Ctx) -> Problem:
    cur, person = c.pick([x for x in currency.CURRENCIES if x.low >= 10000]), c.pick(PEOPLE)
    fee, months, charge = Decimal(c.pick([10, 15, 20, 25, 40, 60, 99, 120, 200])), c.pick([3, 6, 12]), Decimal(c.pick([2, 3, 5]))
    setup = c.amount(1000, 9000, step=500)  # paid once, in taka
    rate = currency._rate(c, cur)
    units = fee * months
    l1 = c.line("মোট বিদেশি মুদ্রা", f"{c.calc(fee)} × {c.num(months)}", units, cur.name)
    taka, l2 = times(c, "টাকায়", units, rate)
    extra, l3 = percent_of(c, "ব্যাংকের চার্জ", taka, charge)
    total, l4 = add(c, "মোট খরচ", taka, extra, setup)
    f, n, r, x, k = c.money(fee), c.num(months), c.num(rate), c.num(charge), c.money(setup)
    return Problem(
        [
            f"{person.base} একটি বিদেশি সফটওয়্যারের জন্য মাসে {f} {cur.name} করে {n} মাসের ফি দেবেন। প্রতি {cur.name} {r} টাকা, আর ব্যাংক টাকার অঙ্কের ওপর {x}% চার্জ নেয়। দেশে চালু করার খরচ আরও {k} টাকা। সব মিলিয়ে কত টাকা লাগবে?",
            f"একটি অফিস {n} মাস ধরে প্রতি মাসে {f} {cur.name} দিয়ে একটি অনলাইন সেবা নেবে। বিনিময় হার প্রতি {cur.name} {r} টাকা, সেবার মোট টাকার ওপর ব্যাংক চার্জ {x}%। এর সঙ্গে এককালীন {k} টাকা স্থাপন খরচ আছে। মোট খরচ কত টাকা?",
            f"অনলাইন সেবার মাসিক ফি {f} {cur.name}, মেয়াদ {n} মাস, দর প্রতি {cur.name} {r} টাকা। ফির টাকার ওপর {x}% ব্যাংক চার্জ এবং আলাদা {k} টাকা প্রশিক্ষণ খরচ যোগ হবে। মোট কত টাকা দিতে হবে?",
        ],
        [l1, l2, l3, l4],
        total,
    )


# --- DPS -------------------------------------------------------------------------------


@template("dps", FRESH_2, "hard", version=V)
def dps_then_fixed_deposit(c: Ctx) -> Problem:
    deposit, rate, months, person = c.amount(500, 50000, step=500), c.pick(dps.RATES), c.pick(dps.TERMS), c.pick(PEOPLE)
    later = Decimal(c.pick([5, 8, 10]))
    exact, pw, lines = _maturity(c, deposit, rate, months)
    interest, l1 = _stable_percent(c, "পরের এক বছরের সুদ", round_money(exact), exact, later)
    d, r, n, x = c.money(deposit), c.num(rate), c.num(months), c.num(later)
    note = _dps_note(c, f"({c.num(1)} + i)^{n} = {c.num(pw)}")
    return Problem(
        [
            f"{person.base} প্রতি মাসের শুরুতে {d} টাকা করে {n} মাস ডিপিএস চালালেন, সুদ বছরে {r}%, মাসিক চক্রবৃদ্ধি। মেয়াদ শেষে পাওয়া পুরো টাকা তিনি বার্ষিক {x}% সরল সুদে এক বছরের জন্য জমা রাখলেন। শুধু এই এক বছরে কত টাকা সুদ পাবেন? {note}",
            f"মাসিক {d} টাকার একটি ডিপিএসের মেয়াদ {n} মাস, বার্ষিক সুদ {r}% (মাসিক চক্রবৃদ্ধি, মাসের শুরুতে জমা)। মেয়াদপূর্তির সব টাকা {x}% বার্ষিক সরল সুদের আমানতে এক বছর রাখলে ওই আমানত থেকে সুদ কত টাকা আসবে? {note}",
            f"প্রতি মাসের শুরুতে {d} টাকা করে {n} মাস জমা দেওয়ার পর একটি ডিপিএসের মেয়াদ পূর্ণ হলো; সুদ ছিল বছরে {r}%, মাসিক চক্রবৃদ্ধি। পাওয়া টাকা পুরোটা এক বছরের জন্য {x}% সরল সুদে খাটানো হলো। সেই বছরের সুদ কত টাকা? {note}",
        ],
        [*lines, l1],
        interest,
    )


@template("dps", FRESH_2, "hard", version=V)
def dps_bigger_deposit(c: Ctx) -> Problem:
    small, rate, months, person = c.amount(500, 25000, step=500), c.pick(dps.RATES), c.pick(dps.TERMS), c.pick(PEOPLE)
    big = small + c.amount(500, 20000, step=500)
    more, l0 = subtract(c, "বাড়তি মাসিক জমা", big, small)
    exact, pw, lines = _maturity(c, more, rate, months)
    whole = [round_money(round_money(x * (pw - 1)) * (1 + rate / 1200) / (rate / 1200)) for x in (small, big)]
    c.require(whole[1] - whole[0] == round_money(exact))  # working both out in full gives the same answer
    a, b, r, n = c.money(small), c.money(big), c.num(rate), c.num(months)
    note = _dps_note(c, f"({c.num(1)} + i)^{n} = {c.num(pw)}")
    return Problem(
        [
            f"{person.base} মাসে {a} টাকা জমার একটি ডিপিএস খুলতে চেয়েছিলেন, পরে মাসে {b} টাকা জমার ডিপিএস খুললেন। জমা দিতে হয় মাসের শুরুতে, মেয়াদ {n} মাস, সুদ বছরে {r}%, মাসিক চক্রবৃদ্ধি। এতে মেয়াদ শেষে কত টাকা বেশি পাবেন? {note}",
            f"একই ব্যাংকে {n} মাসের দুটি ডিপিএস, সুদ বছরে {r}% (মাসিক চক্রবৃদ্ধি, মাসের শুরুতে জমা)। একটির মাসিক জমা {b} টাকা, অন্যটির {a} টাকা। মেয়াদ শেষে দুটির টাকার পার্থক্য কত? {note}",
            f"বছরে {r}% সুদে (মাসিক চক্রবৃদ্ধি) {n} মাসের ডিপিএসে মাসের শুরুতে {a} টাকার বদলে {b} টাকা করে জমা দিলে মেয়াদপূর্তিতে কত টাকা বাড়তি পাওয়া যাবে? {note}",
        ],
        [l0, *lines],
        round_money(exact),
    )


# --- EMI -------------------------------------------------------------------------------


@template("emi", FRESH_2, "hard", version=V)
def emi_left_to_pay(c: Ctx) -> Problem:
    (principal, x), person = emi._draw(c), c.pick(PEOPLE)
    done = c.rng.randint(3, x.months - 3)
    left = x.months - done
    l1 = c.line("বাকি কিস্তি", f"{c.num(x.months)} − {c.num(done)}", Decimal(left), "টি")
    total, l2 = times(c, "বাকি কিস্তির মোট টাকা", x.emi, left)
    c.require(total == round_money(x.exact * left))  # the same answer whether the EMI is rounded first or not
    p, r, n, k, note = c.money(principal), c.num(x.rate), c.num(x.months), c.num(done), emi._note(c, x)
    return Problem(
        [
            f"{person.base} {p} টাকা ঋণ নিয়েছেন, সুদ বছরে {r}% (ক্রমহ্রাসমান স্থিতি), {n}টি সমান মাসিক কিস্তিতে শোধ করতে হবে। এ পর্যন্ত {k}টি কিস্তি দিয়েছেন। বাকি কিস্তিগুলোতে তাঁকে মোট কত টাকা দিতে হবে? {note}",
            f"{p} টাকার ঋণের মেয়াদ {n} মাস, বার্ষিক সুদ {r}% (ক্রমহ্রাসমান)। {k}টি মাসিক কিস্তি দেওয়া হয়ে গেছে। অবশিষ্ট সব কিস্তি মিলিয়ে কত টাকা দিতে হবে? {note}",
            f"একটি ঋণের পরিমাণ {p} টাকা, সুদ বছরে {r}% (ক্রমহ্রাসমান স্থিতি) ও মোট কিস্তি {n}টি। {k}টি কিস্তি শোধের পর বাকি কিস্তিগুলোর যোগফল কত টাকা? {note}",
        ],
        [*x.lines, l1, l2],
        total,
    )


@template("emi", FRESH_2, "hard", version=V)
def emi_shared_payment(c: Ctx) -> Problem:
    (principal, x), share = emi._draw(c), Decimal(c.pick([20, 25, 30, 40, 60]))
    first, second = c.rng.sample(PEOPLE, 2)
    rest = c.raw_line("দ্বিতীয় জনের শতকরা ভাগ", f"{c.num(100)} − {c.num(share)}", 100 - share)
    part, l1 = _stable_percent(c, "দ্বিতীয় জনের টাকা", x.emi, x.exact, 100 - share)
    p, r, n, s, note = c.money(principal), c.num(x.rate), c.num(x.months), c.num(share), emi._note(c, x)
    return Problem(
        [
            f"{first.base} ও {second.base} মিলে {p} টাকা ঋণ নিলেন, সুদ বছরে {r}% (ক্রমহ্রাসমান স্থিতি), মেয়াদ {n} মাস। প্রতি মাসিক কিস্তির {s}% দেন {first.base}, বাকিটা {second.base}। {second.base} প্রতি মাসে কত টাকা দেন? {note}",
            f"দুই অংশীদার {n} মাসের জন্য {p} টাকা ঋণ নিয়েছেন, বার্ষিক সুদ {r}% (ক্রমহ্রাসমান)। প্রথম জন মাসিক কিস্তির {s}% বহন করেন। দ্বিতীয় জনকে মাসে কত টাকা দিতে হয়? {note}",
            f"{p} টাকা ঋণের মাসিক কিস্তি দুজনে ভাগ করে দেন; সুদ বছরে {r}% (ক্রমহ্রাসমান স্থিতি), কিস্তি {n}টি। একজন কিস্তির {s}% দিলে অন্যজনের ভাগে মাসে কত টাকা পড়ে? {note}",
        ],
        [*x.lines, rest, l1],
        part,
    )


# --- Multi-step -----------------------------------------------------------------------


@template("multi_step", FRESH_2, "medium", version=V)
def ms_sales_commission(c: Ctx) -> Problem:
    salary, target, person = c.amount(10000, 40000), c.amount(100000, 1500000, step=1000), c.pick(PEOPLE)
    sold = target + c.amount(20000, 800000, step=1000)
    rate = Decimal(c.pick(["1", "1.5", "2", "2.5", "3", "4", "5"]))
    over, l1 = subtract(c, "লক্ষ্যের বেশি বিক্রি", sold, target)
    bonus, l2 = percent_of(c, "কমিশন", over, rate)
    total, l3 = add(c, "মোট আয়", salary, bonus)
    b, t, s, r = c.money(salary), c.money(target), c.money(sold), c.num(rate)
    return Problem(
        [
            f"একজন বিক্রয়কর্মী মাসে {b} টাকা বেতন পান। মাসে {t} টাকার বেশি বিক্রি করলে বাড়তি বিক্রির ওপর {r}% কমিশন পান। এ মাসে তিনি {s} টাকার পণ্য বিক্রি করেছেন। তাঁর মোট আয় কত টাকা?",
            f"{person.genitive} মাসিক বেতন {b} টাকা এবং বিক্রির লক্ষ্য {t} টাকা। লক্ষ্যের অতিরিক্ত বিক্রির {r}% তিনি কমিশন হিসেবে পান। কোনো মাসে বিক্রি {s} টাকা হলে বেতন ও কমিশন মিলিয়ে কত টাকা পাবেন?",
            f"একটি শোরুমের কর্মীর নির্দিষ্ট বেতন {b} টাকা। প্রথম {t} টাকার বিক্রিতে কমিশন নেই, এরপরের বিক্রিতে {r}% কমিশন। মাসে {s} টাকার বিক্রি হলে তিনি মোট কত টাকা পাবেন?",
        ],
        [l1, l2, l3],
        total,
    )


@template("multi_step", FRESH_2, "medium", version=V)
def ms_rent_with_advance(c: Ctx) -> Problem:
    rent, person, months = c.amount(8000, 80000, step=500), c.pick(PEOPLE), c.pick([6, 12, 18, 24])
    advance = c.amount(50000, 500000, step=1000)
    cut = Decimal(c.rng.randint(2, max(2, int(rent) // 1500)) * 500)
    c.require(cut * 2 <= rent and cut * months <= advance)
    monthly, l1 = subtract(c, "প্রতি মাসে দিতে হয়", rent, cut)
    paid, l2 = times(c, "মাসিক ভাড়া বাবদ মোট", monthly, months)
    total, l3 = add(c, "মোট দেওয়া টাকা", advance, paid)
    h, a, x, n = c.money(rent), c.money(advance), c.money(cut), c.num(months)
    return Problem(
        [
            f"{person.base} {a} টাকা অগ্রিম দিয়ে একটি দোকান ভাড়া নিলেন। মাসিক ভাড়া {h} টাকা, তবে অগ্রিম থেকে প্রতি মাসে {x} টাকা সমন্বয় হয় বলে তিনি ওই পরিমাণ কম দেন। অগ্রিমসহ প্রথম {n} মাসে তিনি মোট কত টাকা দেবেন?",
            f"একটি অফিসের ভাড়া মাসে {h} টাকা এবং শুরুতে অগ্রিম {a} টাকা দিতে হয়। প্রতি মাসের ভাড়া থেকে অগ্রিমের {x} টাকা কেটে বাকিটা দেওয়া হয়। অগ্রিম ও {n} মাসের ভাড়া মিলিয়ে মোট কত টাকা দেওয়া হলো?",
            f"দোকান ভাড়ার চুক্তিতে অগ্রিম {a} টাকা, মাসিক ভাড়া {h} টাকা, আর অগ্রিম থেকে মাসে {x} টাকা করে ভাড়ায় সমন্বয় হবে। চুক্তির প্রথম {n} মাসে ভাড়াটিয়ার পকেট থেকে অগ্রিমসহ মোট কত টাকা যাবে?",
        ],
        [l1, l2, l3],
        total,
    )
