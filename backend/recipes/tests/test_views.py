import pytest
from django.urls import reverse

from accounts.models import Diet
from accounts.tests.factories import UserFactory
from recipes.services import save_recipe

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("diet", "badge"),
    [
        (Diet.VEGAN, "Vegan"),
        (Diet.VEGETARIAN, "Vegetarisch"),
        (Diet.PESCETARIAN, "Pescetarisch"),
        (Diet.OMNIVORE, None),
    ],
)
def test_every_diet_but_omnivore_has_a_badge(client, diet, badge):
    user = UserFactory(language="de")
    save_recipe(user, title="Eintopf", minutes=30, servings=2, diet=diet)
    client.force_login(user)

    content = client.get(reverse("recipes")).content.decode()

    assert "Eintopf" in content
    shown = [
        label
        for label in ("Vegan", "Vegetarisch", "Pescetarisch", "Omnivor")
        if f">{label}</span>" in content
    ]
    assert shown == ([badge] if badge else [])
    assert ("badge" in content) == bool(badge)


def test_recipes_of_other_users_never_appear(client):
    user, other = UserFactory(language="en"), UserFactory()
    save_recipe(user, title="My soup", minutes=30, servings=1, diet=Diet.VEGAN)
    save_recipe(other, title="Their soup", minutes=30, servings=2, diet=Diet.VEGAN)
    client.force_login(user)

    content = client.get(reverse("recipes")).content.decode()

    assert "My soup" in content
    assert "Their soup" not in content
    assert "1 saved recipe\n" in content
