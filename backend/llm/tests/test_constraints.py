import pytest

from llm.constraints import ConstraintViolation, check, mentions, violations
from llm.schemas import GenerationRequest, Ingredient, Origin, Recipe

REQUEST = GenerationRequest(
    wish="Dinner",
    language="en",
    pantry=["Vegetable oil", "Onions", "Pasta"],
    pantry_only=False,
    excluded=["Coriander", "Red onion"],
    diet="vegetarian",
    servings=2,
    max_minutes=30,
    shown_titles=["Tomato Pasta"],
)


def ingredient(name, pantry_item=None, origin=Origin.PLANT):
    return Ingredient(name=name, amount="1", pantry_item=pantry_item, origin=origin)


def recipe(*ingredients, steps=("Cook.",), **fields):
    return Recipe(
        **{"title": "Onion Pasta", "minutes": 20, "servings": 2} | fields,
        ingredients=list(ingredients),
        steps=list(steps),
    )


def test_a_fitting_recipe_passes():
    ok = recipe(ingredient("Pasta", "Pasta"), ingredient("Onion", "onions"), ingredient("Basil"))
    assert violations(ok, REQUEST) == []


@pytest.mark.parametrize(
    ("bad", "reason"),
    [
        (recipe(servings=4), "serves 4"),
        (recipe(minutes=45), "takes 45 minutes"),
        (recipe(title="tomato pasta"), "repeats a title"),
        (recipe(ingredient("Bacon", origin=Origin.MEAT)), "meat does not fit vegetarian"),
        (recipe(ingredient("Anchovies", origin=Origin.FISH)), "fish does not fit"),
        (recipe(ingredient("Sesame oil", "Sesame oil")), "pantry entry 'Sesame oil' not found"),
        (recipe(ingredient("Fresh coriander")), "uses excluded 'Coriander'"),
        (recipe(steps=["Top with corianders."]), "uses excluded 'Coriander'"),
        (recipe(ingredient("Red onions")), "uses excluded 'Red onion'"),
    ],
)
def test_broken_hard_constraints_are_found(bad, reason):
    assert reason in "; ".join(violations(bad, REQUEST))


def test_pantry_only_mode_allows_only_pantry_entries():
    strict = REQUEST.model_copy(update={"pantry_only": True})
    found = violations(recipe(ingredient("Pasta", "Pasta"), ingredient("Basil")), strict)
    assert found == ["Basil: not in the pantry"]


@pytest.mark.parametrize(
    ("diet", "origin", "allowed"),
    [
        ("pescetarian", Origin.FISH, True),
        ("pescetarian", Origin.MEAT, False),
        ("vegetarian", Origin.DAIRY, True),
        ("vegetarian", Origin.HONEY, True),
        ("vegan", Origin.HONEY, False),
        ("vegan", Origin.EGG, False),
        ("omnivore", Origin.MEAT, True),
    ],
)
def test_diets(diet, origin, allowed):
    request = REQUEST.model_copy(update={"diet": diet})
    assert (violations(recipe(ingredient("X", origin=origin)), request) == []) is allowed


def test_partial_words_do_not_match():
    assert not mentions("Onion soup", "Red onion")
    assert not mentions("Eggplant", "Egg")
    assert mentions("Two eggs", "Egg")


def test_check_raises_with_the_title():
    with pytest.raises(ConstraintViolation, match="Onion Pasta: serves 4"):
        check(recipe(servings=4), REQUEST)
