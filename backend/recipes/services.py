"""The user's saved recipes. Every query filters by the owner in the query itself."""

from collections.abc import Sequence
from decimal import Decimal
from typing import NamedTuple
from uuid import UUID

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import QuerySet
from django.utils.translation import gettext as _

from accounts.models import Diet, User
from recipes.models import Recipe, RecipeIngredient, RecipeStep


def list_recipes(user: User) -> QuerySet[Recipe]:
    """The user's recipes, newest first."""
    return Recipe.objects.filter(user=user)


def get_recipe(user: User, recipe_id: UUID) -> Recipe | None:
    """The user's recipe with its ingredients and steps, or None if they have no such recipe."""
    return (
        Recipe.objects.filter(user=user, id=recipe_id)
        .prefetch_related("ingredients", "steps")
        .first()
    )


class NewIngredient(NamedTuple):
    name: str
    amount: Decimal | int | None = None
    unit: str = ""


def save_recipe(
    user: User,
    *,
    title: str,
    minutes: int,
    servings: int,
    diet: Diet,
    ingredients: Sequence[NewIngredient],
    steps: Sequence[str],
) -> Recipe:
    """Save a recipe with its ingredients and steps, in the given order.

    `diet` is the strictest one the recipe fits, not the user's preference.
    Surrounding whitespace is removed, as forms do, so blank texts count as empty.
    """
    recipe = Recipe(user=user, title=title.strip(), minutes=minutes, servings=servings, diet=diet)
    recipe.full_clean()
    if not ingredients:
        raise ValidationError({"ingredients": _("A recipe needs at least one ingredient.")})
    if not steps:
        raise ValidationError({"steps": _("A recipe needs at least one step.")})
    ingredient_rows = [
        RecipeIngredient(
            recipe=recipe,
            position=position,
            name=ingredient.name.strip(),
            amount=ingredient.amount,
            unit=ingredient.unit.strip(),
        )
        for position, ingredient in enumerate(ingredients, start=1)
    ]
    step_rows = [
        RecipeStep(recipe=recipe, position=position, text=text.strip())
        for position, text in enumerate(steps, start=1)
    ]
    for row in (*ingredient_rows, *step_rows):
        row.full_clean(exclude=["recipe"])  # not saved yet
    with transaction.atomic():
        recipe.save()
        RecipeIngredient.objects.bulk_create(ingredient_rows)
        RecipeStep.objects.bulk_create(step_rows)
    return recipe
