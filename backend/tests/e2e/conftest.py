import pytest


@pytest.fixture
def csp_violations(page):
    """Collect Content Security Policy violations reported in the console."""
    violations = []
    page.on(
        "console",
        lambda msg: violations.append(msg.text) if "Content Security Policy" in msg.text else None,
    )
    return violations
