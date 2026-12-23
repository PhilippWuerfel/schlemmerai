"""The user's saved recipes. Every query filters by the owner in the query itself."""

from django.db.models import QuerySet

from accounts.models import Diet, User
from recipes.models import Recipe


def list_recipes(user: User) -> QuerySet[Recipe]:
    """The user's recipes, newest first."""
    return Recipe.objects.filter(user=user)


def save_recipe(user: User, *, title: str, minutes: int, servings: int, diet: Diet) -> Recipe:
    """Save a recipe; `diet` is the strictest one it fits, not the user's preference."""
    recipe = Recipe(user=user, title=title, minutes=minutes, servings=servings, diet=diet)
    recipe.full_clean()
    recipe.save()
    return recipe
