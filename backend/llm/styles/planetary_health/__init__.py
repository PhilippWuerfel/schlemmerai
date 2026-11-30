"""The Planetary Health Diet (EAT-Lancet Commission) as a cooking style.

Its reference values join this block later in MVP step 4.
"""

NAME = "Planetary Health Diet"

GUIDANCE = """\
Favour plant-rich dishes in the spirit of the Planetary Health Diet: mostly
vegetables, fruit, whole grains, legumes, and nuts; little red meat and sugar.
"""


def prompt_block() -> str:
    return f"Cooking style: {NAME}\n{GUIDANCE}"
