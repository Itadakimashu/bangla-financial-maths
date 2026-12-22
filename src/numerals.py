"""Bangla/Western digits, South Asian grouping, and lakh/crore words.

All values are Decimal. Floats are rejected because they cannot hold money exactly.
"""

import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal

BN_DIGITS = "০১২৩৪৫৬৭৮৯"
EN_DIGITS = "0123456789"
_TO_BN = str.maketrans(EN_DIGITS, BN_DIGITS)
_TO_EN = str.maketrans(BN_DIGITS, EN_DIGITS)

HAZAR = 1_000
LAKH = 100_000
CRORE = 10_000_000

# Used when writing numbers, largest first.
_WRITE_SCALES = ((CRORE, "কোটি"), (LAKH, "লাখ"), (HAZAR, "হাজার"))

# Accepted when reading numbers.
_READ_SCALES = {
    "কোটি": CRORE,
    "crores": CRORE,
    "crore": CRORE,
    "লাখ": LAKH,
    "লক্ষ": LAKH,
    "lakhs": LAKH,
    "lakh": LAKH,
    "lacs": LAKH,
    "lac": LAKH,
    "million": 1_000_000,
    "হাজার": HAZAR,
    "thousand": HAZAR,
    "শত": 100,
    "শো": 100,
    "শ": 100,
    "hundred": 100,
}

# Commas must look like real grouping: 12,34,567 or 1,234,567.
_NUMBER = r"(?:\d{1,3}(?:,\d{2,3})*,\d{3}|\d+)(?:\.\d+)?"
_SCALE = "|".join(sorted(_READ_SCALES, key=len, reverse=True))
_TERM = re.compile(rf"\s*({_NUMBER})((?:\s*(?:{_SCALE}))*)\s*")
_SCALE_WORD = re.compile(_SCALE)


def to_bn_digits(text: str) -> str:
    """'123' -> '১২৩'. Other characters are unchanged."""
    return text.translate(_TO_BN)


def to_en_digits(text: str) -> str:
    """'১২৩' -> '123'. Other characters are unchanged."""
    return text.translate(_TO_EN)


def to_decimal(value: Decimal | int | str) -> Decimal:
    """Convert to a finite Decimal, refusing floats."""
    if isinstance(value, (bool, float)):
        raise TypeError(f"Use Decimal, int or str, not {type(value).__name__}")
    result = Decimal(value)
    if not result.is_finite():
        raise ValueError(f"Not a finite number: {value}")
    return result


def round_money(value: Decimal | int | str) -> Decimal:
    """Round to 2 decimal places, with halves rounded away from zero."""
    result = to_decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return abs(result) if result == 0 else result  # avoid "-0.00"


def _split(value: Decimal | int | str) -> tuple[str, str, str]:
    """Return (sign, whole digits, '.fraction' or '')."""
    number = to_decimal(value)
    whole, dot, fraction = format(abs(number), "f").partition(".")
    return ("-" if number < 0 else ""), whole, dot + fraction


def group_indian(value: Decimal | int | str) -> str:
    """1234567.89 -> '12,34,567.89'."""
    sign, whole, fraction = _split(value)
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return sign + ",".join([*groups, tail]) + fraction


def format_words(value: Decimal | int | str) -> str:
    """1250000 -> '12 লাখ 50 হাজার'. Anything below 1000 stays as digits."""
    sign, whole, fraction = _split(value)
    rest = int(whole)
    parts = []
    for scale, word in _WRITE_SCALES:
        count, rest = divmod(rest, scale)
        if count:
            parts.append(f"{count} {word}")
    if rest or fraction.strip(".0") or not parts:
        parts.append(f"{rest}{fraction}")
    return sign + " ".join(parts)


def format_number(
    value: Decimal | int | str, digit_script: str = "bn", number_style: str = "grouped"
) -> str:
    """Write a number in the dataset's digit_script and number_style."""
    if number_style == "plain":
        text = "".join(_split(value))
    elif number_style == "grouped":
        text = group_indian(value)
    elif number_style == "lakh_crore_words":
        text = format_words(value)
    else:
        raise ValueError(f"Unknown number_style: {number_style}")
    if digit_script == "bn":
        return to_bn_digits(text)
    if digit_script == "en":
        return text
    raise ValueError(f"Unknown digit_script: {digit_script}")


def parse_number(text: str) -> Decimal | None:
    """Read a whole string as one number, or return None if it is not one.

    Handles both digit scripts, comma grouping and scale words, e.g.
    '১২ লাখ ৫০ হাজার', '1.5 crore' and '২ লাখ কোটি'. Currency words are not
    handled here; extract.py removes them first.
    """
    text = to_en_digits(unicodedata.normalize("NFC", text)).strip().lower()
    negative = text[:1] in ("-", "−", "–")
    if negative:
        text = text[1:]

    total = Decimal(0)
    previous_scale = None
    position = 0
    while position < len(text):
        term = _TERM.match(text, position)
        if not term:
            return None
        number = Decimal(term.group(1).replace(",", ""))
        scale = 1
        for word in _SCALE_WORD.findall(term.group(2)):
            scale *= _READ_SCALES[word]
        # Parts must shrink: '12 lakh 50 thousand' is one number, '5 10' is not.
        if previous_scale is not None and number * scale >= previous_scale:
            return None
        total += number * scale
        previous_scale = scale
        position = term.end()
        if scale > 1 and text[position : position + 1] == ",":
            position += 1  # '12 lakh, 50 thousand'
            if not text[position:].strip():
                return None
    if previous_scale is None:
        return None
    return -total if negative else total


# In running text a short word such as শ must not match the start of শাড়ি.
_FIND_TERM = re.compile(rf"{_NUMBER}(?:\s*(?:{_SCALE}(?<!শ)(?<!শত)(?<!শো)|(?:শত|শো|শ)(?![\u0980-\u09ff])))*")
_GAP = re.compile(r",?\s+")


def find_numbers(text: str) -> list[Decimal]:
    """All numbers in running text, joining parts such as '১২ লাখ ৫০ হাজার'."""
    text = to_en_digits(unicodedata.normalize("NFC", text)).lower()
    found = []
    term = _FIND_TERM.search(text)
    while term:
        start, end = term.span()
        while text[end - 1 : end] and not text[end - 1].isdigit():  # ended with a scale word
            gap = _GAP.match(text, end)
            following = _FIND_TERM.match(text, gap.end()) if gap else None
            if not following or parse_number(text[start : following.end()]) is None:
                break
            end = following.end()
        value = parse_number(text[start:end])
        if value is not None:
            found.append(value)
        term = _FIND_TERM.search(text, end)
    return found
