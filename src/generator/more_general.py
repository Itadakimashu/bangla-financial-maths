"""Extra training templates (dataset version 2): percentage change, currency, multi-step.

None may ask for the same unknown from the same facts as a val or test template.
"""

from decimal import Decimal

from src.generator import currency, percent_change
from src.generator.core import Ctx, Problem, template
from src.generator.steps import add, as_percent, divide, percent_of, subtract, times
from src.generator.vocab import LARGE_ITEMS, MID_ITEMS, PEOPLE
from src.numerals import round_money

# --- Percentage change -------------------------------------------------------


@template("percent_change", "train", "medium", version=2)
def pc_percent_fall(c: Ctx) -> Problem:
    thing = c.pick(percent_change.THINGS)
    old = c.amount(thing.low, thing.high)
    new = old - old * c.rng.randint(3, 45) / 100
    new = new // 1000 * 1000 if c.number_style == "lakh_crore_words" else new // 10 * 10
    c.require(0 < new < old)
    fall, l1 = subtract(c, "হ্রাস", old, new)
    rate, l2 = as_percent(c, "শতকরা হ্রাস", fall, old)
    a, b = c.money(old), c.money(new)
    return Problem(
        [
            f"{thing.subject} {a} টাকা থেকে কমে {b} টাকা হলো। শতকরা কত কমল?",
            f"{thing.subject} আগে ছিল {a} টাকা, এখন {b} টাকা। হ্রাসের শতকরা হার কত?",
            f"গত বছর {thing.subject} ছিল {a} টাকা, এ বছর তা {b} টাকায় নেমেছে। এক বছরে শতকরা কত কমেছে?",
        ],
        [l1, l2],
        rate,
        "%",
    )


@template("percent_change", "train", "medium", version=2)
def pc_basic_and_allowance(c: Ctx) -> Problem:
    person, rate = c.pick(PEOPLE), c.pick(percent_change.RATES)
    basic, extra = c.amount(10000, 120000, step=50), c.amount(2000, 40000, step=50)
    rise, l1 = percent_of(c, "মূল বেতন বৃদ্ধি", basic, rate)
    new, l2 = add(c, "নতুন মূল বেতন", basic, rise)
    total, l3 = add(c, "নতুন মোট বেতন", new, extra)
    b, e, r = c.money(basic), c.money(extra), c.num(rate)
    return Problem(
        [
            f"{person.genitive} মূল বেতন {b} টাকা ও ভাতা {e} টাকা। শুধু মূল বেতন {r}% বাড়লে এখন মোট বেতন কত টাকা হবে?",
            f"একজন কর্মী মাসে {b} টাকা মূল বেতন ও {e} টাকা ভাতা পান। মূল বেতনে {r}% ইনক্রিমেন্ট হলো, ভাতা একই রইল। মাসে মোট কত টাকা পাবেন?",
            f"ভাতা {e} টাকা অপরিবর্তিত রেখে {b} টাকা মূল বেতন {r}% বাড়ানো হলো। নতুন মাসিক বেতন মোট কত টাকা?",
        ],
        [l1, l2, l3],
        total,
    )


@template("percent_change", "train", "easy", version=2)
def pc_only_the_change(c: Ctx) -> Problem:
    thing, rate, person = c.pick(percent_change.THINGS), c.pick(percent_change.RATES), c.pick(PEOPLE)
    old = c.amount(thing.low, thing.high)
    change, line = percent_of(c, "পরিবর্তন", old, rate)
    a, r = c.money(old), c.num(rate)
    return Problem(
        [
            f"{thing.subject} {a} টাকা। তা {r}% বাড়লে কত টাকা বাড়বে?",
            f"{thing.subject} ছিল {a} টাকা, {r}% কমে গেল। কত টাকা কমল?",
            f"{person.base} হিসাব করছেন, {thing.subject} {a} টাকা থেকে {r}% বদলালে পরিবর্তনের পরিমাণ কত টাকা?",
        ],
        [line],
        change,
    )


@template("percent_change", "train", "medium", version=2)
def pc_share_of_total(c: Ctx) -> Problem:
    person, what = c.pick(PEOPLE), c.pick(["বাসাভাড়ায়", "খাবারে", "সন্তানের পড়াশোনায়", "যাতায়াতে", "চিকিৎসায়"])
    income = c.amount(15000, 300000, step=100)
    spent = c.amount(int(income) * 5 // 100, int(income) * 60 // 100, step=50)
    rate, line = as_percent(c, "খরচের হার", spent, income)
    i, s = c.money(income), c.money(spent)
    return Problem(
        [
            f"{person.genitive} মাসিক আয় {i} টাকা, এর মধ্যে {what} খরচ হয় {s} টাকা। আয়ের শতকরা কত এই খাতে যায়?",
            f"মাসে {i} টাকা আয় করা একটি পরিবার {what} {s} টাকা খরচ করে। এই খরচ আয়ের শতকরা কত ভাগ?",
            f"{person.base} {i} টাকা বেতন থেকে {what} {s} টাকা দেন। বেতনের শতকরা কত অংশ এতে খরচ হয়?",
        ],
        [line],
        rate,
        "%",
    )


@template("percent_change", "train", "medium", version=2)
def pc_two_people(c: Ctx) -> Problem:
    (one, two), rate = c.rng.sample(PEOPLE, 2), c.pick(percent_change.RATES)
    first = c.amount(12000, 250000, step=50)
    more, l1 = percent_of(c, "বেতনের পার্থক্য", first, rate)
    second, l2 = add(c, f"{two.genitive} বেতন", first, more)
    total, l3 = add(c, "দুজনের মোট বেতন", first, second)
    a, r = c.money(first), c.num(rate)
    return Problem(
        [
            f"{one.genitive} বেতন {a} টাকা। {two.genitive} বেতন তার চেয়ে {r}% বেশি। দুজনের মোট বেতন কত টাকা?",
            f"{two.base} {one.genitive} চেয়ে {r}% বেশি বেতন পান। {one.base} মাসে {a} টাকা পেলে দুজনে মিলে কত টাকা পান?",
            f"মাসে {one.genitive} আয় {a} টাকা এবং {two.genitive} আয় এর চেয়ে {r}% বেশি। দুজনের আয়ের যোগফল কত টাকা?",
        ],
        [l1, l2, l3],
        total,
    )


@template("percent_change", "train", "medium", version=2)
def pc_target_left(c: Ctx) -> Problem:
    person, rate = c.pick(PEOPLE), Decimal(c.rng.randint(20, 95))
    target = c.amount(*c.pick([(50000, 900000), (1000000, 20000000)]), step=100)
    done, l1 = percent_of(c, "এ পর্যন্ত বিক্রি", target, rate)
    left, l2 = subtract(c, "আরও দরকার", target, done)
    t, r = c.money(target), c.num(rate)
    return Problem(
        [
            f"একটি দোকানের মাসিক বিক্রির লক্ষ্য {t} টাকা। এ পর্যন্ত লক্ষ্যের {r}% পূরণ হয়েছে। আরও কত টাকার বিক্রি দরকার?",
            f"{person.genitive} বছরের বিক্রয় লক্ষ্য {t} টাকা এবং অর্জন {r}%। লক্ষ্য ছুঁতে আর কত টাকা বাকি?",
            f"{t} টাকা তহবিল তুলতে হবে, উঠেছে {r}%। এখনো কত টাকা তোলা বাকি?",
        ],
        [l1, l2],
        left,
    )


# --- Currency ----------------------------------------------------------------


def _to_taka(c: Ctx, label: str, amount: Decimal, rate: Decimal):
    taka = amount * rate
    return taka, c.line(label, f"{c.calc(amount)} × {c.num(rate)}", taka)


@template("currency", "train", "medium", version=2)
def cur_two_kinds(c: Ctx) -> Problem:
    (a, b), person = c.rng.sample(currency.CURRENCIES, 2), c.pick(PEOPLE)
    x, y = currency._foreign(c), currency._foreign(c)
    ra, rb = currency._rate(c, a), currency._rate(c, b)
    ta, l1 = _to_taka(c, f"{a.name} থেকে টাকা", x, ra)
    tb, l2 = _to_taka(c, f"{b.name} থেকে টাকা", y, rb)
    total, l3 = add(c, "মোট টাকা", ta, tb)
    fx, fy, p, q, one = c.money(x), c.money(y), c.num(ra), c.num(rb), c.num(1)
    return Problem(
        [
            f"{person.genitive} কাছে {fx} {a.name} ও {fy} {b.name} আছে। {one} {a.name} = {p} টাকা ও {one} {b.name} = {q} টাকা হলে মোট কত টাকা হবে?",
            f"{fx} {a.name} এবং {fy} {b.name} একসঙ্গে ভাঙানো হলো। হার যথাক্রমে {p} টাকা ও {q} টাকা। সব মিলিয়ে কত টাকা পাওয়া গেল?",
            f"একটি প্রতিষ্ঠান {fx} {a.name} ({one} {a.name} = {p} টাকা) ও {fy} {b.name} ({one} {b.name} = {q} টাকা) পেল। টাকায় মোট আয় কত?",
        ],
        [l1, l2, l3],
        total,
    )


@template("currency", "train", "medium", version=2)
def cur_trip_cost(c: Ctx) -> Problem:
    cur, person, days = c.pick(currency.CURRENCIES), c.pick(PEOPLE), c.rng.randint(3, 25)
    daily, rate = c.amount(*c.pick([(40, 900), (1000, 9000)])), currency._rate(c, cur)
    spent, l1 = times(c, "মোট বৈদেশিক খরচ", daily, days, cur.name)
    taka, l2 = _to_taka(c, "টাকার পরিমাণ", spent, rate)
    f, n, r, one = c.money(daily), c.num(days), c.num(rate), c.num(1)
    return Problem(
        [
            f"{person.base} {n} দিন বিদেশে থাকবেন, প্রতিদিন খরচ {f} {cur.name}। {one} {cur.name} = {r} টাকা হলে মোট কত টাকা লাগবে?",
            f"ভ্রমণে দৈনিক {f} {cur.name} করে {n} দিন খরচ হলো। বিনিময় হার {one} {cur.name} = {r} টাকা। টাকায় মোট খরচ কত?",
            f"একটি দলের বিদেশ সফরে দিনে {f} {cur.name} লাগে। {n} দিনের জন্য কত টাকা নিতে হবে, যদি {one} {cur.name} কিনতে {r} টাকা লাগে?",
        ],
        [l1, l2],
        taka,
    )


@template("currency", "train", "medium", version=2)
def cur_taka_left(c: Ctx) -> Problem:
    cur, person, amount = c.pick(currency.CURRENCIES), c.pick(PEOPLE), currency._foreign(c)
    rate = currency._rate(c, cur)
    cost, l1 = _to_taka(c, "কিনতে খরচ", amount, rate)
    step = 1000 if cost < 100000 else 10000
    have = (cost // step + c.rng.randint(1, 20)) * step
    left, l2 = subtract(c, "অবশিষ্ট টাকা", have, cost)
    f, r, h, one = c.money(amount), c.num(rate), c.money(have), c.num(1)
    return Problem(
        [
            f"{person.genitive} কাছে {h} টাকা ছিল। তিনি {one} {cur.name} = {r} টাকা দরে {f} {cur.name} কিনলেন। কত টাকা বাকি রইল?",
            f"{h} টাকা নিয়ে মানি এক্সচেঞ্জে গিয়ে {f} {cur.name} কেনা হলো। প্রতিটির দর {r} টাকা। হাতে কত টাকা থাকল?",
            f"বিনিময় হার {one} {cur.name} = {r} টাকা। {h} টাকা থেকে {f} {cur.name} কেনার পর কত টাকা বাঁচবে?",
        ],
        [l1, l2],
        left,
    )


@template("currency", "train", "medium", version=2)
def cur_import_duty(c: Ctx) -> Problem:
    cur, person, item = c.pick(currency.CURRENCIES[:3]), c.pick(PEOPLE), c.pick(MID_ITEMS[2:] + LARGE_ITEMS[:3])
    rate, duty_rate = currency._rate(c, cur), Decimal(c.pick([5, 10, 15, 20, 25, 30]))
    price = c.amount(max(50, item.low // 130), max(2000, item.high // 130))
    taka, l1 = _to_taka(c, "টাকায় দাম", price, rate)
    duty, l2 = percent_of(c, "শুল্ক", taka, duty_rate)
    total, l3 = add(c, "মোট খরচ", taka, duty)
    f, r, d, one = c.money(price), c.num(rate), c.num(duty_rate), c.num(1)
    return Problem(
        [
            f"বিদেশ থেকে একটি {item.base} আনতে {f} {cur.name} লাগে। {one} {cur.name} = {r} টাকা এবং টাকার দামের ওপর {d}% শুল্ক দিতে হলে মোট খরচ কত টাকা?",
            f"{person.base} {f} {cur.name} দামের একটি {item.base} আমদানি করলেন। বিনিময় হার {one} {cur.name} = {r} টাকা, আমদানি শুল্ক {d}%। সব মিলিয়ে কত টাকা লাগল?",
            f"একটি আমদানি করা {item.genitive} মূল্য {f} {cur.name}, হার প্রতি {cur.name} {r} টাকা। {d}% শুল্কসহ দাম কত টাকা পড়বে?",
        ],
        [l1, l2, l3],
        total,
    )


@template("currency", "train", "medium", version=2)
def cur_find_rate(c: Ctx) -> Problem:
    cur, person, amount = c.pick(currency.CURRENCIES), c.pick(PEOPLE), currency._foreign(c)
    taka = amount * currency._rate(c, cur)
    c.require(taka % (1000 if c.number_style == "lakh_crore_words" else 1) == 0)
    rate, line = divide(c, "বিনিময় হার", taka, amount)
    line = c.line("বিনিময় হার", f"{c.calc(taka)} ÷ {c.calc(amount)}", rate)
    f, t, one = c.money(amount), c.money(taka), c.num(1)
    return Problem(
        [
            f"{f} {cur.name} ভাঙিয়ে {t} টাকা পাওয়া গেল। {one} {cur.name} সমান কত টাকা ধরা হয়েছে?",
            f"{person.base} {t} টাকা দিয়ে {f} {cur.name} কিনলেন। প্রতি {cur.name} কিনতে কত টাকা লাগল?",
            f"একটি ব্যাংক {f} {cur.name} নিয়ে {t} টাকা দিল। বিনিময় হার কত টাকা ছিল?",
        ],
        [line],
        rate,
    )


@template("currency", "train", "medium", version=2)
def cur_shared(c: Ctx) -> Problem:
    cur, person, amount = c.pick(currency.CURRENCIES), c.pick(PEOPLE), currency._foreign(c)
    rate, people = currency._rate(c, cur), c.rng.randint(2, 9)
    taka, l1 = _to_taka(c, "টাকার পরিমাণ", amount, rate)
    each, l2 = divide(c, "প্রত্যেকের ভাগ", taka, people)
    f, r, n, one = c.money(amount), c.num(rate), c.num(people), c.num(1)
    return Problem(
        [
            f"{person.genitive} পাঠানো {f} {cur.name} টাকায় বদলে {n} জনের মধ্যে সমান ভাগ করা হলো। {one} {cur.name} = {r} টাকা হলে প্রত্যেকে কত টাকা পেলেন?",
            f"{n} জন বন্ধু মিলে {f} {cur.name} আয় করলেন। বিনিময় হার {one} {cur.name} = {r} টাকা। সমান ভাগে প্রত্যেকে কত টাকা পাবেন?",
            f"{f} {cur.name} অনুদান এসেছে, হার প্রতি {cur.name} {r} টাকা। {n}টি স্কুলে সমান ভাগে দিলে প্রতিটি কত টাকা পাবে?",
        ],
        [l1, l2],
        each,
    )


# --- Multi-step --------------------------------------------------------------


@template("multi_step", "train", "medium", version=2)
def ms_percent_budget(c: Ctx) -> Problem:
    person, income, months = c.pick(PEOPLE), c.amount(15000, 300000, step=100), c.rng.randint(3, 24)
    r1, r2 = Decimal(c.pick([20, 25, 30, 35])), Decimal(c.pick([15, 20, 30, 40]))
    rent, l1 = percent_of(c, "ভাড়া", income, r1)
    food, l2 = percent_of(c, "খাবার খরচ", income, r2)
    rest1, l3 = subtract(c, "ভাড়ার পর থাকে", income, rent)
    rest2, l4 = subtract(c, "মাসে বাকি থাকে", rest1, food)
    total, l5 = times(c, "মোট জমবে", rest2, months)
    i, x, y, n = c.money(income), c.num(r1), c.num(r2), c.num(months)
    return Problem(
        [
            f"{person.genitive} মাসিক আয় {i} টাকা। আয়ের {x}% ভাড়ায় ও {y}% খাবারে যায়। বাকি সব জমালে {n} মাসে কত টাকা জমবে?",
            f"একটি পরিবার মাসে {i} টাকা আয় করে, যার {x}% ভাড়া ও {y}% খাবারে খরচ হয়। অবশিষ্ট টাকা {n} মাস জমালে মোট কত টাকা হবে?",
            f"মাসে {i} টাকা বেতনের {x}% বাসাভাড়া এবং {y}% খাবারের জন্য রাখা হয়। বাকি অংশ সঞ্চয় করলে {n} মাস শেষে সঞ্চয় কত টাকা?",
        ],
        [l1, l2, l3, l4, l5],
        total,
    )


@template("multi_step", "train", "medium", version=2)
def ms_overtime(c: Ctx) -> Problem:
    person, hours = c.pick(PEOPLE), c.rng.randint(5, 60)
    salary, hourly = c.amount(12000, 90000, step=100), Decimal(c.rng.randint(8, 60) * 10)
    rate = Decimal(c.pick([5, 8, 10]))
    extra, l1 = times(c, "ওভারটাইম", hourly, hours)
    gross, l2 = add(c, "মোট আয়", salary, extra)
    fund, l3 = percent_of(c, "ভবিষ্য তহবিল", salary, rate)
    net, l4 = subtract(c, "হাতে পাওয়া বেতন", gross, fund)
    s, h, n, r = c.money(salary), c.money(hourly), c.num(hours), c.num(rate)
    return Problem(
        [
            f"{person.genitive} মাসিক বেতন {s} টাকা। এ মাসে তিনি ঘণ্টায় {h} টাকা হারে {n} ঘণ্টা ওভারটাইম করেছেন। বেতনের {r}% ভবিষ্য তহবিলে কাটা গেলে হাতে কত টাকা পাবেন?",
            f"একজন শ্রমিকের বেতন {s} টাকা, ওভারটাইম {n} ঘণ্টা (প্রতি ঘণ্টা {h} টাকা)। শুধু বেতন থেকে {r}% তহবিলে জমা হলে মাস শেষে কত টাকা মিলবে?",
            f"বেতন {s} টাকার সঙ্গে {n} ঘণ্টার বাড়তি কাজের জন্য ঘণ্টাপ্রতি {h} টাকা যোগ হলো এবং বেতনের {r}% তহবিলে কাটা হলো। নিট প্রাপ্তি কত টাকা?",
        ],
        [l1, l2, l3, l4],
        net,
    )


@template("multi_step", "train", "medium", version=2)
def ms_shared_bill(c: Ctx) -> Problem:
    person, people, rate = c.pick(PEOPLE), c.rng.randint(3, 12), Decimal(c.pick([5, 10, 15]))
    food, drinks = c.amount(1500, 30000), c.amount(300, 6000)
    bill, l1 = add(c, "খাবারের বিল", food, drinks)
    service, l2 = percent_of(c, "সার্ভিস চার্জ", bill, rate)
    total, l3 = add(c, "মোট বিল", bill, service)
    each, l4 = divide(c, "জনপ্রতি খরচ", total, people)
    a, b, r, n = c.money(food), c.money(drinks), c.num(rate), c.num(people)
    return Problem(
        [
            f"{n} জন বন্ধু রেস্তোরাঁয় {a} টাকার খাবার ও {b} টাকার পানীয় নিলেন। বিলের ওপর {r}% সার্ভিস চার্জ যোগ হলো। সমান ভাগে দিলে জনপ্রতি কত টাকা?",
            f"{person.genitive} অফিসের {n} জন মিলে খাওয়াদাওয়া করলেন: খাবার {a} টাকা, পানীয় {b} টাকা ও সার্ভিস চার্জ {r}%। প্রত্যেকে সমান দিলে একজনের ভাগ কত টাকা?",
            f"একটি অনুষ্ঠানে খাবারে {a} টাকা ও পানীয়তে {b} টাকা খরচ হলো, সঙ্গে মোটের ওপর {r}% সার্ভিস চার্জ। {n} জনে সমান ভাগ করলে প্রতিজন কত টাকা দেবেন?",
        ],
        [l1, l2, l3, l4],
        each,
    )


@template("multi_step", "train", "medium", version=2)
def ms_shop_month(c: Ctx) -> Problem:
    person, days = c.pick(PEOPLE), c.pick([24, 25, 26, 28, 30])
    daily, rate = c.amount(3000, 90000, step=100), Decimal(c.pick([60, 65, 70, 75, 80]))
    rent = c.amount(5000, 60000, step=500)
    sales, l1 = times(c, "মাসের বিক্রি", daily, days)
    cost, l2 = percent_of(c, "পণ্যের খরচ", sales, rate)
    gross, l3 = subtract(c, "পণ্যের খরচের পর", sales, cost)
    net, l4 = subtract(c, "নিট লাভ", gross, rent)
    s, n, r, k = c.money(daily), c.num(days), c.num(rate), c.money(rent)
    return Problem(
        [
            f"{person.genitive} দোকানে দিনে গড়ে {s} টাকার বিক্রি হয়, মাসে {n} দিন খোলা। বিক্রির {r}% পণ্য কিনতে যায় এবং দোকানভাড়া {k} টাকা। মাসে নিট লাভ কত টাকা?",
            f"একটি দোকানের দৈনিক বিক্রি {s} টাকা, মাসে {n} দিন চলে। পণ্যের খরচ বিক্রির {r}%, মাসিক ভাড়া {k} টাকা। সব খরচ বাদে কত টাকা থাকে?",
            f"মাসে {n} দিন, দিনে {s} টাকা বিক্রি। বিক্রয়মূল্যের {r}% পণ্যের দাম আর {k} টাকা ভাড়া বাদ দিলে মাসিক লাভ কত টাকা?",
        ],
        [l1, l2, l3, l4],
        net,
    )


@template("multi_step", "train", "medium", version=2)
def ms_electric_bill(c: Ctx) -> Problem:
    person, limit, rate = c.pick(PEOPLE), c.pick([50, 75, 100, 200]), Decimal(c.pick([5, 10, 15]))
    low, high = Decimal(c.rng.randint(8, 14)) / 2, Decimal(c.rng.randint(16, 26)) / 2
    scale = 1 if c.number_style == "plain" else 100  # a factory, so that amounts reach thousands
    first, over = Decimal(limit * scale), Decimal(c.rng.randint(2, 40) * 10 * scale)
    used = first + over
    a, l2 = times(c, "প্রথম ধাপের বিল", first, low)
    b, l3 = times(c, "পরের ধাপের বিল", over, high)
    bill, l4 = add(c, "ভ্যাট ছাড়া বিল", a, b)
    tax, l5 = percent_of(c, "ভ্যাট", bill, rate)
    total, l6 = add(c, "মোট বিল", bill, tax)
    u, f, x, y, r = c.money(used), c.money(first), c.num(low), c.num(high), c.num(rate)
    place = "বাসায়" if scale == 1 else "কারখানায়"
    return Problem(
        [
            f"{person.genitive} {place} এ মাসে {u} ইউনিট বিদ্যুৎ খরচ হয়েছে। প্রথম {f} ইউনিট প্রতিটি {x} টাকা, এর পরের প্রতিটি {y} টাকা। বিলের ওপর {r}% ভ্যাট হলে মোট কত টাকা দিতে হবে?",
            f"বিদ্যুতের দর প্রথম {f} ইউনিটে {x} টাকা ও বাকি ইউনিটে {y} টাকা। {u} ইউনিট ব্যবহার করলে {r}% ভ্যাটসহ বিল কত টাকা হবে?",
            f"মোট ব্যবহার {u} ইউনিট। {f} ইউনিট পর্যন্ত দর {x} টাকা, তার বেশি অংশে {y} টাকা, শেষে {r}% ভ্যাট। মোট বিল কত টাকা?",
        ],
        [c.line("পরের ধাপের ইউনিট", f"{c.calc(used)} − {c.calc(first)}", over, "ইউনিট"), l2, l3, l4, l5, l6],
        total,
    )


@template("multi_step", "train", "medium", version=2)
def ms_sell_then_invest(c: Ctx) -> Problem:
    person, item = c.pick(PEOPLE), c.pick(MID_ITEMS[2:] + LARGE_ITEMS)
    price = c.amount(item.low, item.high, step=100)
    up, rate, years = Decimal(c.pick([5, 10, 15, 20, 25])), Decimal(c.pick([5, 6, 8, 10, 12])), c.rng.randint(2, 5)
    gain, l1 = percent_of(c, "লাভ", price, up)
    sale, l2 = add(c, "বিক্রয়মূল্য", price, gain)
    interest = sale * rate * years / 100
    c.require(interest == round_money(interest))
    p, x, r, n = c.money(price), c.num(up), c.num(rate), c.num(years)
    return Problem(
        [
            f"{person.base} {p} টাকায় কেনা একটি {item.base} {x}% লাভে বিক্রি করে পুরো টাকা বছরে {r}% সরল সুদে {n} বছর রাখলেন। কত টাকা সুদ পাবেন?",
            f"একটি {item.genitive} ক্রয়মূল্য {p} টাকা, বিক্রি হলো {x}% লাভে। বিক্রির সব টাকা বার্ষিক {r}% সরল সুদে {n} বছর জমা রাখলে সুদ কত টাকা হবে?",
            f"{p} টাকার {item.base} বেচে {x}% লাভ হলো। পাওয়া টাকা বছরে {r}% সরল সুদে খাটালে {n} বছরে সুদ আসবে কত টাকা?",
        ],
        [l1, l2, c.line("সুদ", f"{c.calc(sale)} × {r} × {n} ÷ {c.num(100)}", interest)],
        interest,
    )
