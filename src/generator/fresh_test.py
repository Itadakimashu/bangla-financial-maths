"""A fresh test set (dataset version 4): templates written after version 3 was trained.

The first test set was looked at while version 2 and 3 training data were designed,
so its score is no longer independent. None of these templates was seen while any
training data was made, and none asks for the same unknown from the same facts as
an existing train, val or test template. Two templates per family.
"""

from decimal import Decimal

from src.generator import currency, dps, emi, vat
from src.generator.core import FRESH, Ctx, Problem, template
from src.generator.dps import power
from src.generator.steps import add, as_percent, before_percent, percent_of, subtract, times
from src.generator.vocab import LARGE_ITEMS, MID_ITEMS, PEOPLE, SMALL_ITEMS
from src.numerals import round_money

V = 4


def _exact(c: Ctx, value: Decimal) -> Decimal:
    c.require(value == round_money(value))
    return value


def _over_years(c: Ctx, label: str, principal: Decimal, rate: Decimal, years: int):
    """Simple interest for whole years."""
    value = _exact(c, principal * rate * years / 100)
    return value, c.line(label, f"{c.calc(principal)} × {c.num(rate)} × {c.num(years)} ÷ {c.num(100)}", value)


def _grow(c: Ctx, label: str, value: Decimal, factor: Decimal):
    """value × factor ÷ 100, required exact."""
    result = _exact(c, value * factor / 100)
    return result, c.line(label, f"{c.calc(value)} × {c.num(factor)} ÷ {c.num(100)}", result)


# --- VAT ---------------------------------------------------------------------


@template("vat", FRESH, "medium", version=V)
def vat_service_charge_bill(c: Ctx) -> Problem:
    food, service, rate = c.amount(800, 40000), Decimal(c.pick([5, 10])), c.pick(vat.RATES)
    charge, l1 = percent_of(c, "সার্ভিস চার্জ", food, service)
    subtotal, l2 = add(c, "সার্ভিস চার্জসহ বিল", food, charge)
    tax, l3 = percent_of(c, "ভ্যাট", subtotal, rate)
    total, l4 = add(c, "মোট বিল", subtotal, tax)
    f, s, r = c.money(food), c.num(service), c.num(rate)
    return Problem(
        [
            f"একটি রেস্তোরাঁয় খাবারের দাম {f} টাকা। এর ওপর {s}% সার্ভিস চার্জ যোগ হয়, তারপর সার্ভিস চার্জসহ টাকার ওপর {r}% ভ্যাট বসে। মোট কত টাকা দিতে হবে?",
            f"{c.pick(PEOPLE).base} বন্ধুদের নিয়ে খেতে গেলেন। খাবারের বিল {f} টাকা, সার্ভিস চার্জ {s}%, আর খাবার ও সার্ভিস চার্জ মিলিয়ে যা হয় তার ওপর ভ্যাট {r}%। তাঁকে মোট কত টাকা পরিশোধ করতে হবে?",
            f"একটি হোটেলের বিলে খাবার {f} টাকা। প্রথমে {s}% সার্ভিস চার্জ ধরা হয় এবং পরে সার্ভিস চার্জসহ পুরো টাকায় {r}% ভ্যাট যোগ হয়। চূড়ান্ত বিল কত টাকা?",
        ],
        [l1, l2, l3, l4],
        total,
    )


BILLS = [
    ("ইন্টারনেট বিল", 500, 5000),
    ("মোবাইল বিল", 300, 3000),
    ("দোকানের বিদ্যুৎ বিল", 5000, 80000),
    ("অফিসের ভাড়া", 20000, 300000),
]


@template("vat", FRESH, "easy", version=V)
def vat_yearly_on_bill(c: Ctx) -> Problem:
    (name, low, high), rate, person = c.pick(BILLS), c.pick(vat.RATES), c.pick(PEOPLE)
    bill, months = c.amount(low, high), c.pick([6, 12, 18, 24])
    tax, l1 = percent_of(c, "প্রতি মাসের ভ্যাট", bill, rate)
    total, l2 = times(c, "মোট ভ্যাট", tax, months)
    b, r, n = c.money(bill), c.num(rate), c.num(months)
    return Problem(
        [
            f"{person.genitive} {name} মাসে ভ্যাট ছাড়া {b} টাকা, আর এর ওপর {r}% ভ্যাট দিতে হয়। {n} মাসে তিনি শুধু ভ্যাট বাবদ কত টাকা দেবেন?",
            f"প্রতি মাসে {name} {b} টাকা, সঙ্গে {r}% ভ্যাট যোগ হয়। {n} মাসে মোট কত টাকা ভ্যাট দেওয়া হবে?",
            f"ভ্যাট বাদে {name} মাসে {b} টাকা এবং ভ্যাটের হার {r}%। একটানা {n} মাসের বিলে ভ্যাটের মোট পরিমাণ কত টাকা?",
        ],
        [l1, l2],
        total,
    )


# --- Discount ----------------------------------------------------------------


@template("discount", FRESH, "medium", version=V)
def discount_second_item(c: Ctx) -> Problem:
    item, rate, person = c.pick(SMALL_ITEMS + MID_ITEMS[:3]), Decimal(c.pick([20, 25, 40, 50])), c.pick(PEOPLE)
    price = c.amount(item.low, item.high)
    cut, l1 = percent_of(c, "দ্বিতীয়টির ছাড়", price, rate)
    second, l2 = subtract(c, "দ্বিতীয়টির দাম", price, cut)
    total, l3 = add(c, "দুটির মোট দাম", price, second)
    p, r = c.money(price), c.num(rate)
    return Problem(
        [
            f"একটি দোকানে অফার চলছে: একটি {item.base} পুরো দামে কিনলে দ্বিতীয়টিতে {r}% ছাড়। প্রতিটির দাম {p} টাকা হলে দুটি কিনতে কত টাকা লাগবে?",
            f"{person.base} একই রকম দুটি {item.base} কিনলেন, প্রতিটির দাম {p} টাকা। অফার অনুযায়ী দ্বিতীয়টিতে {r}% ছাড় পেলেন। তিনি মোট কত টাকা দিলেন?",
            f"প্রতিটি {item.genitive} দাম {p} টাকা। প্রথমটিতে কোনো ছাড় নেই, কিন্তু দ্বিতীয়টিতে {r}% ছাড় দেওয়া হয়। দুটি {item.genitive} জন্য মোট খরচ কত টাকা?",
        ],
        [l1, l2, l3],
        total,
    )


@template("discount", FRESH, "medium", version=V)
def discount_capped(c: Ctx) -> Problem:
    item, rate, person = c.pick(MID_ITEMS + LARGE_ITEMS[:1]), Decimal(c.pick([10, 15, 20, 25])), c.pick(PEOPLE)
    price = c.amount(item.low, item.high)
    cut, l1 = percent_of(c, "হিসাবমতো ছাড়", price, rate)
    # The cap is near the discount: about half the time it applies, half the time it does not.
    cap = (cut * c.pick([Decimal("0.5"), Decimal("0.7"), Decimal("1.3"), Decimal("1.6")]) / 100).quantize(Decimal(1)) * 100
    c.require(cap >= 100 and cap != cut)
    used = min(cut, cap)
    paid, l2 = subtract(c, "পরিশোধ", price, used)
    p, r, m = c.money(price), c.num(rate), c.money(cap)
    return Problem(
        [
            f"কার্ডে কেনাকাটায় {r}% ছাড়, তবে সর্বোচ্চ {m} টাকা। {person.base} কার্ড দিয়ে {p} টাকার একটি {item.base} কিনলে তাঁকে কত টাকা দিতে হবে?",
            f"একটি অনলাইন শপে {p} টাকা দামের {item.base} কিনলে {r}% ছাড় পাওয়া যায়, কিন্তু ছাড়ের পরিমাণ {m} টাকার বেশি হবে না। ক্রেতাকে কত টাকা পরিশোধ করতে হবে?",
            f"একটি {item.genitive} দাম {p} টাকা। মোবাইল ব্যাংকিংয়ে দাম দিলে {r}% ছাড়, তবে ছাড়ের সর্বোচ্চ সীমা {m} টাকা। কত টাকা দিতে হবে?",
        ],
        [l1, l2],
        paid,
    )


# --- Profit and loss -----------------------------------------------------------

GOODS = [("চাল", "চালের", 50, 90), ("পেঁয়াজ", "পেঁয়াজের", 40, 120), ("আলু", "আলুর", 25, 60), ("ডাল", "ডালের", 90, 160)]


@template("profit_loss", FRESH, "medium", version=V)
def profit_two_sale_prices(c: Ctx) -> Problem:
    (good, _, low, high), person = c.pick(GOODS), c.pick(PEOPLE)
    weight = c.rng.randint(10, 200) * 10
    cost_rate = Decimal(c.rng.randint(low, high))
    cost = cost_rate * weight
    first = c.rng.randint(2, weight // 10 - 2) * 10 if weight >= 40 else weight // 2
    rest = weight - first
    a, b = cost_rate + c.rng.randint(4, 20), cost_rate + c.rng.randint(-6, 6)
    c.require(rest > 0 and b > 0 and a != b)
    s1, l1 = times(c, "প্রথম অংশের বিক্রয়", Decimal(a), first)
    left = c.line(f"বাকি {good}", f"{c.num(weight)} − {c.num(first)}", Decimal(rest), "কেজি")
    s2, l2 = times(c, "বাকি অংশের বিক্রয়", Decimal(b), rest)
    sale, l3 = add(c, "মোট বিক্রয়", s1, s2)
    profit, l4 = subtract(c, "লাভ", sale, cost)
    k, w, f, pa, pb = c.money(cost), c.num(weight), c.num(first), c.money(a), c.money(b)
    return Problem(
        [
            f"{person.base} {k} টাকায় {w} কেজি {good} কিনলেন। তিনি {f} কেজি কেজিপ্রতি {pa} টাকায় এবং বাকিটা কেজিপ্রতি {pb} টাকায় বিক্রি করলেন। তাঁর কত টাকা লাভ হলো?",
            f"একজন পাইকার {w} কেজি {good} মোট {k} টাকায় কেনেন। প্রথমে {f} কেজি {pa} টাকা কেজি দরে বিক্রি হয়, পরে বাকি {good} {pb} টাকা কেজি দরে। মোট লাভ কত টাকা?",
            f"একটি দোকানে {k} টাকা দিয়ে {w} কেজি {good} আনা হলো। এর {f} কেজি বিক্রি হলো প্রতি কেজি {pa} টাকায়, অবশিষ্ট সব প্রতি কেজি {pb} টাকায়। দোকানের লাভ কত টাকা?",
        ],
        [l1, left, l2, l3, l4],
        profit,
    )


@template("profit_loss", FRESH, "hard", version=V)
def profit_loss_same_sale(c: Ctx) -> Problem:
    first, second = c.rng.sample(MID_ITEMS + LARGE_ITEMS[:1], 2)
    rate, person = Decimal(c.pick([10, 20, 25])), c.pick(PEOPLE)
    low, high = max(first.low, second.low), min(first.high, second.high)
    c.require(low < high)
    sale = c.amount(low, high)
    up = c.raw_line("লাভে শতকরা হার", f"{c.num(100)} + {c.num(rate)}", 100 + rate)
    cost1, l1 = before_percent(c, f"{first.genitive} ক্রয়মূল্য", sale, 100 + rate)
    down = c.raw_line("ক্ষতিতে শতকরা হার", f"{c.num(100)} − {c.num(rate)}", 100 - rate)
    cost2, l2 = before_percent(c, f"{second.genitive} ক্রয়মূল্য", sale, 100 - rate)
    cost, l3 = add(c, "মোট ক্রয়মূল্য", cost1, cost2)
    sold, l4 = times(c, "মোট বিক্রয়মূল্য", sale, 2)
    loss, l5 = subtract(c, "ক্ষতি", cost, sold)
    s, r = c.money(sale), c.num(rate)
    return Problem(
        [
            f"{person.base} একটি {first.base} ও একটি {second.base} প্রত্যেকটি {s} টাকায় বিক্রি করলেন। {first.base}টিতে ক্রয়মূল্যের ওপর {r}% লাভ এবং {second.base}টিতে ক্রয়মূল্যের ওপর {r}% ক্ষতি হলো। দুটি মিলিয়ে তাঁর কত টাকা ক্ষতি হলো?",
            f"একটি {first.base} ও একটি {second.base}, দুটিরই বিক্রয়মূল্য {s} টাকা। প্রথমটিতে {r}% লাভ ও দ্বিতীয়টিতে {r}% ক্ষতি হয়েছে (দুটিই ক্রয়মূল্যের ওপর)। সব মিলিয়ে ক্ষতির পরিমাণ কত টাকা?",
            f"একজন বিক্রেতা {s} টাকা করে একটি {first.base} ও একটি {second.base} বেচলেন। ক্রয়মূল্যের তুলনায় {first.base}টিতে {r}% লাভ, কিন্তু {second.base}টিতে {r}% লোকসান। মোট লোকসান কত টাকা?",
        ],
        [up, l1, down, l2, l3, l4, l5],
        loss,
    )


# --- Percentage change ----------------------------------------------------------


@template("percent_change", FRESH, "hard", version=V)
def pc_cut_to_keep_spending(c: Ctx) -> Problem:
    good, of, _, _ = c.pick(GOODS)
    rate, spend, person = Decimal(c.pick(["5", "8", "10", "12.5", "20", "25"])), c.amount(1000, 30000), c.pick(PEOPLE)
    factor = c.raw_line("নতুন দামের শতকরা হার", f"{c.num(100)} + {c.num(rate)}", 100 + rate)
    cut, line = as_percent(c, "ব্যবহার কমাতে হবে", rate, 100 + rate)
    r, s = c.num(rate), c.money(spend)
    return Problem(
        [
            f"{of} দাম {r}% বেড়েছে। {person.genitive} পরিবার আগের মতোই মাসে {s} টাকার {good} কিনতে চায়। {of} ব্যবহার শতকরা কত কমাতে হবে?",
            f"একটি পরিবার প্রতি মাসে {good} কিনতে {s} টাকা খরচ করে। দাম {r}% বাড়ার পরও খরচ একই রাখতে চাইলে {good} কেনার পরিমাণ শতকরা কত কমাতে হবে?",
            f"{of} কেজিপ্রতি দাম {r}% বাড়ল, কিন্তু একটি হোটেলের মাসিক বাজেট {s} টাকাই থাকল। আগের তুলনায় শতকরা কত কম {good} কেনা যাবে?",
        ],
        [factor, line],
        cut,
        "%",
    )


@template("percent_change", FRESH, "medium", version=V)
def pc_raise_then_fund(c: Ctx) -> Problem:
    salary, person = c.amount(15000, 250000), c.pick(PEOPLE)
    rate, fund_rate = Decimal(c.pick([5, 8, 10, 12, 15, 20])), Decimal(c.pick([5, 8, 10]))
    rise, l1 = percent_of(c, "বৃদ্ধি", salary, rate)
    new, l2 = add(c, "নতুন বেতন", salary, rise)
    fund, l3 = percent_of(c, "ভবিষ্য তহবিলে কাটা", new, fund_rate)
    home, l4 = subtract(c, "হাতে পাওয়া বেতন", new, fund)
    s, r, f = c.money(salary), c.num(rate), c.num(fund_rate)
    return Problem(
        [
            f"{person.genitive} মাসিক বেতন {s} টাকা। বেতন {r}% বাড়ার পর নতুন বেতনের {f}% ভবিষ্য তহবিলে কাটা হয়। এখন তিনি মাসে হাতে কত টাকা পাবেন?",
            f"একজন কর্মীর বেতন {s} টাকা থেকে {r}% বাড়ানো হলো। বাড়ানো বেতন থেকে প্রতি মাসে {f}% প্রভিডেন্ট ফান্ডে যায়। মাসে তাঁর হাতে কত টাকা আসবে?",
            f"{s} টাকা বেতনে {r}% বৃদ্ধির পর মোট বেতনের {f}% কেটে রাখা হয়। কাটার পর মাসিক বেতন কত টাকা?",
        ],
        [l1, l2, l3, l4],
        home,
    )


# --- Simple interest --------------------------------------------------------------


@template("simple_interest", FRESH, "medium", version=V)
def si_partial_withdrawal(c: Ctx) -> Problem:
    principal, person = c.amount(20000, 5000000, step=1000), c.pick(PEOPLE)
    rate, first, second = Decimal(c.pick(["5", "6", "7.5", "8", "9", "10"])), c.rng.randint(1, 3), c.rng.randint(1, 3)
    taken = c.amount(int(principal) // 5, int(principal) * 3 // 5, step=1000)
    i1, l1 = _over_years(c, f"প্রথম {c.num(first)} বছরের সুদ", principal, rate, first)
    left, l2 = subtract(c, "তোলার পর আসল", principal, taken)
    i2, l3 = _over_years(c, f"পরের {c.num(second)} বছরের সুদ", left, rate, second)
    total, l4 = add(c, "মোট সুদ", i1, i2)
    p, r, w, a, b = c.money(principal), c.num(rate), c.money(taken), c.num(first), c.num(second)
    return Problem(
        [
            f"{person.base} বার্ষিক {r}% সরল সুদে {p} টাকা জমা রাখলেন। {a} বছর পর তিনি আসল থেকে {w} টাকা তুলে নিলেন এবং বাকি টাকা আরও {b} বছর একই হারে রাখলেন। মোট কত টাকা সুদ পেলেন?",
            f"{p} টাকা বছরে {r}% সরল সুদে রাখা হলো। {a} বছর শেষে আসলের {w} টাকা তোলা হলো, বাকিটা আরও {b} বছর থাকল। পুরো সময়ে সুদ কত টাকা হলো?",
            f"একটি আমানতে শুরুতে {p} টাকা, সরল সুদ বছরে {r}%। প্রথম {a} বছর পর আসল থেকে {w} টাকা কমানো হয়, তারপর বাকি আসল আরও {b} বছর খাটে। দুই ধাপ মিলিয়ে সুদ কত টাকা?",
        ],
        [l1, l2, l3, l4],
        total,
    )


@template("simple_interest", FRESH, "medium", version=V)
def si_borrow_and_lend(c: Ctx) -> Problem:
    principal, person = c.amount(10000, 3000000, step=1000), c.pick(PEOPLE)
    low, high = sorted(c.rng.sample([Decimal(n) for n in ("6", "7.5", "8", "9", "10", "12", "14")], 2))
    years = c.rng.randint(1, 5)
    paid, l1 = _over_years(c, "দেওয়া সুদ", principal, low, years)
    got, l2 = _over_years(c, "পাওয়া সুদ", principal, high, years)
    gain, l3 = subtract(c, "লাভ", got, paid)
    p, a, b, t = c.money(principal), c.num(low), c.num(high), c.num(years)
    return Problem(
        [
            f"{person.base} বার্ষিক {a}% সরল সুদে {p} টাকা ধার করে সেই টাকা বার্ষিক {b}% সরল সুদে আরেকজনকে ধার দিলেন। {t} বছরে তাঁর কত টাকা লাভ হবে?",
            f"একটি সমিতি ব্যাংক থেকে বছরে {a}% সরল সুদে {p} টাকা নিয়ে সদস্যদের বছরে {b}% সরল সুদে ঋণ দিল। {t} বছর পর সুদের পার্থক্য থেকে সমিতির লাভ কত টাকা?",
            f"{p} টাকা {a}% বার্ষিক সরল সুদে ঋণ নিয়ে পুরোটা {b}% বার্ষিক সরল সুদে খাটানো হলো। {t} বছর শেষে সুদ বাবদ নিট লাভ কত টাকা?",
        ],
        [l1, l2, l3],
        gain,
    )


# --- Compound interest --------------------------------------------------------------

CI_RATES = [Decimal(n) for n in ("5", "6", "8", "9", "10", "12")]


@template("compound_interest", FRESH, "hard", version=V)
def ci_withdraw_after_year(c: Ctx) -> Problem:
    principal, rate, person = c.amount(20000, 5000000, step=1000), c.pick(CI_RATES), c.pick(PEOPLE)
    factor = 100 + rate
    l0 = c.raw_line("সুদসহ শতকরা হার", f"{c.num(100)} + {c.num(rate)}", factor)
    year1, l1 = _grow(c, "প্রথম বছর শেষে", principal, factor)
    taken = c.amount(int(principal) // 5, int(principal) * 3 // 5, step=1000)
    left, l2 = subtract(c, "তোলার পর", year1, taken)
    year2, l3 = _grow(c, "দ্বিতীয় বছর শেষে", left, factor)
    p, r, w = c.money(principal), c.num(rate), c.money(taken)
    return Problem(
        [
            f"{person.base} বার্ষিক {r}% চক্রবৃদ্ধি সুদে (বছরে একবার) {p} টাকা রাখলেন। প্রথম বছর শেষে সুদ যোগ হওয়ার পর তিনি {w} টাকা তুলে নিলেন। দ্বিতীয় বছর শেষে হিসাবে কত টাকা থাকবে?",
            f"একটি হিসাবে {p} টাকা আছে, সুদ বছরে {r}%, বার্ষিক চক্রবৃদ্ধি। এক বছর পর সুদসহ টাকা থেকে {w} টাকা তোলা হলো। আরও এক বছর পর হিসাবের টাকা কত?",
            f"বছরে {r}% চক্রবৃদ্ধি সুদে {p} টাকা জমা। প্রথম বছরের শেষে {w} টাকা উত্তোলন করা হয়, বাকিটা আরও এক বছর একই হারে থাকে। দ্বিতীয় বছরের শেষে স্থিতি কত টাকা?",
        ],
        [l0, l1, l2, l3],
        year2,
    )


@template("compound_interest", FRESH, "hard", version=V)
def ci_half_yearly_vs_annual(c: Ctx) -> Problem:
    principal, rate, person = c.amount(20000, 5000000, step=1000), c.pick(CI_RATES), c.pick(PEOPLE)
    half = rate / 2
    l0 = c.raw_line("ছয় মাসের হার", f"{c.num(rate)} ÷ {c.num(2)}", half)
    l1 = c.raw_line("ছয় মাসে সুদসহ শতকরা হার", f"{c.num(100)} + {c.num(half)}", 100 + half)
    six, l2 = _grow(c, "ছয় মাস শেষে", principal, 100 + half)
    twelve, l3 = _grow(c, "ষাণ্মাসিক হিসাবে এক বছর শেষে", six, 100 + half)
    l4 = c.raw_line("বার্ষিক সুদসহ শতকরা হার", f"{c.num(100)} + {c.num(rate)}", 100 + rate)
    yearly, l5 = _grow(c, "বার্ষিক হিসাবে এক বছর শেষে", principal, 100 + rate)
    gap, l6 = subtract(c, "পার্থক্য", twelve, yearly)
    p, r = c.money(principal), c.num(rate)
    return Problem(
        [
            f"{person.base} {p} টাকা এক বছরের জন্য রাখবেন, সুদ বছরে {r}%। সুদ বছরে একবার যোগ না হয়ে প্রতি ছয় মাসে চক্রবৃদ্ধি হলে তিনি কত টাকা বেশি পাবেন?",
            f"বার্ষিক {r}% হারে {p} টাকার এক বছরের সুদ দুই ভাবে হিসাব করা যায়: বছরে একবার চক্রবৃদ্ধি, অথবা ছয় মাস পরপর চক্রবৃদ্ধি। দ্বিতীয় পদ্ধতিতে কত টাকা বেশি আসে?",
            f"দুটি ব্যাংক একই {r}% বার্ষিক সুদ দেয়। একটি সুদ বছরে একবার যোগ করে, অন্যটি প্রতি ছয় মাসে। {p} টাকা এক বছর রাখলে দ্বিতীয় ব্যাংকে কত টাকা বেশি হবে?",
        ],
        [l0, l1, l2, l3, l4, l5, l6],
        gap,
    )


# --- Currency ------------------------------------------------------------------------

ABROAD = [("ল্যাপটপ", 400, 2500), ("মোবাইল ফোন", 150, 1400), ("ক্যামেরা", 300, 2500), ("ঘড়ি", 80, 900)]


@template("currency", FRESH, "medium", version=V)
def cur_cheaper_abroad(c: Ctx) -> Problem:
    cur, person = c.pick([x for x in currency.CURRENCIES if x.low >= 10000]), c.pick(PEOPLE)
    name, low, high = c.pick(ABROAD)
    price, rate = c.amount(low, high, step=5), currency._rate(c, cur)
    in_taka = price * rate
    local = c.amount(int(in_taka * Decimal("1.05")) + 1, int(in_taka * Decimal("1.4")), step=100)
    t, l1 = times(c, "বিদেশে দাম টাকায়", price, rate)
    gap, l2 = subtract(c, "সাশ্রয়", local, t)
    f, r, k, one = c.money(price), c.num(rate), c.money(local), c.num(1)
    return Problem(
        [
            f"একটি {name} দেশে {k} টাকা, আর বিদেশে {f} {cur.name}। {one} {cur.name} = {r} টাকা হলে বিদেশ থেকে কিনলে কত টাকা কম লাগবে?",
            f"{person.base} বিদেশে একটি {name} দেখলেন, দাম {f} {cur.name}। দেশে একই {name} {k} টাকা। বিনিময় হার প্রতি {cur.name} {r} টাকা ধরলে দেশে কিনলে কত টাকা বেশি লাগে?",
            f"বিনিময় হার {one} {cur.name} = {r} টাকা। একটি {name} বিদেশে {f} {cur.name} এবং দেশের দোকানে {k} টাকা। দুই দামের পার্থক্য কত টাকা?",
        ],
        [l1, l2],
        gap,
    )


@template("currency", FRESH, "medium", version=V)
def cur_send_after_spending(c: Ctx) -> Problem:
    cur, person = c.pick([x for x in currency.CURRENCIES if x.low < 10000]), c.pick(PEOPLE)
    salary, spend, months = c.amount(1500, 9000), Decimal(c.pick([20, 25, 30, 40])), c.pick([1, 3, 6, 12])
    rate = currency._rate(c, cur)
    used, l1 = percent_of(c, "খরচ", salary, spend)
    l1 = l1.removesuffix("টাকা") + cur.name
    left = _exact(c, salary - used)
    l2 = c.line("পাঠানো অংশ", f"{c.calc(salary)} − {c.calc(used)}", left, cur.name)
    monthly, l3 = times(c, "প্রতি মাসে টাকায়", left, rate)
    lines = [l1, l2, l3]
    total = monthly
    if months > 1:
        total, l4 = times(c, "মোট টাকা", monthly, months)
        lines.append(l4)
    s, p, r, n, one = c.money(salary), c.num(spend), c.num(rate), c.num(months), c.num(1)
    span = "এক মাসে" if months == 1 else f"{n} মাসে"
    return Problem(
        [
            f"{person.genitive} ভাই বিদেশে মাসে {s} {cur.name} বেতন পান। এর {p}% সেখানে খরচ করে বাকিটা দেশে পাঠান। {one} {cur.name} = {r} টাকা হলে {span} পরিবার কত টাকা পাবে?",
            f"একজন প্রবাসী শ্রমিকের মাসিক আয় {s} {cur.name}। আয়ের {p}% নিজের খরচে রেখে অবশিষ্ট সবটা দেশে পাঠান। বিনিময় হার প্রতি {cur.name} {r} টাকা। {span} দেশে কত টাকা আসে?",
            f"মাসে {s} {cur.name} আয় থেকে {p}% খরচ বাদ দিয়ে বাকি টাকা রেমিট্যান্স হিসেবে পাঠানো হয়। হার {one} {cur.name} = {r} টাকা। {span} মোট কত টাকা পাঠানো হলো?",
        ],
        lines,
        total,
    )


# --- DPS -------------------------------------------------------------------------------


def _maturity(c: Ctx, deposit: Decimal, rate: Decimal, months: int, tag: str = ""):
    monthly = rate / 1200
    pw = power(monthly, months)
    part = deposit * (pw - 1)
    exact = part * (1 + monthly) / monthly
    one = c.num(1)
    lines = [
        c.raw_line(f"{tag}i", f"{c.num(rate)} ÷ {c.num(12)} ÷ {c.num(100)}", monthly),
        c.raw_line(f"{tag}i-এর সঙ্গে এক যোগ", f"{one} + {c.num(monthly)}", 1 + monthly),
        c.raw_line(f"{tag}ঘাতের মান থেকে এক বিয়োগ", f"{c.num(pw)} − {one}", pw - 1),
        c.line(f"{tag}জমা × বৃদ্ধি", f"{c.calc(deposit)} × {c.num(pw - 1)}", part),
        c.line(f"{tag}মেয়াদ শেষে টাকা", f"{c.calc(part)} × {c.num(1 + monthly)} ÷ {c.num(monthly)}", exact),
    ]
    return exact, pw, lines


def _dps_note(c: Ctx, powers: str) -> str:
    one = c.num(1)
    return (
        f"(সূত্র: মেয়াদ শেষে টাকা = মাসিক জমা × [({one} + i)^n − {one}] × ({one} + i) ÷ i, "
        f"যেখানে i = মাসিক সুদের হার ও n = মাসের সংখ্যা; {powers} ধরুন।)"
    )


@template("dps", FRESH, "hard", version=V)
def dps_return_percent(c: Ctx) -> Problem:
    deposit, rate, months, person = c.amount(500, 50000, step=500), c.pick(dps.RATES), c.pick(dps.TERMS), c.pick(PEOPLE)
    exact, pw, lines = _maturity(c, deposit, rate, months)
    total = round_money(exact)
    paid, l1 = times(c, "মোট জমা", deposit, months)
    gain, l2 = subtract(c, "মুনাফা", total, paid)
    percent, l3 = as_percent(c, "মোট জমার তুলনায় মুনাফা", gain, paid)
    c.require(round_money(percent) == round_money((exact - paid) * 100 / paid))
    d, r, n = c.money(deposit), c.num(rate), c.num(months)
    note = _dps_note(c, f"({c.num(1)} + i)^{n} = {c.num(pw)}")
    return Problem(
        [
            f"{person.base} প্রতি মাসের শুরুতে {d} টাকা করে {n} মাস ডিপিএসে জমা দিলেন। বার্ষিক সুদ {r}%, মাসিক চক্রবৃদ্ধি। মেয়াদ শেষে পাওয়া মুনাফা তাঁর মোট জমার শতকরা কত? {note}",
            f"মাসিক {d} টাকার একটি ডিপিএসের মেয়াদ {n} মাস, বার্ষিক সুদ {r}% (মাসিক চক্রবৃদ্ধি, মাসের শুরুতে জমা)। মোট জমার ওপর শতকরা কত হারে মুনাফা পাওয়া গেল? {note}",
            f"একটি ডিপিএসে {n} মাস ধরে মাসের শুরুতে {d} টাকা দেওয়া হলো; সুদ বছরে {r}%, মাসিক চক্রবৃদ্ধি। নিজের জমা টাকার তুলনায় মুনাফা শতকরা কত হলো? {note}",
        ],
        [*lines, l1, l2, l3],
        percent,
        "%",
    )


@template("dps", FRESH, "hard", version=V)
def dps_two_banks(c: Ctx) -> Problem:
    deposit, months, person = c.amount(500, 50000, step=500), c.pick(dps.TERMS[:4]), c.pick(PEOPLE)
    low, high = sorted(c.rng.sample(dps.RATES, 2))
    ea, pa, la = _maturity(c, deposit, high, months, "প্রথম ব্যাংকে ")
    eb, pb, lb = _maturity(c, deposit, low, months, "দ্বিতীয় ব্যাংকে ")
    gap, l1 = subtract(c, "পার্থক্য", round_money(ea), round_money(eb))
    c.require(gap == round_money(ea - eb))
    d, a, b, n, one = c.money(deposit), c.num(high), c.num(low), c.num(months), c.num(1)
    note = _dps_note(c, f"{a}% হারে ({one} + i)^{n} = {c.num(pa)} এবং {b}% হারে ({one} + i)^{n} = {c.num(pb)}")
    return Problem(
        [
            f"{person.base} প্রতি মাসের শুরুতে {d} টাকা করে {n} মাসের একটি ডিপিএস খুলবেন। প্রথম ব্যাংক বার্ষিক {a}% ও দ্বিতীয় ব্যাংক বার্ষিক {b}% সুদ দেয়, দুটিতেই মাসিক চক্রবৃদ্ধি। প্রথম ব্যাংকে মেয়াদ শেষে কত টাকা বেশি পাবেন? {note}",
            f"মাসিক {d} টাকা কিস্তির {n} মাস মেয়াদি দুটি ডিপিএস: একটিতে বছরে {a}% সুদ, অন্যটিতে {b}% (দুটিই মাসিক চক্রবৃদ্ধি, মাসের শুরুতে জমা)। মেয়াদপূর্তিতে দুটির টাকার পার্থক্য কত? {note}",
            f"দুই ব্যাংকের ডিপিএসে একই শর্ত: মাসের শুরুতে {d} টাকা, মেয়াদ {n} মাস, মাসিক চক্রবৃদ্ধি। শুধু সুদের হার আলাদা, {a}% ও {b}%। বেশি হারের ব্যাংকে কত টাকা বেশি জমবে? {note}",
        ],
        [*la, *lb, l1],
        gap,
    )


# --- EMI -------------------------------------------------------------------------------


@template("emi", FRESH, "hard", version=V)
def emi_interest_percent(c: Ctx) -> Problem:
    (principal, x), person = emi._draw(c), c.pick(PEOPLE)
    paid, l1 = times(c, "মোট পরিশোধ", x.emi, x.months)
    interest, l2 = subtract(c, "মোট সুদ", paid, principal)
    percent, l3 = as_percent(c, "ঋণের তুলনায় সুদ", interest, principal)
    c.require(round_money(percent) == round_money((x.exact * x.months - principal) * 100 / principal))
    p, r, n, note = c.money(principal), c.num(x.rate), c.num(x.months), emi._note(c, x)
    return Problem(
        [
            f"{person.base} {p} টাকা ঋণ নিয়ে {n}টি মাসিক কিস্তিতে শোধ করবেন, সুদ বছরে {r}% (ক্রমহ্রাসমান স্থিতি)। পুরো মেয়াদে দেওয়া মোট সুদ ঋণের শতকরা কত? {note}",
            f"{p} টাকার ঋণ, বার্ষিক সুদ {r}% (ক্রমহ্রাসমান), মেয়াদ {n} মাস। সব কিস্তি দেওয়ার পর সুদ বাবদ যা গেল, তা আসল ঋণের শতকরা কত অংশ? {note}",
            f"বছরে {r}% সুদে (ক্রমহ্রাসমান স্থিতি) {n} মাসে {p} টাকা ঋণ শোধ করতে হবে। মোট সুদ আসলের শতকরা কত হবে? {note}",
        ],
        [*x.lines, l1, l2, l3],
        percent,
        "%",
    )


@template("emi", FRESH, "hard", version=V)
def emi_salary_share(c: Ctx) -> Problem:
    (principal, x), person = emi._draw(c), c.pick(PEOPLE)
    salary = c.amount(int(x.emi * 2) + 1, int(x.emi * 8), step=1000)
    c.require(15000 <= salary <= 1500000)
    percent, l1 = as_percent(c, "বেতনের তুলনায় কিস্তি", x.emi, salary)
    p, r, n, s, note = c.money(principal), c.num(x.rate), c.num(x.months), c.money(salary), emi._note(c, x)
    return Problem(
        [
            f"{person.genitive} মাসিক বেতন {s} টাকা। তিনি {p} টাকা ঋণ নিলেন, সুদ বছরে {r}% (ক্রমহ্রাসমান স্থিতি), মেয়াদ {n} মাস। মাসিক কিস্তি তাঁর বেতনের শতকরা কত? {note}",
            f"{p} টাকা ঋণের মেয়াদ {n} মাস, বার্ষিক সুদ {r}% (ক্রমহ্রাসমান)। ঋণগ্রহীতার মাসিক আয় {s} টাকা হলে আয়ের শতকরা কত অংশ কিস্তিতে যাবে? {note}",
            f"মাসে {s} টাকা আয় করেন এমন একজন {n} মাসের জন্য {p} টাকা ঋণ নিলেন, বার্ষিক সুদ {r}% (ক্রমহ্রাসমান স্থিতি)। কিস্তির পরিমাণ আয়ের শতকরা কত? {note}",
        ],
        [*x.lines, l1],
        percent,
        "%",
    )


# --- Multi-step -----------------------------------------------------------------------


@template("multi_step", FRESH, "hard", version=V)
def ms_discount_vat_change(c: Ctx) -> Problem:
    item, person = c.pick(SMALL_ITEMS + MID_ITEMS[:3]), c.pick(PEOPLE)
    price, cut_rate, tax_rate = c.amount(item.low, item.high), Decimal(c.pick([10, 15, 20, 25])), c.pick(vat.RATES)
    cut, l1 = percent_of(c, "ছাড়", price, cut_rate)
    after, l2 = subtract(c, "ছাড়ের পর দাম", price, cut)
    tax, l3 = percent_of(c, "ভ্যাট", after, tax_rate)
    total, l4 = add(c, "মোট দাম", after, tax)
    note = Decimal(500 if total < 5000 else 1000)
    paid = (total // note + 1) * note
    change, l5 = subtract(c, "ফেরত", paid, total)
    p, d, r, g = c.money(price), c.num(cut_rate), c.num(tax_rate), c.money(paid)
    return Problem(
        [
            f"{person.base} {p} টাকা দামের একটি {item.base} {d}% ছাড়ে কিনলেন। ছাড়ের পরের দামের ওপর {r}% ভ্যাট দিতে হলো। তিনি {g} টাকা দিলে কত টাকা ফেরত পাবেন?",
            f"একটি {item.genitive} দাম {p} টাকা। দোকান {d}% ছাড় দেয়, তারপর কমে যাওয়া দামে {r}% ভ্যাট যোগ হয়। ক্রেতা {g} টাকা দিলে দোকানদার কত টাকা ফেরত দেবেন?",
            f"{d}% ছাড় ও ছাড়ের পরের দামে {r}% ভ্যাট ধরে {p} টাকার একটি {item.base} কেনা হলো। ক্যাশ কাউন্টারে {g} টাকা দেওয়া হলে কত টাকা ফেরত আসবে?",
        ],
        [l1, l2, l3, l4, l5],
        change,
    )


@template("multi_step", FRESH, "medium", version=V)
def ms_raise_then_save(c: Ctx) -> Problem:
    salary, person = c.amount(20000, 300000), c.pick(PEOPLE)
    rate, months = Decimal(c.pick([5, 8, 10, 12, 15])), c.rng.randint(3, 24)
    spend = c.amount(int(salary) // 2, int(salary) * 9 // 10)
    rise, l1 = percent_of(c, "বৃদ্ধি", salary, rate)
    new, l2 = add(c, "নতুন বেতন", salary, rise)
    saved, l3 = subtract(c, "মাসিক সঞ্চয়", new, spend)
    total, l4 = times(c, "মোট সঞ্চয়", saved, months)
    s, r, e, n = c.money(salary), c.num(rate), c.money(spend), c.num(months)
    return Problem(
        [
            f"{person.genitive} মাসিক বেতন {s} টাকা ছিল, এখন তা {r}% বেড়েছে। তাঁর মাসিক খরচ {e} টাকাই আছে। বাকি সব টাকা জমালে {n} মাসে কত টাকা জমবে?",
            f"একজন কর্মীর বেতন {s} টাকা থেকে {r}% বাড়ল। প্রতি মাসে খরচ {e} টাকা, বাকিটা সঞ্চয়। নতুন বেতনে {n} মাসে মোট সঞ্চয় কত টাকা?",
            f"{s} টাকা বেতন {r}% বাড়ার পর প্রতি মাসে {e} টাকা খরচ করে বাকিটা ব্যাংকে রাখা হয় (সুদ ধরবেন না)। {n} মাসে ব্যাংকে কত টাকা জমা হবে?",
        ],
        [l1, l2, l3, l4],
        total,
    )
