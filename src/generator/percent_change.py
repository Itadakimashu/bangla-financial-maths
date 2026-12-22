"""Family 8: percentage increase and decrease."""

from decimal import Decimal
from typing import NamedTuple

from src.generator.core import Ctx, Problem, template
from src.generator.vocab import PEOPLE

RATES = [Decimal(n) for n in (4, 5, 6, 8, 10, 12, 15, 18, 20, 25)]


class Thing(NamedTuple):
    subject: str  # "the monthly rent of a flat"
    low: int
    high: int


THINGS = [
    Thing("একটি বাসার মাসিক ভাড়া", 6000, 80000),
    Thing("একজন কর্মীর মাসিক বেতন", 12000, 200000),
    Thing("এক ভরি সোনার দাম", 90000, 250000),
    Thing("এক বস্তা চালের দাম", 1500, 5000),
    Thing("একটি কারখানার মাসিক বিদ্যুৎ বিল", 20000, 900000),
    Thing("এক কাঠা জমির দাম", 300000, 30000000),
]


@template("percent_change", "train", "easy")
def pc_increase(c: Ctx) -> Problem:
    thing, rate, person = c.pick(THINGS), c.pick(RATES), c.pick(PEOPLE)
    old = c.amount(thing.low, thing.high)
    change = old * rate / 100
    new = old + change
    a, r = c.money(old), c.num(rate)
    return Problem(
        [
            f"{thing.subject} ছিল {a} টাকা। তা {r}% বাড়লে নতুন পরিমাণ কত টাকা হবে?",
            f"{thing.subject} {a} টাকা থেকে {r}% বৃদ্ধি পেল। এখন তা কত টাকা?",
            f"{person.base} জানলেন, {thing.subject} {r}% বেড়েছে। আগে তা {a} টাকা হলে বর্তমানে কত টাকা?",
        ],
        [
            c.line("বৃদ্ধি", f"{c.calc(old)} × {r} ÷ {c.num(100)}", change),
            c.line("নতুন পরিমাণ", f"{c.calc(old)} + {c.calc(change)}", new),
        ],
        new,
    )


@template("percent_change", "train", "easy")
def pc_decrease(c: Ctx) -> Problem:
    thing, rate, person = c.pick(THINGS), c.pick(RATES), c.pick(PEOPLE)
    old = c.amount(thing.low, thing.high)
    change = old * rate / 100
    new = old - change
    a, r = c.money(old), c.num(rate)
    return Problem(
        [
            f"{thing.subject} ছিল {a} টাকা। তা {r}% কমলে নতুন পরিমাণ কত টাকা হবে?",
            f"{thing.subject} {a} টাকা থেকে {r}% কমে গেল। এখন তা কত টাকা?",
            f"{person.base} জানলেন, {thing.subject} {r}% কমেছে। আগে তা {a} টাকা হলে বর্তমানে কত টাকা?",
        ],
        [
            c.line("হ্রাস", f"{c.calc(old)} × {r} ÷ {c.num(100)}", change),
            c.line("নতুন পরিমাণ", f"{c.calc(old)} − {c.calc(change)}", new),
        ],
        new,
    )


@template("percent_change", "train", "medium")
def pc_percent(c: Ctx) -> Problem:
    thing = c.pick(THINGS)
    old = c.amount(thing.low, thing.high)
    change = c.amount(max(10, int(old) * 2 // 100), int(old) * 40 // 100) if old >= 5000 else c.amount(50, int(old) // 2)
    c.require(0 < change < old)
    new = old + change
    percent = change * 100 / old
    a, b = c.money(old), c.money(new)
    return Problem(
        [
            f"{thing.subject} {a} টাকা থেকে বেড়ে {b} টাকা হলো। শতকরা কত বৃদ্ধি পেল?",
            f"{thing.subject} আগে ছিল {a} টাকা, এখন {b} টাকা। বৃদ্ধির শতকরা হার কত?",
            f"গত বছর {thing.subject} ছিল {a} টাকা এবং এ বছর {b} টাকা। এক বছরে শতকরা কত বেড়েছে?",
        ],
        [
            c.line("বৃদ্ধি", f"{c.calc(new)} − {c.calc(old)}", change),
            c.line("শতকরা বৃদ্ধি", f"{c.calc(change)} × {c.num(100)} ÷ {c.calc(old)}", percent, "%"),
        ],
        percent,
        "%",
    )


@template("percent_change", "val", "medium")
def pc_old_value(c: Ctx) -> Problem:
    thing, rate = c.pick(THINGS), c.pick(RATES)
    old = c.amount(thing.low, thing.high)
    new = old * (100 + rate) / 100
    b, r = c.money(new), c.num(rate)
    return Problem(
        [
            f"{r}% বাড়ার পর {thing.subject} হয়েছে {b} টাকা। বাড়ার আগে তা কত টাকা ছিল?",
            f"{thing.subject} এখন {b} টাকা, যা আগের চেয়ে {r}% বেশি। আগে কত টাকা ছিল?",
            f"{thing.subject} {r}% বৃদ্ধি পেয়ে {b} টাকায় দাঁড়াল। আগের পরিমাণ কত টাকা?",
        ],
        [
            c.raw_line("বর্তমান শতকরা হার", f"{c.num(100)} + {r}", 100 + rate),
            c.line("আগের পরিমাণ", f"{c.calc(new)} × {c.num(100)} ÷ {c.num(100 + rate)}", old),
        ],
        old,
    )


@template("percent_change", "test", "medium")
def pc_up_then_down(c: Ctx) -> Problem:
    thing, up, down = c.pick(THINGS), c.pick(RATES), c.pick(RATES)
    old = c.amount(thing.low, thing.high, step=100)
    rise = old * up / 100
    peak = old + rise
    fall = peak * down / 100
    new = peak - fall
    a, u, d = c.money(old), c.num(up), c.num(down)
    return Problem(
        [
            f"{thing.subject} ছিল {a} টাকা। প্রথমে তা {u}% বাড়ল, পরে বাড়তি পরিমাণটির ওপর {d}% কমল। শেষে তা কত টাকা হলো?".replace("বাড়তি পরিমাণটির", "বেড়ে যাওয়া মোট পরিমাণের"),
            f"{thing.subject} {a} টাকা। প্রথম বছর {u}% বৃদ্ধি এবং দ্বিতীয় বছর আগের বছরের তুলনায় {d}% হ্রাস পেলে দুই বছর পর তা কত টাকা হবে?",
            f"শুরুতে {thing.subject} ছিল {a} টাকা। {u}% বাড়ার পর নতুন পরিমাণ থেকে আবার {d}% কমে গেল। এখন কত টাকা?",
        ],
        [
            c.line("বৃদ্ধি", f"{c.calc(old)} × {u} ÷ {c.num(100)}", rise),
            c.line("বাড়ার পর", f"{c.calc(old)} + {c.calc(rise)}", peak),
            c.line("হ্রাস", f"{c.calc(peak)} × {d} ÷ {c.num(100)}", fall),
            c.line("কমার পর", f"{c.calc(peak)} − {c.calc(fall)}", new),
        ],
        new,
    )


@template("percent_change", "test", "medium")
def pc_yearly_extra(c: Ctx) -> Problem:
    person, rate = c.pick(PEOPLE), c.pick(RATES)
    old = c.amount(12000, 250000, step=50)
    extra = old * rate / 100
    yearly = extra * 12
    a, r = c.money(old), c.num(rate)
    return Problem(
        [
            f"{person.genitive} মাসিক বেতন {a} টাকা। বেতন {r}% বাড়লে পুরো এক বছরে তিনি আগের চেয়ে মোট কত টাকা বেশি পাবেন?",
            f"মাসে {a} টাকা বেতনের একজন কর্মীর বেতন {r}% বাড়ানো হলো। এতে প্রতিষ্ঠানের বছরে বেতন বাবদ কত টাকা বাড়তি খরচ হবে?",
            f"{person.base} মাসে {a} টাকা বাসাভাড়া দেন। ভাড়া {r}% বেড়ে গেলে বছরে তাঁর মোট কত টাকা অতিরিক্ত দিতে হবে?",
        ],
        [
            c.line("মাসে বৃদ্ধি", f"{c.calc(old)} × {r} ÷ {c.num(100)}", extra),
            c.line("বছরে বৃদ্ধি", f"{c.calc(extra)} × {c.num(12)}", yearly),
        ],
        yearly,
    )
