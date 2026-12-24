import re
from decimal import Decimal
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils.html import strip_tags

from accounts.models import Diet
from accounts.tests.factories import UserFactory
from recipes.services import NewIngredient
from recipes.tests.factories import make_recipe

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("diet", "details"),
    [
        (Diet.VEGAN, "2 Portionen · 30 Min · Vegan"),
        (Diet.VEGETARIAN, "2 Portionen · 30 Min · Vegetarisch"),
        (Diet.PESCETARIAN, "2 Portionen · 30 Min · Pescetarisch"),
        (Diet.OMNIVORE, "2 Portionen · 30 Min"),
    ],
)
def test_every_diet_but_omnivore_is_shown(client, diet, details):
    user = UserFactory(language="de")
    make_recipe(user, title="Eintopf", minutes=30, servings=2, diet=diet)
    client.force_login(user)

    content = client.get(reverse("recipes")).content.decode()

    row = re.search(r"id=\"recipes\".*?<li>(.*?)</li>", content, re.DOTALL).group(1)
    assert " ".join(strip_tags(row).split()) == f"Eintopf {details}"


def test_recipes_of_other_users_never_appear(client):
    user, other = UserFactory(language="en"), UserFactory()
    make_recipe(user, title="My soup", minutes=30, servings=1, diet=Diet.VEGAN)
    make_recipe(other, title="Their soup", minutes=30, servings=2, diet=Diet.VEGAN)
    client.force_login(user)

    content = client.get(reverse("recipes")).content.decode()

    assert "My soup" in content
    assert "Their soup" not in content
    assert "1 saved recipe\n" in content


@pytest.mark.parametrize(
    ("language", "ingredient", "expected"),
    [
        ("en", NewIngredient("flour", Decimal("1.5"), "kg"), "1.5 kg flour"),
        ("de", NewIngredient("Mehl", Decimal("1.5"), "kg"), "1,5 kg Mehl"),
        ("de", NewIngredient("Safran", Decimal("0.25"), "g"), "0,25 g Safran"),
        ("de", NewIngredient("Linsen", 200, "g"), "200 g Linsen"),
        ("de", NewIngredient("Wasser", 1500, "ml"), "1500 ml Wasser"),
        ("de", NewIngredient("Zwiebel", 1), "1 Zwiebel"),
        ("de", NewIngredient("Salz"), "Salz"),
    ],
)
def test_amounts_follow_the_language_without_extra_zeros(client, language, ingredient, expected):
    user = UserFactory(language=language)
    recipe = make_recipe(user, ingredients=[ingredient])
    client.force_login(user)

    content = client.get(reverse("recipe", args=[recipe.id])).content.decode()

    row = re.search(
        r"<ul aria-labelledby=\"ingredients\".*?<li>(.*?)</li>", content, re.DOTALL
    ).group(1)
    assert " ".join(row.split()) == expected


def test_recipes_of_others_and_unknown_addresses_are_not_found(client):
    user, other = UserFactory(language="en"), UserFactory()
    theirs = make_recipe(other, title="Their soup")
    client.force_login(user)

    responses = [
        client.get(address)
        for address in (
            reverse("recipe", args=[theirs.id]),
            reverse("recipe", args=[uuid4()]),
            reverse("recipes") + "not-a-recipe/",
        )
    ]

    assert [response.status_code for response in responses] == [404, 404, 404]
    # The same page for all, so it does not tell that the recipe exists.
    assert len({response.content for response in responses}) == 1
