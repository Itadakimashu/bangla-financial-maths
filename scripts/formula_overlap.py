"""Find test templates that compute the same formula as a training template, whatever the story.

The leakage check compares template names and question texts. This one compares the mathematics:
each solution is turned into one formula over the numbers in its question, and two templates match
if their formulas agree for every order of the inputs. Then the final test is scored separately on
templates with and without a match. Writes results/formula_overlap.json.

    python -m scripts.formula_overlap
"""

import itertools
import json
import re
from collections import Counter
from fractions import Fraction

from scripts.compare_runs import NEW, OLD, compare
from src.generator import TEMPLATES, make_example
from src.generator.build import ROOT
from src.numerals import find_numbers, parse_number

OPERATOR = re.compile(r" ([×÷+−]) ")
CONSTANTS = {Fraction(n) for n in (1, 2, 12, 100)}
PROBES = [Fraction(n) for n in (3, 7, 11, 19, 29, 41, 59)]
EXAMPLES = 12  # per template; a formula must appear in 3, so chance equal numbers don't count


def formula(row: dict):
    """(expression tree, number of inputs) for the final answer of one row."""
    question, known, count = {Fraction(x) for x in find_numbers(row["question_bn"])}, {}, 0

    def leaf(value: Fraction):
        nonlocal count
        if value not in known:
            if value in CONSTANTS or value not in question:
                return ("constant", value)
            known[value] = ("input", count)
            count += 1
        return known[value]

    for line in row["solution_bn"].split("\n"):
        expression, _, result = re.split(" ([=≈]) ", line.split(" = ", 1)[1])
        parts = OPERATOR.split(expression)
        tree = leaf(Fraction(parse_number(parts[0])))
        for operator, text in zip(parts[1::2], parts[2::2]):
            tree = (operator, tree, leaf(Fraction(parse_number(text))))
        known.setdefault(Fraction(find_numbers(result)[0]), tree)
    return tree, count


def work_out(tree, inputs) -> Fraction:
    if tree[0] == "input":
        return inputs[tree[1]]
    if tree[0] == "constant":
        return tree[1]
    a, b = work_out(tree[1], inputs), work_out(tree[2], inputs)
    return {"×": lambda: a * b, "÷": lambda: a / b, "+": lambda: a + b, "−": lambda: a - b}[tree[0]]()


def signature(row: dict):
    """Equal for two rows if their formulas are the same up to the order of the inputs."""
    tree, count = formula(row)
    if count > 6:
        return None
    try:
        return count, tuple(sorted(work_out(tree, inputs) for inputs in itertools.permutations(PROBES[:count])))
    except ZeroDivisionError:
        return None


def signatures(template_id: str) -> set:
    found = Counter(signature(make_example(template_id, i, "en", "plain")) for i in range(EXAMPLES))
    return {key for key, times in found.items() if key and times >= 3}


def main() -> None:
    with open(ROOT / "data/generated/train_v5.jsonl", encoding="utf-8") as file:
        trained = {json.loads(line)["template_id"] for line in file}
    known = {template_id: signatures(template_id) for template_id in TEMPLATES}
    result = {"not_compared": sorted(t for t in trained | set(TEMPLATES) if not known[t]), "same_formula": {}}
    for split in ("val", "test", "fresh", "fresh2"):
        names = [t for t, item in TEMPLATES.items() if item.split == split]
        matches = {t: sorted(u for u in trained if known[t] & known[u]) for t in names}
        result["same_formula"][split] = {t: found for t, found in matches.items() if found}

    old, new = (json.loads((ROOT / f"results/{run}.json").read_text(encoding="utf-8"))["items"] for run in (OLD[0], NEW))
    shared = set(result["same_formula"]["fresh2"])
    result["final_test"] = {"untrained": OLD[0], "fine_tuned": NEW}
    for name, wanted in (("same_formula_as_training", True), ("formula_not_in_training", False)):
        a, b = ([item for item in items if (item["template_id"] in shared) == wanted] for items in (old, new))
        result["final_test"][name] = {"questions": len(a)} | {
            metric: {"untrained": sum(i[metric] for i in a), "fine_tuned": sum(i[metric] for i in b), "tests": compare(a, b, metric)}
            for metric in ("strict", "tolerant")
        }
    path = ROOT / "results/formula_overlap.json"
    path.write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
