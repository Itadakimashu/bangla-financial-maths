"""Bangla words used by the templates. Names are common first names, not real people."""

from typing import NamedTuple


class Noun(NamedTuple):
    base: str
    genitive: str


class Item(NamedTuple):
    base: str
    genitive: str
    low: int  # realistic price range in taka
    high: int


PEOPLE = [
    Noun("রহিম", "রহিমের"),
    Noun("করিম", "করিমের"),
    Noun("সুমাইয়া", "সুমাইয়ার"),
    Noun("নাদিয়া", "নাদিয়ার"),
    Noun("তানভীর", "তানভীরের"),
    Noun("ফারহানা", "ফারহানার"),
    Noun("আরিফ", "আরিফের"),
    Noun("মিতু", "মিতুর"),
    Noun("সজীব", "সজীবের"),
    Noun("রুমানা", "রুমানার"),
]

# Locative forms: "in a shop".
SHOPS_IN = ["একটি দোকানে", "একটি সুপারশপে", "একটি অনলাইন শপে", "একটি শোরুমে"]

SMALL_ITEMS = [
    Item("খাতা", "খাতার", 40, 200),
    Item("বই", "বইয়ের", 150, 900),
    Item("টি-শার্ট", "টি-শার্টের", 250, 1200),
    Item("ছাতা", "ছাতার", 300, 1200),
    Item("চেয়ার", "চেয়ারের", 800, 6000),
    Item("টেবিল ফ্যান", "টেবিল ফ্যানের", 1500, 6000),
]

MID_ITEMS = [
    Item("শাড়ি", "শাড়ির", 1500, 25000),
    Item("পাঞ্জাবি", "পাঞ্জাবির", 1200, 8000),
    Item("মোবাইল ফোন", "মোবাইল ফোনের", 8000, 90000),
    Item("ফ্রিজ", "ফ্রিজের", 22000, 95000),
    Item("ল্যাপটপ", "ল্যাপটপের", 35000, 180000),
    Item("টেলিভিশন", "টেলিভিশনের", 15000, 120000),
]

LARGE_ITEMS = [
    Item("মোটরসাইকেল", "মোটরসাইকেলের", 110000, 550000),
    Item("গাড়ি", "গাড়ির", 1500000, 8000000),
    Item("জেনারেটর", "জেনারেটরের", 150000, 2500000),
    Item("ফ্ল্যাট", "ফ্ল্যাটের", 4000000, 30000000),
]

ALL_ITEMS = SMALL_ITEMS + MID_ITEMS + LARGE_ITEMS
