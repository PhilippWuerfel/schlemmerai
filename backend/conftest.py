"""Test-wide setup for the backend."""

import os

from django.conf import settings
from hypothesis import settings as hypothesis_settings

# ci: the default, brief. deep: on request (AGENTS.md), with more examples and
# longer sequences of steps.
hypothesis_settings.register_profile("ci", max_examples=100, stateful_step_count=30)
hypothesis_settings.register_profile("deep", max_examples=1000, stateful_step_count=60)
hypothesis_settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "ci"))


def pytest_configure(config):
    # Hashing the test users' passwords with PBKDF2 took most of each test's
    # runtime; no test checks hashing strength. Set once per run: a
    # function-scoped fixture would trip Hypothesis' health check.
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
