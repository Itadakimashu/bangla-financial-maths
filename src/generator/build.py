"""Write the dataset files: python -m src.generator.build

Version 1 is the original train, val and test. Version 2 is a training file with
three times as many templates; version 3 adds templates that work backwards.
Val and test stay the same. Version 4 is a fresh test set (fresh_test.jsonl) from
templates written after version 3 was trained. Version 5 is a second fresh test set
(fresh_test_2.jsonl), written before version 5 was trained.
"""

import json
from collections import Counter, defaultdict
from pathlib import Path

from src.generator import TEMPLATES, make_example
from src.generator.core import DIGIT_SCRIPTS, FRESH, FRESH_2, NUMBER_STYLES, SPLITS
from src.numerals import to_en_digits
from src.worked import worked_solution

ROOT = Path(__file__).resolve().parents[2]
PATHS = {
    "train": ROOT / "data/generated/train.jsonl",
    "val": ROOT / "data/generated/val.jsonl",
    "test": ROOT / "data/benchmark/test.jsonl",
}
TRAIN_V2 = ROOT / "data/generated/train_v2.jsonl"
TRAIN_V3 = ROOT / "data/generated/train_v3.jsonl"
FRESH_TEST = ROOT / "data/benchmark/fresh_test.jsonl"
FRESH_TEST_2 = ROOT / "data/benchmark/fresh_test_2.jsonl"
NEW_PATHS = {"train_v2": TRAIN_V2, "train_v3": TRAIN_V3, FRESH: FRESH_TEST, FRESH_2: FRESH_TEST_2}
# Rows per family. Test rows come in pairs, one per digit script.
ROWS_PER_FAMILY = {"train": 500, "val": 50, "test": 40, FRESH: 24, FRESH_2: 24}
# From version 3, redraw numbers whose worked solution is longer than any in version 2,
# so every training row fits the training length limit.
MAX_WORKED_CHARS = 1440


def build_split(split: str, seen: set[str], version: int = 1) -> list[dict]:
    """Rows for one split, spread evenly over families, templates and styles."""
    families = defaultdict(list)
    for item in TEMPLATES.values():
        if item.split == split and item.version <= version:
            families[item.family].append(item.template_id)

    rows = []
    for offset, family in enumerate(sorted(families)):
        templates, count, turn = families[family], 0, 0
        while count < ROWS_PER_FAMILY[split]:
            template_id = templates[turn % len(templates)]
            # The offset stops leftover rows always going to the same style.
            style = NUMBER_STYLES[(turn // len(templates) + offset) % len(NUMBER_STYLES)]
            # Train and val use one script per problem; test sets use both.
            block, place = divmod(turn, len(templates) * len(NUMBER_STYLES))
            scripts = DIGIT_SCRIPTS if split in ("test", FRESH, FRESH_2) else (DIGIT_SCRIPTS[(block + place + offset) % 2],)
            index = turn
            while True:
                new = [make_example(template_id, index, script, style) for script in scripts]
                key = to_en_digits(new[0]["question_bn"])
                if key not in seen and (version < 3 or len(worked_solution(new[0])) <= MAX_WORKED_CHARS):
                    break
                index += 100_000  # same slot, different numbers
            seen.add(key)
            rows += new
            count += len(new)
            turn += 1
    return rows


def check_leakage(splits: dict[str, list[dict]]) -> None:
    """Fail if any template or question is shared between splits."""
    for field in ("template_id", "pair_id", "question_bn"):
        owner = {}
        for split, rows in splits.items():
            for row in rows:
                value = to_en_digits(row[field])
                if owner.setdefault(value, split) != split:
                    raise ValueError(f"{field} is in both {owner[value]} and {split}: {value}")


def build_all() -> dict[str, list[dict]]:
    seen: set[str] = set()
    splits = {split: build_split(split, seen) for split in SPLITS}
    check_leakage(splits)
    return splits


def build_train_v2(splits: dict[str, list[dict]], version: int = 2) -> list[dict]:
    """Training rows from all train templates, sharing nothing with val or test."""
    held_out = {split: splits[split] for split in ("val", "test")}
    seen = {to_en_digits(row["question_bn"]) for rows in held_out.values() for row in rows}
    rows = build_split("train", seen, version=version)
    check_leakage({"train": rows, **held_out})
    return rows


def build_fresh(splits: dict[str, list[dict]]) -> list[dict]:
    """The fresh test set, sharing nothing with any training file, val or the first test set."""
    seen = {to_en_digits(row["question_bn"]) for rows in splits.values() for row in rows}
    rows = build_split(FRESH, seen, version=4)
    for name in ("train", "train_v2", "train_v3"):
        check_leakage({name: splits[name], "val": splits["val"], "test": splits["test"], FRESH: rows})
    return rows


def build_fresh_2(splits: dict[str, list[dict]]) -> list[dict]:
    """The second fresh test set, sharing nothing with any earlier file."""
    seen = {to_en_digits(row["question_bn"]) for rows in splits.values() for row in rows}
    rows = build_split(FRESH_2, seen, version=5)
    held_out = {name: splits[name] for name in ("val", "test", FRESH)}
    for name in ("train", "train_v2", "train_v3"):
        check_leakage({name: splits[name], **held_out, FRESH_2: rows})
    return rows


def main() -> None:
    splits = build_all()
    splits["train_v2"] = build_train_v2(splits)
    splits["train_v3"] = build_train_v2(splits, version=3)
    splits[FRESH] = build_fresh(splits)
    splits[FRESH_2] = build_fresh_2(splits)
    for split, rows in splits.items():
        path = PATHS.get(split) or NEW_PATHS[split]
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as file:
            for row in rows:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"\n{split}: {len(rows)} rows, {len({r['template_id'] for r in rows})} templates")
        for field in ("family", "digit_script", "number_style", "steps", "difficulty"):
            print(f"  {field}:", dict(sorted(Counter(r[field] for r in rows).items())))
    print("\nLeakage check passed.")


if __name__ == "__main__":
    main()
