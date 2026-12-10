import re

import pytest
from django.urls import reverse

from accounts.tests.factories import UserFactory
from pantry import services
from pantry.catalog import load_ingredients
from pantry.models import ExcludedIngredient, Ingredient, PantryItem

pytestmark = pytest.mark.django_db

HTMX = {"HTTP_HX_REQUEST": "true"}
KINDS = [("pantry", PantryItem), ("excluded", ExcludedIngredient)]


@pytest.fixture
def user():
    return UserFactory(language="de")


def item(model, user, name):
    services.add_item(model, user, name)
    return model.objects.get(user=user, name=name)


def count_text(response, kind):
    """The text of the list's count element, whitespace collapsed."""
    match = re.search(
        rf'<span id="{kind}-count"[^>]*>(.*?)</span>', response.content.decode(), re.DOTALL
    )
    assert match, f"no {kind}-count element"
    return " ".join(match.group(1).split())


@pytest.mark.parametrize(
    "url",
    [
        "/pantry/",
        "/pantry/search/?name=lin",
        "/settings/excluded/",
        "/settings/excluded/search/?name=lin",
    ],
)
def test_pages_require_login(client, url):
    response = client.get(url)
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("account_login"))


@pytest.mark.parametrize("kind, model", KINDS)
def test_add_and_remove_require_login(client, user, kind, model):
    existing = item(model, user, "Käse")
    client.post(reverse(f"{kind}_add"), {"name": "Linse"})
    client.post(reverse(f"{kind}_remove", args=[existing.id]))
    assert list(model.objects.values_list("name", flat=True)) == ["Käse"]


def test_pantry_page_lists_the_users_items(client, user):
    services.add_item(PantryItem, user, "Linse rot")
    services.add_item(PantryItem, UserFactory(), "Fremd")
    client.force_login(user)
    response = client.get(reverse("pantry"))
    assert response.status_code == 200
    content = response.content.decode()
    assert "Linse rot" in content and "Fremd" not in content
    assert "1 Zutat" in content


@pytest.mark.parametrize("kind, model", KINDS)
def test_search_offers_the_typed_text_then_suggestions_in_the_ui_language(
    client, user, kind, model
):
    load_ingredients()
    services.add_item(model, user, "lentil flour")
    user.language = "en"
    user.save()
    client.force_login(user)
    content = client.get(reverse(f"{kind}_search"), {"name": " lent "}, **HTMX).content.decode()
    assert "Add “lent”" in content
    assert 'value="Lentil mature"' in content
    assert "Nuts, seeds, and legumes" in content
    assert "Lentil flour" not in content  # already in the list, ignoring case


def test_search_offers_only_the_typed_text_without_matches(client, user):
    client.force_login(user)
    content = client.get("/pantry/search/?name=xyzzy").content.decode()
    assert "„xyzzy“ hinzufügen" in content and 'name="suggestion"' not in content
    assert client.get("/pantry/search/?name=+").content.decode().strip() == ""


@pytest.mark.parametrize("kind, model", KINDS)
def test_add_with_htmx_returns_the_list_and_the_count(client, user, kind, model):
    client.force_login(user)
    response = client.post(reverse(f"{kind}_add"), {"name": "  Käse  "}, **HTMX)
    content = response.content.decode()
    assert f'id="{kind}-items"' in content and "Käse" in content
    assert f'id="{kind}-count"' in content and 'hx-swap-oob="true"' in content
    assert list(model.objects.filter(user=user).values_list("name", flat=True)) == ["Käse"]


@pytest.mark.parametrize("kind, model", KINDS)
def test_the_count_shown_matches_the_items(client, user, kind, model):
    services.add_item(model, UserFactory(), "Paprika")  # another user's item
    client.force_login(user)
    for name in ["Salz", "Pfeffer", "SALZ"]:
        client.post(reverse(f"{kind}_add"), {"name": name}, **HTMX)
    added = client.post(reverse(f"{kind}_add"), {"name": "Käse"}, **HTMX)
    assert count_text(added, kind) == "3 Zutaten"

    pepper = model.objects.get(user=user, name="Pfeffer")
    removed = client.post(reverse(f"{kind}_remove", args=[pepper.id]), **HTMX)

    assert [i.name for i in removed.context["picker"]["items"]] == ["Käse", "Salz"]
    assert count_text(removed, kind) == "2 Zutaten"


@pytest.mark.parametrize(
    "kind, model, hint",
    [
        ("pantry", PantryItem, "„salz“ ist schon im Vorrat."),
        ("excluded", ExcludedIngredient, "„salz“ ist schon ausgeschlossen."),
    ],
)
def test_search_says_when_the_typed_text_is_already_in_the_list(client, user, kind, model, hint):
    services.add_item(model, user, "Salz")
    client.force_login(user)
    content = client.get(reverse(f"{kind}_search"), {"name": "salz"}, **HTMX).content.decode()
    assert hint in content
    assert "hinzufügen" not in content


@pytest.mark.parametrize("kind, model", KINDS)
def test_add_of_a_name_already_in_the_list_changes_nothing(client, user, kind, model):
    services.add_item(model, user, "Salz")
    client.force_login(user)
    response = client.post(reverse(f"{kind}_add"), {"name": "salz"}, **HTMX)
    assert response.status_code == 204
    assert list(model.objects.filter(user=user).values_list("name", flat=True)) == ["Salz"]


@pytest.mark.parametrize("kind, model", KINDS)
def test_add_prefers_the_clicked_suggestion(client, user, kind, model):
    client.force_login(user)
    client.post(reverse(f"{kind}_add"), {"name": "käse", "suggestion": "Bergkäse"}, **HTMX)
    assert list(model.objects.values_list("name", flat=True)) == ["Bergkäse"]


@pytest.mark.parametrize("kind, model", KINDS)
def test_add_collapses_whitespace_and_keeps_up_to_200_characters(client, user, kind, model):
    client.force_login(user)
    longest = "x" * 200
    for name in ["  Linse \t  rot ", longest]:
        client.post(reverse(f"{kind}_add"), {"name": name}, **HTMX)
    assert set(model.objects.values_list("name", flat=True)) == {"Linse rot", longest}


@pytest.mark.parametrize("kind, model", KINDS)
def test_names_keep_their_language_when_the_language_changes(client, user, kind, model):
    Ingredient.objects.create(bls_code="R1", name_de="Salz", name_en="Salt", group="R")
    client.force_login(user)
    client.post(reverse(f"{kind}_add"), {"name": "Salz"}, **HTMX)
    client.post(reverse("settings"), {"language": "en"}, **HTMX)
    content = client.get(reverse(kind)).content.decode()
    assert '<html lang="en">' in content
    assert "Salz" in content and "Salt" not in content


@pytest.mark.parametrize("kind, model", KINDS)
def test_add_ignores_empty_and_too_long_names(client, user, kind, model):
    client.force_login(user)
    for name in ["", "   ", "x" * 201]:
        client.post(reverse(f"{kind}_add"), {"name": name}, **HTMX)
    assert not model.objects.exists()


@pytest.mark.parametrize("kind, model", KINDS)
def test_remove_touches_only_the_signed_in_user(client, user, kind, model):
    other = item(model, UserFactory(), "Käse")
    own = item(model, user, "Käse")
    client.force_login(user)
    client.post(reverse(f"{kind}_remove", args=[other.id]), **HTMX)
    client.post(reverse(f"{kind}_remove", args=[own.id]), **HTMX)
    assert list(model.objects.all()) == [other]


def test_settings_show_the_excluded_ingredients(client, user):
    services.add_item(ExcludedIngredient, user, "Koriander")
    client.force_login(user)
    content = client.get(reverse("settings")).content.decode()
    assert "Ausgeschlossene Zutaten" in content
    assert "Koriander" in content
    assert reverse("excluded") in content


@pytest.mark.parametrize(
    "language, heading", [("de", "Zutatendaten"), ("en", "Ingredient data"), ("fr", "Zutatendaten")]
)
def test_the_about_page_credits_the_suggestion_data(client, language, heading):
    content = client.get(reverse("about"), HTTP_ACCEPT_LANGUAGE=language).content.decode()
    assert f"<h2>{heading}</h2>" in content
    assert "Bundeslebensmittelschlüssel 4.0" in content
    assert "Max Rubner-Institut" in content and "CC BY 4.0" in content
