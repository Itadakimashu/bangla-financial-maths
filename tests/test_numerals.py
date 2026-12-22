import random
from decimal import Decimal

import pytest

from src.numerals import (
    find_numbers,
    format_number,
    format_words,
    group_indian,
    parse_number,
    round_money,
    to_bn_digits,
    to_decimal,
    to_en_digits,
)


def test_digit_conversion_both_ways():
    assert to_bn_digits("0123456789") == "০১২৩৪৫৬৭৮৯"
    assert to_en_digits("০১২৩৪৫৬৭৮৯") == "0123456789"
    assert to_bn_digits("মূল্য 1,250.50 টাকা") == "মূল্য ১,২৫০.৫০ টাকা"
    assert to_en_digits("১২3") == "123"


@pytest.mark.parametrize("bad", [1.5, True, float("nan")])
def test_floats_and_bools_are_rejected(bad):
    with pytest.raises(TypeError):
        to_decimal(bad)


def test_non_finite_is_rejected():
    with pytest.raises(ValueError):
        to_decimal("NaN")


@pytest.mark.parametrize(
    "value, expected",
    [
        ("2.345", "2.35"),
        ("2.344", "2.34"),
        ("-2.345", "-2.35"),
        ("-0.001", "0.00"),
        (5, "5.00"),
    ],
)
def test_round_money(value, expected):
    assert str(round_money(value)) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        (0, "0"),
        (999, "999"),
        (1000, "1,000"),
        (100000, "1,00,000"),
        ("1234567.89", "12,34,567.89"),
        ("-1234567.89", "-12,34,567.89"),
        (10000000, "1,00,00,000"),
        (1234567890, "1,23,45,67,890"),
        (Decimal("1E+5"), "1,00,000"),
        ("125450.50", "1,25,450.50"),
    ],
)
def test_group_indian(value, expected):
    assert group_indian(value) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        (0, "0"),
        ("0.50", "0.50"),
        (500, "500"),
        (50000, "50 হাজার"),
        (1250000, "12 লাখ 50 হাজার"),
        (20000000, "2 কোটি"),
        ("20000000.00", "2 কোটি"),
        ("1250500.75", "12 লাখ 50 হাজার 500.75"),
        ("100000.50", "1 লাখ 0.50"),
        (-1250000, "-12 লাখ 50 হাজার"),
        (1250000000, "125 কোটি"),
    ],
)
def test_format_words(value, expected):
    assert format_words(value) == expected


def test_format_number_styles():
    assert format_number(1250000, "bn", "plain") == "১২৫০০০০"
    assert format_number(1250000, "bn", "grouped") == "১২,৫০,০০০"
    assert format_number(1250000, "bn", "lakh_crore_words") == "১২ লাখ ৫০ হাজার"
    assert format_number(1250000, "en", "lakh_crore_words") == "12 লাখ 50 হাজার"
    with pytest.raises(ValueError):
        format_number(1, "bn", "unknown")
    with pytest.raises(ValueError):
        format_number(1, "fr", "plain")


@pytest.mark.parametrize(
    "text, expected",
    [
        ("০", "0"),
        ("১,২৫,৪৫০.৫০", "125450.50"),
        ("125450.50", "125450.50"),
        ("1,234,567", "1234567"),
        ("-৫০০", "-500"),
        ("−৫০০", "-500"),
        ("১২ লাখ ৫০ হাজার", "1250000"),
        ("১২ লক্ষ, ৫০ হাজার", "1250000"),
        ("৫০হাজার", "50000"),
        ("১২.৫ লাখ", "1250000"),
        ("১ কোটি ২ লাখ ৩ হাজার ৪ শত ৫", "10203405"),
        ("1.5 Crore", "15000000"),
        ("২ লাখ কোটি", "2000000000000"),
        ("  ৭৫  ", "75"),
    ],
)
def test_parse_number(text, expected):
    assert parse_number(text) == Decimal(expected)


def test_parse_accepts_decomposed_unicode():
    # The same word, কোটি, typed with the vowel sign as two characters.
    assert parse_number("২ ক\u09c7\u09beটি") == Decimal(20000000)


@pytest.mark.parametrize(
    "text",
    ["", "  ", "-", "টাকা", "লাখ", "৫ ১০", "১২,৫", "1,,000", "৫ হাজার ২ লাখ", "১২ লাখ,", "৫০০ টাকা", "1.2.3"],
)
def test_parse_rejects_non_numbers(text):
    assert parse_number(text) is None


@pytest.mark.parametrize("script", ["bn", "en"])
@pytest.mark.parametrize("style", ["plain", "grouped", "lakh_crore_words"])
def test_round_trip(script, style):
    rng = random.Random(3407)
    values = [Decimal(0), Decimal("0.01"), Decimal("99999.99"), Decimal(10**7), Decimal(10**9)]
    for digits in range(1, 12):
        values += [Decimal(rng.randrange(10**digits)) / 100 for _ in range(50)]
    for value in values:
        for signed in (value, -value):
            assert parse_number(format_number(signed, script, style)) == signed


@pytest.mark.parametrize(
    "text, expected",
    [
        ("১২ লাখ ৫০ হাজার টাকার ৭.৫% ভ্যাট", ["1250000", "7.5"]),
        ("১১টি পাঞ্জাবি, প্রতিটি ৬ হাজার টাকা", ["11", "6000"]),
        ("৫ শাড়ি ও ৫ শত টাকা", ["5", "500"]),
        ("মোট 1,08,000.50 টাকা।", ["108000.50"]),
        ("৫০০, ৬০০ ও ৭০০ টাকা", ["500", "600", "700"]),
        ("কোনো সংখ্যা নেই", []),
    ],
)
def test_find_numbers(text, expected):
    assert find_numbers(text) == [Decimal(n) for n in expected]
