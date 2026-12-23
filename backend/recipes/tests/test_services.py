import pytest
from django.core.exceptions import ValidationError

from accounts.models import Diet
from accounts.services import update_preferences
from accounts.tests.factories import UserFactory
from recipes import services

pytestmark = pytest.mark.django_db

DAL = {"title": "Dal", "minutes": 30, "servings": 2, "diet": Diet.VEGAN}


def test_the_diet_belongs_to_the_recipe_not_to_the_user():
    user = UserFactory(diet=Diet.OMNIVORE)
    services.save_recipe(user, **DAL)
    assert services.list_recipes(user).get().diet == Diet.VEGAN

    update_preferences(user, diet=Diet.PESCETARIAN)

    assert services.list_recipes(user).get().diet == Diet.VEGAN


@pytest.mark.parametrize(
    "change",
    [
        {"title": ""},
        {"title": "x" * 201},
        {"minutes": 0},
        {"servings": 0},
        {"servings": 13},
        {"diet": ""},
        {"diet": "keto"},
    ],
    ids=str,
)
def test_save_recipe_refuses_invalid_values(change):
    user = UserFactory()
    with pytest.raises(ValidationError) as error:
        services.save_recipe(user, **DAL | change)
    assert set(error.value.message_dict) == set(change)
    assert not services.list_recipes(user).exists()
