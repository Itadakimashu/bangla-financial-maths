import unicodedata
from decimal import Decimal

import pytest

from src.extract import extract_answer
from src.numerals import format_number

FINAL = "চূড়ান্ত উত্তর"


@pytest.mark.parametrize(
    "tail, expected",
    [
        (": ১,২৫,৪৫০.৫০", "125450.50"),
        (": 125450.50", "125450.50"),
        (": ১,২৫,৪৫০.৫০ টাকা।", "125450.50"),
        (": ৳ ১০৮০", "1080"),
        (": Tk. 1,080/-", "1080"),
        (":** ১০৮০ টাকা**", "1080"),
        (": **১০৮০**", "1080"),
        (": ১২ লাখ ৫০ হাজার টাকা", "1250000"),
        (": 12.5 lakh", "1250000"),
        (": 1.25 million", "1250000"),
        (": $\\boxed{1{,}080}$", "1080"),
        (": ৩৮.৭৪%", "38.74"),
        (": ৪ মাস", "4"),
        (": ১২০০ − ১২০ = ১০৮০ টাকা", "1080"),
        (": ১০৮০ টাকা (১০% ছাড়ের পর)", "1080"),
        (" হলো ১০৮০ টাকা", "1080"),
        (" - ১০৮০", "1080"),
        (": -৫০০", "-500"),
        (": −৳৫০০", "-500"),
        (":\n\n১০৮০ টাকা", "1080"),
        (": 1,234,567", "1234567"),
        (": ১,২৫,৪৫০০", "1254500"),
        (": ০", "0"),
    ],
)
def test_final_line(tail, expected):
    result = extract_answer("ছাড় = ১২০০ × ১০ ÷ ১০০ = ১২০ টাকা\n" + FINAL + tail)
    assert result == (Decimal(expected), "final_line")


def test_final_line_spellings():
    for label in (unicodedata.normalize("NFC", FINAL), "চূ\u09dcান্ত উত্তর", "চুড়ান্ত উত্তর", "চূড়ান্ত উত্ত্বর", "চূড়ান্ত উত্ত্র", "Final Answer"):
        assert extract_answer(f"ধাপ ৫\n{label}: ৭৫") == (Decimal(75), "final_line")


def test_last_final_line_wins_and_later_text_is_ignored():
    text = f"{FINAL}: ১০০\nভুল হয়েছে।\n{FINAL}: ২০০\nএখানে ১৫% ভ্যাট ধরা হয়েছে।"
    assert extract_answer(text) == (Decimal(200), "final_line")


def test_looser_answer_line():
    assert extract_answer("৪. = ১০৮০ টাকা\n\n**উত্তর:** ১০৮০ টাকা (১০% ছাড়ে)") == (Decimal(1080), "answer_line")


def test_falls_back_to_last_number():
    assert extract_answer("ছাড় ১২০ টাকা, তাই দাম ১,০৮০ টাকা।") == (Decimal(1080), "last_number")


def test_thinking_is_ignored():
    assert extract_answer(f"<think>{FINAL}: ৫</think>\nদাম ৯০ টাকা") == (Decimal(90), "last_number")
    assert extract_answer("<think>অসমাপ্ত ৫০০") == (None, "none")


@pytest.mark.parametrize("text", ["", "আমি জানি না।", f"হিসাব ৫০০\n{FINAL}: নির্ণয় করা যায় না", f"ধাপ ১\n{FINAL}:"])
def test_no_answer(text):
    assert extract_answer(text) == (None, "none")


@pytest.mark.parametrize("script", ["bn", "en"])
@pytest.mark.parametrize("style", ["plain", "grouped", "lakh_crore_words"])
def test_every_dataset_format_round_trips(script, style):
    for text in ("0.05", "999.99", "1000", "125450.50", "1250000", "16976507.50", "250000000"):
        line = f"{FINAL}: {format_number(text, script, style)}"
        assert extract_answer(line) == (Decimal(text), "final_line")
