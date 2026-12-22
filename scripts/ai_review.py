"""Check a fresh test set with outside AI reviewers (ChatGPT, Gemini), then a person.

python -m scripts.ai_review export [fresh2]
    writes data/benchmark/ai_review/prompt.md (ai_review_2 for fresh2) and part_1.md ... part_3.md to paste into each AI.
python -m scripts.ai_review merge [fresh2]
    reads chatgpt.csv and gemini.csv (the AIs' answers, saved by hand) and fills the
    ok / fix_note columns of fresh_review.csv: y when both AIs approve, empty otherwise,
    so a person decides every flagged row.
"""

import csv
import sys

from scripts.review import SETS, load_pairs

NAME = sys.argv[2] if len(sys.argv) == 3 else "fresh"
if NAME not in ("fresh", "fresh2"):
    raise SystemExit(__doc__)
SOURCE, REVIEW, _, _ = SETS[NAME]
FOLDER = REVIEW.with_name({"fresh": "ai_review", "fresh2": "ai_review_2"}[NAME])
REVIEWERS = ("chatgpt", "gemini")
PART_SIZE = 40

PROMPT = """You are checking a benchmark of Bangla financial word problems. Each item has a question,
a step-by-step solution and a final answer. Check every item for:

1. Bangla language: grammar, spelling, natural wording, polite forms (তিনি/তাঁর).
2. Clarity: the question has exactly one reasonable reading, and it states every rate and rule needed.
3. Realism: amounts and situations are plausible in Bangladesh.
4. Correctness: redo the arithmetic yourself. The final answer must be right to 2 decimal places.
   DPS and EMI questions give the value of (1 + i)^n; use that given value, not your own.

Reply ONLY with CSV lines, one per item, no other text:
id,verdict,note
where verdict is ok or problem, and note briefly says what is wrong (empty when ok).
Example:
example_id-plain-00001,ok,
example_id-grouped-00003,problem,second sentence is ambiguous: is the limit on the discount or the price?

I will send the items in 3 parts. Check each part and reply with its CSV lines."""


def export() -> None:
    FOLDER.mkdir(exist_ok=True)
    (FOLDER / "prompt.md").write_text(PROMPT + "\n", encoding="utf-8")
    pairs = list(load_pairs(SOURCE).items())
    for start in range(0, len(pairs), PART_SIZE):
        part = start // PART_SIZE + 1
        lines = [f"Part {part} of {-(-len(pairs) // PART_SIZE)}\n"]
        for pair_id, pair in pairs[start : start + PART_SIZE]:
            row = pair["bn"]
            lines.append(
                f"### {pair_id}\nQuestion: {row['question_bn']}\nSolution:\n{row['solution_bn']}\n"
                f"Answer: {row['answer']} {row['answer_unit']}\n"
            )
        (FOLDER / f"part_{part}.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote prompt.md and {-(-len(pairs) // PART_SIZE)} parts to {FOLDER}")


def read_verdicts(name: str, ids: set[str]) -> dict[str, tuple[str, str]]:
    verdicts = {}
    with open(FOLDER / f"{name}.csv", encoding="utf-8-sig", newline="") as file:
        for row in csv.reader(file):
            if not row or row[0].strip() in ("id", ""):
                continue
            pair_id, verdict, note = row[0].strip(), row[1].strip().lower(), ",".join(row[2:]).strip()
            if pair_id not in ids or verdict not in ("ok", "problem"):
                raise ValueError(f"{name}.csv: bad line {row}")
            verdicts[pair_id] = (verdict, note)
    missing = ids - verdicts.keys()
    if missing:
        raise ValueError(f"{name}.csv misses {len(missing)} items, e.g. {sorted(missing)[:3]}")
    return verdicts


def merge() -> None:
    with open(REVIEW, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    ids = {row["id"] for row in rows}
    found = {name: read_verdicts(name, ids) for name in REVIEWERS}
    agreed = 0
    for row in rows:
        notes = [f"{name}: {found[name][row['id']][1]}" for name in REVIEWERS if found[name][row["id"]][0] == "problem"]
        row["ok"] = "" if notes else "y"
        row["fix_note"] = " | ".join(notes)
        agreed += not notes
    with open(REVIEW, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Both AIs approved {agreed} of {len(rows)} items; {len(rows) - agreed} are left for you (ok column empty).")


if __name__ == "__main__":
    commands = {"export": export, "merge": merge}
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]]()
