"""Test whether version 5 really beats the untrained model and save results/comparison_fresh2.json.

Three tests of the same difference, from least to most cautious:
  question   exact McNemar test, every question counted separately
  pair       the Bangla-digit and Western-digit copies of a question counted as one
  template   all questions built from one template counted as one
Pair and template use an exact sign-flip test: if training made no difference, each group's gain
was equally likely to be a loss of the same size.

    python -m scripts.compare_runs
"""

import json
from collections import Counter, defaultdict

from src.generator.build import ROOT

NEW = "qlora_v5_step216_fresh2_b1_zero_shot_bn"
OLD = [
    "baseline_fresh2_b1_zero_shot_bn",
    "baseline_fresh2_b2_zero_shot_en",
    "baseline_fresh2_b3_three_shot_bn",
    "baseline_fresh2_b4_three_shot_steps_bn",
]
GROUPS = {"question": "id", "pair": "pair_id", "template": "template_id"}


def sign_flip_p(gains: list[int]) -> float:
    """Exact two-sided p: share of all sign choices whose total is at least as far from 0."""
    totals = Counter({0: 1})
    for gain in gains:
        flipped = Counter()
        for total, ways in totals.items():
            flipped[total + gain] += ways
            flipped[total - gain] += ways
        totals = flipped
    extreme = sum(ways for total, ways in totals.items() if abs(total) >= abs(sum(gains)))
    return extreme / 2 ** len(gains)


def compare(old: list[dict], new: list[dict], metric: str) -> dict:
    after = {item["id"]: item[metric] for item in new}
    if after.keys() != {item["id"] for item in old}:
        raise ValueError("the two runs answered different questions")
    result = {}
    for name, key in GROUPS.items():
        gains = defaultdict(int)
        for item in old:
            gains[item[key]] += after[item["id"]] - item[metric]
        values = list(gains.values())
        result[name] = {
            "groups": len(values),
            "better": sum(v > 0 for v in values),
            "worse": sum(v < 0 for v in values),
            "p": round(sign_flip_p(values), 4),
        }
    return result


def main() -> None:
    def items(run):
        return json.loads((ROOT / f"results/{run}.json").read_text(encoding="utf-8"))["items"]

    result = {"new": NEW, "against": {}}
    for run in OLD:
        result["against"][run] = {m: compare(items(run), items(NEW), m) for m in ("strict", "tolerant")}
    path = ROOT / "results/comparison_fresh2.json"
    path.write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
    for run, metrics in result["against"].items():
        for metric, tests in metrics.items():
            print(run, metric, tests)


if __name__ == "__main__":
    main()
