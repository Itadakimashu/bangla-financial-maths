"""Human review of the test set (M3).

python -m scripts.review make [fresh|fresh2]    write data/benchmark/test_review.csv (or fresh_review.csv, fresh_review_2.csv)
python -m scripts.review build [fresh|fresh2]   write test_verified.jsonl (or fresh_verified...) from the approved rows

One review row covers a pair: the same question in Bangla and Western digits.
"""

import csv
import json
import sys
from collections import Counter

from src.generator.build import FRESH_TEST, FRESH_TEST_2, PATHS
from src.numerals import to_en_digits

SETS = {
    "test": (PATHS["test"], PATHS["test"].with_name("test_review.csv"), PATHS["test"].with_name("test_verified.jsonl"), 300),
    "fresh": (FRESH_TEST, FRESH_TEST.with_name("fresh_review.csv"), FRESH_TEST.with_name("fresh_verified.jsonl"), 200),
    "fresh2": (FRESH_TEST_2, FRESH_TEST_2.with_name("fresh_review_2.csv"), FRESH_TEST_2.with_name("fresh_verified_2.jsonl"), 200),
}
COLUMNS = ["id", "question_bn", "answer", "solution_bn", "ok", "fix_note"]


def load_pairs(source) -> dict[str, dict[str, dict]]:
    """pair_id -> {digit_script: row}, checking that only the digits differ."""
    pairs: dict[str, dict[str, dict]] = {}
    with open(source, encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            pairs.setdefault(row["pair_id"], {})[row["digit_script"]] = row
    for pair_id, pair in pairs.items():
        for field in ("question_bn", "solution_bn", "answer"):
            if to_en_digits(pair["bn"][field]) != pair["en"][field]:
                raise ValueError(f"{pair_id}: {field} differs by more than digits")
    return pairs


def select_verified(pairs: dict, reviews: list[dict]) -> tuple[list[dict], Counter]:
    """Rows from approved pairs, plus a count of each review status."""
    rows, status, seen = [], Counter(), set()
    for review in reviews:
        pair_id, mark = review["id"], review["ok"].strip().lower()
        if pair_id not in pairs or pair_id in seen:
            raise ValueError(f"Unknown or repeated id: {pair_id}")
        seen.add(pair_id)
        if mark not in ("y", "n", ""):
            raise ValueError(f"{pair_id}: ok must be y, n or empty, not {mark!r}")
        status[{"y": "approved", "n": "rejected", "": "not reviewed"}[mark]] += 1
        if mark == "y":
            # An approval only counts for the exact text that was reviewed.
            if review["question_bn"] != pairs[pair_id]["bn"]["question_bn"]:
                raise ValueError(f"{pair_id}: question differs from test.jsonl (regenerated, or saved without UTF-8?)")
            rows += [pairs[pair_id]["bn"], pairs[pair_id]["en"]]
    return rows, status


def make(name: str) -> None:
    source, REVIEW, _, _ = SETS[name]
    if REVIEW.exists():
        raise SystemExit(f"{REVIEW.name} already exists. Not overwriting your review marks.")
    pairs = load_pairs(source)
    # utf-8-sig lets Excel recognise the Bangla text.
    with open(REVIEW, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS)
        writer.writeheader()
        for pair_id, pair in pairs.items():
            row = pair["bn"]
            writer.writerow({
                "id": pair_id,
                "question_bn": row["question_bn"],
                "answer": f"{row['answer']} {row['answer_unit']}",
                "solution_bn": row["solution_bn"],
            })
    print(f"Wrote {len(pairs)} rows to {REVIEW}")


def build(name: str) -> None:
    source, REVIEW, VERIFIED, TARGET = SETS[name]
    with open(REVIEW, encoding="utf-8-sig", newline="") as file:
        rows, status = select_verified(load_pairs(source), list(csv.DictReader(file)))
    print("Review status (pairs):", dict(status))
    with open(VERIFIED, "w", encoding="utf-8", newline="\n") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Wrote {len(rows)} verified questions (target: at least {TARGET})")
    for field in ("family", "digit_script", "number_style", "steps", "difficulty"):
        print(f"  {field}:", dict(sorted(Counter(row[field] for row in rows).items())))


if __name__ == "__main__":
    commands = {"make": make, "build": build}
    args = sys.argv[1:] + ["test"] * (len(sys.argv) == 2)
    if len(args) != 2 or args[0] not in commands or args[1] not in SETS:
        raise SystemExit(__doc__)
    commands[args[0]](args[1])
