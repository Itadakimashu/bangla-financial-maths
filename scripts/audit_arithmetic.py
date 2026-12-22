"""Check the arithmetic written inside replies and save results/arithmetic_audit.json.

A step is "numbers and operators = number", e.g. 4488 × 28.25 = 126438. It is wrong if the number
after the sign is not the true value, allowing any rounding to the decimals shown. Steps with words
or symbols (P × r = ...) can't be checked and are skipped, so the counts cover part of the working.
A line that starts with "=" is checked against the last unfinished calculation above it, so the
result of a multiplication worked out over several lines is checked too.
Results with garbled commas (2,6,5,140) are skipped.

    python -m scripts.audit_arithmetic
"""

import json
import re
import unicodedata
from fractions import Fraction

from src.generator.build import ROOT

RUNS = {
    "fresh_set": {
        "untrained": "baseline_fresh_b1_zero_shot_bn",
        "version_3": "qlora_v3_step313_fresh_b1_zero_shot_bn",
        "version_4": "qlora_v4_step125_fresh_b1_zero_shot_bn",
    },
    "fresh_set_2": {
        "untrained": "baseline_fresh2_b1_zero_shot_bn",
        "version_5": "qlora_v5_step216_fresh2_b1_zero_shot_bn",
    },
}
CALCULATION = re.compile(r"\d\s*\)*\s*(?:[*/+\-]\s*\(*\s*\d|\(\s*\d|\^\d)")
TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯−–", "0123456789--")


def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(TO_ASCII)
    text = re.sub(r"\\text\{[^}]*\}", "", text)
    for _ in range(3):  # nested fractions
        text = re.sub(r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", text)
    text = re.sub(r"টাকা|\$|\*\*|৳|\\left|\\right", "", text)
    text = re.sub(r"\\times|×", "*", text)
    text = re.sub(r"\\div|÷", "/", text).replace("\\approx", "≈")
    text = re.sub(r"\\[,;! ]", "", text)
    text = re.sub(r"\[(?=[\d(])|(?<=[\d)])\s*\]", lambda m: "(" if m[0] == "[" else ")", text)
    text = re.sub(r"\^\{(\d+)\}", r"^\1", text)
    return re.sub(r"(?<=\d),\s*(?=\d{2,3}(?:\D|$))", "", text)


def value(expression: str) -> Fraction | None:
    if not re.fullmatch(r"(?:[\d.\s()+\-*/]|\^[1-9]\d?(?![\d.]))+", expression) or "**" in expression:
        return None
    expression = re.sub(r"(?<=[\d)])\s*(?=\()", "*", expression)  # 87000(1.25) means 87000 × 1.25
    expression = re.sub(r"(?<!\^)(?<![\d.])\d+(?:\.\d+)?", lambda m: f"Fraction('{m[0]}')", expression)
    try:
        return eval(expression.replace("^", "**"), {"Fraction": Fraction})
    except (SyntaxError, TypeError, ZeroDivisionError):
        return None


def steps(text: str) -> list[bool]:
    """True or False for every step that can be checked."""
    found = []
    unfinished = ""  # a calculation whose result has not been written yet
    for line in clean(text).splitlines():
        parts = re.split(r"[=≈]", re.sub(r"^\s*(?:\d+\.\s|-\s|\*\s)", "", line))
        if len(parts) > 1 and not parts[0].strip():
            parts[0], unfinished = unfinished, ""
        last = parts[-1].split(":")[-1].strip()
        if CALCULATION.search(last) and value(last) is not None:
            unfinished = last
        for left, right in zip(parts, parts[1:]):
            left = left.split(":")[-1].strip()
            shown = re.match(r"\s*(-?\d+(?:\.\d+)?)\s*(?:$|(?!,\S)[^\d\s*/+\-(.%])", right)
            if not shown or not CALCULATION.search(left):
                continue
            true = value(left)
            if true is not None:
                decimals = len(shown[1].partition(".")[2])
                found.append(abs(true - Fraction(shown[1])) <= Fraction(1, 10**decimals))
    return found


def summary(checked: list[list[bool]]) -> dict:
    return {
        "replies": len(checked),
        "steps_checked": sum(map(len, checked)),
        "steps_wrong": sum(reply.count(False) for reply in checked),
        "replies_with_wrong_step": sum(False in reply for reply in checked),
    }


def main() -> None:
    result = {**{test_set: {} for test_set in RUNS}, "train_v4": {}}
    for test_set, runs in RUNS.items():
        for name, run in runs.items():
            items = json.loads((ROOT / f"results/{run}.json").read_text(encoding="utf-8"))["items"]
            checked = [steps(item["response"]) for item in items]
            failed = [reply for item, reply in zip(items, checked) if not item["strict"]]
            result[test_set][name] = {"run": run, **summary(checked), "wrong_answers": summary(failed)}
    with open(ROOT / "data/generated/train_v4.jsonl", encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]
    for source in ("greedy", "hint", "reference"):
        result["train_v4"][source] = summary([steps(r["reply"]) for r in rows if r["reply_source"] == source])
    path = ROOT / "results/arithmetic_audit.json"
    path.write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
