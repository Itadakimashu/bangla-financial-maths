"""Family 3: profit, loss and their percentages (always relative to cost price)."""

from decimal import Decimal

from src.generator.core import Ctx, Problem, template
from src.generator.vocab import ALL_ITEMS, MID_ITEMS, PEOPLE, SMALL_ITEMS

RATES = [Decimal(n) for n in (5, 8, 10, 12, 15, 18, 20, 25, 30)]


def _cost_and_change(c: Ctx, item):
    """Cost price and a realistic gap between cost and selling price."""
    cost = c.amount(item.low, item.high)
    if cost >= 2000:
        gap = c.amount(int(cost) * 3 // 100, int(cost) * 35 // 100)
    else:
        gap = c.amount(10, int(cost) // 2)
    c.require(0 < gap < cost)
    return cost, gap


@template("profit_loss", "train", "easy")
def profit_amount(c: Ctx) -> Problem:
    item, person = c.pick(MID_ITEMS + SMALL_ITEMS[3:]), c.pick(PEOPLE)
    cost, profit = _cost_and_change(c, item)
    sale = cost + profit
    a, b = c.money(cost), c.money(sale)
    return Problem(
        [
            f"একজন ব্যবসায়ী {a} টাকায় একটি {item.base} কিনে {b} টাকায় বিক্রি করলেন। তাঁর কত টাকা লাভ হলো?",
            f"একটি {item.genitive} ক্রয়মূল্য {a} টাকা এবং বিক্রয়মূল্য {b} টাকা। লাভ কত টাকা?",
            f"{person.base} {a} টাকায় কেনা একটি {item.base} {b} টাকায় বিক্রি করলেন। এতে কত টাকা লাভ হলো?",
        ],
        [c.line("লাভ", f"{c.calc(sale)} − {c.calc(cost)}", profit)],
        profit,
    )


@template("profit_loss", "train", "medium")
def profit_percent(c: Ctx) -> Problem:
    item, person = c.pick(ALL_ITEMS[2:]), c.pick(PEOPLE)
    cost, profit = _cost_and_change(c, item)
    sale = cost + profit
    percent = profit * 100 / cost
    a, b = c.money(cost), c.money(sale)
    return Problem(
        [
            f"একটি {item.base} {a} টাকায় কিনে {b} টাকায় বিক্রি করা হলো। শতকরা কত লাভ হলো?",
            f"একটি {item.genitive} ক্রয়মূল্য {a} টাকা ও বিক্রয়মূল্য {b} টাকা হলে লাভের শতকরা হার কত?",
            f"{person.base} {a} টাকায় একটি {item.base} কিনেছিলেন। পরে সেটি {b} টাকায় বিক্রি করলেন। ক্রয়মূল্যের ওপর তাঁর শতকরা লাভ কত?",
        ],
        [
            c.line("লাভ", f"{c.calc(sale)} − {c.calc(cost)}", profit),
            c.line("শতকরা লাভ", f"{c.calc(profit)} × {c.num(100)} ÷ {c.calc(cost)}", percent, "%"),
        ],
        percent,
        "%",
    )


@template("profit_loss", "train", "medium")
def loss_percent(c: Ctx) -> Problem:
    item, person = c.pick(ALL_ITEMS[2:]), c.pick(PEOPLE)
    cost, loss = _cost_and_change(c, item)
    sale = cost - loss
    percent = loss * 100 / cost
    a, b = c.money(cost), c.money(sale)
    return Problem(
        [
            f"একটি {item.base} {a} টাকায় কিনে {b} টাকায় বিক্রি করতে হলো। শতকরা কত ক্ষতি হলো?",
            f"একটি {item.genitive} ক্রয়মূল্য {a} টাকা ও বিক্রয়মূল্য {b} টাকা হলে ক্ষতির শতকরা হার কত?",
            f"{person.base} {a} টাকার একটি {item.base} {b} টাকায় বিক্রি করে দিলেন। ক্রয়মূল্যের ওপর তাঁর শতকরা ক্ষতি কত?",
        ],
        [
            c.line("ক্ষতি", f"{c.calc(cost)} − {c.calc(sale)}", loss),
            c.line("শতকরা ক্ষতি", f"{c.calc(loss)} × {c.num(100)} ÷ {c.calc(cost)}", percent, "%"),
        ],
        percent,
        "%",
    )


@template("profit_loss", "val", "easy")
def profit_selling_price(c: Ctx) -> Problem:
    item, rate, person = c.pick(ALL_ITEMS), c.pick(RATES), c.pick(PEOPLE)
    cost = c.amount(item.low, item.high)
    profit = cost * rate / 100
    sale = cost + profit
    a, r = c.money(cost), c.num(rate)
    return Problem(
        [
            f"একটি {item.genitive} ক্রয়মূল্য {a} টাকা। {r}% লাভ করতে চাইলে {item.base}টি কত টাকায় বিক্রি করতে হবে?",
            f"{person.base} {a} টাকায় একটি {item.base} কিনলেন। ক্রয়মূল্যের ওপর {r}% লাভ রাখতে হলে বিক্রয়মূল্য কত টাকা হবে?",
            f"{a} টাকায় কেনা একটি {item.base} বিক্রি করে {r}% লাভ হলো। বিক্রয়মূল্য কত টাকা ছিল?",
        ],
        [
            c.line("লাভ", f"{c.calc(cost)} × {r} ÷ {c.num(100)}", profit),
            c.line("বিক্রয়মূল্য", f"{c.calc(cost)} + {c.calc(profit)}", sale),
        ],
        sale,
    )


@template("profit_loss", "test", "medium")
def profit_cost_price(c: Ctx) -> Problem:
    item, rate, person = c.pick(ALL_ITEMS), c.pick(RATES), c.pick(PEOPLE)
    cost = c.amount(item.low, item.high)
    sale = cost * (100 + rate) / 100
    b, r = c.money(sale), c.num(rate)
    return Problem(
        [
            f"একটি {item.base} {b} টাকায় বিক্রি করায় {r}% লাভ হলো। {item.base}টির ক্রয়মূল্য কত টাকা ছিল?",
            f"{person.base} একটি {item.base} বিক্রি করে {b} টাকা পেলেন এবং এতে ক্রয়মূল্যের ওপর {r}% লাভ হলো। তিনি সেটি কত টাকায় কিনেছিলেন?",
            f"বিক্রেতা জানালেন, ক্রয়মূল্যের ওপর {r}% লাভ রেখে একটি {item.genitive} দাম {b} টাকা ধরা হয়েছে। ক্রয়মূল্য কত টাকা?",
        ],
        [
            c.raw_line("বিক্রয়মূল্যের শতকরা হার", f"{c.num(100)} + {r}", 100 + rate),
            c.line("ক্রয়মূল্য", f"{c.calc(sale)} × {c.num(100)} ÷ {c.num(100 + rate)}", cost),
        ],
        cost,
    )


@template("profit_loss", "test", "medium")
def profit_bulk(c: Ctx) -> Problem:
    item, person = c.pick(SMALL_ITEMS), c.pick(PEOPLE)
    count = c.rng.randint(10, 200)
    buy = c.amount(item.low, item.high)
    sell = buy + c.amount(10, max(20, int(buy) // 2))
    transport = c.amount(200, 5000)
    cost, revenue = buy * count, sell * count
    spent = cost + transport
    profit = revenue - spent
    c.require(profit > 0)
    n, a, b, t = c.num(count), c.money(buy), c.money(sell), c.money(transport)
    return Problem(
        [
            f"{person.base} প্রতিটি {a} টাকা দরে {n}টি {item.base} কিনলেন। পরিবহনে খরচ হলো {t} টাকা। সবগুলো প্রতিটি {b} টাকা দরে বিক্রি করলে তাঁর মোট কত টাকা লাভ হবে?",
            f"একজন দোকানদার {n}টি {item.base} আনলেন, প্রতিটির ক্রয়মূল্য {a} টাকা ও বিক্রয়মূল্য {b} টাকা। আনার ভাড়া {t} টাকা বাদ দিলে সব বিক্রির পর নিট লাভ কত টাকা?",
            f"{n}টি {item.base} প্রতিটি {a} টাকায় কেনা ও {b} টাকায় বিক্রি করা হলো। পরিবহন খরচ {t} টাকা ধরে মোট লাভ কত টাকা?",
        ],
        [
            c.line("মোট ক্রয়মূল্য", f"{c.calc(buy)} × {n}", cost),
            c.line("মোট খরচ", f"{c.calc(cost)} + {c.calc(transport)}", spent),
            c.line("মোট বিক্রয়মূল্য", f"{c.calc(sell)} × {n}", revenue),
            c.line("লাভ", f"{c.calc(revenue)} − {c.calc(spent)}", profit),
        ],
        profit,
    )
