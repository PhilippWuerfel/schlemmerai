import re

import pytest
from django.urls import reverse
from django.utils.html import strip_tags

from accounts.models import Diet
from accounts.tests.factories import UserFactory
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

    row = re.search(r"<li class=\"px-4 py-3\">(.*?)</li>", content, re.DOTALL).group(1)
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
