from accounts.models import Diet, User
from recipes.models import Recipe
from recipes.services import NewIngredient, save_recipe

RECIPE = {
    "title": "Dal",
    "minutes": 30,
    "servings": 2,
    "diet": Diet.VEGAN,
    "ingredients": [NewIngredient("Lentils", 200, "g"), NewIngredient("Salt")],
    "steps": ["Simmer the lentils.", "Season with salt."],
}


def make_recipe(user: User, **changes) -> Recipe:
    """A saved recipe; pass only the values the test is about."""
    return save_recipe(user, **RECIPE | changes)
