"""Cooking style modules (docs/decisions/llm-integration.md).

A style module is a self-contained package that exposes `NAME` and
`prompt_block() -> str`: the guidance recipes lean towards when the user's
constraints and wish leave room. The MVP has one module.
"""

from llm.styles import planetary_health

DEFAULT = planetary_health
