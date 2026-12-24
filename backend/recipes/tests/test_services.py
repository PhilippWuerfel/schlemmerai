from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from accounts.models import Diet
from accounts.services import update_preferences
from accounts.tests.factories import UserFactory
from recipes import services
from recipes.services import NewIngredient
from recipes.tests.factories import make_recipe

pytestmark = pytest.mark.django_db


def test_the_diet_belongs_to_the_recipe_not_to_the_user():
    user = UserFactory(diet=Diet.OMNIVORE)
    make_recipe(user, diet=Diet.VEGAN)
    assert services.list_recipes(user).get().diet == Diet.VEGAN

    update_preferences(user, diet=Diet.PESCETARIAN)

    assert services.list_recipes(user).get().diet == Diet.VEGAN


@pytest.mark.parametrize(
    "change",
    [
        {"title": ""},
        {"title": "  "},
        {"title": "x" * 201},
        {"minutes": 0},
        {"servings": 0},
        {"servings": 13},
        {"diet": ""},
        {"diet": "keto"},
        {"ingredients": []},
        {"steps": []},
    ],
    ids=str,
)
def test_save_recipe_refuses_invalid_values(change):
    user = UserFactory()
    with pytest.raises(ValidationError) as error:
        make_recipe(user, **change)
    assert set(error.value.message_dict) == set(change)
    assert not services.list_recipes(user).exists()


@pytest.mark.parametrize(
    ("ingredient", "field"),
    [
        (NewIngredient(""), "name"),
        (NewIngredient("  "), "name"),
        (NewIngredient("x" * 201), "name"),
        (NewIngredient("Lentils", 0, "g"), "amount"),
        (NewIngredient("Lentils", -1, "g"), "amount"),
        (NewIngredient("Lentils", 1, "x" * 31), "unit"),
        (NewIngredient("Lentils", None, "g"), "__all__"),
    ],
    ids=str,
)
def test_save_recipe_refuses_an_invalid_ingredient(ingredient, field):
    user = UserFactory()
    with pytest.raises(ValidationError) as error:
        make_recipe(user, ingredients=[NewIngredient("Water", 1, "l"), ingredient])
    assert set(error.value.message_dict) == {field}
    assert not services.list_recipes(user).exists()


@pytest.mark.parametrize("step", ["", " \n ", "x" * 1001], ids=["empty", "blank", "too long"])
def test_save_recipe_refuses_an_invalid_step(step):
    user = UserFactory()
    with pytest.raises(ValidationError) as error:
        make_recipe(user, steps=["Boil the water.", step])
    assert set(error.value.message_dict) == {"text"}
    assert not services.list_recipes(user).exists()


def test_ingredients_and_steps_keep_their_order():
    user = UserFactory()
    make_recipe(
        user,
        ingredients=[
            NewIngredient("Zucchini", 2),
            NewIngredient("Milk", Decimal("1.5"), "l"),
            NewIngredient("Salt"),
            NewIngredient("Apple", 1),
        ],
        steps=["Slice.", "Boil.", "Add."],
    )

    recipe = services.list_recipes(user).get()
    # PostgreSQL often returns the rows in order by chance; require the sorting itself.
    assert recipe.ingredients.all().ordered and recipe.steps.all().ordered

    assert list(recipe.ingredients.values_list("name", "amount", "unit")) == [
        ("Zucchini", 2, ""),
        ("Milk", Decimal("1.5"), "l"),
        ("Salt", None, ""),
        ("Apple", 1, ""),
    ]
    assert list(recipe.steps.values_list("text", flat=True)) == ["Slice.", "Boil.", "Add."]


def test_save_recipe_strips_surrounding_whitespace():
    user = UserFactory()
    make_recipe(
        user,
        title=" Dal ",
        ingredients=[NewIngredient(" Lentils ", 200, " g "), NewIngredient("Salt", None, " ")],
        steps=[" Simmer.\n"],
    )

    recipe = services.list_recipes(user).get()

    assert recipe.title == "Dal"
    assert list(recipe.ingredients.values_list("name", "unit")) == [("Lentils", "g"), ("Salt", "")]
    assert recipe.steps.get().text == "Simmer."
