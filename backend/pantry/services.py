"""The user's ingredient lists: the pantry and the excluded ingredients.

Both are per-user lists of names (`PantryItem`, `ExcludedIngredient`) and
share one set of functions; callers pass the model. Every query filters by
the owner in the query itself.
"""

import uuid

from django.db import IntegrityError, transaction
from django.db.models import QuerySet, Value
from django.db.models.functions import Lower
from django.utils import translation

from accounts.models import User
from pantry.basics import STARTERS
from pantry.models import ExcludedIngredient, PantryItem

IngredientList = type[PantryItem] | type[ExcludedIngredient]


def list_items(model: IngredientList, user: User) -> QuerySet:
    """The user's list in alphabetical order, ignoring case."""
    return model.objects.filter(user=user).order_by(Lower("name"))


def item_names(model: IngredientList, user: User) -> set[str]:
    """The lowercase names in the user's list (to leave out of suggestions).

    Lowercased by the database, as the unique constraint does (see contains).
    """
    return set(model.objects.filter(user=user).values_list(Lower("name"), flat=True))


def contains(model: IngredientList, user: User, name: str) -> bool:
    """Whether adding the name would change nothing.

    Asks the database with the unique constraint's own expression: Python's
    lower() differs on a few characters ("İ", a word-final "Σ"), and Django's
    iexact compares uppercase, which differs too ("ı" and "i").
    """
    return (
        model.objects.filter(user=user)
        .alias(lower_name=Lower("name"))
        .filter(lower_name=Lower(Value(name)))
        .exists()
    )


def add_item(model: IngredientList, user: User, name: str) -> bool:
    """Add the name; False if it is already in the list, in any case (no change)."""
    try:
        with transaction.atomic():
            model.objects.create(user=user, name=name)
    except IntegrityError:
        return False
    return True


def remove_item(model: IngredientList, user: User, item_id: uuid.UUID) -> None:
    """Idempotent; touches only the given user's list."""
    model.objects.filter(user=user, id=item_id).delete()


def seed_starter_pantry(user: User) -> None:
    """Add the starter ingredients in the user's language (at registration)."""
    with translation.override(user.language):
        for name in STARTERS:
            add_item(PantryItem, user, str(name))
