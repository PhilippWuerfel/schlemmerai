import re

import pytest
from playwright.sync_api import Page, expect

from accounts.models import User
from pantry.catalog import load_ingredients
from pantry.models import ExcludedIngredient, PantryItem
from tests.e2e.conftest import DESKTOP, PHONE, log_in, next_page_loaded

pytestmark = pytest.mark.django_db(transaction=True)

STARTERS = ["Pflanzenöl", "Salz", "Wasser", "Zucker"]  # alphabetical


@pytest.fixture(autouse=True)
def ingredients(transactional_db):
    """The suggestions are loaded by a management command, not by migrations."""
    load_ingredients()


def register(page: Page, base: str, email: str) -> None:
    page.goto(f"{base}/accounts/signup/")
    page.get_by_label("E-Mail").fill(email)
    page.get_by_label("Passwort").fill("a-long-first-password")
    with next_page_loaded(page):
        page.get_by_role("button", name="Registrieren").click()
    with next_page_loaded(page):
        page.get_by_role("link", name="Weiter zur App").click()


@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_pantry_starts_with_the_basics(page: Page, live_server, csp_violations, viewport):
    page.set_viewport_size(viewport)
    register(page, live_server.url, "pantry@example.org")
    page.get_by_role("link", name="Vorrat").click()
    expect(page.get_by_role("heading", name="Vorrat")).to_be_visible()

    items = page.locator("#pantry-items")
    count = page.locator("#pantry-count")
    expect(items.get_by_role("listitem")).to_have_text(STARTERS)
    expect(count).to_have_text("4 Zutaten")

    # A removed starter stays absent.
    items.get_by_role("button", name="Pflanzenöl entfernen").click()
    expect(count).to_have_text("3 Zutaten")
    page.reload()
    expect(items.get_by_role("listitem")).to_have_text(STARTERS[1:])

    # Added back through the autocomplete; the field empties for the next one.
    search = page.get_by_role("searchbox", name="Zutat hinzufügen…")
    search.fill("pflanz")
    page.locator("#pantry-results").get_by_role("button", name="Pflanzenöl", exact=True).click()
    expect(count).to_have_text("4 Zutaten")
    expect(items.get_by_role("listitem")).to_have_text(STARTERS)
    expect(search).to_have_value("")
    expect(search).to_be_focused()

    # Enter adds the text as typed, even while suggestions are shown.
    search.fill("Käse")
    expect(page.locator("#pantry-results")).to_contain_text("Käsekuchen")
    search.press("Enter")
    expect(count).to_have_text("5 Zutaten")
    expect(items.get_by_role("listitem")).to_have_text(["Käse", *STARTERS])

    # The arrow keys pick a suggestion; Enter adds it.
    search.fill("tomatenm")
    expect(page.locator("#pantry-results")).to_contain_text("Tomatenmark")
    search.press("ArrowDown")  # the typed text
    page.keyboard.press("ArrowDown")  # the best suggestion
    page.keyboard.press("Enter")
    expect(count).to_have_text("6 Zutaten")
    expect(items.get_by_role("listitem")).to_have_text(
        ["Käse", "Pflanzenöl", "Salz", "Tomatenmark", "Wasser", "Zucker"]
    )

    # A name already in the list is pointed out; Enter keeps the field as typed.
    search.fill("salz")
    expect(page.locator("#pantry-results")).to_contain_text("„salz“ ist schon im Vorrat.")
    with page.expect_response(lambda r: r.url.endswith("/add/")) as response:
        search.press("Enter")
    assert response.value.status == 204
    expect(search).to_have_value("salz")
    expect(count).to_have_text("6 Zutaten")

    user = User.objects.get(email="pantry@example.org")
    assert PantryItem.objects.filter(user=user).count() == 6
    assert csp_violations == []


def test_excluded_ingredients_in_the_settings_card(page: Page, live_server, user, csp_violations):
    page.set_viewport_size(DESKTOP)
    log_in(page, live_server.url, user.email)
    page.goto(f"{live_server.url}/settings/")

    page.get_by_role("searchbox", name="Zutat ausschließen…").fill("haseln")
    page.locator("#excluded-results").get_by_role(
        "button", name=re.compile(r"^Haselnuss\b")
    ).first.click()
    items = page.locator("#excluded-items")
    expect(items.get_by_role("listitem")).to_have_text(["Haselnuss"])
    expect(page.locator("#excluded-count")).to_have_text("1 Zutat")

    items.get_by_role("button", name="Haselnuss entfernen").click()
    expect(items).to_have_text("Keine ausgeschlossenen Zutaten.")
    assert not ExcludedIngredient.objects.filter(user=user).exists()
    assert csp_violations == []


def test_excluded_ingredients_on_phone_have_their_own_screen(
    page: Page, live_server, user, csp_violations
):
    page.set_viewport_size(PHONE)
    log_in(page, live_server.url, user.email)
    with next_page_loaded(page):
        page.get_by_role("link", name="Einstellungen").click()
    with next_page_loaded(page):
        page.get_by_role("link", name=re.compile("Ausgeschlossene Zutaten")).click()
    expect(page).to_have_url(re.compile(r"/settings/excluded/$"))

    page.get_by_role("searchbox", name="Zutat ausschließen…").fill("haseln")
    page.locator("#excluded-results").get_by_role(
        "button", name=re.compile(r"^Haselnuss\b")
    ).first.click()
    expect(page.locator("#excluded-items").get_by_role("listitem")).to_have_text(["Haselnuss"])

    page.get_by_role("link", name="Zurück zu den Einstellungen").click()
    expect(page.get_by_role("link", name=re.compile("Ausgeschlossene Zutaten"))).to_contain_text(
        "1"
    )
    assert ExcludedIngredient.objects.filter(user=user).count() == 1
    assert csp_violations == []


@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_long_names_stay_on_one_line(page: Page, live_server, viewport, csp_violations):
    page.set_viewport_size(viewport)
    register(page, live_server.url, "long@example.org")
    user = User.objects.get(email="long@example.org")
    long_name = ("Sehr langer Name " * 12)[:200].strip()
    PantryItem.objects.create(user=user, name=long_name)
    PantryItem.objects.create(user=user, name="Rinderhackfleischbällchen" * 8)
    page.goto(f"{live_server.url}/pantry/")

    item = page.locator("#pantry-items").get_by_role("listitem").filter(has_text="Sehr langer")
    expect(item).to_have_attribute("title", long_name)
    layout = page.evaluate(
        """() => ({
          page: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          heights: [...document.querySelectorAll('#pantry-items li')]
            .map(li => li.getBoundingClientRect().height),
        })"""
    )
    assert layout["page"] == 0  # no sideways scrolling
    assert len(set(layout["heights"])) == 1  # long names are as tall as short ones
    label = item.locator("span").first
    assert label.evaluate("el => getComputedStyle(el).textOverflow") == "ellipsis"
    assert label.evaluate("el => el.scrollWidth > el.clientWidth")  # cut off
    assert csp_violations == []


def test_picker_shows_the_food_group_on_desktop_only(page: Page, live_server, user, csp_violations):
    log_in(page, live_server.url, user.email)
    page.goto(f"{live_server.url}/pantry/")
    search = page.get_by_role("searchbox", name="Zutat hinzufügen…")
    group = page.locator("#pantry-results").get_by_text("Gewürze und Würzmittel").first

    page.set_viewport_size(DESKTOP)
    search.fill("tomatenm")
    expect(group).to_be_visible()

    page.set_viewport_size(PHONE)
    expect(group).to_be_hidden()
    assert csp_violations == []


def test_picker_on_phone_sits_above_the_tab_bar_and_opens_upward(
    page: Page, live_server, user, csp_violations
):
    page.set_viewport_size(PHONE)
    log_in(page, live_server.url, user.email)
    page.goto(f"{live_server.url}/pantry/")
    search = page.get_by_role("searchbox", name="Zutat hinzufügen…")
    search.fill("tomatenm")
    results = page.locator("#pantry-results")
    expect(results).to_contain_text("Tomatenmark")

    box = search.bounding_box()
    tab_bar = page.locator("nav.dock").bounding_box()
    menu = results.bounding_box()
    typed = results.get_by_role("button", name="„tomatenm“ hinzufügen").bounding_box()
    assert box["y"] + box["height"] <= tab_bar["y"]  # the field sits above the tab bar
    assert menu["y"] + menu["height"] <= box["y"]  # the options open upward
    # The typed text is the option next to the field.
    assert typed["y"] + typed["height"] == pytest.approx(menu["y"] + menu["height"], abs=8)
    assert csp_violations == []
