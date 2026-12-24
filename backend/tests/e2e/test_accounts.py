import re

import pytest
from playwright.sync_api import Page, expect

from accounts.models import Diet, User
from tests.e2e.conftest import DESKTOP, PHONE, link_from_mail, log_in, next_page_loaded

pytestmark = pytest.mark.django_db(transaction=True)

EMAIL = "new-cook@example.org"
PASSWORD = "a-long-first-password"
NEW_PASSWORD = "a-long-second-password"


def test_account_lifecycle_on_desktop(page: Page, live_server, mailoutbox, csp_violations):
    page.set_viewport_size(DESKTOP)
    base = live_server.url

    # Register: signed in right away, asked to confirm the address.
    page.goto(f"{base}/accounts/signup/")
    page.get_by_label("E-Mail").fill(EMAIL)
    page.get_by_label("Passwort").fill(PASSWORD)
    expect(page.get_by_label("Sprache")).to_have_value("de")
    page.get_by_label("Ernährungsweise").select_option("vegetarian")
    page.get_by_role("button", name="Registrieren").click()
    expect(page.get_by_role("heading", name="Prüfe dein Postfach")).to_be_visible()
    page.get_by_role("link", name="Weiter zur App").click()
    expect(page.get_by_text("Bestätige deine E-Mail-Adresse")).to_be_visible()

    # Confirm via the mailed link.
    assert len(mailoutbox) == 1
    page.goto(link_from_mail(mailoutbox[0]))
    page.get_by_role("button", name="Bestätigen").click()
    expect(page.get_by_role("heading", name="Kochen")).to_be_visible()
    expect(page.get_by_text("Bestätige deine E-Mail-Adresse")).to_have_count(0)

    # Preferences chosen at signup are stored; later changes save on change
    # and survive a reload.
    assert User.objects.get(email=EMAIL).diet == Diet.VEGETARIAN
    page.goto(f"{base}/settings/")
    expect(page.locator("main").get_by_text("bestätigt").first).to_be_visible()
    expect(page.locator("#id_diet input[value=vegetarian]")).to_be_checked()
    with page.expect_response(re.compile(r"/settings/$")):
        page.get_by_text("Vegan", exact=True).first.click()
    with page.expect_response(re.compile(r"/settings/$")):
        page.locator("select[name=default_time_budget]").select_option("15")
    with page.expect_response(re.compile(r"/settings/$")):
        page.locator("form:visible [data-step='1']").click()
    page.reload()
    expect(page.locator("#id_diet input[value=vegan]")).to_be_checked()
    expect(page.locator("select[name=default_time_budget]")).to_have_value("15")
    expect(page.locator("input[name=default_servings]:visible")).to_have_value("3")
    user = User.objects.get(email=EMAIL)
    assert (user.diet, user.default_time_budget, user.default_servings) == (Diet.VEGAN, "15", 3)

    # Switching the language re-renders the whole app.
    with next_page_loaded(page):
        page.locator("select[name=language]").select_option("en")
    expect(page.get_by_role("heading", name="Settings", level=1)).to_be_visible()
    expect(page.locator("aside")).to_contain_text("Recipes")

    # Sign out (signed-out pages follow the browser language again), reset
    # the password by mail, sign in with the new one: English again.
    page.locator("main").get_by_role("button", name="Sign out").click()
    expect(page).to_have_url(re.compile(r"/accounts/login/"))
    page.get_by_role("link", name="Passwort vergessen?").click()
    page.get_by_label("E-Mail").fill(EMAIL)
    page.get_by_role("button", name="Passwort zurücksetzen").click()
    expect(page.get_by_role("heading", name="Passwort zurücksetzen")).to_be_visible()
    page.goto(link_from_mail(mailoutbox[-1]))
    page.locator("input[name=password1]").fill(NEW_PASSWORD)
    page.locator("input[name=password2]").fill(NEW_PASSWORD)
    page.get_by_role("button", name="Passwort ändern").click()
    expect(page.get_by_text("Dein Passwort wurde geändert.")).to_be_visible()
    log_in(page, base, EMAIL, NEW_PASSWORD)
    expect(page.get_by_role("heading", name="Cook")).to_be_visible()

    # Delete the account; signing in afterwards fails.
    page.goto(f"{base}/settings/")
    page.locator("main").get_by_role("button", name="Delete account").first.click()
    dialog = page.locator("dialog#delete-account")
    dialog.get_by_label("Password to confirm").fill(NEW_PASSWORD)
    dialog.get_by_role("button", name="Delete account").click()
    expect(page.get_by_text("Your account and all of its data have been deleted.")).to_be_visible()
    assert not User.objects.filter(email=EMAIL).exists()
    log_in(page, base, EMAIL, NEW_PASSWORD)
    expect(page).to_have_url(re.compile(r"/accounts/login/"))
    expect(page.locator("form [role=alert], form .errorlist").first).to_be_visible()

    assert csp_violations == []


def test_preferences_on_phone_use_sheets(page: Page, live_server, user, csp_violations):
    page.set_viewport_size(PHONE)
    log_in(page, live_server.url, user.email)
    with next_page_loaded(page):
        page.get_by_role("link", name="Einstellungen").click()

    page.get_by_role("button", name="Ernährungsweise").click()
    sheet = page.locator("dialog#sheet-diet")
    expect(sheet).to_be_visible()
    sheet.get_by_label("Vegetarisch").check()
    sheet.get_by_role("button", name="Übernehmen").click()
    expect(sheet).to_be_hidden()
    expect(page.get_by_role("button", name="Ernährungsweise")).to_contain_text("Vegetarisch")

    with page.expect_response(re.compile(r"/settings/$")):
        page.locator("form:visible [data-step='-1']").click()

    page.reload()
    expect(page.get_by_role("button", name="Ernährungsweise")).to_contain_text("Vegetarisch")
    expect(page.locator("input[name=default_servings]:visible")).to_have_value("1")
    user.refresh_from_db()
    assert (user.diet, user.default_servings) == (Diet.VEGETARIAN, 1)

    # Switching the language in its sheet re-renders the whole app.
    page.get_by_role("button", name="Sprache").click()
    sheet = page.locator("dialog#sheet-language")
    sheet.get_by_label("English").check()
    sheet.get_by_role("button", name="Übernehmen").click()
    expect(page.get_by_role("heading", name="Settings", level=1)).to_be_visible()
    expect(page.locator("nav").last).to_contain_text("Recipes")
    expect(page.get_by_role("button", name="Language")).to_contain_text("English")
    user.refresh_from_db()
    assert user.language == "en"

    assert csp_violations == []
