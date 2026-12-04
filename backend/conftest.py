"""Test-wide setup for the backend."""

from django.conf import settings


def pytest_configure(config):
    # Hashing the test users' passwords with PBKDF2 took most of each test's
    # runtime; no test checks hashing strength. Set once per run: a
    # function-scoped fixture would trip Hypothesis' health check.
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
