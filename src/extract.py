"""Pull the final numeric answer out of a model response.

Looked for in this order:
1. final_line: the requested 'চূড়ান্ত উত্তর: <number>' line (the last one, if repeated)
2. answer_line: a looser 'উত্তর:' or 'Answer:' line, common in untrained output
3. last_number: the last number anywhere in the response
"""

import re
import unicodedata
from decimal import Decimal
from typing import NamedTuple

from src.numerals import find_numbers, to_en_digits


class Extraction(NamedTuple):
    value: Decimal | None
    method: str  # final_line, answer_line, last_number or none


def _nfc(text: str) -> str:
    # ড় can be stored as one character or two; NFC makes both the same.
    return unicodedata.normalize("NFC", text)


_SEPARATOR = r"\s*(?:হলো|হল|হবে|is)?\s*[:：=\-–—]?"
# The base model sometimes misspells উত্তর (উত্ত্বর, উত্ত্র), so any ending is accepted.
_FINAL = re.compile(_nfc(r"(?:(?:চূড়ান্ত|চুড়ান্ত)\s+উত্ত[\u0980-\u09ff]*|final\s+answer)") + _SEPARATOR, re.IGNORECASE)
_ANSWER = re.compile(r"(?:উত্তর|\banswer)\s*[:：]", re.IGNORECASE)
_THINKING = re.compile(r"<think>.*?(?:</think>|$)", re.DOTALL)
_NEGATIVE = re.compile(r"\s*(?:৳|tk\.?|bdt|টাকা)?\s*[-−–]\s*(?:৳|tk\.?|bdt)?\s*\d", re.IGNORECASE)


def _clean(text: str) -> str:
    """Remove thinking, markdown and LaTeX, and use plain Western digits."""
    text = to_en_digits(_nfc(_THINKING.sub("", text)))
    text = text.replace("{,}", ",").replace("\\,", "").replace("\\%", "%")
    text = re.sub(r"\\(?:boxed|text|mathbf|mathrm)\b", "", text)
    text = re.sub(r"[*_`$#{}\\]", "", text)
    # Join grouped digits, so a misplaced comma cannot split one number in two.
    return re.sub(r"(?<=\d),(?=\d)", "", text)


def _from_line(text: str) -> Decimal | None:
    """Number on the first non-empty line, after any '=' working."""
    lines = [line for line in text.split("\n") if line.strip()]
    if not lines:
        return None
    result = re.split("[=≈]", lines[0])[-1]
    numbers = find_numbers(result)
    if not numbers:
        return None
    return -numbers[0] if _NEGATIVE.match(result) else numbers[0]


def extract_answer(response: str) -> Extraction:
    text = _clean(response)
    for pattern, method in ((_FINAL, "final_line"), (_ANSWER, "answer_line")):
        matches = list(pattern.finditer(text))
        if matches:
            value = _from_line(text[matches[-1].end() :])
            # An answer line without a number means no answer was given.
            return Extraction(value, method if value is not None else "none")
    numbers = find_numbers(text)
    return Extraction(numbers[-1], "last_number") if numbers else Extraction(None, "none")
