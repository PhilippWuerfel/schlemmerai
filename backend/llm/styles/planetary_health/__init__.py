"""The Planetary Health Diet (EAT-Lancet Commission) as a cooking style.

`reference.json` holds the Commission's reference intakes per food group
(copied from the planetary-health-diet project). The prompt block is built
once and never contains anything per request, so it stays a cacheable prefix.
"""

import json
from pathlib import Path

NAME = "Planetary Health Diet"

REFERENCE = json.loads((Path(__file__).parent / "reference.json").read_text())


def _food_group(group: dict) -> str:
    if group["range_min_g"] is not None and group["range_max_g"] is not None:
        extent = f" (range {group['range_min_g']}-{group['range_max_g']} g)"
    elif group["range_note"]:
        extent = f" ({group['range_note']})"
    else:
        extent = ""
    return f"- {group['name']} [{group['category']}]: ~{group['reference_g_per_day']} g/day{extent}"


_BLOCK = "\n".join(
    [
        f"Cooking style: {NAME} ({REFERENCE['source']}).",
        "Lean towards plant-rich dishes: mostly vegetables, fruit, whole grains,",
        "legumes, and nuts; animal-sourced foods in small amounts. Treat the",
        "values below as orientation for a day's eating, not as a rule for one",
        "dish.",
        f"Daily energy basis: ~{REFERENCE['energy_target_kcal']} kcal. Reference intakes:",
        *(_food_group(group) for group in REFERENCE["food_groups"]),
        f"- Sodium: max {REFERENCE['sodium']['max_g_per_day']} g/day.",
        f"Source: {REFERENCE['citation']}",
    ]
)


def prompt_block() -> str:
    return _BLOCK
