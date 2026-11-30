import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
IMPORT = re.compile(r"^\s*(from|import)\s+pydantic_ai\b", re.MULTILINE)


def test_only_the_llm_app_imports_pydantic_ai():
    """docs/decisions/llm-integration.md: the library stays replaceable."""
    offenders = [
        path.relative_to(BACKEND)
        for path in BACKEND.rglob("*.py")
        if not path.is_relative_to(BACKEND / "llm")
        and ".venv" not in path.parts
        and "node_modules" not in path.parts
        and IMPORT.search(path.read_text())
    ]
    assert offenders == []
