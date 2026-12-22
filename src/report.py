"""Draw the comparison charts and write the results tables from saved results files.

    python -m src.report

Writes results/chart_overall.png, chart_by_topic.png, chart_by_question_type.png, chart_mistakes.png
and results/tables.md.
"""

import csv
import json
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.generator.build import ROOT

RESULTS = ROOT / "results"
RUNS = {
    "Untrained, Bangla prompt": "baseline_fresh2_b1_zero_shot_bn",
    "Untrained, English prompt": "baseline_fresh2_b2_zero_shot_en",
    "Untrained, 3 examples": "baseline_fresh2_b3_three_shot_bn",
    "Untrained, 3 step-by-step examples": "baseline_fresh2_b4_three_shot_steps_bn",
    "Fine-tuned (version 5)": "qlora_v5_step216_fresh2_b1_zero_shot_bn",
}
OLD, NEW = "Untrained, Bangla prompt", "Fine-tuned (version 5)"
TOPICS = {
    "vat": "VAT", "discount": "Discount", "profit_loss": "Profit and loss", "percent_change": "Percent change",
    "simple_interest": "Simple interest", "compound_interest": "Compound interest", "currency": "Currency",
    "dps": "Savings (DPS)", "emi": "Loan EMI", "multi_step": "Multi-step",
}
KINDS = {
    "Digits": ("digit_script", {"bn": "Bangla", "en": "Western"}),
    "How numbers are written": (
        "number_style",
        {"plain": "Plain", "grouped": "With commas", "lakh_crore_words": "Lakh/crore words"},
    ),
    "Steps in the solution": ("steps", {2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7"}),
}
BLUE, ORANGE = "#257de0", "#f47230"  # untrained, fine-tuned
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


def percent(items: list[dict], metric: str = "strict") -> float:
    # + 1e-9: a half is rounded up (76.25 is shown as 76.3)
    return 100 * sum(item[metric] for item in items) / len(items) + 1e-9


def group(items: list[dict], key: str, value) -> list[dict]:
    return [item for item in items if item[key] == value]


def style(ax, title: str) -> None:
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=10)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(length=0, colors=MUTED, labelsize=9)
    ax.set_axisbelow(True)


def pair_bars(ax, labels: list[str], old: list[float], new: list[float], title: str) -> None:
    """Two columns per label: untrained and fine-tuned, percent exactly right."""
    width = 0.36
    for shift, values, colour, name in ((-0.2, old, BLUE, "Untrained"), (0.2, new, ORANGE, "Fine-tuned")):
        bars = ax.bar([x + shift for x in range(len(labels))], values, width, color=colour, label=name)
        ax.bar_label(bars, [f"{v:.0f}" for v in values], fontsize=8, color=INK, padding=2)
    ax.set_xticks(range(len(labels)), labels)
    ax.set_ylim(0, 108)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    style(ax, title)


def save(fig, name: str) -> None:
    fig.savefig(RESULTS / name, dpi=160, facecolor="white", bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)


def chart_overall(runs: dict) -> None:
    names = list(runs)[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.1), sharey=True)
    for ax, metric, title in zip(axes, ("strict", "tolerant"), ("Exactly right (%)", "Within 1% (%)")):
        values = [percent(runs[name], metric) for name in names]
        bars = ax.barh(names, values, 0.55, color=[ORANGE if name == NEW else BLUE for name in names])
        ax.bar_label(bars, [f"{v:.1f}" for v in values], fontsize=9, color=INK, padding=3)
        ax.set_xlim(0, 100)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        style(ax, title)
    axes[0].tick_params(axis="y", labelcolor=INK)
    save(fig, "chart_overall.png")


def chart_topics(runs: dict) -> None:
    def gain(topic):
        return percent(group(runs[NEW], "family", topic)) - percent(group(runs[OLD], "family", topic))

    topics = sorted(TOPICS, key=gain, reverse=True)
    old, new = ([percent(group(runs[name], "family", t)) for t in topics] for name in (OLD, NEW))
    fig, ax = plt.subplots(figsize=(11, 3.8))
    labels = [TOPICS[t].replace(" ", "\n", 1) for t in topics]
    pair_bars(ax, labels, old, new, "Exactly right by topic (%), 24 questions each, biggest gain first")
    ax.legend(frameon=False, fontsize=9, ncols=2, loc="lower right", bbox_to_anchor=(1, 1), labelcolor=INK)
    save(fig, "chart_by_topic.png")


def chart_kinds(runs: dict) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.6), width_ratios=[2, 3, 6], sharey=True)
    for ax, (title, (key, values)) in zip(axes, KINDS.items()):
        old, new = ([percent(group(runs[name], key, v)) for v in values] for name in (OLD, NEW))
        labels = [f"{label.replace(' ', chr(10), 1)}\n(n={len(group(runs[OLD], key, v))})" for v, label in values.items()]
        pair_bars(ax, labels, old, new, title)
    fig.legend(*axes[0].get_legend_handles_labels(), frameon=False, fontsize=9, ncols=2, loc="upper right",
               bbox_to_anchor=(0.9, 1.06), labelcolor=INK)
    fig.suptitle("Exactly right by kind of question (%)", x=0.125, y=1.04, ha="left", fontsize=12, color=INK)
    save(fig, "chart_by_question_type.png")


def mistakes() -> list[tuple[str, int]]:
    with open(RESULTS / "error_analysis.csv", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    kinds = Counter(row["mistake"] for row in rows)
    problems = Counter(row["method_problem"] for row in rows if row["mistake"] == "method")
    counts = [("Calculation slip only", kinds["calculation"])]
    counts += [(f"Method: {name}", number) for name, number in problems.most_common()]
    return counts + [("Method and calculation", kinds["both"])]


def chart_mistakes() -> None:
    names, numbers = zip(*reversed(mistakes()))
    fig, ax = plt.subplots(figsize=(7.5, 2.5))
    bars = ax.barh(names, numbers, 0.55, color=ORANGE)
    ax.bar_label(bars, fontsize=9, color=INK, padding=3)
    ax.set_xticks([])
    style(ax, f"What went wrong in {sum(numbers)} wrong answers from the fine-tuned model")
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", labelcolor=INK)
    save(fig, "chart_mistakes.png")


def tables(runs: dict) -> str:
    lines = ["| Model | Exactly right | Within 1% | No answer found |", "|---|---|---|---|"]
    for name, items in runs.items():
        missing = 100 * sum(item["predicted"] is None for item in items) / len(items)
        lines.append(f"| {name} | {percent(items):.1f}% | {percent(items, 'tolerant'):.1f}% | {missing:.1f}% |")
    breakdowns = {"Topic": ("family", TOPICS), **KINDS}
    for title, (key, values) in breakdowns.items():
        lines += ["", f"| {title} | Questions | Untrained | Fine-tuned |", "|---|---|---|---|"]
        for value, label in values.items():
            old, new = group(runs[OLD], key, value), group(runs[NEW], key, value)
            lines.append(f"| {label} | {len(old)} | {sum(i['strict'] for i in old)} | {sum(i['strict'] for i in new)} |")
    lines += ["", "| Mistake (hand-sorted sample) | Answers |", "|---|---|"]
    lines += [f"| {name} | {number} |" for name, number in mistakes()]
    return "\n".join(lines) + "\n"


def main() -> None:
    runs = {
        name: json.loads((RESULTS / f"{run}.json").read_text(encoding="utf-8"))["items"] for name, run in RUNS.items()
    }
    if len({frozenset(item["id"] for item in items) for items in runs.values()}) != 1:
        raise SystemExit("the runs answered different questions")
    plt.rcParams["font.family"] = ["DejaVu Sans"]
    chart_overall(runs)
    chart_topics(runs)
    chart_kinds(runs)
    chart_mistakes()
    text = tables(runs)
    (RESULTS / "tables.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
