"""Chat prompts for the baselines, training and the fine-tuned model."""

import json
from decimal import Decimal

from src.generator.build import PATHS
from src.numerals import format_number
from src.worked import worked_solution

INSTRUCTION_BN = (
    "নিচের আর্থিক সমস্যাটি সমাধান করো। সংক্ষেপে ধাপে ধাপে হিসাব দেখাও। "
    "প্রয়োজন হলে উত্তর দুই দশমিক স্থান পর্যন্ত আসন্ন মানে লেখো। "
    "একদম শেষ লাইনে শুধু এই আকারে উত্তর লেখো:\nচূড়ান্ত উত্তর: <সংখ্যা>"
)
INSTRUCTION_EN = (
    "Solve the financial problem below. Show the calculation briefly, step by step. "
    "Round the answer to two decimal places if needed. "
    "On the very last line, write only the answer in this form:\nচূড়ান্ত উত্তর: <number>"
)

# condition -> (instruction, number of solved examples, long arithmetic in small steps as in training)
CONDITIONS = {
    "b1_zero_shot_bn": (INSTRUCTION_BN, 0, False),
    "b2_zero_shot_en": (INSTRUCTION_EN, 0, False),
    "b3_three_shot_bn": (INSTRUCTION_BN, 3, False),
    "b4_three_shot_steps_bn": (INSTRUCTION_BN, 3, True),
}
SHOT_TEMPLATES = ("vat_two_items", "ci_annual", "ms_savings")


def user_message(question: str, instruction: str = INSTRUCTION_BN) -> dict:
    return {"role": "user", "content": f"{instruction}\n\nসমস্যা: {question}"}


def assistant_message(row: dict, worked: bool = False) -> dict:
    """The reply the model should produce: solution steps, then the final line.

    worked=True writes long multiplications and divisions in small steps.
    """
    answer = Decimal(row["answer"])
    if answer == answer.to_integral_value():
        answer = answer.quantize(Decimal(1))
    style = "plain" if row["number_style"] == "plain" else "grouped"
    final = format_number(answer, row["digit_script"], style)
    solution = worked_solution(row) if worked else row["solution_bn"]
    return {"role": "assistant", "content": f"{solution}\nচূড়ান্ত উত্তর: {final}"}


def load_shots() -> dict[str, list[dict]]:
    """Worked examples per digit script: the first train row of each shot template."""
    with open(PATHS["train"], encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]
    return {
        script: [next(r for r in rows if r["template_id"] == t and r["digit_script"] == script) for t in SHOT_TEMPLATES]
        for script in ("bn", "en")
    }


def build_messages(row: dict, condition: str, shots: dict[str, list[dict]]) -> list[dict]:
    """Full chat for one question. Examples use the same digit script as the question."""
    instruction, count, worked = CONDITIONS[condition]
    messages = []
    for shot in shots[row["digit_script"]][:count]:
        messages += [user_message(shot["question_bn"], instruction), assistant_message(shot, worked)]
    return [*messages, user_message(row["question_bn"], instruction)]
