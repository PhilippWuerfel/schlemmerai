import re

import pytest
from playwright.sync_api import Page, expect

from accounts.tests.factories import PASSWORD, UserFactory

DESKTOP = {"width": 1280, "height": 800}
PHONE = {"width": 390, "height": 844}


@pytest.fixture
def browser_context_args(browser_context_args):
    # The tests read German labels; the app falls back to English otherwise.
    return {**browser_context_args, "locale": "de-DE"}


@pytest.fixture
def csp_violations(page):
    """Collect Content Security Policy violations reported in the console."""
    violations = []
    page.on(
        "console",
        lambda msg: violations.append(msg.text) if "Content Security Policy" in msg.text else None,
    )
    return violations


def next_page_loaded(page: Page):
    """Wait in a `with` block for the page that its action opens.

    Without its stylesheet a page shows its desktop and phone variants at once,
    so a locator can match both; its scripts do not react to input yet either.
    """
    return page.expect_event("load")


def log_in(page: Page, base_url: str, email: str, password: str = PASSWORD) -> None:
    page.goto(f"{base_url}/accounts/login/")
    page.get_by_label("E-Mail").fill(email)
    page.get_by_label("Passwort").fill(password)
    with next_page_loaded(page):
        page.get_by_role("button", name="Anmelden").click()


@pytest.fixture
def user(db):
    return UserFactory(language="de")


@pytest.fixture
def logged_in_page(page: Page, live_server, user) -> Page:
    log_in(page, live_server.url, user.email)
    expect(page).to_have_url(re.compile(r"/$"))
    return page


def link_from_mail(message) -> str:
    return re.search(r"https?://\S+", message.body).group(0)
