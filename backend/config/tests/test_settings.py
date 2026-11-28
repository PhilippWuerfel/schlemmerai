import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]


def load_settings(**env) -> subprocess.CompletedProcess:
    """Import the settings module in a fresh interpreter with the given environment."""
    base = {
        "PATH": os.environ["PATH"],
        "DJANGO_SECRET_KEY": "test",
        "POSTGRES_HOST": "unused",
        "POSTGRES_DB": "unused",
        "POSTGRES_USER": "unused",
        "POSTGRES_PASSWORD": "unused",
    }
    return subprocess.run(
        [
            sys.executable,
            "-c",
            'import config.settings as s; print(s.MAILERS["default"]["BACKEND"])',
        ],
        cwd=BACKEND,
        env=base | env,
        capture_output=True,
        text=True,
    )


def test_production_requires_smtp():
    result = load_settings(DJANGO_DEBUG="false")
    assert result.returncode != 0
    assert "SMTP_HOST is required" in result.stderr


def test_production_requires_sender_address():
    result = load_settings(
        DJANGO_DEBUG="false", SMTP_HOST="smtp.example", SMTP_USER="u", SMTP_PASS="p"
    )
    assert result.returncode != 0
    assert "EMAIL_FROM is required" in result.stderr


def test_production_uses_smtp():
    result = load_settings(
        DJANGO_DEBUG="false",
        SMTP_HOST="smtp.example",
        SMTP_USER="u",
        SMTP_PASS="p",
        EMAIL_FROM="SchlemmerAI <no-reply@example.org>",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "django.core.mail.backends.smtp.EmailBackend"


def test_development_logs_mail_to_console():
    result = load_settings(DJANGO_DEBUG="true")
    assert result.stdout.strip() == "django.core.mail.backends.console.EmailBackend"
