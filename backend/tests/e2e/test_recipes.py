import re

import pytest
from playwright.sync_api import Page, expect

from accounts.models import Diet
from recipes.services import NewIngredient
from recipes.tests.factories import make_recipe
from tests.e2e.conftest import DESKTOP, PHONE, next_page_loaded

pytestmark = pytest.mark.django_db(transaction=True)

VIEWPORTS = pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])


@VIEWPORTS
def test_saved_recipes_are_listed_newest_first(
    logged_in_page: Page, user, csp_violations, viewport
):
    page = logged_in_page
    page.set_viewport_size(viewport)
    make_recipe(user, title="Linsensuppe", minutes=40, servings=4, diet=Diet.VEGAN)
    long_title = ("Sehr langer Titel " * 11).strip()
    make_recipe(user, title=long_title, minutes=25, servings=1, diet=Diet.VEGETARIAN)

    with next_page_loaded(page):
        page.get_by_role("link", name="Rezepte").click()

    expect(page.get_by_role("heading", name="Rezepte")).to_be_visible()
    expect(page.get_by_text("2 gespeicherte Rezepte")).to_be_visible()
    rows = page.locator("#recipes").get_by_role("listitem")
    expect(rows).to_have_text(
        [
            f"{long_title} 1 Portion · 25 Min · Vegetarisch",
            "Linsensuppe 4 Portionen · 40 Min · Vegan",
        ]
    )
    # A long title wraps instead of being cut off; nothing scrolls sideways.
    title = rows.first.get_by_text(long_title)
    assert title.evaluate("el => getComputedStyle(el).textOverflow") == "clip"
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


@VIEWPORTS
def test_a_recipe_opens_from_the_list_and_leads_back(
    logged_in_page: Page, live_server, user, csp_violations, viewport
):
    page = logged_in_page
    page.set_viewport_size(viewport)
    make_recipe(user, title="Linsensuppe")
    make_recipe(
        user,
        title="Pfannkuchen",
        minutes=25,
        servings=1,
        diet=Diet.VEGETARIAN,
        ingredients=[NewIngredient("Milch", 250, "ml"), NewIngredient("Eier", 2)],
        steps=["Zutaten verrühren.", "In Butter ausbacken."],
    )
    list_url = f"{live_server.url}/recipes/"
    page.goto(list_url)

    with next_page_loaded(page):
        page.locator("#recipes").get_by_role("link", name="Pfannkuchen").click()

    main = page.get_by_role("main")
    expect(main.get_by_role("heading", level=1)).to_have_text("Pfannkuchen")
    expect(main.get_by_text("25 Min")).to_be_visible()
    expect(main.get_by_text("1 Portion")).to_be_visible()
    expect(main.get_by_text("Vegetarisch")).to_be_visible()
    expect(main.get_by_role("list", name="Zutaten").get_by_role("listitem")).to_have_text(
        ["250 ml Milch", "2 Eier"]
    )
    expect(main.get_by_role("list", name="Zubereitung").get_by_role("listitem")).to_have_text(
        [re.compile(r"1\s*Zutaten verrühren\."), re.compile(r"2\s*In Butter ausbacken\.")]
    )

    back = main if viewport == DESKTOP else page.get_by_role("banner")
    with next_page_loaded(page):
        back.get_by_role("link", name="Rezepte").click()
    expect(page).to_have_url(list_url)
    assert csp_violations == []


def test_a_recipe_opens_with_the_keyboard(logged_in_page: Page, live_server, user):
    page = logged_in_page
    make_recipe(user, title="Linsensuppe")
    page.goto(f"{live_server.url}/recipes/")
    row = page.locator("#recipes").get_by_role("link")

    # The last link before the list in the tab order.
    page.get_by_role("link", name="Einstellungen").focus()
    page.keyboard.press("Tab")
    expect(row).to_be_focused()
    with next_page_loaded(page):
        page.keyboard.press("Enter")

    expect(page.get_by_role("heading", level=1)).to_have_text("Linsensuppe")


@VIEWPORTS
def test_long_recipe_texts_wrap(logged_in_page: Page, live_server, user, viewport):
    page = logged_in_page
    page.set_viewport_size(viewport)
    long_word = "Donaudampfschifffahrt" * 9
    recipe = make_recipe(
        user,
        title=long_word,
        ingredients=[NewIngredient(long_word, 200, "g")],
        steps=[long_word],
    )

    page.goto(f"{live_server.url}/recipes/{recipe.id}/")

    assert page.evaluate(
        "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )
    texts = page.get_by_role("main").get_by_text(long_word)
    expect(texts).to_have_count(3)  # title, ingredient, step
    for text in texts.all():
        assert text.evaluate("el => el.scrollWidth <= el.clientWidth")
        assert text.evaluate("el => getComputedStyle(el).textOverflow") == "clip"
