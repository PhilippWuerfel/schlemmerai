import pytest
from playwright.sync_api import Page, expect

from accounts.models import Diet
from recipes.services import save_recipe
from tests.e2e.conftest import DESKTOP, PHONE

pytestmark = pytest.mark.django_db(transaction=True)

VIEWPORTS = pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])


@VIEWPORTS
def test_saved_recipes_are_listed_newest_first(
    logged_in_page: Page, user, csp_violations, viewport
):
    page = logged_in_page
    page.set_viewport_size(viewport)
    save_recipe(user, title="Linsensuppe", minutes=40, servings=4, diet=Diet.VEGAN)
    long_title = ("Sehr langer Titel " * 11).strip()
    save_recipe(user, title=long_title, minutes=25, servings=1, diet=Diet.VEGETARIAN)

    page.get_by_role("link", name="Rezepte").click()

    expect(page.get_by_role("heading", name="Rezepte")).to_be_visible()
    expect(page.get_by_text("2 gespeicherte Rezepte")).to_be_visible()
    rows = page.locator("#recipes").get_by_role("listitem")
    expect(rows).to_have_text(
        [
            f"{long_title} Vegetarisch 1 Portion · 25 Min",
            "Linsensuppe Vegan 4 Portionen · 40 Min",
        ]
    )
    # A long title wraps instead of being cut off, and its badge moves below it.
    title = rows.first.get_by_text(long_title)
    assert title.evaluate("el => getComputedStyle(el).textOverflow") == "clip"
    title_box = title.bounding_box()
    badge_box = rows.first.get_by_text("Vegetarisch").bounding_box()
    assert badge_box["y"] >= title_box["y"] + title_box["height"]
    # A short title keeps its badge beside it; nothing scrolls sideways.
    short_box = rows.last.get_by_text("Linsensuppe").bounding_box()
    short_badge_box = rows.last.get_by_text("Vegan").bounding_box()
    assert short_badge_box["y"] < short_box["y"] + short_box["height"]
    assert page.evaluate(
        "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )
    assert csp_violations == []


@VIEWPORTS
def test_without_recipes_a_hint_links_to_cooking(
    logged_in_page: Page, live_server, csp_violations, viewport
):
    page = logged_in_page
    page.set_viewport_size(viewport)
    page.get_by_role("link", name="Rezepte").click()

    expect(page.get_by_text("Noch keine Rezepte")).to_be_visible()
    expect(page.get_by_text("Gespeicherte Rezepte erscheinen hier.")).to_be_visible()
    page.get_by_role("link", name="Zum Kochen").click()
    expect(page).to_have_url(f"{live_server.url}/")
    assert csp_violations == []
