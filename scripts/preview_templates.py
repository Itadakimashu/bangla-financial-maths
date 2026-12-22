"""Print one sample per template for checking the Bangla: python -m scripts.preview_templates"""

from src.generator import TEMPLATES, make_example
from src.generator.core import NUMBER_STYLES

for number, (template_id, item) in enumerate(TEMPLATES.items()):
    row = make_example(template_id, 0, "bn", NUMBER_STYLES[number % 3])
    print(f"[{item.split}] {template_id}\n{row['question_bn']}\n{row['solution_bn']}\n=> {row['answer']}\n")
