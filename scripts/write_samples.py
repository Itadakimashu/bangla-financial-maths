"""Write every phrasing of one dataset version's new templates for a language check.

python -m scripts.write_samples 3   ->   data/samples_v3.md
"""

import sys

from src.generator import TEMPLATES, make_example
from src.generator.build import ROOT
from src.generator.core import NUMBER_STYLES
from src.prompts import assistant_message

version = int(sys.argv[1])
new = sorted((t for t in TEMPLATES.values() if t.version == version), key=lambda t: t.family)
lines = [
    f"# Version {version} training templates",
    "",
    f"Every phrasing of the {len(new)} new templates, with one worked solution each.",
    "To report a problem, give the template name and the phrasing number.",
]
family = None
for item in new:
    if item.family != family:
        family = item.family
        lines += ["", f"## {family}"]
    found, index = {}, 0
    while len(found) < 3:
        row = make_example(item.template_id, index, "bn", NUMBER_STYLES[index % 3])
        found.setdefault(row["variant"], row)
        index += 1
    lines += ["", f"### {item.template_id}", ""]
    lines += [f"{n + 1}. {found[n]['question_bn']}" for n in sorted(found)]
    lines += ["", "Solution to 1:", "", "```text", assistant_message(found[0], worked=True)["content"], "```"]
path = ROOT / f"data/samples_v{version}.md"
path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(f"Wrote {path.relative_to(ROOT)}")
